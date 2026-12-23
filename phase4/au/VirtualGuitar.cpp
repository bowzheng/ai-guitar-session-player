// SPDX-License-Identifier: AGPL-3.0-or-later
#include <AudioUnitSDK/MusicDeviceBase.h>
#include <AudioUnitSDK/AUPlugInDispatch.h>
#include "../../phase5/keyboard.hpp"
#include "../../phase5/params.hpp"
#include <dlfcn.h>
#include <string>
#include <atomic>

static CFURLRef viewBundle(){
    Dl_info d{};
    if(!dladdr(reinterpret_cast<void*>(&viewBundle),&d) || !d.dli_fname)return nullptr;
    std::string path(d.dli_fname);
    auto pos=path.rfind("/MacOS/");
    if(pos==std::string::npos)return nullptr;
    path.resize(pos);
    path+="/Resources/VGPanel.bundle";
    return CFURLCreateFromFileSystemRepresentation(nullptr,reinterpret_cast<const UInt8*>(path.data()),path.size(),true);
}

static const AUPreset presets[]={{0,CFSTR("Clean")},{1,CFSTR("Funk")},{2,CFSTR("British")},{3,CFSTR("Hard Rock")}};


class VirtualGuitar final : public ausdk::MusicDeviceBase {
    std::unique_ptr<grmg::VGProcessor> guitar;
    std::array<grmg::VGMessage,4096> queue{};
    grmg::Keyboard keyboard;
    static_assert(std::atomic<vg::StringDisplay>::is_always_lock_free);
    std::atomic<vg::StringDisplay> indicator[6]{};
    std::atomic<int> routing{0};
    size_t count=0;
    bool firstSlice=true, panic=false, playing=false, haveTime=false;
    double expected=0;
    void clear() {
        count=0; panic=playing=haveTime=false;
        firstSlice=true;keyboard.reset();
        for(auto& i:indicator)i.store({});
        routing.store(0);
        if(guitar) guitar->reset();
    }
public:
    explicit VirtualGuitar(AudioComponentInstance instance) : MusicDeviceBase(instance,0,1) {
        CreateElements();
        Globals()->UseIndexedParameters(vg::Count);
        for(unsigned i=0;i<vg::Count;i++)Globals()->SetParameter(i,vg::params[i].initial);
        clear();
    }
    bool CanScheduleParameters() const override {return false;}
    bool StreamFormatWritable(AudioUnitScope scope, AudioUnitElement el) override {
        return !IsInitialized() && scope==kAudioUnitScope_Output && el==0;
    }
    UInt32 SupportedNumChannels(const AUChannelInfo** out) override {
        static const AUChannelInfo formats[]={{0,2},{0,1}};
        if(out) *out=formats;
        return 2;
    }
    bool ValidFormat(AudioUnitScope s, AudioUnitElement e, const AudioStreamBasicDescription& f) override {
        return (f.mSampleRate==44100 || f.mSampleRate==48000) &&
               (f.mChannelsPerFrame==1 || f.mChannelsPerFrame==2) && AUBase::ValidFormat(s,e,f);
    }
    OSStatus GetParameterInfo(AudioUnitScope s,AudioUnitParameterID id,AudioUnitParameterInfo& p) override {
        if(s!=kAudioUnitScope_Global || id>=vg::Count)return kAudioUnitErr_InvalidParameter;
        auto& def=vg::params[id];
        p={};std::strcpy(p.name,def.name);
        p.unit=id==vg::Output?kAudioUnitParameterUnit_LinearGain:
               id==vg::Palm?kAudioUnitParameterUnit_Percent:
               def.labels[0]?kAudioUnitParameterUnit_Indexed:kAudioUnitParameterUnit_Generic;
        p.minValue=0;p.defaultValue=def.initial;p.maxValue=def.maximum;
        p.flags=kAudioUnitParameterFlag_IsReadable|kAudioUnitParameterFlag_IsWritable;
        FillInParameterName(p,CFStringCreateWithCString(nullptr,def.name,kCFStringEncodingUTF8),true);
        return noErr;
    }
    OSStatus GetParameterValueStrings(AudioUnitScope s,AudioUnitParameterID id,CFArrayRef* strings) override {
        if(s!=0 || id>=vg::Count || !vg::params[id].labels[0])return kAudioUnitErr_InvalidProperty;
        if(strings){
            auto arr=CFArrayCreateMutable(nullptr,0,&kCFTypeArrayCallBacks);
            for(auto text:vg::params[id].labels)if(text){
                auto label=CFStringCreateWithCString(nullptr,text,kCFStringEncodingUTF8);
                CFArrayAppendValue(arr,label);CFRelease(label);
            }
            *strings=arr;
        }
        return noErr;
    }
    OSStatus GetPresets(CFArrayRef* out)const override {
        if(out){
            auto a=CFArrayCreateMutable(nullptr,0,nullptr);
            for(auto& p:presets)CFArrayAppendValue(a,&p);
            *out=a;
        }
        return noErr;
    }
    OSStatus NewFactoryPresetSet(const AUPreset& p) override {
        int idx=p.presetNumber;
        if(idx<0 || idx>=int(std::size(presets)))return kAudioUnitErr_InvalidPropertyValue;
        for(unsigned i=0;i<vg::Count;i++)Globals()->SetParameter(i,vg::patches[idx].values[i]);
        SetAFactoryPresetAsCurrent(presets[idx]);return noErr;
    }
    OSStatus GetPropertyInfo(AudioUnitPropertyID id,AudioUnitScope s,AudioUnitElement e,UInt32& size,bool& writable)override{
        if(id==vg::PerformanceDisplay && !s && !e){
            size=sizeof(vg::Performance);writable=false;return noErr;
        }
        if((id==kAudioUnitProperty_CocoaUI || id==vg::Display) && !s && !e){
            size=id==vg::Display?sizeof(vg::Status):sizeof(AudioUnitCocoaViewInfo);
            writable=false;return noErr;
        }
        return MusicDeviceBase::GetPropertyInfo(id,s,e,size,writable);
    }
    OSStatus GetProperty(AudioUnitPropertyID id,AudioUnitScope s,AudioUnitElement e,void* data)override{
        if(!s && !e && id==kAudioUnitProperty_CocoaUI){
            auto* view=static_cast<AudioUnitCocoaViewInfo*>(data);
            view->mCocoaAUViewBundleLocation=viewBundle();
            if(!view->mCocoaAUViewBundleLocation)return kAudioUnitErr_InvalidProperty;
            view->mCocoaAUViewClass[0]=CFSTR("BWVGPanelFactory05");
            CFRetain(view->mCocoaAUViewClass[0]);return noErr;
        }
        if(!s && !e && id==vg::PerformanceDisplay){
            auto* v=static_cast<vg::Performance*>(data);
            for(int i=0;i<6;i++)v->strings[i]=indicator[i].load(std::memory_order_relaxed);
            v->mode=routing.load(std::memory_order_relaxed);return noErr;
        }
        if(!s && !e && id==vg::Display){
            auto* v=static_cast<vg::Status*>(data);
            for(int i=0;i<6;i++)v->frets[i]=indicator[i].load(std::memory_order_relaxed).fret;
            v->mode=routing.load(std::memory_order_relaxed);return noErr;
        }
        return MusicDeviceBase::GetProperty(id,s,e,data);
    }
    bool SupportsTail() override {return true;}
    Float64 GetTailTime() override {return .5;}
    OSStatus Initialize() override {
        const auto rate=Output(0).GetStreamFormat().mSampleRate;
        if(rate!=44100 && rate!=48000) return kAudioUnitErr_FormatNotSupported;
        guitar=std::make_unique<grmg::VGProcessor>(rate);
        clear();
        return noErr;
    }
    void Cleanup() override {guitar.reset(); clear();}
    OSStatus Reset(AudioUnitScope scope,AudioUnitElement bus) override {
        clear();return BaseReset(scope,bus);
    }
    OSStatus MIDIEvent(UInt32 s,UInt32 k,UInt32 v,UInt32 offset) override {
        if(!guitar) return kAudioUnitErr_Uninitialized;
        if(s>255 || k>127 || v>127) return noErr;
        if(count==queue.size()) {panic=true;return kAudioUnitErr_TooManyFramesToProcess;}
        // The SDK delivers events before a render slice. Preserve equal-time order.
        size_t i=count++;
        while(i && queue[i-1].offset>offset){queue[i]=queue[i-1];--i;}
        queue[i]={offset,uint8_t(s),uint8_t(k),uint8_t(v)};
        return noErr;
    }
    OSStatus StartNote(MusicDeviceInstrumentID,MusicDeviceGroupID group,NoteInstanceID* id,
                       UInt32 frame,const MusicDeviceNoteParams& p) override {
        if(group>15 || !(p.mPitch>=0 && p.mPitch<=127 && p.mVelocity>=0 && p.mVelocity<=127))
            return kAudio_ParamError;
        if(id)*id=(group<<8)|UInt32(p.mPitch);
        return MIDIEvent(144|group,UInt32(p.mPitch),UInt32(p.mVelocity),frame);
    }
    OSStatus StopNote(MusicDeviceGroupID group,NoteInstanceID id,UInt32 offset) override {
        return MIDIEvent(128|(id>127 ? (id>>8)&15 : group&15),id&127,0,offset);
    }
    OSStatus Render(AudioUnitRenderActionFlags& flags,const AudioTimeStamp& ts,UInt32 n) override {
        if(!guitar) return kAudioUnitErr_Uninitialized;
        if(!n)return noErr;
        auto& list=Output(0).GetBufferList();
        if(!list.mNumberBuffers || list.mNumberBuffers>2)return kAudio_ParamError;
        for(UInt32 i=0;i<list.mNumberBuffers;++i)
            if(!list.mBuffers[i].mData || list.mBuffers[i].mDataByteSize<n*sizeof(float))return kAudio_ParamError;
        Boolean run=false,changed=false,cycling=false;
        Float64 pos=0,left=0,right=0;
        bool transport=CallHostTransportState(&run,&changed,&pos,&cycling,&left,&right)==noErr;
        if(!transport){run=true;pos=ts.mSampleTime;}
        bool timed=transport || (ts.mFlags & kAudioTimeStampSampleTimeValid);
        if((playing&&!run) || (timed && haveTime && run && std::abs(pos-expected)>1.0))
            {firstSlice=true;keyboard.reset();}
        haveTime=timed && run; playing=run; expected=pos+n;
        if(panic)clear();
        size_t used=0;
        while(used<count && queue[used].offset<n)++used;
        auto* data=static_cast<float*>(list.mBuffers[0].mData);
        auto value=[this](int i){
            float x=GetParameterRT(i);
            return std::isfinite(x)?std::clamp(x,0.f,vg::params[i].maximum):vg::params[i].initial;
        };
        int art=std::lround(value(vg::Gesture));
        guitar->controls(std::lround(value(vg::Pickup)),std::lround(value(vg::Palm)*1.27f),
                         value(vg::Choke)>=.5f,art,value(vg::Tone));
        // Preset changes while stopped must start on the requested pickup
        // without crossfading from the previous patch on the first attack.
        if(firstSlice){guitar->reset();firstSlice=false;}
        keyboard.process(*guitar,data,n,{queue.data(),used},std::lround(value(vg::Input)),art);
        for(int i=0;i<6;i++)indicator[i].store(guitar->display(i),std::memory_order_relaxed);
        routing.store(keyboard.isTagged()?2:1,std::memory_order_relaxed);
        for(size_t i=used;i<count;i++){queue[i-used]=queue[i];queue[i-used].offset-=n;}
        count-=used;
        float gain=value(vg::Output);
        bool sound=false;
        for(UInt32 i=0;i<n;i++){data[i]*=gain;sound|=data[i]!=0.f;}
        if(list.mNumberBuffers==2)std::copy_n(data,n,static_cast<float*>(list.mBuffers[1].mData));
        if(sound)flags&=~kAudioUnitRenderAction_OutputIsSilence;
        else flags|=kAudioUnitRenderAction_OutputIsSilence;
        return noErr;
    }
};
AUSDK_COMPONENT_ENTRY(ausdk::AUMusicDeviceFactory,VirtualGuitar)
