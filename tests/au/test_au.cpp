// SPDX-License-Identifier: AGPL-3.0-or-later
// Run from a regular Mac terminal with an installed plug-in and the system registrar.
#include <AudioToolbox/AudioToolbox.h>
#include <CoreFoundation/CoreFoundation.h>
#include <cassert>
#include <cmath>
#include <algorithm>
#include <iostream>
#include <fstream>
#include <string>
#include "params.hpp"

#define CHECK(call) do{OSStatus result=(call);if(result){std::cerr<<#call<<" error "<<result<<"\n";return 2;}}while(0)
int main(int argc,char** argv){
    AudioComponentDescription d={'aumu','Vg04','BwZg',0,0};
    auto component=AudioComponentFindNext(nullptr,&d);
    if(!component){std::cerr<<"Virtual Guitar is not registered\n";return 1;}
    AudioUnit au=nullptr;CHECK(AudioComponentInstanceNew(component,&au));
    AudioStreamBasicDescription format={48000,kAudioFormatLinearPCM,UInt32(kAudioFormatFlagsNativeFloatPacked)|kAudioFormatFlagIsNonInterleaved,4,1,4,1,32,0};
    CHECK(AudioUnitSetProperty(au,kAudioUnitProperty_StreamFormat,2,0,&format,sizeof(format)));
    CHECK(AudioUnitInitialize(au));
    CFArrayRef presets=nullptr;UInt32 bytes=sizeof(presets);
    CHECK(AudioUnitGetProperty(au,kAudioUnitProperty_FactoryPresets,0,0,&presets,&bytes));
    assert(CFArrayGetCount(presets)==4);
    double energy[4]{};
    for(int i=0;i<4;i++){
        auto p=(const AUPreset*)CFArrayGetValueAtIndex(presets,i);
        CHECK(AudioUnitSetProperty(au,kAudioUnitProperty_PresentPreset,0,0,p,sizeof(*p)));
        CFPropertyListRef saved=nullptr;bytes=sizeof(saved);
        CHECK(AudioUnitGetProperty(au,kAudioUnitProperty_ClassInfo,0,0,&saved,&bytes));
        for(unsigned j=0;j<vg::Count;j++)CHECK(AudioUnitSetParameter(au,j,0,0,0,0));
        if(argc==2){
            auto path=std::string(argv[1])+"/Virtual Guitar "+vg::patches[i].name+".aupreset";
            std::ifstream inp(path,std::ios::binary);assert(inp);
            std::string xml((std::istreambuf_iterator<char>(inp)),{});
            CFDataRef data=CFDataCreate(nullptr,reinterpret_cast<const UInt8*>(xml.data()),xml.size());
            CFRelease(saved);
            saved=CFPropertyListCreateWithData(nullptr,data,kCFPropertyListImmutable,nullptr,nullptr);
            CFRelease(data);assert(saved);
        }
        CHECK(AudioUnitSetProperty(au,kAudioUnitProperty_ClassInfo,0,0,&saved,bytes));CFRelease(saved);
        for(unsigned j=0;j<vg::Count;j++){
            float read=0;CHECK(AudioUnitGetParameter(au,j,0,0,&read));
            assert(std::abs(read-vg::patches[i].values[j])<.001f);
        }
        CHECK(AudioUnitReset(au,0,0));
        for(int note:{40,47,52,55,59,64})CHECK(MusicDeviceMIDIEvent(au,144,note,96,10));
        for(int b=0;b<200;b++){
            if(b==120)for(int note:{40,47,52,55,59,64})CHECK(MusicDeviceMIDIEvent(au,128,note,0,0));
            float pcm[128];AudioBufferList output{1,{{1,sizeof(pcm),pcm}}};
            AudioTimeStamp ts{};ts.mFlags=kAudioTimeStampSampleTimeValid;ts.mSampleTime=b*128;
            AudioUnitRenderActionFlags flags=0;CHECK(AudioUnitRender(au,&flags,&ts,0,128,&output));
            if(b==1 || b==121){
                vg::Status view{};bytes=sizeof(view);
                CHECK(AudioUnitGetProperty(au,vg::Display,0,0,&view,&bytes));
                assert(view.mode==1);
                vg::Performance live{};bytes=sizeof(live);
                CHECK(AudioUnitGetProperty(au,vg::PerformanceDisplay,0,0,&live,&bytes));
                assert(bytes==sizeof(live) && live.mode==view.mode);
                for(int s=0;s<6;s++){
                    assert(live.strings[s].fret==view.frets[s]);
                    if(b==1)assert(view.frets[s]>=0);
                    else assert(live.strings[s]==vg::StringDisplay{});
                }
            }
            for(float x:pcm){assert(std::isfinite(x));energy[i]+=x*x;}
        }
        assert(energy[i]>.01);
        for(int j=0;j<i;j++)assert(std::abs(energy[i]-energy[j])>.001);
        std::cout<<vg::patches[i].name<<" restored, chord energy "<<energy[i]<<"\n";
    }
    CFRelease(presets);CHECK(AudioUnitUninitialize(au));CHECK(AudioComponentInstanceDispose(au));
}
