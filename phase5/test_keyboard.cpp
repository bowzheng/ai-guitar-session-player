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
    assert(!g.recoveries());
    std::cout<<rate<<" Hz keyboard passed\n";
 }
}
