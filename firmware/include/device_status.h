#pragma once
#include "gps_fix.h"
#include <Arduino.h>
#include <SD.h>
#include <SPI.h>
#include <atomic>

namespace device {
using pocket::GpsPhase;
struct Report {
  uint32_t request = 0;
  GpsPhase phase = GpsPhase::Idle;
  pocket::GpsFix fix;
};
static QueueHandle_t reports;
static std::atomic<uint32_t> request{0}; // Odd IDs start a fix, even IDs cancel.
static std::atomic<bool> checkCard{false};
static std::atomic<int> cardMiB{-1}; // -1 pending, 0 absent or unreadable.
static Report screen; // Only the UI task touches this snapshot.

inline void setSearch(bool start) {
  uint32_t next = request.load() + 1;
  if (bool(next & 1) != start) ++next;
  screen = {};
  screen.request = next;
  if (start) screen.phase = GpsPhase::Searching;
  request.store(next);
}
inline void readReport() {
  Report latest;
  if (reports && xQueueReceive(reports, &latest, 0) && latest.request == screen.request)
    screen = latest;
}
inline void probeCard() {
  // The e-paper owns HSPI. Use the independent factory TF socket on FSPI.
  static SPIClass bus(FSPI);
  bus.begin(21, 47, 14, 13);
  int size = 0;
  if (SD.begin(13, bus, 4000000, "/sd", 1, false)) {
    size = int(SD.cardSize() / (1024 * 1024));
    SD.end();
  }
  cardMiB.store(size);
}

// Called exclusively by the modem task. Ignore reports from cancelled requests.
template<class Send>
bool service(Send at) {
  static pocket::GpsAcquisition gps;
  if (checkCard.exchange(false)) probeCard();
  const uint32_t id = request.load();
  return gps.step(id, millis(), at, [id](GpsPhase phase, pocket::GpsFix fix) {
    Report report;
    report.request = id;
    report.phase = phase;
    report.fix = fix;
    if (reports) xQueueOverwrite(reports, &report);
  });
}
} // namespace device
