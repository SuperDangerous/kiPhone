#ifndef ARDUINO
#include "handset.h"
extern "C" {
static pocket::Handset h;
int radio_event(int event, unsigned now, int available) {
  switch (event) {
  case 0:
    h.power(false);
    break;
  case 1:
    h.power(true);
    break;
  case 2:
    return h.talk(true, now);
  case 3:
    return h.talk(false, now);
  case 4:
    return h.play(true, now, available);
  case 5:
    return h.play(false, now, available);
  case 6:
    if (h.mode == pocket::Listening)
      h.mode = pocket::Ready;
    break;
  case 9:
    h.playHeld = false;
    break;
  case 7:
    return h.tick(now);
  case 8:
    return h.select();
  }
  return pocket::None;
}
int radio_mode() { return h.mode; }
int radio_target() { return h.target; }
void radio_restore(int power, int target) {
  h.power(power);
  h.target = static_cast<pocket::Target>(target % 3);
}
}
#endif
#ifndef ARDUINO
#include "paper.h"
extern "C" int radio_paper_bytes() { return sizeof(pocket::Paper::bits); }
extern "C" const uint8_t *radio_paper(int link, int queued, int unread,
                                      const char *msg, const char *sender, int signalBars, int batteryBars, int reply,
                                      int clock, int gps, int progress) {
  static pocket::Paper p;
  auto display=h;
  if (reply==0 || reply==1) display.target=static_cast<pocket::Target>(reply);
  p.draw(display, link, queued, unread, msg, sender, signalBars, batteryBars, reply>=0, clock, gps, progress);
  return p.bits;
}
#endif
#ifndef ARDUINO
#include "cellular.h"
extern "C" int radio_network(const char *pin, const char *reg,
                             const char *attach) {
  return (int)pocket::readModem(pin, reg, attach);
}
extern "C" const char *radio_net_name(int state) {
  return pocket::netName((pocket::Network)state);
}
#endif

#ifndef ARDUINO
extern "C" const uint8_t *radio_ink_font() { return pocket::inkFont; }
extern "C" int radio_ink_font_bytes() { return sizeof(pocket::inkFont); }
#endif

#ifndef ARDUINO
extern "C" const uint16_t *radio_menu_icons() { return &pocket::menuIcons[0][0]; }
extern "C" int radio_menu_icons_bytes() { return sizeof(pocket::menuIcons); }
extern "C" const uint32_t *radio_family_faces() { return &pocket::familyFaces[0][0]; }
extern "C" int radio_family_faces_bytes() { return sizeof(pocket::familyFaces); }
#endif
