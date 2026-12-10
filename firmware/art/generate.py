"""Draw the B31 e-ink pictures and glyphs and bake them into firmware/include/b31_art.h.

Every drawing is described on a 100 x 100 design grid, then rasterised at the
size it is shown on the panel with 8x supersampling and cut to one bit. Each
size is drawn on its own pixel grid, never scaled up from a smaller bitmap,
so curves stay smooth and every stroke is a whole number of pixels thick.

    python3 firmware/art/generate.py            # writes firmware/include/b31_art.h
    python3 firmware/art/generate.py sheet.png  # also writes a contact sheet
"""
import math
import struct
import sys
from pathlib import Path

from PIL import Image, ImageDraw, ImageOps

SS = 8


class Pen:
    def __init__(self, size, stroke, view=(0, 0, 100), height=None):
        self.size, self.height = size, height or size
        self.ox, self.oy, span = view
        self.k = size * SS / float(span)
        self.img = Image.new("L", (size * SS, self.height * SS), 0)
        self.d = ImageDraw.Draw(self.img)
        self.w = stroke  # design units

    def p(self, x, y):
        return ((x - self.ox) * self.k, (y - self.oy) * self.k)

    def line(self, pts, w=None, ink=255):
        w = (w or self.w) * self.k
        pts = [self.p(*q) for q in pts]
        for a, b in zip(pts, pts[1:]):
            self.d.line([a, b], fill=ink, width=max(1, round(w)))
        for q in pts:
            r = w / 2
            self.d.ellipse([q[0] - r, q[1] - r, q[0] + r, q[1] + r], fill=ink)

    def arc(self, cx, cy, rx, ry, a0, a1, w=None, ink=255, n=48):
        pts = [(cx + rx * math.cos(math.radians(a0 + (a1 - a0) * i / n)),
                cy + ry * math.sin(math.radians(a0 + (a1 - a0) * i / n))) for i in range(n + 1)]
        self.line(pts, w, ink)

    def ring(self, cx, cy, r, w=None, ink=255):
        w = (w or self.w)
        self.disc(cx, cy, r + w / 2, ink)
        self.disc(cx, cy, r - w / 2, 0 if ink else 255)

    def disc(self, cx, cy, r, ink=255):
        a, b = self.p(cx - r, cy - r), self.p(cx + r, cy + r)
        self.d.ellipse([a, b], fill=ink)

    def rrect(self, x0, y0, x1, y1, r, ink=255):
        self.d.rounded_rectangle([self.p(x0, y0), self.p(x1, y1)], radius=r * self.k, fill=ink)

    def rframe(self, x0, y0, x1, y1, r, w=None, ink=255):
        w = w or self.w
        self.rrect(x0 - w / 2, y0 - w / 2, x1 + w / 2, y1 + w / 2, r + w / 2, ink)
        self.rrect(x0 + w / 2, y0 + w / 2, x1 - w / 2, y1 - w / 2, max(0, r - w / 2), 0 if ink else 255)

    def poly(self, pts, ink=255):
        self.d.polygon([self.p(*q) for q in pts], fill=ink)

    def done(self):
        small = self.img.resize((self.size, self.height), Image.BOX)
        return small.point(lambda v: 255 if v >= 128 else 0).convert("1")


def bezier(ctrl, n=40):
    out = []
    for i in range(n + 1):
        t = i / n
        pts = list(ctrl)
        while len(pts) > 1:
            pts = [(a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t) for a, b in zip(pts, pts[1:])]
        out.append(pts[0])
    return out


