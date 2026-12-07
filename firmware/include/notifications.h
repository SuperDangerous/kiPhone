#pragma once

#include <atomic>

namespace notifications {
// The LTE task can finish a download while the user is recording. Keep one
// pending alert for a batch of arrivals until the audio path is quiet.
class Arrivals {
  std::atomic<bool> pending{false};

public:
  void stored(char sender) {
    if (sender == '0' || sender == '1')
      pending.store(true);
  }

  bool take(bool quiet) {
    return quiet && pending.exchange(false);
  }
};

inline Arrivals &inbox() {
  static Arrivals arrivals;
  return arrivals;
}
} // namespace notifications
