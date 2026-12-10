#pragma once
#include "build_flags.h"
#include "handset.h"
#include "ink_type.h"
#include "menu_icons.h"
#ifdef KIPHONE_B31
#include "b31_art.h"
#endif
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
  uint8_t page, pages; // B31: which page of a longer list these rows are, of how many (0: one page).
  uint8_t apart; // B31: the first row of a section set apart at the foot of the page (0: none).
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
  // B31 status bar: the time on the left; a waiting message, GPS, signal and
  // battery on the right. Everything is in dots (see drawB31) and every mark
  // is the S type's cap height, 9 dots, with 2-dot strokes and 4-dot gaps.
  static constexpr int statusBase = 19, markH = 9;
  void statusB31(int signalBars, int batteryBars, bool unread, int clock, int gps) {
#ifdef KIPHONE_B31
    if (clock >= 0) {
      char time[6];
      snprintf(time, sizeof time, "%d:%02d", (clock / 60 + 11) % 12 + 1, clock % 60);
      text(time, statusBase, TypeS, margin);
    }
    const int top = statusBase - markH;
    int x = dotsW - margin - 19;
    // Battery: a 2-dot case and nib, up to four 2-dot cells inside.
    dots(x, top, 17, 2); dots(x, top + 7, 17, 2); dots(x, top + 2, 2, 5); dots(x + 15, top + 2, 2, 5);
    dots(x + 17, top + 2, 2, 5);
    if (batteryBars < 0) dots(x + 6, top + 4, 5, 1);
    else for (int i = 0; i < batteryBars && i < 4; ++i) dots(x + 3 + 3 * i, top + 3, 2, 3);
    // Signal: four 2-dot bars, 3, 5, 7 and 9 dots tall; a missing bar keeps a 1-dot foot.
    x -= 4 + 11;
    for (int i = 0; i < 4; ++i) {
      const int h = i < signalBars ? 3 + 2 * i : 1;
      dots(x + 3 * i, statusBase - h, 2, h);
    }
    if (gps == 2) {
      x -= 4 + measure("GPS", TypeS);
      text("GPS", statusBase, TypeS, x);
    }
    if (unread) {
      x -= 4 + artW(Art::Mail);
      blit(Art::Mail, x, top);
    }
#else
    (void)signalBars; (void)batteryBars; (void)unread; (void)clock; (void)gps;
#endif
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
            int clock = -1, int gps = 0, int progress = -1, int card = -1, int fresh = 0) {
    memset(bits, 0, sizeof(bits));
    // A sleeping screen keeps its ink for hours, so it shows no time.
    statusBar(link,signalBars,batteryBars,unread > 0,h.mode == Off ? -1 : clock,gps);
    if (unit == 3) {
      drawB31(h, queued, unread, notice, sender, replying, progress, card, fresh);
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
  // B31 draws in dots of 3 x 3 pixels: a 160 x 266 dot screen with a 10-dot
  // margin, so every mark lands on one grid and nothing is ever resampled.
  // Spacing comes from one scale: 2, 4, 6, 10 and 16 dots. Cards share one
  // structure, top to bottom, in dots:
  //   status bar   rows 10-19     time | message, GPS, signal, battery
  //   picture      rows 36-132    32 x 32 pixel art at 3 dots per pixel
  //   name         baseline 166   L type
  //   slot         middle 206     one state glyph, the count line or a fault
  //   dot row      rows 246-254   where you are, or how far along
  // Pictures come from firmware/art/pictures.txt (firmware/art/generate.py).
  static constexpr int D = 3, dotsW = width / D, margin = 10;
  static constexpr int pictureTop = 36, nameBase = 166, slotMid = 206, dotRowTop = 246;
  static constexpr int dotSize = 8, dotPitch = 14;
  enum TypeStyle : uint8_t { TypeS, TypeM, TypeL };
  // The home screen is a ring of five cards that Up and Down step through.
  enum Card : uint8_t { CardAsk, CardMom, CardDad, CardMessages, CardTools, cardCount };
  static int cardOf(Target t) { return t == Ask ? CardAsk : t == Mom ? CardMom : CardDad; }
  static const char *cardName(int card) {
    static const char *names[] = {"Ask", "Mom", "Dad", "Messages", "Tools"};
    return card >= 0 && card < cardCount ? names[card] : "";
  }
#ifdef KIPHONE_B31
  void fill(int x, int y, int w, int h, bool ink = true) {
    for (int row = y; row < y + h; ++row)
      for (int col = x; col < x + w; ++col) pixel(col, row, ink);
  }
  void dots(int x, int y, int w, int h, bool ink = true) { fill(x * D, y * D, w * D, h * D, ink); }
  // A bar whose corners step in by steps[0], steps[1], ... dots on the rows
  // nearest each end: pixel-rounded corners on the dot grid.
  void bar(int x, int y, int w, int h, const uint8_t *steps, int n, bool ink = true) {
    for (int r = 0; r < h; ++r) {
      const int k = r < n ? steps[r] : h - 1 - r < n ? steps[h - 1 - r] : 0;
      dots(x + k, y + r, w - 2 * k, 1, ink);
    }
  }
  static const uint8_t *artEntry(Art a) { return inkArt + 1 + 8 * static_cast<unsigned>(a); }
  static int artW(Art a) { return artEntry(a)[0] | artEntry(a)[1] << 8; }
  static int artH(Art a) { return artEntry(a)[2] | artEntry(a)[3] << 8; }
  // A picture at k dots per art pixel, its top-left corner at dot (x, y).
  void blit(Art a, int x, int y, int k = 1, bool ink = true) {
    const uint8_t *e = artEntry(a);
    const int w = artW(a), h = artH(a), stride = (w + 7) / 8;
    const uint8_t *rows = inkArt + 1 + 8 * inkArt[0] + (e[4] | e[5] << 8 | uint32_t(e[6]) << 16 | uint32_t(e[7]) << 24);
    for (int r = 0; r < h; ++r)
      for (int c = 0; c < w; ++c)
        if (rows[r * stride + c / 8] & (128 >> (c % 8))) dots(x + c * k, y + r * k, k, k, ink);
  }
  // Type: each glyph carries its ink and then a gap of empty dots; the last
  // gap is not part of a word's width, so words centre on their ink.
  static int gapOf(int style) { return style == TypeS ? 1 : 2; }
  static int measure(const char *value, int style) {
    return *value ? InkType(style).measure(value) - gapOf(style) : 0;
  }
  // Where a style's capitals sit in its glyph box: top row and baseline row.
  static void caps(int style, int &top, int &base) {
    top = 255; base = 0;
    InkType(style).paint("H", 0, 0, [&](int, int y) { if (y < top) top = y; if (y + 1 > base) base = y + 1; });
  }
  static int capHeight(int style) { int t, b; caps(style, t, b); return b - t; }
  // Text on a baseline, in dots. Without x it is centred. It steps down a
  // size, then ends in "..." rather than run past room.
  int text(const char *value, int baseline, int style, int x = -1, bool ink = true, int room = 0) {
    if (!room) room = x < 0 ? dotsW - 2 * margin : dotsW - margin - x;
    while (style > TypeS && measure(value, style) > room) --style;
    char shortened[48];
    if (measure(value, style) > room) {
      InkType font(style);
      int n = 0, used = font.measure("...");
      while (value[n] && n < int(sizeof(shortened)) - 4 && used + font.width(value[n]) <= room) {
        used += font.width(value[n]);
        shortened[n] = value[n];
        ++n;
      }
      strcpy(shortened + n, "...");
      value = shortened;
    }
    int top, base;
    caps(style, top, base);
    const int w = measure(value, style), left = x < 0 ? (dotsW - w) / 2 : x;
    InkType(style).paint(value, left, baseline - base, [&](int col, int row) { dots(col, row, 1, 1, ink); });
    return w;
  }
  // The dot row: n pixel discs, filled where lit(i), hollow elsewhere. The
  // same row shows your place in the ring, progress and list pages.
  template <class Lit> void dotRow(int n, Lit lit) {
    const int x0 = (dotsW - (n - 1) * dotPitch - dotSize) / 2;
    for (int i = 0; i < n; ++i) blit(lit(i) ? Art::Dot : Art::Ring, x0 + i * dotPitch, dotRowTop);
  }
  void place(int at, int n = cardCount) { dotRow(n, [&](int i) { return i == at; }); }
  void progress(int done) { dotRow(4, [&](int i) { return i < done; }); }
  // A pixel disc of diameter d with its box at (x, y).
  void disc(int x, int y, int d, bool ink = true) {
    const int r2 = d * d;
    for (int yy = 0; yy < d; ++yy)
      for (int xx = 0; xx < d; ++xx) {
        const int dx = 2 * xx + 1 - d, dy = 2 * yy + 1 - d;
        if (dx * dx + dy * dy <= r2 + 2 * d) dots(x + xx, y + yy, 1, 1, ink);
      }
  }
  // "1 message": the count in a filled disc, centred on the digits' own ink,
  // then the words, both in M, centred together on the slot.
  void countLine(int count, const char *one, const char *many) {
    char number[4];
    snprintf(number, sizeof number, "%d", count > 99 ? 99 : count);
    const char *words = count == 1 ? one : many;
    int inkTop = 255, inkBottom = -1;
    InkType(TypeM).paint(number, 0, 0, [&](int, int y) { if (y < inkTop) inkTop = y; if (y > inkBottom) inkBottom = y; });
    const int iw = measure(number, TypeM), ih = inkBottom - inkTop + 1, cap = capHeight(TypeM);
    int d = cap + 8;
    if ((d - iw) % 2) ++d;
    const int gap = 6, x = (dotsW - (d + gap + measure(words, TypeM))) / 2, top = slotMid - d / 2;
    disc(x, top, d);
    int capTop, base;
    caps(TypeM, capTop, base);
    const int y0 = top + (d - ih) / 2 - inkTop; // glyph-box origin that centres the ink
    InkType(TypeM).paint(number, x + (d - iw) / 2, y0, [&](int col, int row) { dots(col, row, 1, 1, false); });
    text(words, top + (d - cap) / 2 + cap, TypeM, x + d + gap);
  }
  static Art cardArt(int card) {
    static const Art art[] = {Art::Ask, Art::Mom, Art::Dad, Art::Messages, Art::Tools};
    return art[card];
  }
  void picture(Art a) { blit(a, (dotsW - 3 * artW(a)) / 2, pictureTop, 3); }
  void glyph(Art a) { blit(a, (dotsW - 3 * artW(a)) / 2, slotMid - 3 * artH(a) / 2, 3); }
#endif
  void drawB31(const Handset &h, int queued, int, const char *notice, const char *, bool,
               int progressStep, int card = -1, int fresh = 0) {
#ifdef KIPHONE_B31
    if (h.mode == Off) {
      blit(Art::Moon, (dotsW - 3 * artW(Art::Moon)) / 2, (height / D - 3 * artH(Art::Moon)) / 2, 3);
      return;
    }
    if (card == CardMessages || card == CardTools) {
      picture(cardArt(card));
      text(cardName(card), nameBase, TypeL);
      if (card == CardMessages && fresh > 0) countLine(fresh, "message", "messages");
      place(card);
      return;
    }
    picture(cardArt(cardOf(h.target)));
    text(h.target == Ask ? "Ask" : targetName(h.target), nameBase, TypeL);
    const bool busy = h.mode == Recording || h.mode == Listening;
    if (notice && *notice && h.mode == Ready) { // Faults are for grown-ups, so they stay in words.
      const char *split = strstr(notice, ". ");
      const int cap = capHeight(TypeS);
      if (split && split - notice < 24) {
        char first[24];
        snprintf(first, sizeof first, "%.*s.", int(split - notice), notice);
        text(first, slotMid - 3, TypeS);
        text(split + 2, slotMid + cap + 3, TypeS);
      } else {
        text(notice, slotMid + cap / 2, TypeS);
      }
      place(cardOf(h.target));
      return;
    }
    if (busy || queued)
      glyph(h.mode == Recording ? Art::Mic : h.mode == Listening ? Art::Speaker : Art::Wait);
    else if (fresh > 0) {
      if (h.target == Ask) countLine(fresh, "answer", "answers");
      else countLine(fresh, "message", "messages");
    }
    if (busy && progressStep >= 0) progress(progressStep);
    else place(cardOf(h.target));
#else
    (void)h; (void)queued; (void)notice; (void)progressStep; (void)card; (void)fresh;
#endif
  }
  // Lists (Messages and Tools) on B31: the title in L, then rows of a
  // picture and a name in M, four to a page. The chosen row is a solid bar
  // with pixel-rounded corners; its picture sits on a paper tile, so a face
  // never turns negative. An unheard row carries the status bar's envelope.
  // Rows after the first with no picture on Tools are readings in S under a
  // 1-dot rule; they cannot be chosen. A longer list pages, with the dot row
  // showing which page. Talk always goes home, so there is no Back row.
  static constexpr int titleBase = 49, listTop = 58, rowH = 40, perPage = 4;
  void listB31(const MenuFrame &frame) {
#ifdef KIPHONE_B31
    static constexpr uint8_t barSteps[] = {3, 1, 1};
    text(frame.title, titleBase, TypeL, margin);
    unsigned rows = 0;
    while (rows < frame.count && rows < MenuFrame::capacity && (rows == 0 || frame.icons[rows] != MenuIcon::None)) ++rows;
    // The caller may page the list itself (frame.pages), or hand over every row.
    const unsigned pages = frame.pages ? frame.pages : (rows + perPage - 1) / perPage;
    const unsigned page = frame.pages ? frame.page : frame.selected / perPage;
    const unsigned first = frame.pages ? 0 : page * perPage;
    int y = listTop;
    for (unsigned i = first; i < rows && i < first + perPage; ++i) {
      const MenuIcon icon = frame.icons[i];
      const bool chosen = frame.selected == i;
      // The chosen row is one dark bar. Its face is drawn for the dark: paper skin
      // and a paper outline, so it still looks like itself. 4 dots of bar on every side.
      if (chosen) bar(margin - 2, y, dotsW - 2 * margin + 4, rowH, barSteps, 3);
      int x = margin + 4;
      if (icon == MenuIcon::Dad || icon == MenuIcon::Mom || icon == MenuIcon::Ask) {
        const int who = icon == MenuIcon::Dad ? 2 : icon == MenuIcon::Mom ? 1 : 0;
        if (chosen) blit(static_cast<Art>(static_cast<int>(Art::AskOnInk) + who), margin + 2, y + 4, 1, false);
        else blit(static_cast<Art>(who), margin + 2, y + 4);
        x = margin + 40;
      }
      int room = dotsW - margin - 4 - x;
      if (frame.fresh[i]) {
        blit(Art::Mail, dotsW - margin - 4 - artW(Art::Mail), y + (rowH - artH(Art::Mail)) / 2, 1, !chosen);
        room -= artW(Art::Mail) + 6;
      }
      text(frame.rows[i], y + (rowH + capHeight(TypeM)) / 2, TypeM, x, !chosen, room);
      y += rowH;
    }
    // Readings that answer the last row sit directly under it, in S.
    const int cap = capHeight(TypeS);
    const unsigned end = frame.apart && frame.apart < frame.count ? frame.apart : frame.count;
    y += 6;
    for (unsigned i = rows; i < end && i < MenuFrame::capacity; ++i) {
      y += cap;
      text(frame.rows[i], y, TypeS, margin + 4);
      y += 6;
    }
    // A section of its own at the foot of the page, under a 1-dot rule.
    if (end < frame.count) {
      int base = dotRowTop + dotSize - int(frame.count - end - 1) * (cap + 6);
      dots(margin, base - cap - 7, dotsW - 2 * margin, 1);
      for (unsigned i = end; i < frame.count && i < MenuFrame::capacity; ++i, base += cap + 6)
        text(frame.rows[i], base, TypeS, margin + 4);
    }
    if (pages > 1) place(page, pages);
#else
    (void)frame;
#endif
  }
};
} // namespace pocket
