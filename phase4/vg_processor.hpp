// SPDX-License-Identifier: AGPL-3.0-or-later
#pragma once
#include "grm/core/engine.hpp"
#include "string_display.hpp"
#include <cstdint>
#include <span>
#include <stdexcept>

namespace grmg {
struct VGMessage {
    unsigned offset;
    uint8_t status, key, value;
};

// One instance per mono pickup. Allocate and solve on the control thread.
// Events are in file/host order with offsets relative to this block.
class VGProcessor {
    friend class Keyboard;
    std::array<models::GuitarWiring,3> pickups{};
    int pickup=0, palmOverride=0, articulation=0;
    bool fastRelease=false;
    void send(int op,int k,int v) noexcept {
        dispatch({0,uint8_t(op),uint8_t(k),uint8_t(v)});
    }
    void advance(float* out,unsigned n) noexcept { render(out,n); }
    struct String {
        int key = -1;
        vg::StringDisplay display{};
        int art = 0, palm = 0, partial = 0, vibrato = 0;
        bool nextChoke = false, choke = false, up = false, released = false, fresh = false;
    };
    std::array<String,6> strings{};
    std::unique_ptr<Model> model;
    std::unique_ptr<Engine> engine;
    std::array<models::Palm,6> pressure;
    std::array<float,256> force{};
    // Each string has a pre-sized scratch solution. StringVoice consumes the
    // modal parameters at start. No network solving or resizing on a note.
    const models::Palm* contact(int i, int fret, int depth) noexcept {
        const auto* p=model->palm[i][fret].get();
        if (!depth || !p) return nullptr;
        if (depth==127) return p;
        auto& dst=pressure[i];
        const double weight=depth/127.;
        for(size_t k=0;k<dst.sigma.size();++k) dst.sigma[k]=weight*p->sigma_at(k);
        for(size_t k=0;k<dst.ratio.size();++k) dst.ratio[k]=1+weight*(p->ratio_at(k)-1);
        return &dst;
    }

    void off(int i) noexcept {
        auto& s=strings[i];
        auto& v=engine->voices_[i];
        ++engine->string_gen_[i]; // cancel in-flight fret steps
        if (s.key>=0 && v.active) {
            // High release velocity means the fretting hand clamps the string.
            // Ramp modal losses over 4 ms instead of chopping the pickup signal.
            if(s.choke) v.damp(210.,nullptr,.004);
            else v.damp();
            v.note=-1;
        }
        s.key=-1;
        s.released=s.fresh=false;
    }

    void on(int i,int key,int velocity) noexcept {
        auto& s=strings[i];
        const int fret=key-model->open_midi(i);
        int art=articulation?articulation:s.art;
        if(!fret && articulation && (art==4 || art==6))art=0;
        if(fret<0 || fret>=NUM_FRETS || ((art==4 || art==6) && !fret)) return;
        auto& e=*engine;
        auto& v=e.voices_[i];
        const auto* palm=contact(i,fret,palmOverride?palmOverride:s.palm);
        const double effort=velocity/(127.*.8);
        const int from=v.what.fret;
        const bool linked=(art==2 || art==3) && s.key>=0 && v.active && from!=fret;
        ++e.string_gen_[i];
        // Record the executed attack, including fallbacks for unlinked notes.
        // Later controllers prepare the next attack and must not relabel this one.
        using A = vg::Attack;
        using D = vg::StringDisplay;
        auto& display=s.display;
        display={};
        if(linked && art==3 && from && fret) {
            display.attack=from<fret ? A::SlideUp : A::SlideDown;
            e.finger_to(i,from,fret,velocity/127.,true);
        } else if(linked || art==4) {
            display.attack=linked ? (from<fret ? A::Hammer : A::Pull) : A::Tap;
            e.start(FrettingHand::contact(*model,i,linked?from:0,fret,effort,!linked,palm));
        } else {
            const double pick=model->s.pluck;
            const int h=s.partial>=2 ? std::min(s.partial,8) : Harmonics::nearest(pick,PINCH_MAX_N);
            const double node=Harmonics::node(h,pick);
            const double at=art==6 ? Harmonics::pinch_pick(node,model->place[i][fret].Leff) : pick;
            auto p=FrettingHand::pluck(*model,i,fret,model->y0[i][fret]/Y_REF*effort,
                                        model->tau[i][fret],at,models::Kind::strike,palm);
            p.up=s.up;
            display.attack=art==1 ? A::Dead : art==5 ? A::Harmonic : art==6 ? A::Pinch : A::Pick;
            if(s.up) display.flags|=D::Up;
            e.start(p);
            if(art==1) e.schedule(DEAD_TOUCH,i,nullptr);
            if(art==5) v.touch(1./(s.partial>=2?s.partial:2),TOUCH_DAMP,TOUCH_HOLD_S);
            if(art==6) v.touch(node,PINCH_DAMP,PINCH_HOLD_S);
        }
        v.note=s.key=key;
        v.note_channel=i+1;
        s.choke=fastRelease || s.nextChoke; s.released=false;
        if(palm && display.attack!=A::SlideUp && display.attack!=A::SlideDown) display.flags|=D::Palm;
        if(s.choke) display.flags|=D::Choke;
        s.fresh=true;
        e.wheel_vibrato_[i+1]=s.vibrato/32.;
        e.follow_wheels(v,true);
    }

