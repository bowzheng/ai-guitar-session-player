// SPDX-License-Identifier: AGPL-3.0-or-later
// Offscreen integration test. Load only the panel published by this AU.
#import <Cocoa/Cocoa.h>
#import <AudioToolbox/AudioToolbox.h>
#import <AudioToolbox/AUCocoaUIView.h>
#include <cassert>
#include "params.hpp"

// Render a real six-string performance before creating the view. The screenshot
// exercises the same read-only property used by the live refresh timer.
static void play(AudioUnit au){
    auto event=[&](int s,int k,int v,int offset=0){
        assert(MusicDeviceMIDIEvent(au,s,k,v,offset)==noErr);
    };
    event(176,21,92);event(144,45,100);
    event(177,20,1);event(177,22,127);event(145,52,90);
    event(146,55,90);event(130,55,0,48);event(178,20,2,48);event(146,57,96,48);
    event(147,62,92);event(131,62,0,48);event(179,20,3,48);event(147,64,96,48);
    event(180,23,8);event(148,69,100);event(228,0,72,32);
    event(181,20,6);event(149,76,90);
    float pcm[128]{};
    AudioBufferList output{1,{{1,sizeof(pcm),pcm}}};
    AudioTimeStamp ts{};ts.mFlags=kAudioTimeStampSampleTimeValid;
    AudioUnitRenderActionFlags flags=0;
    assert(AudioUnitRender(au,&flags,&ts,0,128,&output)==noErr);
    vg::Performance state{};UInt32 size=sizeof(state);
    assert(AudioUnitGetProperty(au,vg::PerformanceDisplay,0,0,&state,&size)==noErr);
    using A=vg::Attack;
    using D=vg::StringDisplay;
    auto& s=state.strings;
    assert(size==sizeof(state) && state.mode==2);
    assert(s[0].has(D::Palm) && s[1].attack==A::Dead && s[1].has(D::Up));
    assert(s[2].attack==A::Hammer && s[3].attack==A::SlideUp);
    assert(s[4].has(D::Bend) && s[4].has(D::Vibrato) && s[5].attack==A::Pinch);
    for(auto d:s)assert(d.fret>=0);
}
int main(int argc,char** argv){@autoreleasepool{
    if(argc!=2)return 2;
    AudioComponentDescription d={'aumu','Vg04','BwZg',0,0};
    auto component=AudioComponentFindNext(nullptr,&d);if(!component)return 3;
    AudioUnit au=nullptr;assert(!AudioComponentInstanceNew(component,&au));
    AudioStreamBasicDescription format={48000,kAudioFormatLinearPCM,UInt32(kAudioFormatFlagsNativeFloatPacked)|kAudioFormatFlagIsNonInterleaved,4,1,4,1,32,0};
    assert(!AudioUnitSetProperty(au,kAudioUnitProperty_StreamFormat,2,0,&format,sizeof(format)));
    assert(!AudioUnitInitialize(au));
    play(au);
    AudioUnitCocoaViewInfo info{};UInt32 len=sizeof(info);
    assert(!AudioUnitGetProperty(au,kAudioUnitProperty_CocoaUI,0,0,&info,&len));
    NSBundle* b=[NSBundle bundleWithURL:(__bridge_transfer NSURL*)info.mCocoaAUViewBundleLocation];
    NSString* className=(__bridge_transfer NSString*)info.mCocoaAUViewClass[0];
    assert([className isEqual:@"BWVGPanelFactory05"] && [b load]);
    id<AUCocoaUIBase> factory=[[[b classNamed:className] alloc] init];assert(factory);
    @autoreleasepool{
        NSView* view=[factory uiViewForAudioUnit:au withSize:NSZeroSize];
        assert(view && view.subviews.count==8);
        NSBitmapImageRep* rep=[view bitmapImageRepForCachingDisplayInRect:view.bounds];
        [view cacheDisplayInRect:view.bounds toBitmapImageRep:rep];
        assert([[rep representationUsingType:NSBitmapImageFileTypePNG properties:@{}] writeToFile:[NSString stringWithUTF8String:argv[1]] atomically:YES]);
    }
    AudioUnitUninitialize(au);AudioComponentInstanceDispose(au);puts("AU panel OK");
}}
