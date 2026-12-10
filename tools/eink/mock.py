"""Mock every kiPhone B31 screen on the dot grid (1 dot = 3 x 3 panel pixels)."""
import sys
from PIL import Image, ImageFont
import art as A
import art2 as B

DOT = 3
W, H = 160, 266
M = 10  # margin
from pathlib import Path
DJ = str(Path(__file__).resolve().parents[2] / 'firmware/fonts/DejaVuSans-Bold.ttf')
SIZES = {'L': 24, 'M': 16, 'S': 12}
if len(sys.argv) > 2:
    SIZES = dict(zip('LMS', map(int, sys.argv[2].split(','))))
FONTS = {k: ImageFont.truetype(DJ, v) for k, v in SIZES.items()}


def rows(s):
    return [r for r in s.strip('\n').split('\n')]


class Screen:
    def __init__(self):
        self.px = [[0] * W for _ in range(H)]

    def dot(self, x, y, ink=1):
        if 0 <= x < W and 0 <= y < H:
            self.px[y][x] = ink

    def fill(self, x, y, w, h, ink=1):
        for yy in range(y, y + h):
            for xx in range(x, x + w):
                self.dot(xx, yy, ink)

    def sprite(self, s, x, y, k=1, ink=1):
        for r, line in enumerate(rows(s)):
            for c, ch in enumerate(line):
                if ch == '#':
                    self.fill(x + c * k, y + r * k, k, k, ink)

    # Type -------------------------------------------------------------
    def glyphs(self, text, style):
        f = FONTS[style]
        m = f.getmask(text, mode='1')
        bbox = f.getbbox(text, anchor='ls')
        return m, bbox

    def measure(self, text, style):
        return round(FONTS[style].getlength(text))

    def caps(self, style):
        b = FONTS[style].getbbox('H', anchor='ls')
        return -b[1]

    def text(self, text, base, style, x=None, ink=1):
        f = FONTS[style]
        w = self.measure(text, style)
        if x is None:
            ib = f.getbbox(text, anchor='ls')
            x = (W - (ib[2] - ib[0])) // 2 - ib[0]
        m = f.getmask(text, mode='1', anchor='ls')
        bb = f.getbbox(text, anchor='ls')
        mw, mh = m.size
        for yy in range(mh):
            for xx in range(mw):
                if m.getpixel((xx, yy)):
                    self.dot(x + bb[0] + xx, base + bb[1] + yy, ink)
        return w

    def ink_box(self, text, style):
        f = FONTS[style]
        m = f.getmask(text, mode='1', anchor='ls')
        bb = f.getbbox(text, anchor='ls')
        xs, ys = [], []
        for yy in range(m.size[1]):
            for xx in range(m.size[0]):
                if m.getpixel((xx, yy)):
                    xs.append(xx + bb[0]); ys.append(yy + bb[1])
        return min(xs), min(ys), max(xs) + 1, max(ys) + 1

    # Shapes -----------------------------------------------------------
    def rounded(self, x, y, w, h, steps, ink=1):
        """A bar with pixel-stepped corners: steps lists the inset of each corner row."""
        for r in range(h):
            k = steps[r] if r < len(steps) else steps[h - 1 - r] if h - 1 - r < len(steps) else 0
            self.fill(x + k, y + r, w - 2 * k, 1, ink)

    def disc(self, cx, cy, d, ink=1):
        """A pixel disc of diameter d whose box starts at (cx, cy)."""
        r = d / 2
        for yy in range(d):
            for xx in range(d):
                if (xx + .5 - r) ** 2 + (yy + .5 - r) ** 2 <= r * r + .3 * r:
                    self.dot(cx + xx, cy + yy, ink)

    def image(self):
        im = Image.new('L', (W * DOT, 800), 241)
        for y in range(H):
            for x in range(W):
                if self.px[y][x]:
                    for dy in range(DOT):
                        for dx in range(DOT):
                            im.putpixel((x * DOT + dx, y * DOT + dy), 31)
        return im


# Grid ------------------------------------------------------------------
STATUS_BASE = M + 9
PIC_Y = 36
NAME_BASE = 162
SLOT_MID = 204
DOTS_Y = 246
DOT_D = 8
DOT_PITCH = 14

