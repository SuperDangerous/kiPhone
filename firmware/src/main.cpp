#include "build_flags.h"
#ifdef ARDUINO
#include "board_io.h"
#ifdef KIPHONE_B31
#include "navigation_adc.h"
#endif
#include <Arduino.h>
#include <LittleFS.h>
#include <Preferences.h>
#include <algorithm>
#include <vector>
using namespace pocket;
namespace {
Handset radio;
Preferences prefs;
board::Button talk(board::TALK), play(board::PLAY);
File recording, playing, incoming;
String captureName, playingName, rxName, cmd;
uint32_t bytesWritten = 0, rxLeft = 0, rxTime = 0;
bool fsOK = false;
uint8_t outCount = 0, newCount = 0;
String firstOut, firstNew, lastHeard, receipt;
#ifdef KIPHONE_B31
String channelNew[3], channelHeard[3];
uint8_t channelCount[3]; // Unheard messages from each of Dad, Mom and Ask.
navigation::Reader navReader;
#endif
int replyTarget = -1;
#ifdef KIPHONE_B31
// The home screen is a ring of cards: Ask, Mom, Dad, Messages, Tools.
int card = Paper::CardAsk;
bool cardCue = false; // Say the card's name once Up or Down lands on it.
#endif
bool bufferTalk = false;
int16_t preRoll[2880];
size_t preCount = 0;
char notice[26] = "";
uint32_t clearAt = 0;
void feedback(const char *s) {
  snprintf(notice, sizeof(notice), "%s", s);
  clearAt = millis() + 2600;
}
void scan() {
  firstOut = firstNew = lastHeard = receipt = "";
  outCount = newCount = 0;
#ifdef KIPHONE_B31
  for (int i=0; i<3; ++i) { channelNew[i] = channelHeard[i] = ""; channelCount[i] = 0; }
#endif
  if (!fsOK)
    return;
  File d = LittleFS.open("/");
  for (File f = d.openNextFile(); f; f = d.openNextFile()) {
    String n = f.path();
#ifdef KIPHONE_B31
    if ((n.startsWith("/i") || n.startsWith("/h")) && n.endsWith(".wav") && n.length() >= 5) {
      const int channel = n[n.length()-5] - '0';
      if (channel >= 0 && channel < 3) {
        if (n.startsWith("/i") && channelCount[channel] < 255) ++channelCount[channel];
        if (n.startsWith("/i") && (!channelNew[channel].length() || n < channelNew[channel])) channelNew[channel] = n;
        if (n.startsWith("/h") && n > channelHeard[channel]) channelHeard[channel] = n;
      }
    }
#endif
    if (n.startsWith("/q")) {
      if (outCount < 255)
        outCount++;
      if (firstOut == "" || n < firstOut)
        firstOut = n;
    } else if (n.startsWith("/i")) {
      if (newCount < 255)
        newCount++;
      if (firstNew == "" || n < firstNew)
        firstNew = n;
    } else if (n.startsWith("/h") && n > lastHeard)
      lastHeard = n;
    else if (n.startsWith("/r") && n.length() == 18)
      receipt = n.substring(2);
  }
}
struct __attribute__((packed)) Wav {
  char riff[4] = {'R', 'I', 'F', 'F'};
  uint32_t size = 36;
  char wave[8] = {'W', 'A', 'V', 'E', 'f', 'm', 't', ' '};
  uint32_t fmt = 16;
  uint16_t pcm = 1, channels = 1;
  uint32_t rate = 16000, bytes = 32000;
  uint16_t align = 2, depth = 16;
  char data[4] = {'d', 'a', 't', 'a'};
  uint32_t count = 0;
};
static_assert(sizeof(Wav) == 44, "PCM header");
bool checkWav(File &f) {
  Wav w;
  if (f.size() < 44 || f.read((uint8_t *)&w, 44) != 44)
    return false;
  return !memcmp(w.riff, "RIFF", 4) && !memcmp(w.wave, "WAVEfmt ", 8) &&
         !memcmp(w.data, "data", 4) && w.fmt == 16 && w.pcm == 1 &&
         w.channels == 1 && w.rate == 16000 && w.depth == 16 &&
         w.count <= 960000 && w.count + 44 == f.size();
}
void stopSound() {
  digitalWrite(16, LOW);
  if (playing)
    playing.close();
  if (board::audioOK)
    i2s_zero_dma_buffer(I2S_NUM_0);
}
void recordStart() {
  stopSound();
  if (!board::audioOK || !fsOK ||
      LittleFS.totalBytes() - LittleFS.usedBytes() < 1000000) {
    radio.mode = Ready;
    feedback("Ask a grown-up for help");
    return;
  }
  char path[30];
  auto seq = prefs.getUInt("seq", 0) + 1;
  prefs.putUInt("seq", seq);
  snprintf(path, sizeof(path), "/q%08lx-%u.wav", (unsigned long)seq,
           (unsigned)(replyTarget >= 0 ? replyTarget : radio.target));
  captureName = path;
  recording = LittleFS.open("/record.tmp", "w");
  Wav w;
  bytesWritten = 0;
  if (!recording || recording.write((uint8_t *)&w, sizeof(w)) != sizeof(w)) {
    recording.close();
    radio.mode = Ready;
    feedback("Storage unavailable");
  } else if (preCount) {
    size_t size=preCount*sizeof(int16_t);
    if (recording.write((uint8_t*)preRoll,size)==size) bytesWritten=size;
    else { recording.close(); radio.mode=Ready; feedback("Storage unavailable"); }
  }
  preCount=0; bufferTalk=false;
#ifdef KIPHONE_B31
  digitalWrite(12, recording ? LOW : HIGH);
#endif
}
void recordEnd(bool keep) {
#ifdef KIPHONE_B31
  digitalWrite(12, HIGH);
#endif
  if (!recording)
    return;
  bool ok = false;
  Wav w;
  w.count = bytesWritten;
  w.size += bytesWritten;
  if (keep && bytesWritten >= 3200 && recording.seek(0))
    ok = recording.write((uint8_t *)&w, sizeof(w)) == sizeof(w);
  recording.flush();
  recording.close();
  if (ok && LittleFS.rename("/record.tmp", captureName)) {
    replyTarget=-1; feedback("Saved. Sends with signal");
  }
  else {
    LittleFS.remove("/record.tmp");
    feedback(keep ? "Could not save. Try again" : "Hold Talk a bit longer");
  }
  scan();
}
void playFile(const String &name) {
  stopSound();
  playingName = name;
  playing = LittleFS.open(name);
  if (!board::audioOK || !playing || !checkWav(playing)) {
    playing.close();
    radio.mode = Ready;
    feedback("Audio unavailable");
  } else {
    radio.mode = Listening;
    digitalWrite(16, HIGH);
  }
}
void effect(Effect e) {
  if (e == StartCapture)
    recordStart();
  else if (e == CommitCapture || e == DiscardCapture)
    recordEnd(e == CommitCapture);
  else if (e == SelectTarget)
    prefs.putUChar("target", radio.target);
  else if (e == StopPlayback)
    stopSound();
  else if (e == StartPlayback)
    playFile(firstNew.length() ? firstNew : lastHeard);
}
void audioStep() {
  static int32_t slots[512];
  static int16_t pcm[256];
  size_t n = 0;
  if (!board::audioOK)
    return;
  if (i2s_read(I2S_NUM_0, slots, sizeof(slots), &n, 0) == ESP_OK && (recording || bufferTalk)) {
    int frames = min(unsigned(n / 8), recording ? (960000U - bytesWritten) / 2 : 256U);
    for (int j = 0; j < frames; j++)
      pcm[j] = int16_t(slots[2 * j] >> 16);
    if (!recording) {
      size_t count=std::min<size_t>(frames,2880-preCount);
      memcpy(preRoll+preCount,pcm,count*sizeof(int16_t));preCount+=count;
    } else if (recording.write((uint8_t *)pcm, frames * 2) != size_t(frames * 2)) {
      radio.mode = Ready;
      recordEnd(false);
      feedback("Memory full. Ask a grown-up");
    } else
      bytesWritten += frames * 2;
  }
  if (playing) {
    n = playing.read((uint8_t *)pcm, sizeof(pcm));
    if (!n) {
      digitalWrite(16, LOW);
      playing.close();
      radio.mode = Ready;
      const char sender = playingName.length() >= 5 ? playingName[playingName.length()-5] : 0;
      if (playingName.startsWith("/i") || playingName.startsWith("/h")) {
        replyTarget=sender=='0'?0:sender=='1'?1:-1;
      }
      if (playingName.startsWith("/i")) {
        String heard = "/h" + playingName.substring(2);
        String tag = playingName.substring(11, 27);
        File ack = LittleFS.open("/r" + tag, "w");
        bool saved = bool(ack);
        ack.close();
        String previousHeard = lastHeard;
#ifdef KIPHONE_B31
        if (sender >= '0' && sender <= '2') previousHeard = channelHeard[sender-'0'];
#endif
        if (saved && LittleFS.rename(playingName, heard) && previousHeard.length())
          LittleFS.remove(previousHeard);
      }
      scan();
      return;
    }
    for (size_t j = 0; j < n / 2; j++)
      slots[2 * j] = slots[2 * j + 1] = int32_t(pcm[j]) * 4096;
    size_t sent = 0;
    i2s_write(I2S_NUM_0, slots, n * 4, &sent, 40 / portTICK_PERIOD_MS);
  }
}
// USB bench transport. A file is removed only after the relay acknowledges its
// ID.
bool hex16(const String &s) {
  if (s.length() != 16)
    return false;
  for (char c : s)
    if (!isxdigit(c))
      return false;
  return true;
}
void command(const String &s) {
  if (s == "STATUS") {
    Serial.printf("RADIO %u %u %u %s\n", board::carrier, outCount, newCount,
                  receipt.length() ? receipt.c_str() : "-");
    return;
  }
  if (!fsOK) {
    Serial.println("NOFS");
    return;
  }
  if (s.startsWith("RACK ") && hex16(s.substring(5))) {
    LittleFS.remove("/r" + s.substring(5));
    scan();
    Serial.println("OK");
    return;
  }
  if (radio.mode != Ready) {
    Serial.println("BUSY");
    return;
  }
  if (s == "FETCH") {
    if (!firstOut.length()) {
      Serial.println("EMPTY");
      return;
    }
    File f = LittleFS.open(firstOut);
    Serial.printf("NOTE %s %u\n", firstOut.substring(1).c_str(),
                  (unsigned)f.size());
    uint8_t buf[1024];
    while (f.available()) {
      int n = f.read(buf, sizeof(buf));
      if (n <= 0)
        break;
      Serial.write(buf, n);
    }
    return;
  }
  if (s.startsWith("ACK ") && firstOut.length() &&
      s.substring(4) == firstOut.substring(1)) {
    LittleFS.remove(firstOut);
    scan();
    Serial.println("OK");
    return;
  }
  if (s.startsWith("PUT ")) {
    int sp = s.indexOf(' ', 4);
    if (sp < 0) {
      Serial.println("BAD");
      return;
    }
    String id = s.substring(4, sp);
    int last = s.indexOf(' ', sp + 1);
    long size = s.substring(sp + 1, last).toInt();
    String who = s.substring(last + 1);
    if (last < 0 || !hex16(id) || size < 3244 || size > 960044 ||
        who.length() != 1 || who[0] < '0' || who[0] > '2') {
      Serial.println("BAD");
      return;
    }
    if (LittleFS.exists("/r" + id)) {
      Serial.println("HAVE");
      return;
    }
    File dir = LittleFS.open("/");
    for (File item = dir.openNextFile(); item; item = dir.openNextFile()) {
      String name = item.path();
      if ((name.startsWith("/i") || name.startsWith("/h")) &&
          name.substring(11, 27) == id) {
        Serial.println("HAVE");
        return;
      }
    }
    uint32_t seq = prefs.getUInt("rxseq", 0) + 1;
    prefs.putUInt("rxseq", seq);
    char prefix[14];
    snprintf(prefix, sizeof(prefix), "/i%08lx-", (unsigned long)seq);
    rxName = String(prefix) + id + "-" + who + ".wav";
    if (LittleFS.totalBytes() - LittleFS.usedBytes() < uint32_t(size) + 4096) {
      Serial.println("FULL");
      return;
    }
    incoming = LittleFS.open("/receive.tmp", "w");
    if (!incoming) {
      Serial.println("FULL");
      return;
    }
    rxLeft = size;
    rxTime = millis();
    Serial.println("READY");
    return;
  }
  Serial.println("BAD");
}
void usbStep() {
  if (incoming) {
    uint8_t buf[512];
    int n = min(int(rxLeft), min(Serial.available(), int(sizeof(buf))));
    if (n > 0) {
      n = Serial.read(buf, n);
      if (n > 0 && incoming.write(buf, n) == size_t(n)) {
        rxLeft -= n;
        rxTime = millis();
      } else
        rxTime = millis() - 6000;
    }
    if (!rxLeft || millis() - rxTime > 5000) {
      incoming.close();
      File f = LittleFS.open("/receive.tmp");
      bool ok = !rxLeft && checkWav(f);
      f.close();
      if (ok && LittleFS.rename("/receive.tmp", rxName)) {
#ifdef KIPHONE_B31
        notifications::inbox().stored(rxName[rxName.length() - 5]);
#endif
        Serial.println("OK");
      } else {
        LittleFS.remove("/receive.tmp");
        Serial.println("BAD");
      }
      scan();
    }
    return;
  }
  while (Serial.available()) {
    char c = Serial.read();
    if (c == '\n') {
      cmd.trim();
      command(cmd);
      cmd = "";
      break;
    }
    if (cmd.length() < 90)
      cmd += c;
  }
}
// File names carry the sender and durable sequence. The USB bench protocol
// transports PCM; the parent transcript stays at the relay.
enum class Page { Home, Menu, Inbox, Outbox, Device };
Page page = Page::Home;
size_t choice = 0;
size_t firstFile = 0;
std::vector<String> menuFiles;
const char *pages[] = {"Home","Menu","Messages","Sent","Tools"};
#ifdef KIPHONE_B31
const Target destinations[] = {Ask, Mom, Dad};
const char *menuItems[] = {"Ask","Mom","Dad","Messages","Sent"};
#else
const Target destinations[] = {Dad, Mom, Ask};
const char *menuItems[] = {"Dad","Mom","Ask","Messages","Sent"};
#endif
void openPage(Page p) {
#ifdef KIPHONE_B31
  if (page == Page::Device) device::setSearch(false);
  if (p == Page::Device) {
    device::cardMiB.store(-1);
    device::checkCard.store(true);
  }
#endif
  page = p;
  firstFile = 0;
  choice = 0;
  if (p == Page::Menu) {
    while (choice < 2 && destinations[choice] != radio.target) ++choice;
  }
  menuFiles.clear();
  if (!fsOK || (p != Page::Inbox && p != Page::Outbox)) return;
  File root = LittleFS.open("/");
  for (File item = root.openNextFile(); item; item = root.openNextFile()) {
    String name = item.path();
    bool valid = p == Page::Inbox ? name.startsWith("/i") || name.startsWith("/h")
                                  : name.startsWith("/q");
    if (valid && name.endsWith(".wav")) menuFiles.push_back(name);
  }
  std::sort(menuFiles.begin(),menuFiles.end(),[](const String &a, const String &b) {
    return a.substring(2,10) > b.substring(2,10);
  });
}
size_t visibleFiles() {
#ifdef KIPHONE_B31
  // Four rows to a page; the dot row shows which page, so there is no More row.
  return std::min<size_t>(4, menuFiles.size() - firstFile);
#endif
  if (menuFiles.size() <= 5) return menuFiles.size();
  return std::min<size_t>(4, menuFiles.size() - firstFile);
}
#ifdef KIPHONE_B31
// Lists have no Back row: Talk always goes home. On a list of messages the
// choice counts across every page; Down from a page's last row opens the next.
size_t entryCount() {
  if (page == Page::Device || menuFiles.empty()) return 1;
  return menuFiles.size();
}
void chooseEntry() {
  if (page == Page::Device) {
    if (device::reports) device::setSearch(device::screen.phase != pocket::GpsPhase::Searching);
    else device::screen.phase = pocket::GpsPhase::Unavailable;
    return;
  }
  if (menuFiles.empty() || choice >= menuFiles.size()) return;
  const String selected = menuFiles[choice];
  // Play it on its sender's card, so the face on the screen matches the voice.
  const int sender = selected.length() >= 5 ? selected[selected.length()-5] - '0' : -1;
  if (sender >= 0 && sender < 3) {
    replyTarget = -1;
    radio.target = static_cast<Target>(sender);
    card = Paper::cardOf(radio.target);
    prefs.putUChar("target", radio.target);
  }
  openPage(Page::Home);
  if (LittleFS.exists(selected)) playFile(selected);
  else feedback("Already sent");
}
#else
size_t entryCount() {
#ifdef KIPHONE_B31
  if (page == Page::Device) return 2;
  if (page == Page::Menu) return 7;
#endif
  if (page == Page::Menu) return 6;
  return visibleFiles() + (menuFiles.size() > 5 ? 2 : 1);
}
void chooseEntry() {
  if (choice == entryCount() - 1) {
    replyTarget=-1;
    openPage(Page::Home);
  }
#ifdef KIPHONE_B31
  else if (page == Page::Device) {
    if (device::reports) device::setSearch(device::screen.phase != pocket::GpsPhase::Searching);
    else device::screen.phase = pocket::GpsPhase::Unavailable;
  } else if (page == Page::Menu && choice == 5) openPage(Page::Device);
#endif
  else if (page == Page::Menu) {
    if (choice < 3) {
      replyTarget=-1;
      radio.target = destinations[choice];
      prefs.putUChar("target",radio.target);
      openPage(Page::Home);
    } else openPage(choice == 3 ? Page::Inbox : Page::Outbox);
  } else if (choice == visibleFiles()) {
    firstFile += visibleFiles();
    if (firstFile == menuFiles.size()) firstFile = 0;
    choice = 0;
  } else {
    const String selected = menuFiles[firstFile + choice];
    openPage(Page::Home);
    if (LittleFS.exists(selected)) playFile(selected);
    else feedback("Already sent");
  }
}
#endif
void menuFrame(MenuFrame &frame) {
  if (page == Page::Home) return;
  snprintf(frame.title,sizeof(frame.title),"%s",pages[static_cast<unsigned>(page)]);
  auto row = [&](const char *label, MenuIcon icon) {
    frame.icons[frame.count] = icon;
    snprintf(frame.rows[frame.count++],sizeof(frame.rows[0]),"%s",label);
  };
  frame.selected = choice;
  if (page == Page::Menu) {
    static constexpr MenuIcon icons[] = {static_cast<MenuIcon>(destinations[0]), MenuIcon::Mom, static_cast<MenuIcon>(destinations[2]), MenuIcon::Inbox, MenuIcon::Outbox};
    for (size_t i=0; i<5; ++i) row(menuItems[i],icons[i]);
#ifdef KIPHONE_B31
    row("Tools", MenuIcon::Device);
  } else if (page == Page::Device) {
    device::readReport();
    const auto &info = device::screen;
    row(info.phase == pocket::GpsPhase::Searching ? "Stop looking" : "Where am I?", MenuIcon::Device);
    char value[26];
    // What Where am I? found, under it, once it has been asked.
    if (info.phase == pocket::GpsPhase::Fixed) {
      row(info.fix.mode == 3 ? "3D fix" : "2D fix", MenuIcon::None);
      snprintf(value, sizeof(value), "Lat %.5f", info.fix.latitude);
      row(value, MenuIcon::None);
      snprintf(value, sizeof(value), "Lon %.5f", info.fix.longitude);
      row(value, MenuIcon::None);
    } else if (info.phase != pocket::GpsPhase::Idle) {
      row(info.phase == pocket::GpsPhase::Searching ? "Finding satellites" :
          info.phase == pocket::GpsPhase::TimedOut ? "Try outside" : "GPS unavailable", MenuIcon::None);
    }
    // The memory card is a thing of its own, set apart at the foot of the page.
    frame.apart = frame.count;
    const int mib = device::cardMiB.load();
    // In GB with one decimal, short enough for one line: 1910 MiB is "2.0 GB".
    const int tenths = int((mib * 1048576LL + 50000000) / 100000000);
    if (mib > 0) snprintf(value, sizeof(value), "Memory card %d.%d GB", tenths / 10, tenths % 10);
    row(mib > 0 ? value : mib < 0 ? "Checking memory card" : "No memory card", MenuIcon::None);
    frame.selected = 0;
#endif
  } else if (menuFiles.empty()) {
    row(page == Page::Inbox ? "No messages yet" : "Nothing sent yet", MenuIcon::None);
#ifdef KIPHONE_B31
    frame.selected = 0;
#else
    frame.selected = 1;
#endif
  } else {
#ifdef KIPHONE_B31
    firstFile = choice / 4 * 4;
    frame.selected = choice % 4;
    frame.page = choice / 4;
    frame.pages = (menuFiles.size() + 3) / 4;
#endif
    for (size_t i=0; i<visibleFiles(); ++i) {
      const String &name = menuFiles[firstFile+i];
      const char t = name[name.length()-5];
      char label[24];
#ifdef KIPHONE_B31
      // The face says who; "new" marks what nobody has heard yet.
      snprintf(label,sizeof(label),"%s",t=='0' ? "Dad" : t=='1' ? "Mom" : "Ask");
      frame.fresh[frame.count] = name.startsWith("/i");
#else
      snprintf(label,sizeof(label),"%u %s",unsigned(firstFile+i+1),
               t=='0' ? "Dad" : t=='1' ? "Mom" : "Ask");
#endif
      row(label, t=='0' ? MenuIcon::Dad : t=='1' ? MenuIcon::Mom : MenuIcon::Ask);
    }
#ifndef KIPHONE_B31
    if (menuFiles.size()>5) row("More",MenuIcon::More);
#endif
  }
#ifndef KIPHONE_B31
  row("Back", MenuIcon::Back);
#endif
}
uint32_t cueAt=0;
void menuCue(int t,int p) {
  if (t>=0 || p>=0) {
    if (playingName.startsWith("/cues/") && playing) stopSound();
    cueAt=millis()+450;
  }
  if (!cueAt || int32_t(millis()-cueAt)<0 || talk.stable || play.stable) return;
  cueAt=0;
  if (!fsOK || !board::audioOK || recording || playing) return;
  String name;
#ifdef KIPHONE_B31
  if (page==Page::Home) {
    if (!cardCue) return;
    cardCue=false;
    name=Paper::cardName(card);
  } else
#else
  if (page==Page::Home) return;
#endif
  {
    MenuFrame frame={};menuFrame(frame);
    if(frame.selected>=frame.count) return;
    name=frame.rows[frame.selected];
  }
  const char *names[]={"dad","mom","ask","messages","sent","back","more","tools","where-am-i","stop-looking"};
  name.toLowerCase();name.replace(' ','-');name.replace("?","");
  for(auto cue:names) {
    if(name==cue && LittleFS.exists("/cues/"+name+".wav")) {
      playFile("/cues/"+name+".wav");radio.mode=Ready;return;
    }
  }
}
#ifdef KIPHONE_B31
void buttons(int talkEdge, navigation::Key key) {
  // A held Talk at boot, or the Talk press that cancels a menu, must never send.
  static bool releasedSinceBoot = false;
  const auto now = millis();
  if (!talk.raw && !talk.stable && now-talk.changed >= 30) releasedSinceBoot = true;
  if (talkEdge >= 0) cardCue = false;
  if (talkEdge == 1 && releasedSinceBoot) {
    // Talk always talks or goes home. On Messages and Tools there is nobody to talk to.
    if (page != Page::Home) {
      replyTarget = -1;
      openPage(Page::Home);
    } else if (card < Paper::CardMessages) effect(radio.talk(true,now));
    return;
  }
  if (talkEdge == 0) effect(radio.talk(false,now));
  if (talk.raw || talk.stable || radio.mode == Recording) return;
  if (key == navigation::Key::Up || key == navigation::Key::Down) {
    if (radio.mode == Listening) { radio.mode = Ready; stopSound(); }
    const bool up = key == navigation::Key::Up;
    if (page == Page::Home) {
      // Up and Down step around the ring of cards; a person's card is also the target.
      card = (card + (up ? Paper::cardCount - 1 : 1)) % Paper::cardCount;
      replyTarget = -1;
      cardCue = true;
      if (card < Paper::CardMessages) {
        radio.target = destinations[card];
        prefs.putUChar("target", radio.target);
      }
    } else {
      const auto count = entryCount();
      choice = (choice + (up ? count-1 : 1)) % count;
    }
  } else if (key == navigation::Key::Select) {
    cardCue = false;
    if (page != Page::Home) chooseEntry();
    else if (radio.mode == Listening) { radio.mode = Ready; stopSound(); }
    else if (card == Paper::CardMessages) {
      // An empty Messages card stays put: no page of words for a child to read.
      openPage(Page::Inbox);
      if (menuFiles.empty()) page = Page::Home;
    }
    else if (card == Paper::CardTools) openPage(Page::Device);
    else {
      const int channel = replyTarget >= 0 ? replyTarget : int(radio.target);
      const String &file = channelNew[channel].length() ? channelNew[channel] : channelHeard[channel];
      if (file.length()) playFile(file);
      else feedback("No messages yet");
    }
  }
}
#else
void buttons(int t,int p) {
  static bool talkDown=false, playDown=false, chord=false, started=false;
  static uint32_t talkAt=0;
  const uint32_t now = millis();
  if (t >= 0) { talkDown = t == 1; if (talkDown) talkAt = now; }
  if (t==1 && page==Page::Home && radio.mode==Ready) {preCount=0;bufferTalk=true;}
  if (t==0) {bufferTalk=false;preCount=0;}
  if (p >= 0) playDown = p == 1;
  if (!chord && talkDown && playDown) {
    chord = true; bufferTalk=false; preCount=0;
    if (page!=Page::Home) replyTarget=-1;
    if (radio.mode == Recording) { radio.mode = Ready; effect(DiscardCapture); }
    if (radio.mode == Listening) { radio.mode = Ready; effect(StopPlayback); }
    started = false;
    openPage(page == Page::Home ? Page::Menu : Page::Home);
  }
  if (chord) { if (!talkDown && !playDown) chord = false; return; }
  if (page != Page::Home) {
    if (p == 0) choice = (choice+1)%entryCount();
    if (t == 0) chooseEntry();
    return;
  }
  if (talkDown && !started && now-talkAt >= 180) {
    started = true;
    effect(radio.talk(true,now));
  }
  if (t == 0 && started) { started = false; effect(radio.talk(false,now)); }
  if (p == 0) {
    const bool available = firstNew.length() || lastHeard.length();
    radio.play(true,now,available);
    effect(radio.play(false,now,available));
  }
}
#endif
void screen() {
  static board::ScreenState prev = {};
  board::ScreenState s = {};
  s.handset.mode = radio.mode;
  s.handset.target = replyTarget>=0 ? static_cast<Target>(replyTarget) : radio.target;
  s.link = board::carrier;
  s.signalBars = board::signalBars;
  s.batteryBars = board::batteryBars;
  s.queued = outCount;
  s.unread = newCount;
  if (clearAt && (int32_t)(millis() - clearAt) >= 0) {
    clearAt = 0;
    notice[0] = 0;
  }
  snprintf(s.notice, sizeof(s.notice), "%s", notice);
  s.replying=replyTarget>=0;
#ifdef KIPHONE_LTE
  s.clock = relay::minutes();
#else
  s.clock = -1;
#endif
#ifdef KIPHONE_B31
  s.card = page == Page::Home ? card : -1;
  s.gps = device::screen.phase == pocket::GpsPhase::Fixed ? 2 : 0;
  // The card says how many are waiting in words: a person's own, or all of them on Messages.
  s.fresh = card == Paper::CardMessages ? newCount : card < Paper::CardMessages ? channelCount[int(s.handset.target)] : 0;
#endif
  // Four coarse steps: each one is a partial e-ink refresh, so no more than four.
  s.progress = -1;
  if (radio.mode == Recording)
    s.progress = int8_t(min<uint32_t>(4, (millis() - radio.recordingAt) * 4 / pocket::maxRecording + 1));
  else if (radio.mode == Listening && playing && playing.size())
    s.progress = int8_t(min<uint32_t>(4, uint32_t(uint64_t(playing.position()) * 4 / playing.size()) + 1));
  String from = radio.mode == Listening ? playingName : firstNew;
#ifdef KIPHONE_B31
  if (radio.mode != Listening) from = channelNew[int(s.handset.target)];
#endif
  if (from.length() >= 5 && from.endsWith(".wav")) {
    char t = from[from.length() - 5];
    snprintf(s.sender, sizeof(s.sender), "%s",
             t == '0'   ? "From Dad"
             : t == '1' ? "From Mom"
                        : "Answer");
  }
  menuFrame(s.menu);
  if (memcmp(&s, &prev, sizeof(s))) {
    xQueueOverwrite(board::frames, &s);
    prev = s;
  }
}
} // namespace
void setup() {
  Serial.begin(115200);
  prefs.begin("pocket-radio", false);
  radio.target = (Target)(prefs.getUChar("target", destinations[0]) % 3);
#ifdef KIPHONE_B31
  card = Paper::cardOf(radio.target);
#endif
  fsOK = LittleFS.begin(false);
  if (fsOK) {
    LittleFS.remove("/record.tmp");
    LittleFS.remove("/receive.tmp");
  } else
    feedback("Prepare flash storage");
  scan();
  board::init();
  screen();
}
void loop() {
  audioStep();
  int t = talk.poll();
#ifdef KIPHONE_B31
  auto key = navReader.tick(navigation::classify(analogReadMilliVolts(board::PLAY)), millis());
  buttons(t,key);
  menuCue(t,key == navigation::Key::Released ? -1 : 1);
#else
  int p = play.poll();
  buttons(t,p);
  menuCue(t,p);
#endif
  effect(radio.tick(millis()));
#ifdef KIPHONE_LTE
  if(relay::changed.exchange(false)) scan();
#else
  usbStep();
#endif
#ifdef KIPHONE_B31
  board::hapticStep(radio.mode == Ready && !talk.raw && !recording && !playing);
#endif
  screen();
  delay(1);
}
#endif
