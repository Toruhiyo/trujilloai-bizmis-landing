#!/usr/bin/env python3
"""Gen 2.0: lays the 2.0 clerk (record-hero-clerks.mjs) over the old live takes: same picture, voice and timing.
  uv run --with pillow --with numpy python film/scripts/composite-hero-clerks.py plan <work>        writes each <work>/<hero>/plan.json
  uv run --with pillow --with numpy python film/scripts/composite-hero-clerks.py compose <work> <hero>   writes <work>/<hero>/out/###.png
<work>/old/<hero>/###.png are the old take's frames, <work>/old/<hero>.wav its sound."""
import json, math, os, sys, wave
import numpy as np
from PIL import Image

# box: the clerk at rest, in the clip's pixels (x0, y0, x1, y1); pivot: what the highlight lifts the bar around;
# u0: the 1-based frame where the highlight starts (and du how many frames it lasts, both measured from its gloss and ring); span: frames it can be seen in
HEROES = {
    'fashion': dict(n=94, box=(52, 2056, 199, 2236), corner=75, pivot=(540, 2246), u0=42.9, du=28.2, span=(43, 70), last=72, voice=('agent-fashion', 1.42)),
    'gaming': dict(n=57, box=(52, 2056, 199, 2236), corner=75, pivot=(540, 2246), u0=3.4, du=23, span=(7, 28), voice=('gaming', 0)),
    'books': dict(n=96, box=(198, 1348, 265, 1420), pivot=(540, 1424), u0=-2, du=27, span=(5, 25), voice=('books', 0)),
    'electronics': dict(n=89, box=(1506, 774, 1892, 1083), hole=(1858, 794, 27), pivot=None, u0=None, span=None, voice=('electronics', 0), speak=(0, 82)),
}
LIFT = 0.0595


def envelope(path, n, at):
    with wave.open(path) as w:
        a = np.frombuffer(w.readframes(w.getnframes()), np.int16).astype(float) / 32768
        sr = w.getframerate()
    out = []
    for f in range(n):
        t = (f + 0.5) / 30 - at
        seg = a[max(0, int((t - 0.025) * sr)):max(0, int((t + 0.025) * sr))]
        out.append(float(np.sqrt((seg ** 2).mean())) if len(seg) > 10 else 0.0)
    top = np.percentile([v for v in out if v > 0.005] or [1], 90)
    return [round(min(1, max(0, (v / top - 0.12) / 0.88)) ** 0.7, 3) for v in out]


def u_at(h, frame):
    if not h['span'] or not h['span'][0] <= frame <= h['span'][1]:
        return -1
    return round(min(1, max(0, (frame - h['u0']) / h['du'])), 4)


def plan(work):
    for name, h in HEROES.items():
        os.makedirs(f'{work}/{name}', exist_ok=True)
        src, at = h['voice']
        json.dump({'frames': h.get('last', h['n']), 'u': [u_at(h, f) for f in range(1, h['n'] + 1)],
                   'open': envelope(f'{work}/old/{src}.wav', h['n'], at), 'speak': h.get('speak')}, open(f'{work}/{name}/plan.json', 'w'))
    # the results page at the end of the fashion take: the clerk pops in at frame 90
    os.makedirs(f'{work}/fashion-results', exist_ok=True)
    json.dump({'frames': 8, 'u': [], 'open': []}, open(f'{work}/fashion-results/plan.json', 'w'))


def mask(size, box, feather, radius=0, hole=None, corner=0):
    w, hh = size
    x = np.arange(w)[None, :]; y = np.arange(hh)[:, None]
    # distance inside a rounded box: its corners stay clear of the bar's rounded end
    qx = np.abs(x - (box[0] + box[2]) / 2) - (box[2] - box[0]) / 2 + radius
    qy = np.abs(y - (box[1] + box[3]) / 2) - (box[3] - box[1]) / 2 + radius
    d = radius - np.hypot(np.maximum(qx, 0), np.maximum(qy, 0)) - np.minimum(np.maximum(qx, qy), 0)
    if corner:   # top-left: the lifted bar's own ring passes there
        cx, cy = box[0] + corner, box[1] + corner
        d = np.where((x < cx) & (y < cy), np.minimum(d, corner - np.hypot(x - cx, y - cy)), d)
        cx, cy, r = box[0] + 45, box[3] - 45, 45
        d = np.where((x < cx) & (y > cy), np.minimum(d, r - np.hypot(x - cx, y - cy)), d)
    if hole:   # the sound button keeps its old state
        d = np.minimum(d, np.hypot(x - hole[0], y - hole[1]) - hole[2])
    return np.clip(d / feather, 0, 1)[..., None]


def clone(old, new, box):
    """new, its light shifted so that it meets old all around the box."""
    x0, y0, x1, y1 = box
    d = old - new
    smooth = lambda e: np.stack([np.convolve(np.pad(e[:, c], 12, 'edge'), np.ones(25) / 25, 'valid') for c in range(3)], 1)
    left, right = smooth(d[y0:y1, x0:x0 + 3].mean(1)), smooth(d[y0:y1, x1 - 3:x1].mean(1))
    top, bottom = smooth(d[y0:y0 + 3, x0:x1].mean(0)), smooth(d[y1 - 3:y1, x0:x1].mean(0))
    left[-50:], bottom[:50] = left[-51], bottom[50]   # not the bar's rounded corner
    w, h = x1 - x0, y1 - y0
    x = (np.arange(w)[None, :] + 1.0) ; y = (np.arange(h)[:, None] + 1.0)
    wl, wr, wt, wb = 1 / x ** 2 + 0 * y, 1 / (w + 1 - x) ** 2 + 0 * y, 1 / y ** 2 + 0 * x, 1 / (h + 1 - y) ** 2 + 0 * x
    f = (wl[..., None] * left[:, None] + wr[..., None] * right[:, None] + wt[..., None] * top[None] + wb[..., None] * bottom[None]) / (wl + wr + wt + wb)[..., None]
    out = new.copy(); out[y0:y1, x0:x1] += f
    return out


def compose(work, name):
    h = HEROES[name]
    os.makedirs(f'{work}/{name}/out', exist_ok=True)
    for f in range(1, h['n'] + 1):
        old = np.asarray(Image.open(f'{work}/old/{name}/{f:03d}.png').convert('RGB')).astype(np.float32)
        src = f'{work}/{name}/f{f:03d}.png'
        if name == 'fashion' and f > h['last']:
            src = f'{work}/fashion-results/f{f - 86:03d}.png' if f >= 90 else None
        if src:
            new = np.asarray(Image.open(src).convert('RGB')).astype(np.float32)
            box = h['box']
            if h['pivot']:
                u = u_at(h, f); k = 1 + LIFT * (math.sin(math.pi * u) if u >= 0 else 0)
                px, py = h['pivot']
                box = tuple(p + (v - p) * k for v, p in zip(box, (px, py, px, py)))
            m = mask((old.shape[1], old.shape[0]), box, 4, 8, h.get('hole'), h.get('corner', 0))
            if name == 'fashion' and f >= 90:   # the results page: the bar is still fading in, its glass lighter than at rest
                new = clone(old, new, [int(v) for v in box])
            old = old * (1 - m) + new * m
        Image.fromarray(np.clip(old + 0.5, 0, 255).astype(np.uint8)).save(f'{work}/{name}/out/{f:03d}.png', compress_level=1)


if sys.argv[1] == 'plan':
    plan(sys.argv[2])
else:
    compose(sys.argv[2], sys.argv[3])