FILLED = """
..####..
.######.
########
########
########
########
.######.
..####..
"""
HOLLOW2 = """
..####..
.######.
###..###
##....##
##....##
###..###
.######.
..####..
"""


def dotrow(s, n, filled):
    x = (W - (n * DOT_D + (n - 1) * (DOT_PITCH - DOT_D))) // 2
    for i in range(n):
        s.sprite(FILLED if filled(i) else HOLLOW2, x + i * DOT_PITCH, DOTS_Y)


MAIL = """
#########
##.....##
#.#...#.#
#..#.#..#
#...#...#
#.......#
#########
"""
SIGNAL = """
.......##
.......##
....##.##
....##.##
.##.##.##
.##.##.##
##.##.##.
"""
SIGNAL = """
.........##
.........##
......##.##
......##.##
...##.##.##
...##.##.##
##.##.##.##
"""
BATTERY = """
############.
#..........#.
#.##.##.##.##
#.##.##.##.##
#.##.##.##.##
#..........#.
############.
"""


def status(s, unread=False, clock='8:30', gps=True):
    base = STATUS_BASE
    cap = s.caps('S')
    if clock:
        s.text(clock, base, 'S', M)
    x = W - M
    def place(spr, w):
        nonlocal x
        x -= w
        top = base - len(rows(spr))
        s.sprite(spr, x, top)
        x -= 4
    place(B.BATTERY, 17)
    place(B.SIGNAL, 11)
    if gps:
        w = s.measure('GPS', 'S')
        x -= w
        s.text('GPS', base, 'S', x)
        x -= 4
    if unread:
        place(B.MAIL, 13)


PICS = {'Ask': A.ASK, 'Mom': A.MOM, 'Dad': A.DAD, 'Messages': B.messages(), 'Tools': B.tools()}
HEADS = {'Ask': A.ASK, 'Mom': A.MOM, 'Dad': A.DAD}
GLYPHS = {'mic': A.MIC, 'speaker': B.SPEAKER, 'wait': A.WAIT, 'check': A.CHECK, 'letter': B.MAIL}
RING = ['Ask', 'Mom', 'Dad', 'Messages', 'Tools']


