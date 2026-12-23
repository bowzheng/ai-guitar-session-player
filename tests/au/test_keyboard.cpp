#include "keyboard.hpp"
#include <cassert>
#include <iostream>
using namespace grmg;
static thread_local bool live=false;
void* operator new(size_t n){if(live)std::abort();if(auto p=malloc(n?n:1))return p;throw std::bad_alloc();}
void operator delete(void* p) noexcept {if(live && p)std::abort();free(p);}
void* operator new[](size_t n){return ::operator new(n);}
void operator delete[](void* p) noexcept {::operator delete(p);}
int main(){
 for(int rate:{44100,48000}){
    VGProcessor g(rate);
    Keyboard kb;
    float samples[256];
    auto run=[&](std::initializer_list<VGMessage> list,int mode=0,int art=0){
        live=true;kb.process(g,samples,256,list,mode,art);live=false;
        for(float v:samples)assert(std::isfinite(v));
    };
    auto held=[&](){int count=0;for(int s=0;s<6;s++)count+=g.held(s)>=0;return count;};
    run({{2,144,64,100},{2,144,40,90},{2,144,59,90},{2,144,55,90},{2,144,50,90},{2,144,45,90}});
    assert(held()==6 && g.held(5)==64 && g.held(0)==40);
    run({{0,176,64,127},{17,128,40,32}});
    assert(held()==6);
    run({{0,176,64,0}});
    assert(held()==5 && g.held(0)<0);
    run({{0,176,123,0}});assert(!held());
    for(int k=40;k<=83;k++){
        run({{0,159,uint8_t(k),96}});assert(held()==1);
        run({{0,159,uint8_t(k),0}});assert(!held());
    }
    run({{0,144,39,100},{0,144,84,100}});assert(!held());
    run({{0,144,60,100},{0,144,64,90},{0,144,67,95}});
    assert(held()==3);
    run({{0,144,60,87}});assert(held()==3);
    run({{3,176,120,0}});assert(!held());
    run({{0,176,20,0},{0,144,45,94},{0,149,66,72}});
    assert(kb.isTagged() && g.held(0)==45 && g.held(5)==66);
    run({{0,144,62,100}},1);assert(!kb.isTagged() && held()==1);
    run({{0,144,64,100}},1,2);assert(held()==1);
    for(int i=0;i<75;i++){
        live=true;g.controls(i%3,i,i%2,i%7,i%11);live=false;
        run({{0,144,uint8_t(60+i%9),100},{102,176,123,0}},1,i%7);
    }
    // The readout follows the actual voice, not a controller prepared for a later note.
    using A=vg::Attack;
    using D=vg::StringDisplay;
    g.reset();kb.reset();g.controls(0,0,false,0,10);
    auto string0=[&](){
        live=true;auto d=g.display(0);live=false;
        return d;
    };
    run({{0,176,20,2},{0,144,45,96}});
    assert(string0().attack==A::Pick && string0().fret==5);
    run({{0,128,45,0},{0,144,48,96}});
    assert(string0().attack==A::Hammer);
    run({{0,128,48,0},{0,144,46,96}});
    assert(string0().attack==A::Pull);
    run({{0,176,21,88},{0,176,20,3},{0,176,22,127},{0,176,23,12}});
    assert(string0().attack==A::Pull && string0().flags==0);
    run({{0,128,46,0},{0,144,43,90}});
    assert(string0().attack==A::SlideDown && !string0().has(D::Up));
    run({{0,128,43,0}});
    assert(string0()==D{});
    run({{0,176,20,0},{0,176,72,0},{0,144,44,90}});
    auto before=string0();
    assert(before.has(D::Palm) && before.has(D::Choke) && before.has(D::Up) && before.has(D::Vibrato));
    run({{0,224,0,72},{0,176,21,0},{0,176,23,0}});
    assert(string0().has(D::Bend) && string0().has(D::Palm) && string0().has(D::Vibrato));
    run({{0,224,0,64}});
    assert(string0()==before);
    run({{0,176,123,0},{0,144,30,90},{0,144,40,91}});
    assert(string0().attack==A::Harmonic && string0().fret==0);
    run({{0,144,31,90},{0,144,46,91}});
    assert(string0().attack==A::Tap);
    g.reset();kb.reset();g.controls(0,75,true,1,10);
    run({{0,144,42,90}},1,1);
    assert(string0().attack==A::Dead && string0().has(D::Palm) && string0().has(D::Choke));
    run({{0,176,64,127},{1,128,42,0}},1,1);
    assert(string0().fret==2);
    run({{0,176,64,0}},1,1);
    assert(string0()==D{});
    assert(!g.recoveries());
    std::cout<<rate<<" Hz keyboard passed\n";
 }
}
