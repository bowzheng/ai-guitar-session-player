// SPDX-License-Identifier: AGPL-3.0-or-later
// Standalone host simulator. Only VGProcessor::process and reset run under
// the allocation guard. File I/O, sorting and instrumentation belong here.
#include "vg_processor.hpp"
#include <chrono>
#include <cstdlib>
#include <fstream>
#include <iostream>
#include <new>
#include <cassert>
using namespace grmg;
static thread_local bool realtime=false;
void* operator new(size_t n) {
    if (realtime) std::abort();
    if(void* p=std::malloc(n?n:1)) return p;
    throw std::bad_alloc();
}
void operator delete(void* p) noexcept { if(realtime && p) std::abort(); std::free(p); }
void* operator new[](size_t n) { return ::operator new(n); }
void operator delete[](void* p) noexcept { ::operator delete(p); }

static void probe(VGProcessor& g) {
    float samples[256]{};
    auto run=[&](std::initializer_list<VGMessage> m){
        realtime=true;
        assert(g.process(samples,256,m));
        realtime=false;
    };
    for(int i=0;i<6;++i){
        constexpr int base[]={40,45,50,55,59,64};
        uint8_t key=base[i]+i, status=0x90+i;
        run({{71,status,key,115}});
        assert(g.held(i)==key && g.fret(i)==i);
        if(!i) assert(std::all_of(samples,samples+71,[](float f){return f==0;}));
    }
    run({{0,0xe4,85,74}});
    for(int n=0;n<12;++n) run({});
    assert(g.cents(4)>60 && std::abs(g.cents(5))<.01);
    run({{0,0x94,63,0},{0,0xb4,20,2},{0,0x94,65,77}});
    assert(g.held(4)==65 && g.fret(4)==6);
    run({{1,0x84,63,0},{10,0xb5,123,0},{12,0x96,70,120}});
    assert(g.held(4)==65 && g.held(5)==-1);
    run({{0,0x84,65,0},{0,0xb4,20,3},{0,0x94,70,80}});
    realtime=true;
    g.reset();
    realtime=false;
    for(int n=0;n<48;++n){
        run({});
        for(float f:samples) assert(f==0);
    }
    run({{0,0x94,64,100}});
    assert(g.cents(4)==0);
    VGMessage invalid[]={{34,0x94,64,100},{1,0x94,65,100}};
    assert(!g.process(samples,256,invalid) && g.held(4)==-1);
    assert(!g.process(samples,34,{invalid,1}));
    run({{0,0x90,39,90},{4,0x90,60,90},{29,0x91,25,100}});
    assert(g.held(0)==-1 && g.held(1)==-1);
    g.reset();
}

int main(int argc,char** argv){
    if(argc!=3) return 2;
    int rate=std::stoi(argv[1]), block=std::stoi(argv[2]);
    if(block<1 || block>4096) return 2;
    VGProcessor g(rate);
    probe(g);
    std::string path;
    unsigned frames,count,repeats;
    while(std::cin>>path>>frames>>count>>repeats){
        if(!frames || !repeats || count>2000000) return 2;
        std::vector<VGMessage> events(count), local(count);
        for(auto& m:events){
            int op,key,val;
            if(!(std::cin>>m.offset>>op>>key>>val) || m.offset>=frames ||
               op<128 || op>239 || key<0 || key>127 || val<0 || val>127) return 2;
            m.status=op; m.key=key; m.value=val;
        }
        std::vector<float> out(frames);
        std::vector<double> times;
        double total=0, peak=0;
        unsigned over=0;
        for(unsigned rep=0;rep<repeats;++rep){
            g.reset();
            size_t k=0;
            for(unsigned pos=0;pos<frames;){
                unsigned n=std::min<unsigned>(block,frames-pos);
                size_t used=0;
                while(k<count && events[k].offset<pos+n){
                    local[used]=events[k++];
                    local[used++].offset-=pos;
                }
                auto begin=std::chrono::steady_clock::now();
                realtime=true;
                bool ok=g.process(out.data()+pos,n,{local.data(),used});
                realtime=false;
                double secs=std::chrono::duration<double>(std::chrono::steady_clock::now()-begin).count();
                if(!ok) return 3;
                times.push_back(secs);
                total+=secs;
                over+=secs>double(block)/rate;
                pos+=n;
            }
            for(int i=0;i<6;++i) assert(g.held(i)==-1);
            for(float f:out){
                assert(std::isfinite(f));
                peak=std::max(peak,double(std::abs(f)));
            }
            assert(g.recoveries()==0 && peak>1e-7);
        }
        std::sort(times.begin(),times.end());
        std::ofstream stream(path,std::ios::binary);
        if(!stream.write(reinterpret_cast<char*>(out.data()),frames*sizeof(float))) return 4;
        std::cout<<path<<" peak="<<peak<<" load="<<100*total*rate/frames/repeats
                 <<"% p99_ms="<<1000*times[times.size()*99/100]<<" over_budget="<<over
                 <<"/"<<times.size()<<" audio_s="<<double(frames)*repeats/rate<<std::endl;
    }
    return std::cin.eof()?0:2;
}
