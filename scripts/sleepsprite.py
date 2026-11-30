# A sleeping drawing (sprites/hires/<name>.webp, from scripts/newsprite.py) made the sleeping sprite:
# drawn at the awake one's scale (scale: its pixels to the sprite's, from the awake drawing's and how much
# bigger the head is drawn asleep), feet on the bottom of a frame as tall as the awake one's (480), and
# breathing slowly, its back rising and falling, head, feet and tail tip still.
# Usage: python3 scripts/sleepsprite.py adult/bary-m-sleep 0.39
# then python3 scripts/sheets.py, node scripts/version.js; and the sprite named in js/art.js
# (SLEEP_SPRITES, with where its head is in SLEEP_HEAD)
import sys
import cv2
import numpy as np
from PIL import Image

name, k = sys.argv[1], float(sys.argv[2])
h = Image.open(f'sprites/hires/{name}.webp').convert('RGBA')
w, hh = round(h.width * k), round(h.height * k)


def pm(a):
    a = a.astype(np.float32).copy()
    a[..., :3] *= a[..., 3:4] / 255
    return a


def upm(r):
    al = r[..., 3:4] / 255
    r[..., :3] = np.where(al > 0, r[..., :3] / np.maximum(al, 1e-6), 0)
    return np.clip(r, 0, 255)


small = upm(cv2.resize(pm(np.asarray(h)), (w, hh), interpolation=cv2.INTER_AREA))
W, H = w + 4, 480
base = np.zeros((H, W, 4), np.float32)
base[H - 2 - hh:H - 2, 2:2 + w] = small
ys, xs = np.nonzero(base[..., 3] > 128)
top, bot = ys.min(), ys.max()
X, Y = np.meshgrid(np.arange(W, dtype=np.float32), np.arange(H, dtype=np.float32))
# (how much each point rises: by its height above the ground, over the body only, fading out toward the
# tail's end on the left and the head on the right)
hgt = np.clip((bot - Y) / (bot - top), 0, 1)
wx = np.clip((X - 0.12 * W) / (0.12 * W), 0, 1) * np.clip((0.82 * W - X) / (0.1 * W), 0, 1)
wgt = ((hgt ** 1.2) * wx).astype(np.float32)
frames, N = [], 24
for f in range(N):
    amp = 2.6 * (0.5 - 0.5 * np.cos(2 * np.pi * f / N))
    r = cv2.remap(pm(base), X, (Y + amp * wgt).astype(np.float32), cv2.INTER_LINEAR, borderMode=cv2.BORDER_CONSTANT, borderValue=0)
    frames.append(Image.fromarray(upm(r).astype(np.uint8)))
frames[0].save(f'sprites/{name}.webp', 'WEBP', save_all=True, append_images=frames[1:], duration=170, loop=0, quality=90, method=6)
print(f'sprites/{name}.webp: {W} x {H}, {N} frames')
