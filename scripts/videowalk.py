# A walk cycle from a generated video of the animal walking in place on flat green (docs/ART.md): the
# stretch of frames that closes on itself best (a loop) found, keyed (the green out of its soft edge),
# fitted onto the idle's canvas by one scale and offset for all (its head as big as the idle's, snout and ground
# where the idle's are; a tail too long for the canvas drawn in behind the hips), toned to the idle, and written as sprites/<name>-walk.webp, every frame at
# 50 ms (three refreshes of a 60 Hz screen). Prints its frames and the even step the body moves on by
# each frame (the video walks in place at an even pace), for js/art.js ADULT_WALKS.
# Usage: python3 scripts/videowalk.py walk.mp4 adult/dilo-f   (needs opencv, numpy, Pillow, scipy)
# then python3 scripts/defringe-walk.py adult/dilo-f, python3 scripts/sheets.py, node scripts/version.js, node --test
import sys
import cv2
import numpy as np
from PIL import Image
from scipy import ndimage

video, name = sys.argv[1:3]
cap, raw = cv2.VideoCapture(video), []
while True:
    ok, f = cap.read()
    if not ok:
        break
    raw.append(f[..., ::-1])
raw = np.array(raw)
fps = 24

# the loop: the stretch whose last frame comes back to its first, and the one after to the one after
g = np.array([cv2.resize(cv2.cvtColor(f, cv2.COLOR_RGB2GRAY), (320, 180), interpolation=cv2.INTER_AREA) for f in raw]).astype(np.float32)
best = min((np.abs(g[a] - g[a + L]).mean() + 0.5 * np.abs(g[a + 1] - g[a + L + 1]).mean(), a, L)
           for a in range(len(g)) for L in range(20, 90) if a + L + 1 < len(g))
_, A, L = best
fr = raw[A:A + L].astype(np.float32)

bg = np.median(np.concatenate([raw[:, :8, -8:], raw[:, -8:, -8:]], 1).reshape(-1, 3), 0).astype(np.float32)
full = bg[1] - max(bg[0], bg[2])


def key(f):
    r, gg, b = f[..., 0], f[..., 1], f[..., 2]
    spill = gg - np.maximum(r, b)
    al = np.clip(1 - (spill - 20) / (full * 0.8 - 20), 0, 1)
    rgb = np.dstack([r, np.where(spill > 0, np.maximum(r, b), gg), b])
    part = (al > 0) & (al < 1)
    mixed = (f - bg * (1 - al[..., None])) / np.maximum(al[..., None], 1e-3)
    mixed[..., 1] = np.minimum(mixed[..., 1], np.maximum(mixed[..., 0], mixed[..., 2]))
    rgb = np.where(part[..., None], np.clip(mixed, 0, 255), rgb)
    lab, n = ndimage.label(al > 0.3)
    sizes = ndimage.sum(np.ones_like(al), lab, range(1, n + 1))
    al = al * ndimage.binary_dilation(np.isin(lab, 1 + np.where(sizes >= 500)[0]), iterations=3)
    return np.dstack([rgb, al * 255])


K = [key(f) for f in fr]
idle = Image.open(f'sprites/{name}.webp')
idle.seek(0)
I = np.asarray(idle.convert('RGBA')).astype(np.float32)
H, W = I.shape[:2]
iys, ixs = np.nonzero(I[..., 3] > 128)
# (one scale for all: as tall as the idle, top of the head to the feet; the snout where its snout is,
# the feet on its ground)
tops, bots, tips = [], [], []
for k in K:
    ys, xs = np.nonzero(k[..., 3] > 128)
    tops.append(ys.min()); bots.append(ys.max()); tips.append(xs.max())
s = (iys.max() - iys.min()) / np.median(np.array(bots) - np.array(tops))
# (then by the head, which a stride doesn't change: walking, with its legs bent, an animal stands lower
# than the idle does, so by its height it would come out bigger and its head pass the canvas's top. The
# head's length, snout to the back of the crest, in a band down from the top of the head)


