// SPDX-License-Identifier: AGPL-3.0-or-later
// Offscreen integration test. Load only the panel published by this AU.
#import <Cocoa/Cocoa.h>
#import <AudioToolbox/AudioToolbox.h>
#import <AudioToolbox/AUCocoaUIView.h>
#include <cassert>
int main(int argc,char** argv){@autoreleasepool{
    if(argc!=2)return 2;
    AudioComponentDescription d={'aumu','Vg04','BwZg',0,0};
    auto component=AudioComponentFindNext(nullptr,&d);if(!component)return 3;
    AudioUnit au=nullptr;assert(!AudioComponentInstanceNew(component,&au));
    assert(!AudioUnitInitialize(au));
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
