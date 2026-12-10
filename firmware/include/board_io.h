#pragma once
#include "build_flags.h"
#include "cellular.h"
#include "relay_lte.h"
#include "paper.h"
#include <Arduino.h>
#ifdef KIPHONE_B31
#include "device_status.h"
#include "notifications.h"
#include <esp_timer.h>
#endif
#include <GxEPD2_BW.h>
#include <SPI.h>
#include <new>
#include <driver/i2s.h>
namespace board {
constexpr int TALK = 1, PLAY = 2;
constexpr int micBclk = 6, micWs = 7, micData = 8, speakerData = 15;
struct ScreenState {
  pocket::Handset handset;
  uint8_t link;
  int8_t signalBars, batteryBars;
  uint8_t queued, unread;
  bool replying;
  int16_t clock; // Local minutes since midnight, or -1 before the network has told us.
  uint8_t gps;   // 2 once the GPS has a fix.
  int8_t progress; // Filled steps of four while talking or playing, else -1.
  int8_t card; // B31: which card of the home ring is showing, or -1 on a list.
  uint8_t fresh; // B31: unheard messages for this card (its person, or all of them on Messages).
  char notice[26];
  char sender[12];
  pocket::MenuFrame menu;
};
static QueueHandle_t frames;
static volatile uint8_t carrier = 1;
static volatile int8_t signalBars = -1, batteryBars = -1;
static bool audioOK = false;
inline void paperTask(void *) {
  SPIClass bus(HSPI);
  bus.begin(40, -1, 41, 38);
#ifdef KIPHONE_B31
  using Panel = GxEPD2_426_GDEQ0426T82;
  static_assert(Panel::HEIGHT == pocket::Paper::width && Panel::WIDTH == pocket::Paper::height, "portrait geometry");
#elif defined(KIPHONE_PANEL_266)
  using Panel = GxEPD2_266_GDEY0266T90;
#else
  using Panel = GxEPD2_213_BN;
#endif
  using Display = GxEPD2_BW<Panel, Panel::HEIGHT>;
#ifdef KIPHONE_B31
  // Each image is 48 KB. Keep both out of the display task stack and internal DMA RAM.
  void *displayStorage = ps_malloc(sizeof(Display)), *imageStorage = ps_malloc(sizeof(pocket::Paper));
  if (!displayStorage || !imageStorage) {
    free(displayStorage); free(imageStorage);
    Serial.println("Display requires PSRAM");
    vTaskDelete(nullptr);
    return;
  }
  Display &ep = *new(displayStorage) Display(Panel(38,39,42,48));
  pocket::Paper &image = *new(imageStorage) pocket::Paper;
  ep.setRotation(1);
#else
  Display ep(Panel(38,39,42,48));
  pocket::Paper image;
#endif
  ep.epd2.selectSPI(bus, SPISettings(4000000, MSBFIRST, SPI_MODE0));
  ep.init(0, true, 2, false);
  ScreenState state, shown = {};
  unsigned changes = 0;
  for (;;)
    if (xQueueReceive(frames, &state, portMAX_DELAY)) {
      // A minute ticking over or a progress step only changes a few marks, so
      // it gets a partial refresh and does not count toward the next full clean.
      ScreenState other = state;
      other.clock = shown.clock;
      other.progress = shown.progress;
      const bool clockOnly = changes && !memcmp(&other, &shown, sizeof(other));
      shown = state;
      if (state.menu.title[0]) image.drawMenu(state.menu, state.link, state.signalBars, state.batteryBars, state.unread > 0,
                                              state.clock, state.gps);
      else image.draw(state.handset, state.link, state.queued, state.unread,
                 state.notice, state.sender, state.signalBars, state.batteryBars, state.replying,
                 state.clock, state.gps, state.progress, state.card, state.fresh);
      ep.fillScreen(GxEPD_WHITE);
      ep.drawBitmap(0, 0, image.bits, image.width, image.height, GxEPD_BLACK);
#if defined(KIPHONE_PANEL_266) || defined(KIPHONE_B31)
      constexpr unsigned cleanEvery=6;
#else
      constexpr unsigned cleanEvery=12;
#endif
      if (clockOnly) ep.display(true);
      else ep.display((changes++ % cleanEvery) != 0);
      ep.powerOff();
    }
}
inline String at(const char *command) {
  while (Serial1.available())
    Serial1.read();
  Serial1.println(command);
  String s;
  auto start = millis();
  while (millis() - start < 850 && s.length() < 320) {
    while (Serial1.available() && s.length() < 320)
      s += (char)Serial1.read();
    if (s.indexOf("\r\nOK\r\n") >= 0 || s.indexOf("ERROR") >= 0)
      break;
    delay(8);
  }
  return s;
}
inline void modemTask(void *) {
  pinMode(9, OUTPUT);
  digitalWrite(9, LOW);
  pinMode(17, OUTPUT);
  digitalWrite(17, HIGH);
  pinMode(18, OUTPUT);
  digitalWrite(18, LOW);
  Serial1.begin(115200, SERIAL_8N1, 10, 11);
  if (at("AT").indexOf("OK") < 0) {
    delay(100);
    digitalWrite(18, HIGH);
    delay(100);
    digitalWrite(18, LOW);
    delay(2000);
  }
  at("AT+CMEE=2");
#ifdef KIPHONE_LTE
  relay::configure();
#endif
  for (;;) {
    String sim = at("AT+CPIN?"), reg = at("AT+CEREG?"), data = at("AT+CGATT?");
    carrier = (uint8_t)pocket::readModem(sim.c_str(), reg.c_str(), data.c_str());
    signalBars = pocket::signalLevel(at("AT+CSQ").c_str());
    // H707 BAT_ADC is GPIO4 with a 1:2 divider, per LILYGO ReadBatteryToSerial.
    uint32_t total = 0;
    for (int i=0; i<8; ++i) total += analogReadMilliVolts(4);
    batteryBars = pocket::batteryLevel((total * 2) / 8);
#ifdef KIPHONE_B31
    // GNSS and LTE share Serial1. A manual fix yields the UART back to
    // the relay when it completes, is cancelled, or reaches its time limit.
    if (device::service(at)) { delay(650); continue; }
#endif
#ifdef KIPHONE_LTE
    if (carrier==uint8_t(pocket::Network::Online) || carrier==uint8_t(pocket::Network::DataWait)) relay::step();
#endif
    delay(3500);
  }
}
#ifdef KIPHONE_B31
constexpr int hapticPin = 44; // RX header, UART0 unused with native USB CDC.
static esp_timer_handle_t hapticTimer = nullptr;
inline void stopVibration(void *) { digitalWrite(hapticPin, LOW); }
inline void initHaptics() {
  digitalWrite(hapticPin, LOW);
  pinMode(hapticPin, OUTPUT);
  esp_timer_create_args_t timer = {};
  timer.callback = stopVibration;
  timer.name = "haptic-off";
  if (esp_timer_create(&timer, &hapticTimer) != ESP_OK)
    hapticTimer = nullptr;
}
inline void hapticStep(bool quiet) {
  if (!hapticTimer)
    return;
  if (esp_timer_is_active(hapticTimer)) {
    if (!quiet) {
      esp_timer_stop(hapticTimer);
      stopVibration(nullptr);
    }
    return;
  }
  if (notifications::inbox().take(quiet)) {
    digitalWrite(hapticPin, HIGH);
    if (esp_timer_start_once(hapticTimer, 150000) != ESP_OK)
      stopVibration(nullptr);
  }
}
#endif
inline void init() {
  pinMode(16, OUTPUT);
  digitalWrite(16, LOW);
  pinMode(TALK, INPUT_PULLUP);
#ifdef KIPHONE_B31
  initHaptics();
  digitalWrite(12, HIGH); // Active-low recording indicator on the H707.
  pinMode(12, OUTPUT);
  device::reports = xQueueCreate(1, sizeof(device::Report));
  pinMode(PLAY, INPUT);
  analogSetPinAttenuation(PLAY, ADC_11db);
#else
  pinMode(PLAY, INPUT_PULLUP);
#endif
  frames = xQueueCreate(1, sizeof(ScreenState));
  xTaskCreate(paperTask, "paper", 24576, nullptr, 1, nullptr);
  xTaskCreate(modemTask, "modem", 12288, nullptr, 1, nullptr);
  i2s_config_t c = {};
  c.mode = (i2s_mode_t)(I2S_MODE_MASTER | I2S_MODE_TX | I2S_MODE_RX);
  c.sample_rate = 16000;
  c.bits_per_sample = I2S_BITS_PER_SAMPLE_32BIT;
  c.channel_format = I2S_CHANNEL_FMT_RIGHT_LEFT;
  c.communication_format = I2S_COMM_FORMAT_STAND_I2S;
  c.intr_alloc_flags = ESP_INTR_FLAG_LEVEL1;
  c.dma_buf_count = 8;
  c.dma_buf_len = 128;
  c.tx_desc_auto_clear = true;
  i2s_pin_config_t pins = {};
  pins.mck_io_num = I2S_PIN_NO_CHANGE;
  pins.bck_io_num = micBclk;
  pins.ws_io_num = micWs;
  pins.data_out_num = speakerData;
  pins.data_in_num = micData;
  audioOK = i2s_driver_install(I2S_NUM_0, &c, 0, nullptr) == ESP_OK &&
            i2s_set_pin(I2S_NUM_0, &pins) == ESP_OK;
}
// Edge events after 22 ms stable, with no blocking debounce.
struct Button {
  int pin;
  bool raw = false, stable = false;
  uint32_t changed = 0;
  explicit Button(int p) : pin(p) {}
  int poll() {
    bool x = digitalRead(pin) == LOW;
    auto now = millis();
    if (x != raw) {
      raw = x;
      changed = now;
    }
    if (raw != stable && now - changed >= 22) {
      stable = raw;
      return raw ? 1 : 0;
    }
    return -1;
  }
};
} // namespace board
