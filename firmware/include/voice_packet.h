#pragma once
#include <stddef.h>
#include <stdint.h>
namespace voice {
constexpr int block = 256;
constexpr int stepTable[] = {
    7,     8,     9,     10,    11,    12,    13,    14,    16,    17,
    19,    21,    23,    25,    28,    31,    34,    37,    41,    45,
    50,    55,    60,    66,    73,    80,    88,    97,    107,   118,
    130,   143,   157,   173,   190,   209,   230,   253,   279,   307,
    337,   371,   408,   449,   494,   544,   598,   658,   724,   796,
    876,   963,   1060,  1166,  1282,  1411,  1552,  1707,  1878,  2066,
    2272,  2499,  2749,  3024,  3327,  3660,  4026,  4428,  4871,  5358,
    5894,  6484,  7132,  7845,  8630,  9493,  10442, 11487, 12635, 13899,
    15289, 16818, 18500, 20350, 22385, 24623, 27086, 29794, 32767};
constexpr int change[] = {-1, -1, -1, -1, 2, 4, 6, 8};
inline size_t blockBytes(size_t n) { return 4 + n / 2; }
inline size_t packetBytes(size_t n) {
  return 8 + (n / block) * blockBytes(block) +
         (n % block ? blockBytes(n % block) : 0);
}
inline size_t encode(const int16_t *samples, size_t count, uint8_t *dest,
                     int &index) {
  if (!count || count > block)
    return 0;
  int prediction = samples[0];
  dest[0] = uint8_t(prediction);
  dest[1] = uint8_t(prediction >> 8);
  dest[2] = index;
  dest[3] = 0;
  for (size_t i = 1; i < count; ++i) {
    const int step = stepTable[index];
    int error = int(samples[i]) - prediction;
    unsigned code = error < 0 ? 8 : 0;
    if (error < 0)
      error = -error;
    int delta = step >> 3;
    for (int bit = 4, value = step; bit; bit >>= 1, value >>= 1)
      if (error >= value) {
        code |= bit;
        error -= value;
        delta += value;
      }
    prediction += (code & 8) ? -delta : delta;
    prediction = prediction < -32768  ? -32768
                 : prediction > 32767 ? 32767
                                      : prediction;
    index += change[code & 7];
    index = index < 0 ? 0 : index > 88 ? 88 : index;
    size_t pos = 4 + (i - 1) / 2;
    if (i & 1)
      dest[pos] = code;
    else
      dest[pos] |= code << 4;
  }
  return blockBytes(count);
}
} // namespace voice
