#pragma once
#include <stdint.h>
#include <stdio.h>
#include <string.h>
namespace pocket {
enum class Network : uint8_t {
  NoCoverage,
  Finding,
  Online,
  NoSim,
  Registering,
  DataWait,
  Denied,
  Locked
};
inline const char *netName(Network state) {
  switch (state) {
  case Network::Online:
    return "LTE connected";
  case Network::NoSim:
    return "No SIM";
  case Network::Registering:
    return "Registering";
  case Network::DataWait:
    return "Connecting data";
  case Network::Denied:
    return "Network denied";
  case Network::Locked:
    return "SIM locked";
  case Network::Finding:
    return "Searching";
  default:
    return "No service";
  }
}
// CSQ codes 0..31 are defined; 99 means the modem has no reading.
inline int signalLevel(const char *reply) {
  const char *line = strstr(reply, "+CSQ:");
  int rssi, ber;
  if (!line || sscanf(line, "+CSQ: %d,%d", &rssi, &ber) != 2 || rssi < 0 || rssi > 31)
    return -1;
  return rssi == 0 ? 0 : rssi < 10 ? 1 : rssi < 16 ? 2 : rssi < 23 ? 3 : 4;
}
// Approximate single-cell voltage bands; an absent/implausible input is unknown.
inline int batteryLevel(unsigned mv) {
  if (mv < 2500 || mv > 4350) return -1;
  return mv < 3400 ? 0 : mv < 3650 ? 1 : mv < 3850 ? 2 : mv < 4050 ? 3 : 4;
}
inline Network readModem(const char *cpin, const char *cereg,
                         const char *attach) {
  if (strstr(cpin, "NOT INSERTED") || strstr(cpin, "SIM not inserted") ||
      strstr(cpin, "ERROR: 10\r"))
    return Network::NoSim;
  if (strstr(cpin, "SIM PIN") || strstr(cpin, "SIM PUK"))
    return Network::Locked;
  if (!strstr(cpin, "READY"))
    return Network::Finding;
  int setting = -1, reg = -1;
  auto v = strstr(cereg, "+CEREG:");
  if (!v || sscanf(v, "+CEREG: %d,%d", &setting, &reg) != 2)
    return Network::Finding;
  if (reg == 3)
    return Network::Denied;
  if (reg == 2)
    return Network::Registering;
  if (reg != 1 && reg != 5)
    return Network::NoCoverage;
  return strstr(attach, "+CGATT: 1") ? Network::Online : Network::DataWait;
}
} // namespace pocket
