#pragma once
#include "build_flags.h"
#ifdef KIPHONE_B31
#include "ink_font_b31.h"
#else
#include "ink_font_data.h"
#endif

namespace pocket {
struct InkType {
  const uint8_t *table;
  explicit InkType(unsigned style) : table(inkFont + u16(inkFont + style * 2)) {}
  static unsigned u16(const uint8_t *p) { return p[0] | unsigned(p[1]) << 8; }
  unsigned index(char ch) const { return ch >= 32 && ch <= 126 ? unsigned(ch - 32) : '?' - 32; }
  unsigned offset(unsigned i) const { return u16(table + 1 + 2 * i); }
  unsigned stride() const { return (table[0] + 7) / 8; }
  int width(char ch) const {
    unsigned i = index(ch);
    return (offset(i + 1) - offset(i)) / stride();
  }
  int measure(const char *s) const {
    int length = 0;
    while (*s) length += width(*s++);
    return length;
  }
  template<class Draw> void paint(const char *s, int x, int y, Draw dot) const {
    while (*s) {
      char ch = *s++;
      const uint8_t *cols = table + 193 + offset(index(ch));
      int advance = width(ch);
      for (int col = 0; col < advance; ++col) {
        for (int row = 0; row < table[0]; ++row)
          if (cols[row / 8] & (1u << (row % 8))) dot(x + col, y + row);
        cols += stride();
      }
      x += advance;
    }
  }
};
}
