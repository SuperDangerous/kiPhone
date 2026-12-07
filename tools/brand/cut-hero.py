"""Cut the hero handset out of its studio background so it sits on the page's paper.

Run from the repository root:  python3 tools/brand/cut-hero.py
Needs opencv-python-headless, numpy and Pillow. Reads site/assets/handset.webp and
writes site/assets/handset-hero.webp with transparency and a soft, baked shadow.
"""
from pathlib import Path

import cv2
import numpy as np
from PIL import Image

ROOT = Path(__file__).resolve().parents[2]
src = Image.open(ROOT / 'site/assets/handset.webp').convert('RGB')
rgb = np.asarray(src).astype(int)
# The shell is blue-green; the studio backdrop and its shadow are neutral grey.
blue = ((rgb[..., 2] - rgb[..., 0]) >= 18).astype(np.uint8) * 255
disc = lambda r: cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (2 * r + 1, 2 * r + 1))
core = cv2.erode(blue, disc(10))
_, labels, stats, _ = cv2.connectedComponentsWithStats((core > 127).astype(np.uint8))
handset = (labels == 1 + np.argmax(stats[1:, cv2.CC_STAT_AREA])).astype(np.uint8)
# The handset's outline is convex, so its hull also covers the neutral e-paper screen.
contours, _ = cv2.findContours(handset, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_NONE)
mask = np.zeros(blue.shape, np.uint8)
cv2.fillPoly(mask, [cv2.convexHull(max(contours, key=cv2.contourArea))], 255)
mask = cv2.erode(cv2.dilate(mask, disc(10)), disc(1))
mask = cv2.GaussianBlur(mask, (0, 0), 1.1)

W, H = src.size
pad = 80
canvas = Image.new('RGBA', (W + 2 * pad, H + 2 * pad), (0, 0, 0, 0))
shade = np.zeros((H + 2 * pad, W + 2 * pad), np.uint8)
shade[pad + 28:pad + 28 + H, pad + 10:pad + 10 + W] = mask
shade = cv2.GaussianBlur(shade, (0, 0), 26)
shadow = np.zeros((*shade.shape, 4), np.uint8)
shadow[..., :3] = (19, 33, 30)
shadow[..., 3] = (shade * 0.38).astype(np.uint8)
canvas.alpha_composite(Image.fromarray(shadow, 'RGBA'))
phone = src.copy()
phone.putalpha(Image.fromarray(mask))
canvas.alpha_composite(phone, (pad, pad))
canvas = canvas.crop(canvas.getbbox())
canvas.save(ROOT / 'site/assets/handset-hero.webp', quality=90, method=6)
print('handset-hero.webp', canvas.size)
