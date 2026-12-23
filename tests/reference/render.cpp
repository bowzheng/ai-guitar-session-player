// SPDX-License-Identifier: AGPL-3.0-or-later
#include <fstream>
#include <iostream>
#include "grm/core/offline.hpp"
#include "grm/core/offline_renderer.hpp"
#include "grm/tests/support/rigs.hpp"
using namespace grmg;
void dump(std::string id,const std::vector<double>& a){
 std::ofstream f("raw/"+id,std::ios::binary); f.write((const char*)a.data(),a.size()*8);
}
int main(){
 auto cfg=rigs::named("pickup");cfg.imperfection=0;cfg.human_amount=.25;cfg.body_amount=0;cfg.string_set=2;
 OfflineRenderer r(cfg,48000);
 std::string id,mode;int count;
 while(std::cin>>id>>mode>>count){
 auto song=Song::blank(2);song.tempo=100;
 for(int i=0;i<count;i++){
 models::RollNote n;int bend;
 std::cin>>n.string>>n.fret>>n.start>>n.length>>n.velocity>>n.palm>>n.dead>>n.attack>>bend;
 if(bend)n.bend={{0,0},{.35,2},{.68,2},{.95,0}};
 n.end=models::RollNote::stop;song.notes.push_back(n);
 }
 std::ofstream("raw/"+id+".txt")<<song.to_text();
 auto take=r.render_song(song,42,2.4);
 dump(id+".di",take.pickup);
 auto model=amp_model(rigs::named(mode).amp,nullptr,48000);
 AmpRig amp;amp.prepare(48000);amp.set_model(model);
 std::vector<float> a(take.pickup.begin(),take.pickup.end());
 amp.process(a.data(),a.size());
 std::vector<double> v(a.begin(),a.end());dump(id+".amp",v);
 auto room=body_and_room(v,r.model());
 dump(id+".L",room[0]);dump(id+".R",room[1]);
 std::cout<<id<<" "<<r.performance()->events.size()<<" events "<<v.size()<<" samples "<<room[0].size()<<std::endl;
 }
}