def face(pen, kind):
    w = pen.w
    cx, cy, r = 50, 45, 21
    # Shoulders: a solid soft arch cut by the bottom edge, a paper gap under the chin.
    pen.disc(50, 112, 38)
    pen.disc(50, 112, 0)
    pen.rrect(0, 100, 100, 100, 0)
    pen.disc(cx, cy, r + w / 2 + 4.5, 0)
    # The head: a clean ring.
    pen.disc(cx, cy, r + w / 2)
    pen.disc(cx, cy, r - w / 2, 0)
    if kind == "mom":
        # Hair falls past the ears to the jaw, with a bun on top.
        pen.disc(cx, cy - r - 6, 7.5)
        # A bob: the hair follows the head a little way out and stops at the jaw.
        R = r + w / 2 + 3.5
        outer = [(cx + R * math.cos(math.radians(a)), cy + R * math.sin(math.radians(a))) for a in range(150, 391, 4)]
        inner = [(cx + r * math.cos(math.radians(a)), cy + r * math.sin(math.radians(a))) for a in range(390, 149, -4)]
        pen.poly(outer + inner)
        for a in (150, 30):
            x, y = cx + (R - 1.7) * math.cos(math.radians(a)), cy + (R - 1.7) * math.sin(math.radians(a))
            pen.disc(x, y, 1.9)
        edge = bezier([(cx + r, cy + 2), (cx + 4, cy - 16), (cx - 12, cy - 4), (cx - r, cy - 2)])
    else:
        edge = bezier([(cx + r, cy - 6), (cx + 8, cy - 15), (cx - 8, cy - 15), (cx - r, cy - 6)])
    # Hair covers the top of the head down to its hairline.
    top = [(cx + r * math.cos(math.radians(a)), cy + r * math.sin(math.radians(a))) for a in range(180, 361, 6)]
    pen.poly([*edge, *top])
    if kind == "dad":
        lw = w * 0.7
        pen.rframe(cx - 15, cy - 2, cx - 3, cy + 7, 3.5, lw)
        pen.rframe(cx + 3, cy - 2, cx + 15, cy + 7, 3.5, lw)
        pen.line([(cx - 3, cy + 1), (cx + 3, cy + 1)], lw)
        pen.disc(cx - 9, cy + 2.5, w * 0.42)
        pen.disc(cx + 9, cy + 2.5, w * 0.42)
    else:
        pen.arc(cx - 8.5, cy + 6, 4.2, 3.4, 200, 340, w * 0.85)
        pen.arc(cx + 8.5, cy + 6, 4.2, 3.4, 200, 340, w * 0.85)
    pen.arc(cx, cy + 10.5, 6.5, 4.5, 25, 155, w * 0.85)


def ask(pen):
    pen.rframe(12, 14, 88, 70, 16)
    pen.poly([(28, 68), (24, 88), (44, 68)])
    pen.rrect(30, 64 - pen.w / 2, 46, 70 + pen.w / 2, 0, 0)  # open the tail
    pen.poly([(28.5, 70 - pen.w / 2), (24, 88), (44, 70 - pen.w / 2)], 255)
    pen.poly([(31.5, 70 - pen.w / 2), (28.3, 81), (38.5, 70 - pen.w / 2)], 0)
    # Question mark
    pen.arc(50, 32, 9, 8.5, 190, 400)
    pen.line([(50 + 9 * math.cos(math.radians(40)), 32 + 8.5 * math.sin(math.radians(40))), (50, 45), (50, 49)])
    pen.disc(50, 58, pen.w * 0.75)


def envelope(pen, x0, y0, x1, y1, fill_back=False):
    if fill_back:
        pen.rrect(x0 - pen.w, y0 - pen.w, x1 + pen.w, y1 + pen.w, 6, 0)
    pen.rframe(x0, y0, x1, y1, 5)
    pen.line([(x0 + 2, y0 + 3), ((x0 + x1) / 2, y0 + (y1 - y0) * 0.55), (x1 - 2, y0 + 3)])


def messages(pen):
    envelope(pen, 26, 16, 88, 58)
    envelope(pen, 12, 36, 74, 82, fill_back=True)


def tools(pen):
    for y, k in [(22, 34), (50, 64), (78, 42)]:
        pen.line([(12, y), (88, y)])
        pen.disc(k, y, 11, 0)
        pen.ring(k, y, 8.5)


def mic(pen):
    pen.rframe(38, 10, 62, 56, 12)
    pen.arc(50, 40, 22, 22, 0, 180)
    pen.line([(50, 62), (50, 80)])
    pen.line([(34, 86), (66, 86)])
    pen.line([(50, 80), (50, 86)])


def speaker(pen):
    pen.poly([(14, 38), (28, 38), (48, 20), (48, 80), (28, 62), (14, 62)])
    pen.arc(52, 50, 14, 16, -45, 45)
    pen.arc(52, 50, 28, 32, -48, 48)


def wait(pen):
    pen.line([(24, 12), (76, 12)])
    pen.line([(24, 88), (76, 88)])
    pen.line([(30, 12), (30, 24), (50, 46), (70, 24), (70, 12)])
    pen.line([(30, 88), (30, 76), (50, 54), (70, 76), (70, 88)])
    pen.poly([(38, 82), (50, 70), (62, 82)])


