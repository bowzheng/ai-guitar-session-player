// SPDX-License-Identifier: AGPL-3.0-or-later
#include <AudioUnitSDK/MusicDeviceBase.h>
#include <AudioUnitSDK/AUPlugInDispatch.h>
#include "../vg_processor.hpp"

class VirtualGuitar final : public ausdk::MusicDeviceBase {
    std::unique_ptr<grmg::VGProcessor> guitar;
    std::array<grmg::VGMessage,4096> queue{};
    size_t count=0;
    bool panic=false, playing=false, haveTime=false;
    double expected=0;
    void clear() {
        count=0; panic=playing=haveTime=false;
        if(guitar) guitar->reset();
    }
public:
    explicit VirtualGuitar(AudioComponentInstance instance) : MusicDeviceBase(instance,0,1) {
        CreateElements();
        Globals()->UseIndexedParameters(1);
        Globals()->SetParameter(0,1.f);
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
        if(s!=kAudioUnitScope_Global || id!=0) return kAudioUnitErr_InvalidParameter;
        p={}; std::strcpy(p.name,"Pickup output");
        p.unit=kAudioUnitParameterUnit_LinearGain;
        p.minValue=0; p.defaultValue=1; p.maxValue=2;
        p.flags=kAudioUnitParameterFlag_IsReadable|kAudioUnitParameterFlag_IsWritable;
        return noErr;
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
        if(s>255 || k>127 || v>127 || (s&15)>5) return noErr;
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
            guitar->reset();
        haveTime=timed && run; playing=run; expected=pos+n;
        if(panic)clear();
        size_t used=0;
        while(used<count && queue[used].offset<n)++used;
        auto* data=static_cast<float*>(list.mBuffers[0].mData);
        guitar->process(data,n,{queue.data(),used});
        for(size_t i=used;i<count;i++){queue[i-used]=queue[i];queue[i-used].offset-=n;}
        count-=used;
        float gain=std::clamp(GetParameterRT(0),0.f,2.f);
        bool sound=false;
        for(UInt32 i=0;i<n;i++){data[i]*=gain;sound|=data[i]!=0.f;}
        if(list.mNumberBuffers==2)std::copy_n(data,n,static_cast<float*>(list.mBuffers[1].mData));
        if(sound)flags&=~kAudioUnitRenderAction_OutputIsSilence;
        else flags|=kAudioUnitRenderAction_OutputIsSilence;
        return noErr;
    }
};
AUSDK_COMPONENT_ENTRY(ausdk::AUMusicDeviceFactory,VirtualGuitar)