def card(name, count=0, words=('message', 'messages'), glyph=None, progress=None, unread=False, notice=None):
    s = Screen()
    status(s, unread=unread or count > 0)
    s.sprite(PICS[name], (W - 96) // 2, PIC_Y, 3)
    s.text(name, NAME_BASE, 'L')
    if glyph:
        g = rows(GLYPHS[glyph]); gw, gh = len(g[0]) * 3, len(g) * 3
        s.sprite(GLYPHS[glyph], (W - gw) // 2, SLOT_MID - gh // 2, 3)
    elif count:
        countline(s, count, words[0] if count == 1 else words[1])
    elif notice:
        a, b = notice
        s.text(a, SLOT_MID - 2, 'S')
        s.text(b, SLOT_MID + 12, 'S')
    if progress is not None:
        dotrow(s, 4, lambda i: i < progress)
    else:
        dotrow(s, 5, lambda i: i == RING.index(name))
    return s


def countline(s, n, words):
    num = str(n)
    x0, y0, x1, y1 = s.ink_box(num, 'M')
    iw, ih = x1 - x0, y1 - y0
    cap = s.caps('M')
    d = cap + 8
    if (d - iw) % 2:
        d += 1
    gap = 6
    total = d + gap + s.measure(words, 'M')
    x = (W - total) // 2
    top = SLOT_MID - d // 2
    s.disc(x, top, d)
    # centre the digit's ink in the disc
    base = top + (d - ih) // 2 - y0
    s.text(num, base, 'M', x + (d - iw) // 2 - x0, ink=0)
    base_words = top + (d - cap) // 2 + cap
    s.text(words, base_words, 'M', x + d + gap)


TITLE_BASE = 49
ROW_TOP = 58
ROW_H = 40
CORNER = [3, 1, 1]


def listscreen(title, items, chosen, readings=(), page=None):
    s = Screen()
    status(s, unread=any(i[1] for i in items))
    s.text(title, TITLE_BASE, 'L', M)
    y = ROW_TOP
    for i, (label, fresh, head) in enumerate(items):
        on = i == chosen
        if on:
            s.rounded(M - 2, y, W - 2 * M + 4, ROW_H, CORNER)
        x = M + 4
        if head:
            if on:
                s.rounded(M, y + 2, 36, 36, [2, 1], ink=0)
            s.sprite(HEADS[head], M + 2, y + 4)
            x = M + 2 + 32 + 6
        cap = s.caps('M')
        s.text(label, y + (ROW_H + cap) // 2, 'M', x, ink=0 if on else 1)
        if fresh:
            s.sprite(B.MAIL, W - M - 4 - 13, y + (ROW_H - 9) // 2, 1, ink=0 if on else 1)
        y += ROW_H
    if readings:
        y += 6
        s.fill(M, y, W - 2 * M, 1)
        y += 6
        cap = s.caps('S')
        for r in readings:
            y += cap
            s.text(r, y, 'S', M)
            y += 6
    if page:
        dotrow(s, page[1], lambda i: i == page[0])
    return s


def asleep():
    s = Screen()
    s.sprite(B.moon(), (W - 48) // 2, (H - 48) // 2, 3)
    return s


SCREENS = [
    ('ask', card('Ask')), ('mom', card('Mom')), ('dad', card('Dad')),
    ('messages', card('Messages', count=1)), ('tools', card('Tools')),
    ('mom-1', card('Mom', 1)), ('mom-2', card('Mom', 2)), ('ask-1', card('Ask', 1, ('answer', 'answers'))),
    ('talking', card('Mom', glyph='mic', progress=2)), ('sending', card('Mom', glyph='wait', progress=3)),
    ('delivered', card('Mom', glyph='check')), ('playing', card('Mom', glyph='speaker', progress=1, unread=True)),
    ('arriving', card('Dad', glyph='letter', progress=2)), ('fault', card('Mom', notice=('Memory full.', 'Ask a grown-up.'))),
    ('list', listscreen('Messages', [('Mom', True, 'Mom'), ('Dad', False, 'Dad'), ('Ask', False, 'Ask'), ('Mom', False, 'Mom')], 0)),
    ('list-3', listscreen('Messages', [('Mom', True, 'Mom'), ('Dad', False, 'Dad'), ('Ask', False, 'Ask'), ('Mom', False, 'Mom')], 2)),
    ('list-paged', listscreen('Messages', [('Dad', False, 'Dad'), ('Ask', False, 'Ask'), ('Mom', False, 'Mom'), ('Dad', False, 'Dad')], 1, page=(1, 2))),
    ('tools-list', listscreen('Tools', [('Where am I?', False, None)], 0, readings=('3D fix', 'Lat 48.85837', 'Lon 2.29448', 'SD 1910 MiB'))),
    ('asleep', asleep()),
]

if __name__ == '__main__':
    out = sys.argv[1] if len(sys.argv) > 1 else 'mock'
    ims = [s.image() for _, s in SCREENS]
    cols = 5
    gap = 24
    rowsn = (len(ims) + cols - 1) // cols
    sheet = Image.new('L', (cols * 480 + (cols + 1) * gap, rowsn * 800 + (rowsn + 1) * gap), 222)
    for i, im in enumerate(ims):
        sheet.paste(im, (gap + (i % cols) * (480 + gap), gap + (i // cols) * (800 + gap)))
    sheet.save(out + '.png')
    import os
    os.makedirs('mock', exist_ok=True)
    for (name, _), im in zip(SCREENS, ims):
        im.save(f'mock/{name}.png')
    # A half-size preview for me only: every third pixel, so dots stay whole.
    small = Image.new('L', (cols * 160 + (cols + 1) * 8, rowsn * 267 + (rowsn + 1) * 8), 222)
    for i, im in enumerate(ims):
        small.paste(im.resize((160, 267), Image.NEAREST), (8 + (i % cols) * 168, 8 + (i // cols) * 275))
    small.resize((small.width * 2, small.height * 2), Image.NEAREST).save(out + '-dots.png')
