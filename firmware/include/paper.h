#pragma once
#include "build_flags.h"
#include "handset.h"
#include "ink_type.h"
#include "menu_icons.h"
#include <stdio.h>
#include <string.h>
namespace pocket {
struct MenuFrame {
#ifdef KIPHONE_B31
  static constexpr unsigned capacity = 7; // Six actions plus Back.
#else
  static constexpr unsigned capacity = 6;
#endif
  char title[16];
  char rows[capacity][26];
  MenuIcon icons[capacity];
  bool fresh[capacity]; // A message nobody has heard yet.
  uint8_t count, selected;
};
struct Paper {
#ifdef KIPHONE_B31
  static constexpr int width = 480, height = 800, unit = 3, faceScale = 3, rowStep = 31;
#elif defined(KIPHONE_PANEL_266)
  static constexpr int unit = 1, width = 152, height = 296, faceScale = 3, rowStep = 34;
#else
  static constexpr int unit = 1, width = 122, height = 250, faceScale = 2, rowStep = 29;
#endif
  static constexpr int layoutWidth = width / unit, layoutHeight = height / unit;
  static constexpr int stride = (width + 7) / 8;
  static constexpr int inset = 10, contentWidth = layoutWidth - 2 * inset;
  uint8_t bits[stride * height];
  void pixel(int x, int y, bool ink = true) {
    if (x < 0 || x >= width || y < 0 || y >= height) return;
    auto &byte = bits[y * stride + x / 8];
    const uint8_t mask = 128 >> (x % 8);
    if (ink) byte |= mask;
    else byte &= ~mask;
  }
  void rect(int x, int y, int w, int h, bool ink = true) {
    for (int row = y*unit; row < (y+h)*unit; ++row)
      for (int col = x*unit; col < (x+w)*unit; ++col)
        pixel(col, row, ink);
  }
  void dot(int x, int y) { rect(x,y,1,1); }
  // Fit by glyph advance, reserving space for the ellipsis before painting.
  void label(const char *value, int y, int style = 0, int x = -1, bool inverse = false, unsigned rowHeight = 0) {
    const int room = unit * (x < 0 ? contentWidth : layoutWidth - inset - x - (inverse ? 3 : 0));
    if (style == 2 && InkType(2).measure(value) > room) style = 1;
    if (style == 1 && InkType(1).measure(value) > room) style = 0;
    InkType font(style);
    char shortened[48];
    if (font.measure(value) > room) {
      int n = 0, used = font.measure("...");
      while (value[n] && n < int(sizeof(shortened))-4 && used + font.width(value[n]) <= room) {
        used += font.width(value[n]);
        shortened[n] = value[n];
        ++n;
      }
      strcpy(shortened+n, "...");
      value = shortened;
    }
    const int left = x < 0 ? (width-font.measure(value))/2 : x * unit;
    y *= unit;
    rowHeight *= unit;
    if (rowHeight) {
      int top = 255, bottom = -1;
      font.paint(value, 0, 0, [&](int, int py) {
        if (py < top) top = py;
        if (py > bottom) bottom = py;
      });
      if (bottom >= top) y += (int(rowHeight) - (bottom-top+1))/2 - top;
    }
    font.paint(value, left, y, [&](int col, int row) {
      pixel(col,row,!inverse);
    });
  }
  static constexpr int portraitTop = unit == 3 ? 36 : 50;
  static constexpr int titleY = unit == 3 ? 139 : 122 + (faceScale-2)*32;
  static constexpr int secondaryY = unit == 3 ? 166 : 154 + (faceScale-2)*32;
  static constexpr int ruleY = unit == 3 ? 189 : 175 + (faceScale-2)*32;
  // A 16 x 16 glyph from menu_icons.h, scaled in layout units.
  void stamp(MenuIcon icon, int x, int y, int scale = 1, bool ink = true) {
    const auto &rows = menuIcons[static_cast<unsigned>(icon)];
    for (int r = 0; r < 16; ++r)
      for (int c = 0; c < 16; ++c)
        if (rows[r] & (0x8000u >> c)) rect(x + c*scale, y + r*scale, scale, scale, ink);
  }
  void statusBar(uint8_t link, int signalBars, int batteryBars, bool unread, int clock = -1, int gps = 0) {
    if (unit == 3) { statusB31(signalBars, batteryBars, unread, clock, gps); return; }
    // Filled bars show measured strength; the outline preserves the silhouette.
    for (int i=0; i<4; ++i) {
      const int h = 4 + 3*i, x = inset + 5*i;
      if (i < signalBars) rect(x,25-h,4,h);
      else { rect(x,25-h,1,h); rect(x+3,25-h,1,h); rect(x,25-h,4,1); rect(x,24,4,1); }
    }
    const char *network[] = {"Off", "...", "4G", "SIM", "...", "Data", "Off", "SIM"};
    label(link < 8 ? network[link] : "?", 11, 0, 33);
    if (unread) {
      rect(layoutWidth-46,14,11,1); rect(layoutWidth-46,21,11,1); rect(layoutWidth-46,15,1,6); rect(layoutWidth-36,15,1,6);
      for (int i=0; i<5; ++i) { dot(layoutWidth-45+i,15+i/2); dot(layoutWidth-37-i,15+i/2); }
    }
    const int bx = layoutWidth-inset-23;
    rect(bx,12,21,2); rect(bx,23,21,2);
    rect(bx,14,2,9); rect(bx+19,14,2,9); rect(bx+21,16,2,5);
    if (batteryBars < 0) rect(bx+8,18,5,2);
    else for (int i=0; i<batteryBars && i<4; ++i) rect(bx+3+4*i,15,3,7);
  }
  // B31 status bar: one set of marks, all 12 units tall on one baseline and
  // all drawn with 2-unit strokes, the same weight as the status type.
  // The time on the left; a waiting message, GPS, signal and battery on the right.
  static constexpr int barTop = 11, barH = 12, stroke = 2;
  int statusText(const char *text, int x) {
    for (; *text; ++text) {
      const char *at = strchr(statusChars, *text);
      if (!at) { x += 4; continue; }
      const auto &rows = statusType[at - statusChars];
      const int shift = *text == ':' ? -2 : 0;
      for (int r = 0; r < 12; ++r)
        for (int c = 0; c < 7; ++c)
          if (rows[r] & (0x40 >> c)) rect(x + shift + c, barTop + r, 1, 1);
      x += *text == ':' ? 4 : 9;
    }
    return x - 2;
  }
  static int statusWidth(const char *text) {
    int w = 0;
    for (; *text; ++text) w += *text == ':' ? 4 : strchr(statusChars, *text) ? 9 : 4;
    return w - 2;
  }
  void statusB31(int signalBars, int batteryBars, bool unread, int clock, int gps) {
    const int base = barTop + barH;
    if (clock >= 0) {
      char time[6];
      snprintf(time, sizeof time, "%d:%02d", (clock / 60 + 11) % 12 + 1, clock % 60);
      statusText(time, inset);
    }
    // Right to left, 6 units apart: battery, signal, GPS, waiting message.
    int x = layoutWidth - inset - 24;
    rect(x, barTop, 22, stroke); rect(x, base - stroke, 22, stroke);
    rect(x, barTop, stroke, barH); rect(x + 20, barTop, stroke, barH);
    rect(x + 22, barTop + 4, 2, 4);
    if (batteryBars < 0) rect(x + 8, barTop + 5, 6, 2);
    else for (int i = 0; i < batteryBars && i < 4; ++i) rect(x + 3 + 4 * i, barTop + 4, 3, 4);
    // Signal: four 2-unit bars on a 4-unit pitch; missing bars keep a 2 x 2 foot.
    x -= 6 + 14;
    for (int i = 0; i < 4; ++i) {
      const int h = 3 * (i + 1);
      rect(x + 4 * i, i < signalBars ? base - h : base - stroke, stroke, i < signalBars ? h : stroke);
    }
    if (gps == 2) {
      x -= 6 + statusWidth("GPS");
      statusText("GPS", x);
    }
    if (unread) {
      x -= 6 + 16;
      stamp(MenuIcon::Mail, x, barTop);
    }
  }
  void drawMenu(const MenuFrame &frame, uint8_t link, int signalBars, int batteryBars, bool unread, int clock = -1, int gps = 0) {
    memset(bits, 0, sizeof(bits));
    statusBar(link,signalBars,batteryBars,unread,clock,gps);
    if (unit == 3) { listB31(frame); return; }
    const bool root = strcmp(frame.title,"Menu") == 0;
    if (!root) label(frame.title,38,2,inset);
    for (unsigned i = 0; i < frame.count && i < MenuFrame::capacity; ++i) {
      const MenuIcon icon = frame.icons[i];
      const int y = icon == MenuIcon::Back ? layoutHeight-34 : (root ? 46 : 72) + rowStep*i;
      bool selected = frame.selected == i;
      if (selected) rect(inset,y-2,contentWidth,24);
      if (icon != MenuIcon::None) {
        const auto &rows = menuIcons[static_cast<unsigned>(icon)];
        for (int dy = 0; dy < 16; ++dy)
          for (int dx = 0; dx < 16; ++dx)
            if (rows[dy] & (0x8000u >> dx)) {
              const int x = inset+3+dx, py = y+2+dy;
              rect(x,py,1,1,!selected);
            }
      }
      label(frame.rows[i],y-2,1,inset+(icon == MenuIcon::None ? 3 : 24),selected,24);
    }
  }
  void footer(const char *value) {
    InkType font(0);
    for (int line = 0; line < 3 && *value; ++line) {
      if (line == 2) { label(value,layoutHeight-28); break; }
      char lineText[32];
      unsigned n = 0, space = 0;
      int span = 0;
      while (value[n] && n < sizeof(lineText)-1 && span+font.width(value[n]) <= contentWidth*unit) {
        span += font.width(value[n]);
        if (value[n] == ' ') space = n;
        ++n;
      }
      if (value[n] && space) n = space;
      memcpy(lineText, value, n);
      lineText[n] = 0;
      label(lineText,layoutHeight-68 + 20 * line);
      value += n;
      while (*value == ' ') ++value;
    }
  }
  // Home and menu portraits each have their own pixel grid.
  // One of the five 32 x 32 card pictures, at any scale, in ink or knocked out.
  void picture(unsigned which, int x, int y, int scale, bool ink = true) {
    for (int r = 0; r < 32; ++r)
      for (int c = 0; c < 32; ++c)
        if (familyFaces[which][r] & (0x80000000u >> c)) rect(x + scale*c, y + scale*r, scale, scale, ink);
  }
  void portrait(unsigned channel, int top = portraitTop) {
    if (channel < 5) {
      for (int y = 0; y < 32; ++y)
        for (int x = 0; x < 32; ++x)
          if (familyFaces[channel][y] & (0x80000000u >> x))
            rect((layoutWidth-32*faceScale)/2+faceScale*x, top+faceScale*y, faceScale, faceScale);
      return;
    }
    for (int y = 0; y < 16; ++y)
      for (int x = 0; x < 16; ++x)
        if (menuIcons[channel][y] & (0x8000u >> x))
          rect((layoutWidth-32*faceScale)/2 + x*faceScale*2, top+1 + y*faceScale*2, faceScale*2, faceScale*2);
  }
  void draw(const Handset &h, uint8_t link, int queued, int unread,
            const char *notice, const char *sender, int signalBars, int batteryBars, bool replying=false,
            int clock = -1, int gps = 0, int progress = -1, int card = -1) {
    memset(bits, 0, sizeof(bits));
    // A sleeping screen keeps its ink for hours, so it shows no time.
    statusBar(link,signalBars,batteryBars,unread > 0,h.mode == Off ? -1 : clock,gps);
    if (unit == 3) {
      drawB31(h, queued, unread, notice, sender, replying, progress, card);
      return;
    }
    if (h.mode == Off) {
      label("Asleep", 107, 2);
      return;
    }
    const char *title = h.mode == Recording   ? "Talking"
                        : h.mode == Listening ? "Playing"
                                              : h.target == Ask   ? "Ask"
                                              : targetName(h.target);
    if (h.mode == Recording || h.mode == Listening) {
      const int heights[] = {12, 30, 22, 56, 38, 18, 28};
      for (int i = 0; i < 7; i++)
        rect((layoutWidth-66)/2 + i * 10, 83 - heights[i] / 2, 5, heights[i]);
    } else {
      portrait(static_cast<unsigned>(h.target));
    }
    label(title, titleY, 2);
    if (h.mode == Recording)
      label(h.target == Ask   ? "To Ask"
           : h.target == Dad ? "To Dad"
                             : "To Mom",
           secondaryY, 0);
    else if (h.mode == Listening && sender && *sender)
      label(sender, secondaryY);
    else if (replying) {
      const int y=secondaryY;
      const auto &arrow=menuIcons[static_cast<unsigned>(MenuIcon::Back)];
      for(int row=0;row<16;++row)
        for(int col=0;col<16;++col)
          if(arrow[row] & (0x8000u>>col)) dot(layoutWidth/2-28+col,y+row);
      label("Reply",y,0,layoutWidth/2-7);
    }
    else if (unread && sender && *sender)
      label(sender, secondaryY);
    const bool channelUnread = unread && (unit == 1 || (sender && *sender));
    if ((notice && *notice) || queued || channelUnread || h.mode != Ready) rect(inset, ruleY, contentWidth, 1);
    if (notice && *notice)
      footer(notice);
    else if (queued)
      footer(link == 2 ? "Sending soon" : "Waiting for signal");
    else if (h.mode == Recording)
      footer("Let go to send");
    else if (h.mode == Listening)
      footer(unit == 3 ? "Press Select to stop" : "Press Play to stop");
    else if (channelUnread) label("New message", layoutHeight-61, 1);
  }
  // B31 screens share one structure, top to bottom:
  //   status bar  rows 11-23   time | message, GPS, signal, battery
  //   picture     rows 54-150  32 x 32 at three dots: Ask, Mom, Dad, Messages or Tools
  //   name        row 160      the card's name
  //   state slot  rows 200-236 one 16 x 12 glyph at three dots, or nothing
  //   bottom row  rows 248-256 where you are in the ring, or how far along you are
  // No words for the child to read and no key hints: the picture says who,
  // the state glyph says what is happening, and a grown-up teaches the keys.
  static constexpr int faceTop = 54, nameY = 160, slotY = 200;
  // The home screen is a ring of five cards that Up and Down step through.
  enum Card : uint8_t { CardAsk, CardMom, CardDad, CardMessages, CardTools, cardCount };
  static int cardOf(Target t) { return t == Ask ? CardAsk : t == Mom ? CardMom : CardDad; }
  static const char *cardName(int card) {
    static const char *names[] = {"Ask", "Mom", "Dad", "Messages", "Tools"};
    return card >= 0 && card < cardCount ? names[card] : "";
  }
  static int cardPicture(int card) { return card == CardAsk ? 2 : card == CardMom ? 1 : card == CardDad ? 0 : card; }
  // Progress on e-ink moves in four steps, not a smooth bar: each step costs a
  // refresh, so four rings under the state glyph fill one quarter at a time.
  static constexpr int stepsY = 248;
  void steps(int done) {
    for (int i = 0; i < 4; ++i) {
      const int x = (layoutWidth - 50) / 2 + 14 * i;
      rect(x + 2, stepsY, 4, 8); rect(x, stepsY + 2, 8, 4); rect(x + 1, stepsY + 1, 6, 6); // An 8 x 8 disc.
      if (i >= done) { rect(x + 2, stepsY + 2, 4, 4, false); } // A ring with a 2-unit wall.
    }
  }
  // Where you are in the ring: five thin dashes on the same row as the steps,
  // the current card a longer, heavier bar. Flat lines never read as the round
  // progress steps. It answers "is there more?" without arrows.
  static constexpr int marksY = 251, markW = 8, markLong = 20, markGap = 5;
  void marks(int at) {
    int x = (layoutWidth - (markLong + (cardCount - 1) * (markW + markGap))) / 2;
    for (int i = 0; i < cardCount; ++i) {
      if (i == at) rect(x, marksY - 1, markLong, 4);
      else rect(x, marksY, markW, 2);
      x += (i == at ? markLong : markW) + markGap;
    }
  }
  void drawB31(const Handset &h, int queued, int unread,
               const char *notice, const char *sender, bool, int progress, int card = -1) {
    if (h.mode == Off) {
      stamp(MenuIcon::Moon, (layoutWidth - 96) / 2, faceTop + 15, 6);
      return;
    }
    if (card == CardMessages || card == CardTools) {
      picture(card, (layoutWidth - 96) / 2, faceTop, 3);
      label(cardName(card), nameY, 2);
      // Messages carries the same envelope as a face when something is unheard.
      if (card == CardMessages && unread) stamp(MenuIcon::Mail, (layoutWidth - 48) / 2, slotY, 3);
      marks(card);
      return;
    }
    portrait(static_cast<unsigned>(h.target), faceTop);
    label(h.target == Ask ? "Ask" : targetName(h.target), nameY, 2);
    const bool busy = h.mode == Recording || h.mode == Listening;
    if (notice && *notice && h.mode == Ready) { // Faults are for grown-ups, so they stay in words.
      const char *split = strstr(notice, ". ");
      if (split && split - notice < 24) {
        char first[24];
        snprintf(first, sizeof first, "%.*s.", int(split - notice), notice);
        label(first, slotY + 2, 0);
        label(split + 2, slotY + 20, 0);
      } else {
        label(notice, slotY + 12, 0);
      }
      marks(cardOf(h.target));
      return;
    }
    const bool here = unread && sender && *sender;
    const MenuIcon state = h.mode == Recording ? MenuIcon::Mic
                         : h.mode == Listening ? MenuIcon::Speaker
                         : here ? MenuIcon::Mail
                         : queued ? MenuIcon::Wait
                         : MenuIcon::None;
    if (state != MenuIcon::None) stamp(state, (layoutWidth - 48) / 2, slotY, 3);
    if (busy) { if (progress >= 0) steps(progress); }
    else marks(cardOf(h.target));
  }
  // Lists (Messages and Tools) on B31: a title for grown-ups, then rows of
  // 32-unit pictures, the same drawings as the cards at one dot per pixel.
  // The chosen row is knocked out of a solid bar. Talk always goes home, so
  // there is no Back row.
  static constexpr int listTop = 66, listStep = 37, rowH = 32;
  void listB31(const MenuFrame &frame) {
    label(frame.title, 42, 0, inset);
    for (unsigned i = 0; i < frame.count && i < MenuFrame::capacity; ++i) {
      const int y = listTop + listStep * int(i);
      const bool chosen = frame.selected == i;
      if (chosen) {
        rect(inset, y, contentWidth, rowH);
        rect(inset, y, 1, 1, false); rect(inset + contentWidth - 1, y, 1, 1, false); // Round the corners.
        rect(inset, y + rowH - 1, 1, 1, false); rect(inset + contentWidth - 1, y + rowH - 1, 1, 1, false);
      }
      const MenuIcon icon = frame.icons[i];
      int text = inset + 6;
      if (icon == MenuIcon::Dad || icon == MenuIcon::Mom || icon == MenuIcon::Ask) {
        // On the chosen row the face sits on its own paper tile, never in negative.
        if (chosen) { rect(inset + 3, y + 2, 34, 28, false); rect(inset + 4, y + 1, 32, 30, false); }
        picture(static_cast<unsigned>(icon), inset + 4, y, 1);
        text = inset + 44;
      } else if (icon != MenuIcon::None) {
        stamp(icon, inset + 12, y + 8, 1, !chosen);
        text = inset + 44;
      }
      label(frame.rows[i], y, 1, text, chosen, rowH);
      if (frame.fresh[i]) stamp(MenuIcon::Mail, layoutWidth - inset - 22, y + 10, 1, !chosen);
    }
  }
};
} // namespace pocket
