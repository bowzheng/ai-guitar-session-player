// SPDX-License-Identifier: AGPL-3.0-or-later
#include <iostream>
#include <fstream>
#include "grm/core/offline_renderer.hpp"
#include "grm/tests/support/rigs.hpp"
using namespace grmg;
int main(){
 auto cfg=rigs::named("pickup");cfg.imperfection=0;cfg.human_amount=.19;cfg.body_amount=0;cfg.string_set=2;
 OfflineRenderer r(cfg,48000);
 int bars,seed,count; double tempo; std::string id;
 while(std::cin>>id>>tempo>>bars>>seed>>count){
 auto song=Song::blank(bars);song.tempo=tempo;
 for(int i=0;i<count;i++){
 models::RollNote n;double bend;bool up;
 if(!(std::cin>>n.string>>n.fret>>n.start>>n.length>>n.velocity>>n.palm>>n.dead>>n.attack>>bend>>up>>n.vibrato))return 2;
 if(bend)n.bend={{0,0},{.35,bend},{.68,bend},{.95,0}};
 n.end=models::RollNote::stop;song.notes.push_back(n);
 song.set_pick(n.start,PickStroke::directed(up));
 }
 std::ofstream(id+".grm")<<song.to_text();
 auto take=r.render_song(song,seed,240.0/tempo);
 std::ofstream f(id+".raw",std::ios::binary);
 f.write((const char*)take.pickup.data(),take.pickup.size()*sizeof(double));
 if(!f)return 3;
 std::cout<<id<<" "<<count<<" notes "<<r.performance()->events.size()<<" events "<<take.pickup.size()<<" frames"<<std::endl;
 }
}
