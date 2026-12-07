#pragma once
#include <cmath>
#include <cstdint>
#include <cstdlib>
#include <cstring>

namespace pocket {
struct GpsFix {
  unsigned mode = 0;
  double latitude = 0, longitude = 0;
};

// SIM767XX CGNSSINFO uses decimal degrees with separate hemisphere fields.
inline bool readGpsFix(const char *response, GpsFix &fix) {
  const char *line = strstr(response, "+CGNSSINFO:");
  if (!line) return false;
  line += strlen("+CGNSSINFO:");
  while (*line == ' ') ++line;
  if ((*line != '2' && *line != '3') || line[1] != ',') return false;
  GpsFix parsed;
  parsed.mode = *line - '0';
  for (int field = 0; field < 5; ++field) {
    line += strcspn(line, ",\r\n");
    if (*line != ',') return false;
    ++line;
  }
  auto coordinate = [&](char positive, char negative, double limit, double &out) {
    char *end;
    if (*line < '0' || *line > '9') return false;
    double degrees = strtod(line, &end);
    if (!std::isfinite(degrees) || degrees < 0 || degrees > limit || *end != ',' ||
        (end[1] != positive && end[1] != negative) || end[2] != ',') return false;
    out = end[1] == negative ? -degrees : degrees;
    line = end + 3;
    return true;
  };
  if (!coordinate('N', 'S', 90, parsed.latitude) ||
      !coordinate('E', 'W', 180, parsed.longitude)) return false;
  fix = parsed;
  return true;
}

enum class GpsPhase { Idle, Searching, Fixed, TimedOut, Unavailable };

class GpsAcquisition {
  uint32_t handled = 0, started = 0;
  bool searching = false, powerOffPending = true, biasOffPending = true;

public:
  // A true return keeps the shared modem UART available for prompt cancellation.
  template<class Send, class Publish>
  bool step(uint32_t id, uint32_t now, Send at, Publish publish) {
    auto ok = [&](const char *cmd) { return strstr(at(cmd).c_str(), "\r\nOK\r\n") != nullptr; };
    if (id != handled && searching) {
      searching = false;
      powerOffPending = biasOffPending = true;
    }
    if (powerOffPending || biasOffPending) {
      // A soft reset of the ESP can leave the modem and active antenna powered.
      if (powerOffPending) {
        auto state = at("AT+CGNSSPWR?");
        if (strstr(state.c_str(), "+CGNSSPWR: 0") || ok("AT+CGNSSPWR=0")) powerOffPending = false;
      }
      if (biasOffPending && ok("AT+CGDRT=4,1") && ok("AT+CGSETV=4,0")) biasOffPending = false;
      if (powerOffPending || biasOffPending) {
        if ((id & 1) && id != handled) { handled = id; publish(GpsPhase::Unavailable, GpsFix{}); }
        return false;
      }
    }
    if (id != handled) {
      handled = id;
      if (!(id & 1)) return false;
      started = now;
      if (!ok("AT+CGDRT=4,1") || !ok("AT+CGSETV=4,1") || !ok("AT+CGNSSPWR=1")) {
        publish(GpsPhase::Unavailable, GpsFix{});
        powerOffPending = biasOffPending = true;
        return true;
      }
      searching = true;
    }
    if (!searching) return false;
    GpsFix fix;
    if (readGpsFix(at("AT+CGNSSINFO").c_str(), fix)) {
      publish(GpsPhase::Fixed, fix);
    } else if (now - started >= 120000) {
      publish(GpsPhase::TimedOut, GpsFix{});
    } else {
      return true;
    }
    searching = false;
    powerOffPending = biasOffPending = true;
    return true;
  }
};
} // namespace pocket
