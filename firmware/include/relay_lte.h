#pragma once
#include "build_flags.h"
#ifdef KIPHONE_LTE
#include "voice_packet.h"
#ifdef KIPHONE_B31
#include "notifications.h"
#endif
#include <Arduino.h>
#include <ESP_SSLClient.h>
#include <LittleFS.h>
#include <Preferences.h>
#include <TinyGsmClient.h>
#include <atomic>
#include <time.h>
namespace relay {
static std::atomic<bool> changed{false};
static TinyGsm modem(Serial1);
static TinyGsmClient socket(modem);
static ESP_SSLClient tls;
static String host, token, apn, pem;
static unsigned port;
static Preferences prefs;
static bool configured = false;
// The clock on the status bar: local minutes since midnight from the modem's
// network time, carried forward by millis() between relay sessions.
static std::atomic<int> clockBase{-1};
static std::atomic<uint32_t> clockAt{0};
inline int minutes() {
  const int base = clockBase.load();
  if (base < 0) return -1;
  return int((base + (millis() - clockAt.load()) / 60000) % 1440);
}
inline void configure() {
  File file = LittleFS.open("/wan.cfg");
  if (!file)
    return;
  host = file.readStringUntil('\n');
  String number = file.readStringUntil('\n');
  apn = file.readStringUntil('\n');
  token = file.readStringUntil('\n');
  host.trim();
  number.trim();
  apn.trim();
  token.trim();
  port = number.toInt();
  File root = LittleFS.open("/ca.pem");
  if (!root || root.size() > 8192 || host.isEmpty() || host.length() > 253 ||
      !port || port > 65535 || token.length() < 32 || token.length() > 128 ||
      apn.length() > 100)
    return;
  for (char c : host)
    if (!isalnum(c) && c != '-' && c != '.')
      return;
  for (char c : apn)
    if (!isalnum(c) && c != '-' && c != '.')
      return;
  for (char c : token)
    if (!isalnum(c) && c != '-' && c != '_')
      return;
  pem = root.readString();
  if (!pem.startsWith("-----BEGIN CERTIFICATE-----"))
    return;
  prefs.begin("pocket-wan", false);
  tls.setClient(&socket);
  tls.setCACert(pem.c_str());
  tls.setBufferSizes(16384, 1024);
  tls.setTimeout(15);
  configured = true;
}
struct Response {
  int status = 0;
  long length = -1;
  String id, sender;
};
inline bool headers(const char *method, const String &path, size_t length) {
  tls.stop();
  if (!tls.connect(host.c_str(), port))
    return false;
  String request = String(method) + " " + path + " HTTP/1.1\r\nHost: " + host +
                   ":" + String(port) + "\r\nAuthorization: Bearer " + token +
                   "\r\nConnection: close\r\nContent-Type: "
                   "application/octet-stream\r\nContent-Length: " +
                   String(length) + "\r\n\r\n";
  return tls.print(request) == request.length();
}
inline Response response() {
  Response r;
  String line = tls.readStringUntil('\n');
  if (!line.startsWith("HTTP/1."))
    return r;
  r.status = line.substring(9, 12).toInt();
  for (int i = 0; i < 40; ++i) {
    line = tls.readStringUntil('\n');
    line.trim();
    if (!line.length())
      break;
    int colon = line.indexOf(':');
    if (colon < 1)
      continue;
    String k = line.substring(0, colon), v = line.substring(colon + 1);
    v.trim();
    if (k.equalsIgnoreCase("Content-Length"))
      r.length = v.toInt();
    else if (k.equalsIgnoreCase("X-Note"))
      r.id = v;
    else if (k.equalsIgnoreCase("X-Sender"))
      r.sender = v;
  }
  return r;
}
inline bool ack(const char *verb, const String &id) {
  return headers("POST", String("/v1/") + verb + "/" + id, 0) &&
         response().status == 200;
}
inline String oldest(char prefix) {
  File root = LittleFS.open("/");
  String first;
  for (File f = root.openNextFile(); f; f = root.openNextFile()) {
    String n = f.path();
    if (n.length() > 2 && n[1] == prefix && (!first.length() || n < first))
      first = n;
  }
  return first;
}
inline void push() {
  String file = oldest('q');
  if (file.isEmpty())
    return;
  File f = LittleFS.open(file);
  if (!f || f.size() < 3244 || f.size() > 960044 || !f.seek(44))
    return;
  uint32_t n = (f.size() - 44) / 2;
  if (!headers("POST", "/v1/outbox" + file, voice::packetBytes(n)))
    return;
  uint8_t prefix[8] = {'L', 'I', 'M', 'A'};
  memcpy(prefix + 4, &n, 4);
  if (tls.write(prefix, 8) != 8)
    return;
  int index = 0;
  int16_t pcm[voice::block];
  uint8_t encoded[voice::block / 2 + 4];
  while (n) {
    size_t batch = std::min<size_t>(n, voice::block);
    if (f.read((uint8_t *)pcm, batch * 2) != batch * 2)
      return;
    size_t size = voice::encode(pcm, batch, encoded, index);
    if (tls.write(encoded, size) != size)
      return;
    n -= batch;
  }
  Response reply = response();
  f.close();
  if (reply.status == 200 && reply.id == file.substring(1) &&
      LittleFS.remove(file))
    changed = true;
}
inline bool have(const String &id) {
  File root = LittleFS.open("/");
  for (File f = root.openNextFile(); f; f = root.openNextFile()) {
    String n = f.path();
    if ((n.startsWith("/i") || n.startsWith("/h")) && n.substring(11, 27) == id)
      return true;
  }
  return LittleFS.exists("/r" + id);
}
inline void pull() {
  if (!headers("GET", "/v1/inbox", 0))
    return;
  Response r = response();
  if (r.status != 200 || r.length < 3244 || r.length > 960044 ||
      r.id.length() != 16 || r.sender.length() != 1 || r.sender[0] < '0' ||
      r.sender[0] > '2')
    return;
  for (char c : r.id)
    if (!isxdigit(c))
      return;
  if (!have(r.id)) {
    if (LittleFS.totalBytes() - LittleFS.usedBytes() <
        size_t(r.length) + 1004096)
      return;
    File out = LittleFS.open("/wan.tmp", "w");
    if (!out)
      return;
    uint8_t data[1024];
    size_t left = r.length;
    while (left) {
      size_t n = tls.readBytes(data, std::min(left, sizeof(data)));
      if (!n || out.write(data, n) != n) {
        out.close();
        LittleFS.remove("/wan.tmp");
        return;
      }
      left -= n;
    }
    out.close();
    File check = LittleFS.open("/wan.tmp");
    uint8_t h[44] = {};
    bool valid = check.read(h, 44) == 44;
    uint32_t count = 0;
    memcpy(&count, h + 40, 4);
    valid = valid && !memcmp(h, "RIFF", 4) && !memcmp(h + 8, "WAVEfmt ", 8) &&
            !memcmp(h + 36, "data", 4) && h[20] == 1 && h[22] == 1 &&
            h[24] == 0x80 && h[25] == 0x3e && h[34] == 16 &&
            count + 44 == r.length;
    check.close();
    if (!valid) {
      LittleFS.remove("/wan.tmp");
      return;
    }
    uint32_t seq = prefs.getUInt("rx", 0) + 1;
    prefs.putUInt("rx", seq);
    char path[45];
    snprintf(path, sizeof(path), "/i%08lx-%s-%s.wav", (unsigned long)seq,
             r.id.c_str(), r.sender.c_str());
    if (!LittleFS.rename("/wan.tmp", path))
      return;
    changed = true;
#ifdef KIPHONE_B31
    notifications::inbox().stored(r.sender[0]);
#endif
  }
  ack("stored", r.id);
}
inline void step() {
  if (!configured)
    return;
  if (!modem.isGprsConnected() && !modem.gprsConnect(apn.c_str()))
    return;
  int year, month, day, hour, minute, second;
  float zone;
  if (!modem.getNetworkTime(&year, &month, &day, &hour, &minute, &second,
                            &zone) ||
      year < 2025 || year > 2099)
    return;
  clockAt = millis() - uint32_t(second) * 1000;
  clockBase = hour * 60 + minute;
  struct tm tm = {};
  tm.tm_year = year - 1900;
  tm.tm_mon = month - 1;
  tm.tm_mday = day;
  tm.tm_hour = hour;
  tm.tm_min = minute;
  tm.tm_sec = second;
  tls.setX509Time(mktime(&tm) - long(zone * 3600));
  push();
  pull();
  String receipt = oldest('r');
  if (receipt.length() == 18 && ack("heard", receipt.substring(2)) &&
      LittleFS.remove(receipt))
    changed = true;
  tls.stop();
}
} // namespace relay
#endif
