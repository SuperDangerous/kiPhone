"""Paint a firmware screen onto the studio render's e-paper.

Run from the repository root:  python3 tools/brand/paint-screen.py [frame.png]
The frame defaults to site/simulator/frames/mom-unheard.png (a new message from Mom),
which simulator/export_display.py draws with the board's own C++ renderer. The script
keeps the render's lighting: it fits a smooth gradient to the screen's paper, ignoring
the old ink, and multiplies the new frame into it. Then run cut-hero.py and render-og.cjs.
Needs opencv-python-headless, numpy and Pillow.
"""
import sys
from pathlib import Path

import cv2
import numpy as np
from PIL import Image

ROOT = Path(__file__).resolve().parents[2]
RENDER = ROOT / 'site/assets/handset.webp'
frame_path = Path(sys.argv[1]) if len(sys.argv) > 1 else ROOT / 'site/simulator/frames/mom-unheard.png'

src = np.asarray(Image.open(RENDER).convert('RGB')).astype(np.float32)
frame = np.asarray(Image.open(frame_path).convert('RGB')).astype(np.float32)
# The panel's corners in the render: top-left, top-right, bottom-right, bottom-left.
quad = np.float32([[311, 296], [608, 146], [774, 651], [476, 806]])
H, W = src.shape[:2]
fh, fw = frame.shape[:2]
S = 4  # Warp at 4x and shrink, so the pixel art stays crisp but not jagged.
M = cv2.getPerspectiveTransform(np.float32([[0, 0], [fw, 0], [fw, fh], [0, fh]]), quad * S)
warp = cv2.resize(cv2.warpPerspective(frame, M, (W * S, H * S), flags=cv2.INTER_LINEAR), (W, H), interpolation=cv2.INTER_AREA)
cover = cv2.warpPerspective(np.ones((fh, fw), np.float32), M, (W * S, H * S), flags=cv2.INTER_LINEAR)
alpha = cv2.resize(cover, (W, H), interpolation=cv2.INTER_AREA)[..., None]

inside = cv2.erode((alpha[..., 0] > 0.99).astype(np.uint8), np.ones((9, 9), np.uint8)) > 0
ys, xs = np.nonzero(inside & (src.mean(2) > 150))
terms = lambda x, y: np.stack([np.ones_like(x), x, y, x * x, x * y, y * y], -1).astype(np.float64)
gy, gx = np.mgrid[0:H, 0:W]
grid = terms(gx, gy)
shade = np.zeros_like(src)
for ch in range(3):
    coef, *_ = np.linalg.lstsq(terms(xs, ys), src[ys, xs, ch], rcond=None)
    shade[..., ch] = grid @ coef

paper = np.float32([241, 239, 228])  # The frame PNG's paper colour.
out = src * (1 - alpha) + shade * (warp / paper) * alpha
Image.fromarray(np.clip(out, 0, 255).astype(np.uint8)).save(RENDER, quality=92, method=6)
print('Painted', frame_path.name, 'onto', RENDER.relative_to(ROOT))