def check(pen):
    pen.line([(16, 52), (38, 74), (84, 26)], pen.w * 1.15)


def mail(pen):
    # The status bar's envelope, on a 100 x 75 grid.
    pen.rframe(4, 4, 96, 71, 9)
    pen.line([(8, 10), (50, 44), (92, 10)])


def moon(pen):
    pen.disc(50, 50, 38)
    pen.disc(66, 38, 32, 0)


DRAW = {
    "ask": ask, "mom": lambda p: face(p, "mom"), "dad": lambda p: face(p, "dad"),
    "messages": messages, "tools": tools, "mic": mic, "speaker": speaker,
    "wait": wait, "check": check, "moon": moon, "mail": mail,
}

# What the panel shows, in firmware order: name, drawing, width, height,
# stroke in design units, and the part of the design grid in view.
# Strokes come out 5 to 7 pixels wide at every size.
SPRITES = [
    ("Ask", "ask", 240, 240, 5.2, (0, 0, 100)),
    ("Mom", "mom", 240, 240, 5.2, (0, 0, 100)),
    ("Dad", "dad", 240, 240, 5.2, (0, 0, 100)),
    ("Messages", "messages", 240, 240, 5.2, (0, 0, 100)),
    ("Tools", "tools", 240, 240, 5.2, (0, 0, 100)),
    # Heads for list rows: the same drawings framed tighter, so a face reads at 64 pixels.
    ("AskHead", "ask", 64, 64, 7.4, (8, 8, 84)),
    ("MomHead", "mom", 64, 64, 4.6, (19, 8, 62)),
    ("DadHead", "dad", 64, 64, 4.6, (19, 8, 62)),
    ("Mic", "mic", 112, 112, 6.4, (0, 0, 100)),
    ("Speaker", "speaker", 112, 112, 6.4, (0, 0, 100)),
    ("Wait", "wait", 112, 112, 6.4, (0, 0, 100)),
    ("Check", "check", 112, 112, 6.4, (0, 0, 100)),
    ("Moon", "moon", 200, 200, 6, (0, 0, 100)),
    ("Mail", "mail", 32, 24, 14, (0, 0, 100)),
    # A letter in the state slot while a message arrives.
    ("Letter", "mail", 112, 84, 6.4, (0, 0, 100)),
]


def sprite(entry):
    _, drawing, width, height, stroke, view = entry
    pen = Pen(width, stroke, view, height)
    DRAW[drawing](pen)
    return pen.done()


def pack(image):
    # Rows top to bottom, most significant bit first, each row padded to a byte.
    w, h = image.size
    out = bytearray()
    for y in range(h):
        row = 0
        for x in range(w):
            row = row << 1 | (image.getpixel((x, y)) > 0)
        pad = -w % 8
        out += (row << pad).to_bytes((w + pad) // 8, "big")
    return bytes(out)


def main():
    images = [sprite(entry) for entry in SPRITES]
    # One blob for the board and the simulator alike: a count, then a width,
    # height and data offset for each sprite, then the rows.
    data, table = bytearray(), bytearray([len(images)])
    for image in images:
        table += struct.pack("<HHI", *image.size, len(data))
        data += pack(image)
    blob = bytes(table) + bytes(data)
    lines = [", ".join(f"0x{v:02x}" for v in blob[i:i + 24]) + "," for i in range(0, len(blob), 24)]
    names = ", ".join(entry[0] for entry in SPRITES)
    header = Path(__file__).resolve().parents[1] / "include" / "b31_art.h"
    header.write_text(
        "// Generated by firmware/art/generate.py: the B31 pictures and glyphs at panel size.\n"
        "#pragma once\n#include <stdint.h>\nnamespace pocket {\n"
        f"enum class Art : uint8_t {{ {names} }};\n"
        "static constexpr uint8_t inkArt[] = {\n" + "\n".join(lines) + "\n};\n}\n")
    if len(sys.argv) > 1:
        gap = 16
        sheet = Image.new("L", (sum(i.width for i in images) + gap * (len(images) + 1), 240 + 2 * gap), 255)
        x = gap
        for image in images:
            sheet.paste(ImageOps.invert(image.convert("L")), (x, gap))
            x += image.width + gap
        sheet.save(sys.argv[1])


if __name__ == "__main__":
    main()

