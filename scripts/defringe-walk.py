# Clears the pale or green fringe a keyed walk (scripts/videowalk.py) keeps round its outline: every
# see-through pixel of the edge takes the darkest colour of the solid pixels next to it (the drawing's
# dark outline) when darker than its own, its opacity unchanged; and the specks apart from the animal go.
# Usage: python3 scripts/defringe-walk.py adult/dilo-m   (sprites/adult/dilo-m-walk.webp, in place)
# then python3 scripts/sheets.py, node scripts/version.js
import sys
import numpy as np
from PIL import Image
from scipy import ndimage

name = sys.argv[1]
path = f'sprites/{name}-walk.webp'
im = Image.open(path)
frames, durs = [], []
for k in range(im.n_frames):
    im.seek(k)
    durs.append(im.info.get('duration', 50))
    a = np.asarray(im.convert('RGBA')).copy()
    al = a[..., 3]
    rgb = a[..., :3].astype(np.float32)
    lum = rgb.mean(2)
    # (each see-through pixel of the edge takes the darkest colour among the solid-ish pixels within 2 px,
    # the outline's, when that is darker than its own: a pale or green rim goes dark, thin dark spines stay)
    soft = (al > 0) & (al < 235)
    best_l = np.where(soft, lum, np.inf)
    best = rgb.copy()
    H, W = al.shape
    pad = 2
    L = np.pad(np.where(al >= 128, lum, np.inf), pad, constant_values=np.inf)
    C = np.pad(rgb, ((pad, pad), (pad, pad), (0, 0)))
    for dy in range(-pad, pad + 1):
        for dx in range(-pad, pad + 1):
            l = L[pad + dy:pad + dy + H, pad + dx:pad + dx + W]
            take = soft & (l < best_l)
            best_l = np.where(take, l, best_l)
            best[take] = C[pad + dy:pad + dy + H, pad + dx:pad + dx + W][take]
    a[..., :3] = np.clip(best, 0, 255).astype(np.uint8)
    # (specks apart from the animal)
    lab, n = ndimage.label(al > 0)
    if n > 1:
        sizes = ndimage.sum(np.ones(al.shape), lab, range(1, n + 1))
        a[..., 3][~np.isin(lab, 1 + np.where(sizes >= 40)[0])] = 0
    a[..., :3][a[..., 3] == 0] = 0
    frames.append(Image.fromarray(a))
frames[0].save(path, 'WEBP', save_all=True, append_images=frames[1:], duration=durs, loop=0, quality=90, method=6)
print(f'{path}: {len(frames)} frames defringed')
