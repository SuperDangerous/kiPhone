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
  void statusBar(uint8_t link, int signalBars, int batteryBars, bool unread) {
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
  void drawMenu(const MenuFrame &frame, uint8_t link, int signalBars, int batteryBars, bool unread) {
    memset(bits, 0, sizeof(bits));
    statusBar(link,signalBars,batteryBars,unread);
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
  // B31 key hints: a filled key cap named like the physical key, then what it does.
  // Up and Down share one cap with two arrows, because they work as a pair.
  static constexpr int hintCap = 15;
  int keyCap(const char *key, int x, int y) {
    const bool arrows = key[0] == '^';
    const int w = arrows ? 30 : (InkType(0).measure(key) + unit - 1) / unit + 10;
    rect(x+1,y,w-2,hintCap); rect(x,y+1,w,hintCap-2);
    if (arrows) {
      for (int i=0; i<5; ++i) {
        rect(x+8-i,y+4+i,1+2*i,1,false);   // Up
        rect(x+22-i,y+10-i,1+2*i,1,false); // Down
      }
    } else {
      label(key,y,0,x+5,true,hintCap);
    }
    return w;
  }
  void hint(int row, const char *key, const char *action) {
    const int y = 200 + 28*row;
    if (!key) { label(action,y,0,inset,false,hintCap); return; }
    const int w = keyCap(key,inset,y);
    label(action,y,0,inset+w+7,false,hintCap);
  }
  void banner(const char *value, int y) {
    InkType font(0);
    const int textW = (font.measure(value) + unit - 1) / unit, w = textW + 34, x = (layoutWidth - w) / 2;
    rect(x+1,y,w-2,17); rect(x,y+1,w,15);
    // A small envelope ahead of the words.
    const int ex = x + 8, ey = y + 4;
    rect(ex,ey,14,1,false); rect(ex,ey+8,14,1,false); rect(ex,ey,1,9,false); rect(ex+13,ey,1,9,false);
    for (int i=0; i<6; ++i) { rect(ex+1+i,ey+1+i/2,1,1,false); rect(ex+12-i,ey+1+i/2,1,1,false); }
    label(value,y,0,x+28,true,17);
  }
  // Home and menu portraits each have their own pixel grid.
  void portrait(unsigned channel) {
    if (channel < 2) {
      for (int y = 0; y < 32; ++y)
        for (int x = 0; x < 32; ++x)
          if (familyFaces[channel][y] & (0x80000000u >> x))
            rect((layoutWidth-32*faceScale)/2+faceScale*x, portraitTop+faceScale*y, faceScale, faceScale);
      return;
    }
    for (int y = 0; y < 16; ++y)
      for (int x = 0; x < 16; ++x)
        if (menuIcons[channel][y] & (0x8000u >> x))
          rect((layoutWidth-32*faceScale)/2 + x*faceScale*2, portraitTop+1 + y*faceScale*2, faceScale*2, faceScale*2);
  }
  void draw(const Handset &h, uint8_t link, int queued, int unread,
            const char *notice, const char *sender, int signalBars, int batteryBars, bool replying=false) {
    memset(bits, 0, sizeof(bits));
    statusBar(link,signalBars,batteryBars,unread > 0);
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
    if (unit == 3) {
      drawB31(h, link, queued, unread, notice, sender, replying);
      return;
    }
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
  // B31: every resting screen names who you are with, what just happened and
  // which key to press next. Key names match the printing on the keys.
  void drawB31(const Handset &h, uint8_t link, int queued, int unread,
               const char *notice, const char *sender, bool replying) {
    const char *who = h.target == Ask ? "Ask" : targetName(h.target);
    const bool fromHere = unread && sender && *sender;
    if (h.mode == Recording) label(h.target == Ask ? "To Ask" : h.target == Dad ? "To Dad" : "To Mom", secondaryY, 1);
    else if (h.mode == Listening && sender && *sender) label(sender, secondaryY, 1);
    else if (fromHere) banner(strncmp(sender, "Answer", 6) == 0 ? "New answer" : "New message", secondaryY - 2);
    else if (replying) {
      const auto &arrow = menuIcons[static_cast<unsigned>(MenuIcon::Back)];
      InkType font(0);
      char line[24];
      snprintf(line, sizeof line, "Reply to %s", who);
      const int x = (layoutWidth - 20 - (font.measure(line) + unit - 1) / unit) / 2;
      for (int row=0; row<16; ++row)
        for (int col=0; col<16; ++col)
          if (arrow[row] & (0x8000u>>col)) dot(x+col, secondaryY-1+row);
      label(line, secondaryY-2, 0, x+20, false, 17);
    } else if (h.target == Ask && h.mode == Ready) label("Ask a question", secondaryY, 0);
    else if (unread && h.mode == Ready) label("Message waiting", secondaryY, 0);
    else if (h.mode == Ready) {
      char line[24];
      snprintf(line, sizeof line, "Talk to %s", who);
      label(line, secondaryY, 0);
    }
    rect(inset, ruleY, contentWidth, 1);
    if (h.mode == Recording) { hint(0, "Talk", "Keep holding"); hint(1, nullptr, "Let go to send"); return; }
    if (h.mode == Listening) { hint(0, "Select", "Stop"); return; }
    if (notice && *notice) { footer(notice); return; }
    int row = 0;
    if (queued) hint(row++, nullptr, link == 2 ? "Sending soon" : "Waiting for signal");
    if (fromHere) {
      hint(row++, "Select", "Listen");
      if (row < 2) hint(row++, "Talk", h.target == Ask ? "Hold to ask" : "Hold to talk");
      return;
    }
    if (replying) {
      hint(row++, "Talk", "Hold to reply");
      if (row < 2) hint(row++, "Select", "Play again");
      return;
    }
    hint(row++, "Talk", h.target == Ask ? "Hold to ask" : "Hold to talk");
    if (row < 2) hint(row++, "^", unread ? "Find it" : "Pick someone");
  }
};
} // namespace pocket
