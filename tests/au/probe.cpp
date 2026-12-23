// SPDX-License-Identifier: AGPL-3.0-or-later
// Exercise the installed bundle even when the system registrar is unavailable.
#include <AudioToolbox/AudioToolbox.h>
#include <dlfcn.h>
#include <array>
#include <cmath>
#include <cstdio>
#include <cstdlib>
#include <cassert>
#include <fstream>
#include <iostream>
#include <vector>
#include <algorithm>
#define OK(expr) do { OSStatus err_=(expr); if(err_) {fprintf(stderr,"%s -> %d\n",#expr,int(err_));return 2;} } while(false)
struct Event {unsigned at,s,k,v;};
struct Stereo {UInt32 count=2; AudioBuffer buf[2];};
int main(int argc,char** argv){
 if(argc!=4)return 2;
 auto* lib=dlopen(argv[1],RTLD_NOW|RTLD_LOCAL);
 if(!lib){std::cerr<<dlerror()<<std::endl;return 3;}
 auto factory=reinterpret_cast<AudioComponentFactoryFunction>(dlsym(lib,"VirtualGuitarFactory"));
 assert(factory);
 AudioComponentDescription desc={'aumu','Vg04','BwZg',0,0};
 auto* au=factory(&desc);
 assert(au);
 OK(au->Open(au,nullptr));
 // Dispatch the public Audio Component selectors without a registrar.
 #define METHOD(api,selector) reinterpret_cast<decltype(&api)>(au->Lookup(selector))
 #define CALL(api,selector,...) METHOD(api,selector)(reinterpret_cast<AudioUnit>(au) __VA_OPT__(,) __VA_ARGS__)
 const double rate=std::atoi(argv[2]);const UInt32 block=std::atoi(argv[3]);
 AudioStreamBasicDescription f={rate,kAudioFormatLinearPCM,UInt32(kAudioFormatFlagsNativeFloatPacked)|kAudioFormatFlagIsNonInterleaved,4,1,4,2,32,0};
 OK(CALL(AudioUnitSetProperty,kAudioUnitSetPropertySelect,kAudioUnitProperty_StreamFormat,2,0,&f,sizeof(f)));
 OK(CALL(AudioUnitSetProperty,kAudioUnitSetPropertySelect,kAudioUnitProperty_MaximumFramesPerSlice,0,0,&block,sizeof(block)));
 OK(CALL(AudioUnitInitialize,kAudioUnitInitializeSelect));
 OK(CALL(AudioUnitSetParameter,kAudioUnitSetParameterSelect,0,0,0,.73,0));
 CFPropertyListRef state=nullptr;UInt32 size=sizeof(state);
 OK(CALL(AudioUnitGetProperty,kAudioUnitGetPropertySelect,kAudioUnitProperty_ClassInfo,0,0,&state,&size));
 OK(CALL(AudioUnitSetParameter,kAudioUnitSetParameterSelect,0,0,0,0,0));
 OK(CALL(AudioUnitSetProperty,kAudioUnitSetPropertySelect,kAudioUnitProperty_ClassInfo,0,0,&state,size));
 CFRelease(state);AudioUnitParameterValue value=0;
 OK(CALL(AudioUnitGetParameter,kAudioUnitGetParameterSelect,0,0,0,&value));assert(std::abs(value-.73)<.001);
 OK(CALL(AudioUnitSetParameter,kAudioUnitSetParameterSelect,0,0,0,1,0));
 std::string name;unsigned frames,count,repeats;
 while(std::cin>>name>>frames>>count>>repeats){
  assert(name.find('/')==std::string::npos && count && frames && repeats);
  if(name.size()>2 && name[0]=='P' && name[1]>='0' && name[1]<='3'){
   int preset=name[1]-'0';AUPreset choice{preset,CFSTR("Virtual Guitar")};
   OK(CALL(AudioUnitSetProperty,kAudioUnitSetPropertySelect,kAudioUnitProperty_PresentPreset,0,0,&choice,sizeof(choice)));
   CFPropertyListRef patch=nullptr;size=sizeof(patch);
   OK(CALL(AudioUnitGetProperty,kAudioUnitGetPropertySelect,kAudioUnitProperty_ClassInfo,0,0,&patch,&size));
   CFDataRef xml=CFPropertyListCreateData(nullptr,patch,kCFPropertyListXMLFormat_v1_0,0,nullptr);
   assert(xml);
   std::ofstream file(name.substr(0,name.find('.'))+".aupreset",std::ios::binary);
   file.write(reinterpret_cast<const char*>(CFDataGetBytePtr(xml)),CFDataGetLength(xml));assert(file.good());
   CFRelease(xml);CFRelease(patch);
  }
  std::vector<Event> events(count);
  for(auto& e:events)std::cin>>e.at>>e.s>>e.k>>e.v;
  std::vector<float> left(frames),right(frames),prior;
  AudioTimeStamp ts{};ts.mFlags=kAudioTimeStampSampleTimeValid;
  for(unsigned pass=0;pass<repeats;pass++){
   OK(CALL(AudioUnitReset,kAudioUnitResetSelect,0,0));
   size_t j=0;
   for(unsigned i=0;i<frames;i+=block){
    UInt32 n=std::min(block,frames-i);ts.mSampleTime=i;
    while(j<count && events[j].at<i+n){
     auto& e=events[j++];OK(CALL(MusicDeviceMIDIEvent,kMusicDeviceMIDIEventSelect,e.s,e.k,e.v,e.at-i));
    }
    Stereo b{2,{{1,4*n,left.data()+i},{1,4*n,right.data()+i}}};
    AudioUnitRenderActionFlags flags=0;
    OK(CALL(AudioUnitRender,kAudioUnitRenderSelect,&flags,&ts,0,n,reinterpret_cast<AudioBufferList*>(&b)));
   }
   assert(j==count && left==right);
   if(pass)assert(prior==left);
   else if(repeats>1)prior=left;
  }
  float peak=0;
  for(float a:left){assert(std::isfinite(a));peak=std::max(peak,std::abs(a));}
  assert(peak>1e-5f);
  std::ofstream out(name,std::ios::binary);out.write(reinterpret_cast<char*>(left.data()),4*frames);
  assert(out.good());std::cout<<name<<" peak="<<peak<<" repeats="<<repeats<<std::endl;
 }
 OK(CALL(AudioUnitUninitialize,kAudioUnitUninitializeSelect));OK(au->Close(au));
}
