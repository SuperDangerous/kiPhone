#include "../include/gps_fix.h"
#include <cassert>
#include <string>

int main() {
  using namespace pocket;
  GpsFix fix;
  const std::string sample = "\r\n+CGNSSINFO: 3,8,2,1,0,48.85837,N,2.29448,E,011226,121100.0\r\nOK\r\n";
  assert(readGpsFix(sample.c_str(), fix) && fix.mode == 3 && fix.longitude == 2.29448);
  assert(readGpsFix("+CGNSSINFO: 2,0,,8,,33.86,S,151.22,W,", fix));
  assert(fix.latitude == -33.86 && fix.longitude == -151.22);
  for (auto raw : {"ERROR", "+CGNSSINFO: ,,,,,,,,,", "+CGNSSINFO: 1,4,0,0,0,1,N,1,E,",
                   "+CGNSSINFO: 2,1,2", "+CGNSSINFO: 3,1,1,1,1,91,N,1,E,",
                   "+CGNSSINFO: 3,1,1,1,1,45,N,181,W,", "+CGNSSINFO: 3,1,1,1,1,45,X,0,E,"})
    assert(!readGpsFix(raw, fix));
  GpsAcquisition gps;
  bool powered = true, bias = true, hasFix = false, failBias = false;
  auto modem = [&](std::string cmd) -> std::string {
    if (cmd == "AT+CGNSSPWR?") return powered ? "+CGNSSPWR: 1" : "+CGNSSPWR: 0";
    if (cmd == "AT+CGNSSINFO") return hasFix ? sample : "+CGNSSINFO: ,,,,,,,,,,";
    if (cmd == "AT+CGSETV=4,1") {
      if (failBias) return "ERROR";
      bias = true;
    }
    if (cmd == "AT+CGSETV=4,0") bias = false;
    if (cmd == "AT+CGNSSPWR=1") { assert(bias); powered = true; }
    if (cmd == "AT+CGNSSPWR=0") powered = false;
    return "\r\nOK\r\n";
  };
  GpsPhase phase = GpsPhase::Idle;
  auto publish = [&](GpsPhase p, GpsFix f) { phase = p; fix = f; };
  assert(!gps.step(0, 0, modem, publish) && !powered && !bias);
  assert(gps.step(1, 25, modem, publish) && powered && bias);
  assert(!gps.step(2, 35, modem, publish) && !powered && !bias);
  hasFix = true;
  assert(gps.step(3, 40, modem, publish) && phase == GpsPhase::Fixed && fix.latitude == 48.85837);
  assert(!gps.step(3, 41, modem, publish) && !powered && !bias);
  hasFix = false;
  const uint32_t start = 0xffffff80;
  assert(gps.step(5, start, modem, publish));
  assert(gps.step(5, start + 120000, modem, publish) && phase == GpsPhase::TimedOut);
  assert(!gps.step(5, 120100, modem, publish) && !powered && !bias);
  failBias = true;
  assert(gps.step(7, 120200, modem, publish) && phase == GpsPhase::Unavailable);
  assert(!gps.step(7, 120300, modem, publish) && !powered && !bias);
}
