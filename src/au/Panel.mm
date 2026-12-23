// SPDX-License-Identifier: AGPL-3.0-or-later
#import <Cocoa/Cocoa.h>
#import <AudioToolbox/AudioToolbox.h>
#import <AudioToolbox/AUCocoaUIView.h>
#import <AudioToolbox/AudioUnitUtilities.h>
#include "params.hpp"

static NSColor* rgb(unsigned v){
    return [NSColor colorWithSRGBRed:(v>>16)/255. green:((v>>8)&255)/255. blue:(v&255)/255. alpha:1];
}
static void box(NSRect r,CGFloat radius,unsigned color){
    [rgb(color) setFill];[[NSBezierPath bezierPathWithRoundedRect:r xRadius:radius yRadius:radius] fill];
}
static void text(NSString* label,CGFloat x,CGFloat y,CGFloat size,unsigned color,BOOL mono=NO){
    NSFont* font=mono?[NSFont monospacedSystemFontOfSize:size weight:NSFontWeightMedium]:
                       [NSFont systemFontOfSize:size weight:NSFontWeightSemibold];
    [label drawAtPoint:NSMakePoint(x,y) withAttributes:@{NSFontAttributeName:font,NSForegroundColorAttributeName:rgb(color)}];
}
static NSString* title(const char* s){return [NSString stringWithUTF8String:s];}

// Compose labels only on the UI thread. Use the full names whenever they fit.
static NSString* technique(vg::StringDisplay d, bool compact=false){
    using A=vg::Attack;
    using D=vg::StringDisplay;
    NSString* attack=nil;
    bool picked=false;
    switch(d.attack){
        case A::Pick: picked=true; break;
        case A::Dead: attack=compact?@"Dead":@"Dead Note";picked=true;break;
        case A::Hammer: attack=@"Hammer-on";break;
        case A::Pull: attack=@"Pull-off";break;
        case A::SlideUp: attack=@"Slide Up";break;
        case A::SlideDown: attack=@"Slide Down";break;
        case A::Tap: attack=@"Tap";break;
        case A::Harmonic: attack=compact?@"Harm.":@"Harmonic";picked=true;break;
        case A::Pinch: attack=compact?@"Pinch":@"Pinch Harmonic";picked=true;break;
    }
    NSMutableArray<NSString*>* parts=[NSMutableArray array];
    if(attack)[parts addObject:attack];
    if(d.has(D::Palm))[parts addObject:compact?@"PM":@"Palm Mute"];
    if(d.has(D::Bend))[parts addObject:@"Bend"];
    if(d.has(D::Vibrato))[parts addObject:compact?@"Vib":@"Vibrato"];
    if(!parts.count){
        [parts addObject:d.has(D::Up)?@"Upstroke":@"Downstroke"];
        picked=false;
    }
    if(d.has(D::Choke))[parts addObject:@"Choke"];
    NSString* label=[parts componentsJoinedByString:compact?@"·":@" · "];
    return picked?[label stringByAppendingString:d.has(D::Up)?@" ↑":@" ↓"]:label;
}
static void drawTechnique(vg::StringDisplay d,CGFloat y){
    NSString* label=technique(d);
    NSFont* font=[NSFont systemFontOfSize:12.5 weight:NSFontWeightSemibold];
    auto width=[&](){return [label sizeWithAttributes:@{NSFontAttributeName:font}].width;};
    constexpr CGFloat room=162;
    if(width()>room)label=technique(d,true);
    CGFloat size=width()>room ? 12.5*room/width() : 12.5;
    text(label,562,y-size*.58,size,0x85ddba);
}

