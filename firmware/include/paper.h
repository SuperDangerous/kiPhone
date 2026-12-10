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
  // B31 status bar, drawn at panel pixels on one baseline: the time on the
  // left; a waiting message, GPS, signal and battery on the right. Marks are
  // 24 pixels tall, the cap height of the time, with 5-pixel strokes.
  static constexpr int barBase = 66, barH = 24, stroke = 5, edge = 30;
  void statusB31(int signalBars, int batteryBars, bool unread, int clock, int gps) {
#ifdef KIPHONE_B31
    const int top = barBase - barH;
    if (clock >= 0) {
      char time[6];
      snprintf(time, sizeof time, "%d:%02d", (clock / 60 + 11) % 12 + 1, clock % 60);
      text(time, barBase, 3, edge);
    }
    // Right to left, 18 pixels apart: battery, signal, GPS, waiting message.
    int x = width - edge - 46;
    frame(x, top, 42, barH, 6, 4);
    fill(x + 42, top + 7, 4, barH - 14);
    if (batteryBars < 0) fill(x + 14, top + 10, 14, 4);
    else for (int i = 0; i < batteryBars && i < 4; ++i) fill(x + 8 + 7 * i, top + 8, 5, barH - 16);
    // Signal: four bars on a 9-pixel pitch; a missing bar keeps a square foot.
    x -= 18 + 32;
    for (int i = 0; i < 4; ++i) {
      const int h = 6 * (i + 1);
      fill(x + 9 * i, i < signalBars ? barBase - h : barBase - stroke, stroke, i < signalBars ? h : stroke);
    }
    if (gps == 2) {
      x -= 18 + InkType(3).measure("GPS");
      text("GPS", barBase, 3, x);
    }
    if (unread) {
      x -= 18 + artWidth(Art::Mail);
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
  // B31 screens share one structure, top to bottom, in panel pixels:
  //   status bar  rows 42-66    time | message, GPS, signal, battery
  //   picture     rows 128-368  Ask, Mom, Dad, Messages or Tools, drawn at this size
  //   name        baseline 446  the card's name
  //   slot        rows 520-632  one state glyph, or "2 new messages" in words
  //   bottom row  centred 738   where you are in the ring, or how far along you are
  // Pictures come from firmware/art/generate.py, drawn for this panel's own
  // pixel grid so every curve is smooth and every stroke the same weight.
  static constexpr int pictureY = 128, nameBase = 446, slotTop = 520, slotMid = 576, rowMid = 738;
  // The home screen is a ring of five cards that Up and Down step through.
  enum Card : uint8_t { CardAsk, CardMom, CardDad, CardMessages, CardTools, cardCount };
  static int cardOf(Target t) { return t == Ask ? CardAsk : t == Mom ? CardMom : CardDad; }
  static const char *cardName(int card) {
    static const char *names[] = {"Ask", "Mom", "Dad", "Messages", "Tools"};
    return card >= 0 && card < cardCount ? names[card] : "";
  }
#ifdef KIPHONE_B31
  // Pixel-level drawing for B31.
  void fill(int x, int y, int w, int h, bool ink = true) {
    for (int row = y; row < y + h; ++row)
      for (int col = x; col < x + w; ++col) pixel(col, row, ink);
  }
  // A rounded box: each row is inset where the corner circle cuts it.
  void round(int x, int y, int w, int h, int r, bool ink = true) {
    if (r * 2 > h) r = h / 2;
    for (int row = 0; row < h; ++row) {
      int in = 0;
      const int dy = row < r ? r - row : row >= h - r ? row - (h - r) + 1 : 0;
      if (dy) {
        const float fy = dy - 0.5f;
        float span = float(r * r) - fy * fy;
        int k = 0;
        while ((k + 1) * (k + 1) <= span) ++k;
        in = r - k;
      }
      fill(x + in, y + row, w - 2 * in, 1, ink);
    }
  }
  void frame(int x, int y, int w, int h, int r, int line) {
    round(x, y, w, h, r);
    round(x + line, y + line, w - 2 * line, h - 2 * line, r > line ? r - line : 0, false);
  }
  void disc(int cx, int cy, int r, bool ink = true) { round(cx - r, cy - r, 2 * r, 2 * r, r, ink); }
  static const uint8_t *artEntry(Art a) { return inkArt + 1 + 8 * static_cast<unsigned>(a); }
  static int artWidth(Art a) { return artEntry(a)[0] | artEntry(a)[1] << 8; }
  static int artHeight(Art a) { return artEntry(a)[2] | artEntry(a)[3] << 8; }
  void blit(Art a, int x, int y, bool ink = true) {
    const uint8_t *e = artEntry(a);
    const int w = artWidth(a), h = artHeight(a), stride = (w + 7) / 8;
    const uint8_t *rows = inkArt + 1 + 8 * inkArt[0] + (e[4] | e[5] << 8 | uint32_t(e[6]) << 16 | uint32_t(e[7]) << 24);
    for (int r = 0; r < h; ++r)
      for (int c = 0; c < w; ++c)
        if (rows[r * stride + c / 8] & (128 >> (c % 8))) pixel(x + c, y + r, ink);
  }
  // Where a style's capital letters sit in its glyph box: top row and baseline.
  static void caps(int style, int &top, int &base) {
    top = 255; base = 0;
    InkType(style).paint("H", 0, 0, [&](int, int y) { if (y < top) top = y; if (y + 1 > base) base = y + 1; });
  }
  // Text on a baseline. Without x it is centred; it steps down a style, then
  // ends in "..." rather than run past room.
  int text(const char *value, int baseline, int style, int x = -1, bool ink = true, int room = 0) {
    if (!room) room = x < 0 ? width - 2 * edge : width - edge - x;
    while (style == 2 || style == 1) {
      if (InkType(style).measure(value) <= room) break;
      style = style == 2 ? 1 : 0;
    }
    InkType font(style);
    char shortened[48];
    if (font.measure(value) > room) {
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
    const int w = font.measure(value), left = x < 0 ? (width - w) / 2 : x;
    font.paint(value, left, baseline - base, [&](int col, int row) { pixel(col, row, ink); });
    return w;
  }
  // The baseline that centres a style's capitals on a row's middle.
  static int middle(int style, int mid) {
    int top, base;
    caps(style, top, base);
    return mid + (base - top) / 2;
  }
  // Where you are in the ring: five short rounded dashes, the current card a
  // longer, heavier one. They answer "is there more?" without arrows.
  void marks(int at) {
    const int shortW = 16, longW = 44, gap = 12;
    int x = (width - (longW + (cardCount - 1) * (shortW + gap))) / 2;
    for (int i = 0; i < cardCount; ++i) {
      if (i == at) round(x, rowMid - 4, longW, 8, 4);
      else round(x, rowMid - 3, shortW, 6, 3);
      x += (i == at ? longW : shortW) + gap;
    }
  }
  // Progress on e-ink moves in four steps, not a smooth bar: each step costs a
  // refresh, so four rings fill one at a time.
  void steps(int done) {
    const int d = 26, pitch = 42;
    const int x0 = (width - (3 * pitch + d)) / 2;
    for (int i = 0; i < 4; ++i) {
      round(x0 + pitch * i, rowMid - d / 2, d, d, d / 2);
      if (i >= done) round(x0 + pitch * i + 5, rowMid - d / 2 + 5, d - 10, d - 10, d / 2 - 5, false);
    }
  }
  // "1 new message": the count in a solid disc, then the words, centred as one line.
  void waiting(int count, const char *one, const char *many) {
    char number[12];
    snprintf(number, sizeof number, "%d", count > 99 ? 99 : count);
    const char *words = count == 1 ? one : many;
    InkType font(1);
    const int d = 56, gap = 14, w = d + gap + font.measure(words);
    const int x = (width - w) / 2, base = middle(1, slotMid);
    disc(x + d / 2, slotMid, d / 2);
    text(number, base, 1, x + (d - font.measure(number)) / 2 + 1, false);
    text(words, base, 1, x + d + gap);
  }
  static Art cardArt(int card) {
    static const Art art[] = {Art::Ask, Art::Mom, Art::Dad, Art::Messages, Art::Tools};
    return art[card];
  }
  void picture(Art a) { blit(a, (width - artWidth(a)) / 2, pictureY); }
#endif
  void drawB31(const Handset &h, int queued, int, const char *notice, const char *, bool,
               int progress, int card = -1, int fresh = 0) {
#ifdef KIPHONE_B31
    if (h.mode == Off) {
      blit(Art::Moon, (width - artWidth(Art::Moon)) / 2, 300);
      return;
    }
    if (card == CardMessages || card == CardTools) {
      picture(cardArt(card));
      text(cardName(card), nameBase, 2);
      if (card == CardMessages && fresh > 0) waiting(fresh, "new message", "new messages");
      marks(card);
      return;
    }
    picture(cardArt(cardOf(h.target)));
    text(h.target == Ask ? "Ask" : targetName(h.target), nameBase, 2);
    const bool busy = h.mode == Recording || h.mode == Listening;
    if (notice && *notice && h.mode == Ready) { // Faults are for grown-ups, so they stay in words.
      const char *split = strstr(notice, ". ");
      if (split && split - notice < 24) {
        char first[24];
        snprintf(first, sizeof first, "%.*s.", int(split - notice), notice);
        text(first, slotMid - 6, 0);
        text(split + 2, slotMid + 40, 0);
      } else {
        text(notice, middle(0, slotMid), 0);
      }
      marks(cardOf(h.target));
      return;
    }
    const bool glyph = busy || queued;
    if (glyph) {
      const Art state = h.mode == Recording ? Art::Mic : h.mode == Listening ? Art::Speaker : Art::Wait;
      blit(state, (width - artWidth(state)) / 2, slotTop);
    } else if (fresh > 0) {
      if (h.target == Ask) waiting(fresh, "new answer", "new answers");
      else waiting(fresh, "new message", "new messages");
    }
    if (busy) { if (progress >= 0) steps(progress); }
    else marks(cardOf(h.target));
#else
    (void)h; (void)queued; (void)notice; (void)progress; (void)card; (void)fresh;
#endif
  }
  // Lists (Messages and Tools) on B31: a small title for grown-ups, then rows
  // of a face and a name. The chosen row is a solid rounded bar; its face sits
  // on a paper disc so it never turns negative. Rows after the first with no
  // picture on Tools are readings: they sit under a rule and cannot be chosen.
  // Talk always goes home, so there is no Back row.
  static constexpr int listTop = 166, rowH = 92, rowPitch = 104;
  void listB31(const MenuFrame &frame) {
#ifdef KIPHONE_B31
    text(frame.title, 136, 0, edge);
    int y = listTop;
    bool rule = false;
    for (unsigned i = 0; i < frame.count && i < MenuFrame::capacity; ++i) {
      const MenuIcon icon = frame.icons[i];
      const bool face = icon == MenuIcon::Dad || icon == MenuIcon::Mom || icon == MenuIcon::Ask;
      if (i > 0 && icon == MenuIcon::None) { // A reading.
        if (!rule) { fill(edge, y + 4, width - 2 * edge, 3); y += 30; rule = true; }
        text(frame.rows[i], y + 34, 0, edge);
        y += 52;
        continue;
      }
      const bool chosen = frame.selected == i;
      if (chosen) round(edge - 8, y, width - 2 * edge + 16, rowH, rowH / 2);
      int x = edge + 22;
      if (face) {
        if (chosen) disc(edge + 38, y + rowH / 2, 38, false);
        const Art head = icon == MenuIcon::Dad ? Art::DadHead : icon == MenuIcon::Mom ? Art::MomHead : Art::AskHead;
        blit(head, edge + 38 - artWidth(head) / 2, y + (rowH - artHeight(head)) / 2);
        x = edge + 98;
      }
      int room = width - edge - 22 - x;
      if (frame.fresh[i]) {
        const int w = InkType(0).measure("new");
        text("new", middle(0, y + rowH / 2), 0, width - edge - 22 - w, !chosen);
        room -= w + 16;
      }
      text(frame.rows[i], middle(1, y + rowH / 2), 1, x, !chosen, room);
      y += rowPitch;
    }
#else
    (void)frame;
#endif
  }
};
} // namespace pocket
