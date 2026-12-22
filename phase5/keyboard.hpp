// SPDX-License-Identifier: AGPL-3.0-or-later
#pragma once
#include "../phase4/vg_processor.hpp"
#include <bit>

namespace grmg {
// Keep the 0.4 signal path for tagged performances. Keyboard notes own a
// physical string until released or stolen. All scheduling is sample-local.
class Keyboard {
    static constexpr int tuning[6]={40,45,50,55,59,64};
    struct Voice { int key=-1,channel=-1; bool pedal=false; };
    std::array<Voice,6> voices{};
    std::array<bool,16> pedals{};
    std::array<int,16> wheels{};
    std::array<int,16> mods{};
    int mode=-1,position=4;
    bool tagged=false;
    static bool press(VGMessage e){return (e.status>>4)==9 && e.value;}
    static bool tag(VGMessage e){
        return ((e.status&15)<6) && (((e.status>>4)==11 && e.key>=20 && e.key<=23)
            || (press(e) && e.key>=24 && e.key<=32));
    }
    void off(VGProcessor& g,int s) {
        if(voices[s].key>=0)g.send(128+s,voices[s].key,0);
        voices[s]={};
    }
    void bend(VGProcessor& g,int s,int ch){
        // Keyboard wheel spans two semitones up. VG performance files use 12.
        int raw=8192+std::max(0,wheels[ch])/6;
        g.send(224+s,raw&127,raw>>7);
    }
    void control(VGProcessor& g,VGMessage e){
        int ch=e.status&15,op=e.status>>4;
        if(op==14)wheels[ch]=e.key+128*e.value-8192;
        if(op==11){
            if(e.key==64)pedals[ch]=e.value>=64;
            if(e.key==1)mods[ch]=e.value/8;
            if(e.key==121){pedals[ch]=false;wheels[ch]=mods[ch]=0;}
            if(e.key==120 || e.key==123)pedals[ch]=false;
        }
        for(int s=0;s<6;s++){
            auto& v=voices[s];
            if(v.channel!=ch)continue;
            if(op==8 || (op==9 && !e.value)){
                if(v.key==e.key && !v.pedal){
                    if(pedals[ch])v.pedal=true;
                    else off(g,s);
                }
            }else if(op==14)bend(g,s,ch);
            else if(op==11){
                if(e.key==121)bend(g,s,ch);
                if(e.key==120)g.send(176+s,120,0);
                if(e.key==120 || e.key==123 || (v.pedal && !pedals[ch]))off(g,s);
            }
        }
    }
    // Search only monotone fingerings, at most 63 subsets. Preserve sounding
    // strings wherever possible and favor compact frets near the last chord.
    void chord(VGProcessor& g,std::array<VGMessage,6>& notes,int n,int art){
        if(!n)return;
        for(int i=1;i<n;i++){
            auto a=notes[i];int j=i;
            while(j && notes[j-1].key>a.key){notes[j]=notes[j-1];--j;}
            notes[j]=a;
        }
        int best=1000000,chosen=0;
        for(unsigned mask=1;mask<64;mask++){
            if(std::popcount(mask)!=n)continue;
            int j=0,cost=0,lo=20,hi=0;
            for(int s=0;s<6;s++)if(mask&(1u<<s)){
                auto a=notes[j++];int f=a.key-tuning[s];
                if(f<0 || f>19){cost=2000000;break;}
                if(f){lo=std::min(lo,f);hi=std::max(hi,f);}
                cost+=f?std::abs(position-f)*3+f:3;
                auto v=voices[s];
                if(v.key>=0)cost+=v.pedal?180:450;
                if(n==1 && (art==2 || art==3) && v.channel==(a.status&15)
                    && v.key!=a.key && !v.pedal && f && v.key>tuning[s])cost-=550;
                for(int k=0;k<6;k++)if(voices[k].key==a.key && voices[k].channel==(a.status&15) && k!=s)cost+=600;
            }
            cost+=std::max(0,hi-lo-3)*24;
            if(cost<best){best=cost;chosen=mask;}
        }
        if(!chosen){
            // Impossible chord in this tuning. Give the outer voices priority.
            if(n>1){for(int i=n/2;i+1<n;i++)notes[i]=notes[i+1];chord(g,notes,n-1,art);}
            return;
        }
        int j=0,sum=0,fretted=0;
        for(int s=0;s<6;s++)if(chosen&(1<<s)){
            auto a=notes[j++];int ch=a.status&15;
            for(int k=0;k<6;k++)if(k!=s && voices[k].key==a.key && voices[k].channel==ch)off(g,k);
            auto& v=voices[s];
            if(v.key>=0)off(g,s);
            v={a.key,ch,false};
            bend(g,s,ch);
            g.send(176+s,23,mods[ch]);
            g.send(144+s,a.key,a.value);
            int f=a.key-tuning[s];if(f){sum+=f;fretted++;}
        }
        if(fretted)position=std::clamp((sum+fretted/2)/fretted,2,15);
    }
public:
    void reset(){*this=Keyboard{};}
    bool isTagged()const{return tagged;}
    void process(VGProcessor& g,float* out,unsigned frames,std::span<const VGMessage> events,int input,int art){
        if(mode!=input){
            if(mode!=-1)g.reset();
            reset();mode=input;tagged=mode==2;
        }
        unsigned pos=0;
        while(!events.empty()){
            unsigned t=events.front().offset;
            if(t<pos || t>=frames){g.reset();reset();std::fill_n(out,frames,0.f);return;}
            size_t end=1;while(end<events.size() && events[end].offset==t)end++;
            auto group=events.first(end);events=events.subspan(end);
            if(!mode && !tagged && std::any_of(group.begin(),group.end(),tag)){
                for(int s=0;s<6;s++)if(voices[s].key>=0){
                    g.advance(out+pos,t-pos);pos=t;off(g,s);
                }
                tagged=true;
            }
            if(tagged){
                for(auto e:group){
                    if((e.status&15)>=6)continue;
                    int op=e.status>>4;
                    if(e.key>=24 && e.key<=32 && (op==8 || (op==9 && !e.value)))continue;
                    g.advance(out+pos,t-pos);pos=t;
                    g.send(e.status,e.key,e.value);
                }
            }else{
                g.advance(out+pos,t-pos);pos=t;
                std::array<VGMessage,6> notes{};int count=0;
                for(auto e:group){
                    if(!press(e)){control(g,e);continue;}
                    if(e.key<40 || e.key>83)continue;
                    int k=0;
                    while(k<count && (notes[k].key!=e.key || notes[k].status!=e.status))k++;
                    if(k<6){notes[k]=e;if(k==count)++count;}
                }
                chord(g,notes,count,art);
            }
        }
        g.advance(out+pos,frames-pos);
    }
};
}