@interface BWVGPanel05 : NSView {
    AudioUnit unit;
    NSTimer* timer;
    vg::Performance status;
    NSControl* controls[vg::Count];
    float values[vg::Count];
    NSSegmentedControl* bank;
}
- (instancetype)initWithUnit:(AudioUnit)au;
@end
@implementation BWVGPanel05
- (BOOL)isFlipped{return YES;}
- (BOOL)isOpaque{return YES;}
- (instancetype)initWithUnit:(AudioUnit)au {
    if(!(self=[super initWithFrame:NSMakeRect(0,0,760,478)]))return nil;
    unit=au;
    self.appearance=[NSAppearance appearanceNamed:NSAppearanceNameDarkAqua];
    self.wantsLayer=YES;
    NSMutableArray* names=[NSMutableArray array];
    for(auto p:vg::patches)[names addObject:title(p.name)];
    bank=[NSSegmentedControl segmentedControlWithLabels:names trackingMode:NSSegmentSwitchTrackingSelectOne target:self action:@selector(preset:)];
    bank.frame=NSMakeRect(350,22,385,32);
    bank.accessibilityLabel=@"Guitar voicing";
    [self addSubview:bank];
    for(int i=0;i<vg::Count;i++){
        const auto& p=vg::params[i];
        NSControl* c=nil;
        if(p.labels[0]){
            NSMutableArray* options=[NSMutableArray array];
            for(auto name:p.labels)if(name)[options addObject:title(name)];
            auto segmented=[NSSegmentedControl segmentedControlWithLabels:options trackingMode:NSSegmentSwitchTrackingSelectOne target:self action:@selector(change:)];
            if(i==vg::Input)segmented.frame=NSMakeRect(24,260,264,31);
            if(i==vg::Pickup)segmented.frame=NSMakeRect(304,260,251,31);
            if(i==vg::Choke)segmented.frame=NSMakeRect(571,260,165,31);
            if(i==vg::Gesture)segmented.frame=NSMakeRect(24,326,712,32);
            c=segmented;
        }else{
            int x=i==vg::Palm?26:i==vg::Tone?274:522;
            NSSlider* slider=[NSSlider sliderWithValue:p.initial minValue:0 maxValue:p.maximum target:self action:@selector(change:)];
            slider.frame=NSMakeRect(x,396,212,24);
            slider.trackFillColor=rgb(0xebb16a);
            slider.continuous=YES;
            c=slider;
        }
        c.tag=i;c.accessibilityLabel=title(p.name);
        controls[i]=c;
        [self addSubview:c];
    }
    [self refresh];
    return self;
}
- (void)viewDidMoveToWindow {
    [super viewDidMoveToWindow];[timer invalidate];timer=nil;
    if(!self.window || !unit)return;
    __weak BWVGPanel05* panel=self;
    timer=[NSTimer scheduledTimerWithTimeInterval:1./24 repeats:YES block:^(NSTimer* t){
        BWVGPanel05* view=panel;if(view)[view refresh];else [t invalidate];
    }];
}
- (void)dealloc{[timer invalidate];}
- (void)refresh {
    if(!unit)return;
    BOOL changed=NO;
    for(int i=0;i<vg::Count;i++){
        float f=0;
        if(AudioUnitGetParameter(unit,i,0,0,&f)!=noErr || !std::isfinite(f))continue;
        if(f!=values[i])changed=YES;
        values[i]=f;
        auto c=controls[i];
        if(vg::params[i].labels[0]){
            NSSegmentedControl* segmented=(NSSegmentedControl*)c;
            if(segmented.selectedSegment!=lroundf(f))segmented.selectedSegment=lroundf(f);
        }else if(c.floatValue!=f)c.floatValue=f;
    }
    int selected=-1;
    for(int k=0;k<4;k++){
        bool same=true;
        for(int i=0;i<vg::Count;i++)same&=fabsf(values[i]-vg::patches[k].values[i])<.001;
        if(same)selected=k;
    }
    if(bank.selectedSegment!=selected)bank.selectedSegment=selected;
    vg::Performance current{};UInt32 size=sizeof(current);
    if(AudioUnitGetProperty(unit,vg::PerformanceDisplay,0,0,&current,&size)==noErr &&
       size==sizeof(current) && current!=status){status=current;changed=YES;}
    if(changed)self.needsDisplay=YES;
}
- (void)write:(int)i value:(float)v {
    if(!unit)return;
    AudioUnitParameter p={unit,(UInt32)i,0,0};
    AudioUnitEvent e{};e.mArgument.mParameter=p;
    e.mEventType=kAudioUnitEvent_BeginParameterChangeGesture;
    AUEventListenerNotify(NULL,NULL,&e);
    AUParameterSet(NULL,NULL,&p,v,0);
    e.mEventType=kAudioUnitEvent_EndParameterChangeGesture;
    AUEventListenerNotify(NULL,NULL,&e);
}
- (void)change:(NSControl*)sender {
    int i=(int)sender.tag;
    float f=vg::params[i].labels[0]?[(NSSegmentedControl*)sender selectedSegment]:sender.floatValue;
    [self write:i value:f];[self refresh];
}
- (void)preset:(NSSegmentedControl*)sender {
    NSInteger k=sender.selectedSegment;if(k<0 || k>3)return;
    for(int i=0;i<vg::Count;i++)[self write:i value:vg::patches[k].values[i]];
    [self refresh];
}
- (void)drawRect:(NSRect)rect {
    const unsigned white=0xf4f1e9,sub=0xaebfba,gold=0xefb565,green=0x85ddba;
    box(self.bounds,0,0x142222);
    for(int i=0;i<6;i++)box(NSMakeRect(25+i*5,22+(i%3)*4,2,27-(i%3)*4),1,gold);
    text(@"Virtual Guitar",68,13,24,white);
    text(@"BOWEN ZHENG    /    PHYSICAL MODEL    05",70,44,9,sub,YES);
    box(NSMakeRect(24,75,712,144),10,0x0c1618);
    const int x0=83,step=24;
    box(NSMakeRect(550,86,1,104),0,0x354340);
    text(@"TECHNIQUE",562,195,10,sub,YES);
    for(int f=0;f<=19;f++){
        int x=x0+f*step;
        box(NSMakeRect(x,88,f?1:3,99),0,f?0x384747:0xc7bba4);
        if(f==3 || f==5 || f==7 || f==9 || f==12 || f==15 || f==17 || f==19){
            for(int i=0;i<(f==12?2:1);i++)box(NSMakeRect(x-step/2-3,f==12?116+i*36:134,7,7),4,0x465553);
            text([NSString stringWithFormat:@"%d",f],x-step/2-(f>9?6:3),195,10,sub,YES);
        }
    }
    NSArray* strings=@[@"E",@"A",@"D",@"G",@"B",@"e"];
    for(int s=0;s<6;s++){
        int y=182-s*18;
        int f=status.strings[s].fret;
        text(strings[s],38,y-8,12,f<0?sub:green,YES);
        box(NSMakeRect(x0,y,19*step,.65+.21*(5-s)),0,0x8d9489);
        if(f>=0 && f<=19){
            drawTechnique(status.strings[s],y);
            int x=x0+f*step-(f?step/2:16);
            box(NSMakeRect(x-8,y-8,17,17),8.5,gold);
            text([NSString stringWithFormat:@"%d",f],x-(f>9?6:3),y-6,10,0x102022,YES);
        }
    }
    text(@"INPUT",26,239,11,sub,YES);text(@"PICKUP",306,239,11,sub,YES);
    text(@"RELEASE",573,239,11,sub,YES);text(@"ARTICULATION",26,305,11,sub,YES);
    for(int i:{vg::Palm,vg::Tone,vg::Output}){
        int x=i==vg::Palm?26:i==vg::Tone?274:522;
        NSString* label=i==vg::Palm?@"PALM MUTE":i==vg::Tone?@"TONE":@"OUTPUT";
        text(label,x,375,11,sub,YES);
        NSString* val=i==vg::Palm?[NSString stringWithFormat:@"%.0f%%",values[i]]:
            i==vg::Tone?[NSString stringWithFormat:@"%.1f",values[i]]:
            [NSString stringWithFormat:@"%.2f×",values[i]];
        text(val,x+170,373,13,gold,YES);
    }
    box(NSMakeRect(24,435,712,1),0,0x354340);
    text(status.mode==2?@"●  VG-MIDI":status.mode==1?@"●  KEYBOARD":@"○  READY",26,449,11,green,YES);
    text(status.mode==2?@"Channels 1–6   /   Low E to high E":@"E2–B5   /   Six strings",165,449,11,sub,YES);
    text(@"DRY OUT    →    AMP",608,449,11,sub,YES);
}
@end

@interface BWVGPanelFactory05 : NSObject<AUCocoaUIBase>
@end
@implementation BWVGPanelFactory05
- (unsigned)interfaceVersion{return 0;}
- (NSString*)description{return @"Virtual Guitar";}
- (NSView*)uiViewForAudioUnit:(AudioUnit)au withSize:(NSSize)size {
    return [[BWVGPanel05 alloc] initWithUnit:au];
}
@end
