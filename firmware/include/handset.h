// Pocket radio interaction contract. No platform libraries or dynamic allocation.
#pragma once
#include <stdint.h>
namespace pocket {
enum Target : uint8_t { Dad, Mom, Ask };
enum Mode : uint8_t { Off, Ready, Recording, Listening };
enum Effect : uint8_t {
  None,
  StartCapture,
  CommitCapture,
  DiscardCapture,
  StartPlayback,
  StopPlayback,
  SelectTarget
};
constexpr uint32_t longPress = 650, minRecording = 280, maxRecording = 30000;
struct Handset {
  Mode mode = Ready;
  Target target = Dad;
  bool playHeld = false;
  uint32_t pressedAt = 0, recordingAt = 0;
  void power(bool on) {
    mode = on ? Ready : Off;
    playHeld = false;
  }
  Effect select() {
    if (mode != Ready)
      return None;
    target = static_cast<Target>((target + 1) % 3);
    return SelectTarget;
  }
  Effect talk(bool down, uint32_t now) {
    if (mode == Off)
      return None;
    if (down) {
      if (mode == Recording)
        return None;
      playHeld = false;
      mode = Recording;
      recordingAt = now;
      return StartCapture;
    }
    if (mode != Recording)
      return None;
    mode = Ready;
    return now - recordingAt < minRecording ? DiscardCapture : CommitCapture;
  }
  Effect play(bool down, uint32_t now, bool available) {
    if (mode == Off || mode == Recording)
      return None;
    if (down) {
      if (!playHeld) {
        playHeld = true;
        pressedAt = now;
      }
      return None;
    }
    if (!playHeld)
      return None;
    playHeld = false;
    if (mode == Listening) {
      mode = Ready;
      return StopPlayback;
    }
    if (now - pressedAt >= longPress)
      return select();
    if (!available)
      return None;
    mode = Listening;
    return StartPlayback;
  }
  Effect tick(uint32_t now) {
    if (mode == Recording && now - recordingAt >= maxRecording)
      return talk(false, now);
    return None;
  }
};
inline const char *targetName(Target v) {
  return v == Dad ? "Dad" : v == Mom ? "Mom" : "Ask";
}
} // namespace pocket