def head(m, band):
    ys, xs = np.nonzero(m)
    b = m[ys.min():ys.min() + int(band)]
    return xs.max() - np.nonzero(b.any(0))[0][0]


ib = 0.19 * (iys.max() - iys.min())
s = head(I[..., 3] > 128, ib) / np.median([head(k[..., 3] > 128, ib / s) for k in K])
# (never so big that, feet on the ground, its head in its highest frame passes the canvas's top)
s = min(s, (iys.max() - 6) / max(np.array(bots) - np.array(tops)))
tx, ty = ixs.max() - np.median(tips) * s, iys.max() - max(bots) * s


def pm(a):
    a = a.copy(); a[..., :3] *= a[..., 3:4] / 255; return a


def upm(r):
    al = r[..., 3:4] / 255; r = r.copy()
    r[..., :3] = np.where(al > 0, r[..., :3] / np.maximum(al, 1e-6), 0)
    return np.clip(r, 0, 255)


# (laid on a canvas with room to its left: a tail longer, for its height, than the idle's would pass the
# idle's left edge; then only the part behind the hips is drawn in, evenly, until it fits, so the body
# stays as big as the idle's and the walk starts without a change of size)
E = W
M = np.float32([[s, 0, tx + E], [0, s, ty]])
P = [upm(cv2.warpAffine(pm(k), M, (W + E, H), flags=cv2.INTER_AREA, borderValue=0)) for k in K]
left = min(int(np.nonzero((p[..., 3] > 20).any(0))[0][0]) for p in P)
xs_idle = np.nonzero((I[..., 3] > 128).any(0))[0]
hip = E + xs_idle[0] + 0.45 * (xs_idle[-1] - xs_idle[0])
want = E + 2
if left < want:
    X, Y = np.meshgrid(np.arange(W, dtype=np.float32), np.arange(H, dtype=np.float32))
    # (canvas x of the idle's frame back to the wide one: unchanged past the hips, behind them stretched
    # back out so the tail's end comes from where it lies)
    xc = X + E
    src = np.where(xc >= hip, xc, hip - (hip - xc) * (hip - left) / (hip - want)).astype(np.float32)
    P = [upm(cv2.remap(pm(p), src, Y, cv2.INTER_LINEAR, borderValue=0)) for p in P]
    print(f'tail drawn in behind the hips to {(hip - want) / (hip - left):.3f} of its length')
else:
    P = [p[:, E:] for p in P]


def upper(a):
    al = a[..., 3] > 250
    ys, _ = np.nonzero(al)
    m = al.copy(); m[int(ys.min() + (ys.max() - ys.min()) * 0.5):] = False
    return a[m][:, :3].mean(0)


gain = upper(I) / np.mean([upper(p) for p in P], 0)
P = [np.dstack([np.clip(p[..., :3] * gain, 0, 255), p[..., 3:]]) for p in P]

# the step: how far the foot on the ground goes back from frame to frame, the median over the loop
dis = cv2.DISOpticalFlow_create(2)


def gray(a):
    al = a[..., 3:4] / 255
    return cv2.cvtColor((a[..., :3] * al + 128 * (1 - al)).astype(np.uint8), cv2.COLOR_RGB2GRAY)


steps = []
for i in range(L):
    a, b = P[i], P[(i + 1) % L]
    f = dis.calc(gray(a), gray(b), None)
    al = a[..., 3] > 200
    ys, _ = np.nonzero(al)
    c = al.copy(); c[:ys.max() - 10] = False
    steps.append(-float(np.median(f[..., 0][c])))
step = float(np.median(steps))
imgs = [Image.fromarray(p.astype(np.uint8)) for p in P]
imgs[0].save(f'sprites/{name}-walk.webp', 'WEBP', save_all=True, append_images=imgs[1:], duration=50, loop=0, quality=90, method=6)
print(f'sprites/{name}-walk.webp: frames {A}-{A + L - 1} of the video ({L}), scale {s:.3f}; '
      f"ADULT_WALKS: frames: {L}, ms: 50, advance: Array({L}).fill({step:.1f}), step: {step * L / 2 / H:.2f}")