    void dispatch(VGMessage m) noexcept {
        int i=m.status&15, op=m.status>>4;
        if(i>=6 || m.key>127 || m.value>127) return;
        auto& s=strings[i];
        if(op==8 || (op==9 && !m.value)) {
            // Keep a released string until the end of this sample, so that
            // Off, controls and On at one timestamp can form a legato chain.
            if(s.key==m.key) { s.released=true; s.choke|=op==8 && m.value>=100; }
        } else if(op==9) {
            if(m.key>=24 && m.key<=32) {
                constexpr int types[]={0,0,1,2,2,3,5,4,6};
                s.art=types[m.key-24];
                s.palm=m.key==25 ? 127 : 0;
            } else on(i,m.key,m.value);
        } else if(op==11) {
            switch(m.key) {
                case 20: if(m.value<=6) s.art=m.value; break;
                case 21: s.palm=m.value; break;
                case 22: s.up=m.value>=64; break;
                case 23: s.vibrato=std::min<int>(m.value,96); break;
                case 27: s.partial=m.value<=12 ? m.value : 0; break;
                case 72: s.nextChoke=m.value==0; break;
                case 120: case 123:
                    off(i);
                    if(m.key==120) engine->voices_[i].active=engine->fading_[i].active=false;
                    s=String{};
                    engine->wheel_bend_[i+1]=engine->wheel_vibrato_[i+1]=0;
                    break;
            }
        } else if(op==14) {
            const int raw=m.key+128*m.value-8192;
            engine->wheel_bend_[i+1]=std::clamp(raw*12./8191,0.,3.);
            if(s.key>=0) engine->follow_wheels(engine->voices_[i],s.fresh);
        }
    }

