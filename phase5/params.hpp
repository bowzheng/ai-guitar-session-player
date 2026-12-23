// SPDX-License-Identifier: AGPL-3.0-or-later
#pragma once
#include <array>
#include "../phase4/string_display.hpp"
namespace vg {
enum ID {Output,Input,Pickup,Palm,Choke,Gesture,Tone,Count};
struct Definition { const char* name; float initial,maximum; const char* labels[7]; };
constexpr Definition params[]={
    {"Pickup output",1,2,{}},
    {"Input",0,2,{"Auto","Keyboard","VG-MIDI"}},
    {"Pickup",0,2,{"Classic","Bridge","Neck"}},
    {"Palm mute",0,100,{}},
    {"Fast release",0,1,{"As played","Choke"}},
    {"Articulation",0,6,{"As played","Dead","Legato","Slide","Tap","Harmonic","Pinch"}},
    {"Tone",10,10,{}}
};
struct Patch {const char* name; std::array<float,Count> values;};
constexpr Patch patches[]={
    {"Clean",    {1,0,2,0,0,0,8.6f}},
    {"Funk",     {1,0,0,0,0,0,10}},
    {"British",  {.82f,0,1,0,0,0,7.8f}},
    {"Hard Rock",{.76f,0,1,68,0,0,9.6f}}
};
constexpr unsigned int Display=65005;
struct Status {int frets[6];int mode;};
// Keep the original property layout for hosts with the old panel loaded.
constexpr unsigned int PerformanceDisplay=65006;
struct Performance {
    StringDisplay strings[6]{};
    int mode=0;
    bool operator==(const Performance&) const = default;
};
}
