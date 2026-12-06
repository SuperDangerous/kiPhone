#pragma once
#include <stdint.h>

namespace navigation {
enum class Key { Released, Up, Select, Down, Ambiguous };

inline Key classify(unsigned mv) {
  if (mv >= 2460 && mv <= 2800) return Key::Released;
  if (mv >= 1770 && mv <= 1990) return Key::Up;
  if (mv >= 1360 && mv <= 1560) return Key::Select;
  if (mv >= 944 && mv <= 1085) return Key::Down;
  return Key::Ambiguous;
}

// Accept one stable press per full release. Ignore a switch held at boot and
// require a fresh release if more than one key was pressed together.
struct Reader {
  Key candidate = Key::Ambiguous;
  uint32_t changed = 0;
  bool armed = false;
  Key tick(Key raw, uint32_t now) {
    if (raw != candidate) { candidate = raw; changed = now; }
    if (uint32_t(now - changed) < 30) return Key::Released;
    if (raw == Key::Released) { armed = true; return Key::Released; }
    if (!armed) return Key::Released;
    armed = false;
    return raw;
  }
};

}