    void render(float* output,unsigned n) noexcept {
        if(!n) return;
        for(int i=0;i<6;++i) {
            if(strings[i].released) off(i);
            strings[i].fresh=false;
        }
        while(n) {
            unsigned part=std::min(n,256u);
            engine->render(force.data(),part,models::Transport{},output);
            // Fixed pickup gain, independent of future audio or block size.
            for(unsigned k=0;k<part;++k) output[k]*=.05f;
            output+=part;
            n-=part;
        }
    }
public:
    explicit VGProcessor(double rate) {
        if(rate!=44100 && rate!=48000) throw std::invalid_argument("expected 44.1 or 48 kHz");
        models::Settings cfg;
        cfg.sensor=1; cfg.hollow=0; cfg.imperfection=0;
        cfg.human_amount=.19; cfg.body_amount=0; cfg.string_set=2;
        model=std::make_unique<Model>();
        model->solve(cfg,rate,nullptr,true);
        // Preserve the original 100 mm coil. Precompute two more sensors so
        // a switch also works on sustained notes, without solving mid-block.
        pickups[0]=model->wiring;
        for(int k=1;k<3;k++){
            auto alt=std::make_unique<Model>();
            alt->s=cfg;alt->s.pickup_mm=k==1?65:255;
            alt->s.pickup_type=k==1?1:0;
            alt->solve_pickup();
            pickups[k]=alt->wiring;
            pickups[k].on={};pickups[k].on[k]=true;
            pickups[k].coils[k]=alt->wiring.coils[0];
            model->pickups[k]=alt->pickups[0];
        }
        engine=std::make_unique<Engine>();
        engine->prepare(rate);
        engine->set_model(model.get());
        for(int i=0;i<6;++i) {
            for(const auto& p:model->palm[i]) if(p) {
                pressure[i].sigma.resize(std::max(pressure[i].sigma.size(),p->sigma.size()));
                pressure[i].ratio.resize(std::max(pressure[i].ratio.size(),p->ratio.size()));
            }
        }
    }
    void controls(int sensor,int palm,bool choke,int art,float tone) noexcept {
        articulation=std::clamp(art,0,6);
        palmOverride=std::clamp(palm,0,127);
        fastRelease=choke;
        engine->knobs.tone=std::clamp(tone,0.f,10.f);
        if(sensor==pickup || sensor<0 || sensor>2)return;
        engine->switched_=engine->circuit_;
        engine->switching_=1.;
        model->wiring=pickups[pickup=sensor];
        engine->circuit_.set(model->wiring,engine->wired_knobs_,engine->sr_);
    }
    void reset() noexcept {
        strings.fill(String{});
        engine->all_off();
        engine->switching_=0;
        engine->knob_tone_.jump(engine->knobs.tone);
        engine->wired_knobs_=engine->knobs;
        engine->circuit_.set(model->wiring,engine->wired_knobs_,engine->sr_);
        engine->circuit_.reset();
        engine->wheel_bend_.fill(0);
        engine->wheel_vibrato_.fill(0);
        // Restore noise generators as well as note state on transport jumps.
        static_assert(std::is_trivially_destructible_v<StringVoice>);
        for(int i=0;i<6;++i) {
            std::construct_at(&engine->voices_[i]);
            std::construct_at(&engine->fading_[i]);
            engine->free_string(i,0,.05);
        }
    }
    // Reject malformed timestamps before changing state. No host buffer retained.
    bool process(float* output,unsigned n,std::span<const VGMessage> messages) noexcept {
        unsigned pos=0;
        for(auto m:messages) {
            if(m.offset<pos || m.offset>=n) {
                std::fill_n(output,n,0.f);
                reset();
                return false;
            }
            pos=m.offset;
        }
        pos=0;
        for(auto m:messages) {
            // A released keyswitch is not a musical boundary.
            const int op=m.status>>4;
            if(m.key>=24 && m.key<=32 && (op==8 || (op==9 && !m.value))) continue;
            render(output+pos,m.offset-pos);
            dispatch(m);
            pos=m.offset;
        }
        render(output+pos,n-pos);
        return true;
    }
    int held(int i) const noexcept { return strings.at(i).key; }
    int fret(int i) const noexcept { return engine->shown_fret.at(i).load(); }
    vg::StringDisplay display(int i) const noexcept {
        if(held(i)<0) return {};
        auto d=strings[i].display;
        d.fret=static_cast<int16_t>(fret(i));
        if(d.fret>0 && d.fret<NUM_FRETS){
            const bool bendable=model->bend_reach[i][d.fret]>0;
            if(bendable && engine->wheel_bend_[i+1]>0) d.flags|=vg::StringDisplay::Bend;
            if((bendable || model->nylon(i)) && engine->wheel_vibrato_[i+1]>0)
                d.flags|=vg::StringDisplay::Vibrato;
        }
        return d;
    }
    int recoveries() const noexcept { return engine->recoveries(); }
    double cents(int i) const noexcept { return engine->string_cents(i); }
};
}
