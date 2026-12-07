"""Generate the kiPhone logo files from the handset mark and Instrument Sans outlines.

Run from the repository root:  python3 tools/brand/make-logo.py
Needs fonttools and brotli (pip install fonttools brotli). Writes SVGs to site/assets/brand/.
"""
from pathlib import Path

from fontTools.pens.boundsPen import BoundsPen
from fontTools.pens.recordingPen import DecomposingRecordingPen
from fontTools.pens.svgPathPen import SVGPathPen
from fontTools.pens.transformPen import TransformPen
from fontTools.ttLib import TTFont
from fontTools.varLib.instancer import instantiateVariableFont

ROOT = Path(__file__).resolve().parents[2]
OUT = ROOT / 'site/assets/brand'
INK, FOREST, PAPER, SIGNAL = '#13211e', '#12302b', '#f4f2ea', '#ff8f4a'

# The handset: a forest body, a paper screen with a friendly face, and the orange Talk key on its side.
# Drawn on a 28 x 36 grid.
MARK_W, MARK_H = 28, 36


def mark(x=0, y=0, s=1, body=FOREST, screen=PAPER, key=SIGNAL):
    t = f'translate({x:g} {y:g}) scale({s:g})'
    return (f'<g transform="{t}">'
            f'<rect x="0" y="7" width="6" height="11" rx="3" fill="{key}"/>'
            f'<rect x="3" y="0" width="25" height="36" rx="7" fill="{body}"/>'
            f'<rect x="7" y="4" width="17" height="22" rx="3.5" fill="{screen}"/>'
            f'<circle cx="12.6" cy="13" r="1.55" fill="{body}"/><circle cx="18.4" cy="13" r="1.55" fill="{body}"/>'
            f'<path d="M11.6 17.6q3.9 3.6 7.8 0" fill="none" stroke="{body}" stroke-width="1.7" stroke-linecap="round"/>'
            f'<rect x="12.5" y="29.6" width="6" height="2" rx="1" fill="{screen}" opacity=".45"/>'
            '</g>')


def wordmark_paths():
    font = TTFont(ROOT / 'site/assets/fonts/instrument-sans.woff2')
    font = instantiateVariableFont(font, {'wght': 640, 'wdth': 90})
    glyphs, cmap = font.getGlyphSet(), font.getBestCmap()
    upm = font['head'].unitsPerEm
    kern_tracking = -0.03 * upm
    x, ink, dot = 0, [], []
    for ch in 'kiPhone':
        name = cmap[ord(ch)]
        rec = DecomposingRecordingPen(glyphs)
        glyphs[name].draw(rec)
        # Split the "i" into stem and tittle so the tittle can be the Talk-key orange.
        contours, cur = [], []
        for op, args in rec.value:
            cur.append((op, args))
            if op in ('closePath', 'endPath'):
                contours.append(cur); cur = []
        for contour in contours:
            bp = BoundsPen(glyphs)
            for op, args in contour:
                getattr(bp, op)(*args)
            sp = SVGPathPen(glyphs)
            tp = TransformPen(sp, (1, 0, 0, -1, x, 0))
            for op, args in contour:
                getattr(tp, op)(*args)
            if ch == 'i' and bp.bounds[1] > 0.55 * upm:
                # A round tittle reads as a signal light rather than a square pixel.
                x0, y0, x1, y1 = bp.bounds
                r = max(x1 - x0, y1 - y0) / 2 * 1.06
                cx, cy = x + (x0 + x1) / 2, -(y0 + y1) / 2
                dot.append(f'M{cx - r:.1f} {cy:.1f}a{r:.1f} {r:.1f} 0 1 0 {2 * r:.1f} 0a{r:.1f} {r:.1f} 0 1 0 {-2 * r:.1f} 0Z')
            else:
                ink.append(sp.getCommands())
        x += glyphs[name].width + kern_tracking
    asc = font['OS/2'].sCapHeight
    return ' '.join(ink), ' '.join(dot), x - kern_tracking, asc, upm


def write(name, svg):
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / name).write_text(svg + '\n')


ink, dot, width, cap, upm = wordmark_paths()
# Wordmark height = cap height scaled to 22 units; place beside the 36-unit mark.
s = 22 / cap
word_w = width * s
gap = 9
lock_w = MARK_W + gap + word_w
base = 29  # baseline in lockup units, so the caps sit optically centred on the handset
word = (f'<g transform="translate({MARK_W + gap} {base}) scale({s:.5f})">'
        f'<path fill="{{ink}}" d="{ink}"/><path fill="{SIGNAL}" d="{dot}"/></g>')

lockup = lambda ink_c, body: (f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {lock_w:.1f} {MARK_H}" role="img" aria-label="kiPhone">'
                              f'{mark(body=body)}{word.replace("{ink}", ink_c)}</svg>')
write('logo.svg', lockup(INK, FOREST))
write('logo-reverse.svg', lockup(PAPER, '#2c5a51'))
write('wordmark.svg', f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {word_w:.1f} {MARK_H}" role="img" aria-label="kiPhone">'
      f'<g transform="translate(0 {base}) scale({s:.5f})"><path fill="{INK}" d="{ink}"/><path fill="{SIGNAL}" d="{dot}"/></g></svg>')
write('mark.svg', f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {MARK_W} {MARK_H}" role="img" aria-label="kiPhone">{mark()}</svg>')
# App icon: the handset on a paper tile, used for favicons and the home-screen icon.
icon = (f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 64 64"><rect width="64" height="64" rx="15" fill="{PAPER}"/>'
        f'{mark(x=13.4, y=7.1, s=1.38)}</svg>')
write('icon.svg', icon)
(ROOT / 'site/assets/mark.svg').write_text(icon + '\n')
# Inline header lockup without the XML namespace noise, for pasting into pages.
inline = (f'<svg class="logo" viewBox="0 0 {lock_w:.1f} {MARK_H}" aria-hidden="true">{mark()}'
          f'{word.replace("{ink}", "currentColor")}</svg>')
write('logo-inline.html', inline)
print(f'lockup {lock_w:.1f} x {MARK_H}, inline {len(inline)} bytes')
