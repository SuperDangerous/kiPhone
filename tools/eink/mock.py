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
sys.path.insert(0, str(Path(__file__).resolve().parents[2] / 'firmware/fonts'))
from generate import b31_glyphs, B31
GAPS = {k: g for k, _, g in B31}
if len(sys.argv) > 2:
    SIZES = dict(zip('LMS', map(int, sys.argv[2].split(','))))
else:
    SIZES = {k: s for k, s, _ in B31}
GLYPHS_ = {k: b31_glyphs(SIZES[k], GAPS[k]) for k in 'SML'}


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

    # Type: the firmware's own glyph tables -----------------------------
    def measure(self, text, style):
        g = GLYPHS_[style][0]
        return sum(g.get(c, g['?'])[1] for c in text) - GAPS[style]

    def caps(self, style):
        g, top, h = GLYPHS_[style]
        cols = g['H'][0]
        rows = [r for r in range(h) if any(c >> r & 1 for c in cols)]
        return -(top + rows[0])

    def text(self, text, base, style, x=None, ink=1):
        g, top, h = GLYPHS_[style]
        w = self.measure(text, style)
        if x is None:
            x = (W - w) // 2
        cx = x
        for ch in text:
            cols, adv = g.get(ch, g['?'])
            for i, col in enumerate(cols):
                for r in range(h):
                    if col >> r & 1:
                        self.dot(cx + i, base + top + r, ink)
            cx += adv
        return w

    def ink_box(self, text, style):
        g, top, h = GLYPHS_[style]
        cols = [c for ch in text for c in g[ch][0]]
        rows = [r for r in range(h) if any(c >> r & 1 for c in cols)]
        return 0, top + rows[0], self.measure(text, style), top + rows[-1] + 1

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
NAME_BASE = 166
SLOT_MID = 206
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
    place(B.BATTERY, 19)
    place(B.SIGNAL, 11)
    if gps:
        w = s.measure('GPS', 'S')
        x -= w
        s.text('GPS', base, 'S', x)
        x -= 4
    if unread:
        place(B.MAIL, 13)


# The firmware's own pixel art, so the mock and the handset can't drift apart.
import importlib.util
_spec = importlib.util.spec_from_file_location('art_generate', Path(__file__).resolve().parents[2] / 'firmware/art/generate.py')
_art = importlib.util.module_from_spec(_spec); _spec.loader.exec_module(_art)
ART = {name: '\n'.join(r) for name, r in _art.pictures()}
ART.update({name + 'OnInk': '\n'.join(_art.on_ink(r)) for name, r in _art.pictures() if name in ('Ask', 'Mom', 'Dad')})
PICS = {k: ART[k] for k in ('Ask', 'Mom', 'Dad', 'Messages', 'Tools')}
HEADS = {k: ART[k] for k in ('Ask', 'Mom', 'Dad')}
GLYPHS = {'mic': ART['Mic'], 'speaker': ART['Speaker'], 'wait': ART['Wait'], 'check': ART['Check'], 'letter': ART['Mail']}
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


def listscreen(title, items, chosen, readings=(), page=None, apart=()):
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
            # On the dark bar, the face drawn for the dark: paper skin, paper outline.
            s.sprite(ART[head + 'OnInk'] if on else HEADS[head], M + 2, y + 4, 1, ink=0 if on else 1)
            x = M + 2 + 32 + 6
        cap = s.caps('M')
        s.text(label, y + (ROW_H + cap) // 2, 'M', x, ink=0 if on else 1)
        if fresh:
            s.sprite(ART['Mail'], W - M - 4 - 13, y + (ROW_H - 9) // 2, 1, ink=0 if on else 1)
        y += ROW_H
    # Readings answer the last row, directly under it; a section of its own
    # (the memory card) sits apart at the foot of the page under a 1-dot rule.
    cap = s.caps('S')
    y += 6
    for r in readings:
        y += cap
        s.text(r, y, 'S', M + 4)
        y += 6
    if apart:
        base = DOTS_Y + DOT_D - (len(apart) - 1) * (cap + 6)
        s.fill(M, base - cap - 7, W - 2 * M, 1)
        for r in apart:
            s.text(r, base, 'S', M + 4)
            base += cap + 6
    if page:
        dotrow(s, page[1], lambda i: i == page[0])
    return s


def asleep():
    s = Screen()
    s.sprite(ART['Moon'], (W - 48) // 2, (H - 48) // 2, 3)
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
    ('tools-list', listscreen('Tools', [('Where am I?', False, None)], 0, apart=('No memory card',))),
    ('tools-fix', listscreen('Tools', [('Where am I?', False, None)], 0, readings=('3D fix', 'Lat 48.85837', 'Lon 2.29448'), apart=('Memory card 2.0 GB',))),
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
