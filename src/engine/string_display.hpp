// SPDX-License-Identifier: AGPL-3.0-or-later
#pragma once
#include <cstdint>

namespace vg {
// Publish fret and technique together so the UI never mixes two notes on a string.
enum class Attack : uint8_t {
    Pick, Dead, Hammer, Pull, SlideUp, SlideDown, Tap, Harmonic, Pinch
};
struct StringDisplay {
    int16_t fret = -1;
    Attack attack = Attack::Pick;
    uint8_t flags = 0;
    enum Flag : uint8_t { Up=1, Palm=2, Vibrato=4, Bend=8, Choke=16 };
    bool has(Flag flag) const noexcept { return (flags & flag) != 0; }
    bool operator==(const StringDisplay&) const = default;
};
}
