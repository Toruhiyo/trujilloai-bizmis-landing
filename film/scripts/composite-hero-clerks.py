#!/usr/bin/env python3
"""Gen 2.0: the four live takes again with the 2.0 clerk and the shared highlight: same picture, voice and timing.
  uv run --with pillow --with numpy python film/scripts/composite-hero-clerks.py plan <work>        writes each <work>/<hero>/plan.json
  uv run --with pillow --with numpy python film/scripts/composite-hero-clerks.py compose <work> <hero>   writes <work>/<hero>/out/###.png
<work>/old/<hero>/###.png are the old take's frames, <work>/old/<hero>.wav its sound; record-hero-clerks.mjs renders <work>/<hero>/f###.png.
While the old take's own highlight runs (it stretched the bar, doubled its outline and took the bubbles' glass away) the frame is
rebuilt: the page from the new render, the bar and the bubbles from the old take's still frames, then highlight.py on top."""
import json, math, os, sys, wave
from concurrent.futures import ThreadPoolExecutor
import numpy as np
from PIL import Image
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from highlight import highlight, sdf

# clerk: its box at rest in the clip's pixels (x0, y0, x1, y1), and the still corner it keeps clear of; bar: the widget's outline (box, radius);
# hl: the highlight's first frame and length; redo: the frames rebuilt; bar_from / after: still frames of the old take;
# parts: [still frame, box, radius, moves (dy at the start), from frame, frames it takes, 'in' | 'move' | 'out']
PHONE = dict(clerk=(52, 2056, 199, 2236), corner=75, bar=((36, 2035, 1044, 2244), 72), kind='bar')
HEROES = {
    'fashion': dict(PHONE, n=94, last=72, color='#FFD51C', voice=('agent-fashion', 1.42), hl=(42.5, 28), redo=(43, 71), bar_from=40, parts=[
        (40, (188, 1660, 1045, 1844), 54, 0, 43, 4, 'out'), (40, (36, 1869, 1044, 2004), 48, 0, 43, 9, 'from'),
        (72, (36, 1694, 1044, 1830), 48, 175, 43, 9, 'to'), (72, (36, 1854, 1044, 2004), 48, 36, 43, 9, 'in')]),
    'gaming': dict(PHONE, n=57, color='#A855F7', voice=('gaming', 0), hl=(6.5, 25), redo=(7, 32), bar_from=45, parts=[
        (50, (36, 1863, 1046, 2004), 48, 30, 7, 7, 'in'), (50, (681, 1732, 1046, 1842), 48, 162, 7, 8, 'move')]),
    'books': dict(n=96, clerk=(198, 1348, 265, 1420), bar=((193, 1331, 887, 1424), 29), kind='bar', color='#2A5C42', voice=('books', 0), hl=(4.5, 26), redo=(5, 31), bar_from=40,
                  parts=[(40, (193, 1250, 887, 1317), 19, 14, 5, 6, 'in')]),
    'electronics': dict(n=89, clerk=(1506, 774, 1892, 1083), hole=(1858, 794, 27), bar=((1509, 770, 1893, 1162), 16), kind='card', color='#D1001A', voice=('electronics', 0), speak=(0, 82), hl=(14.5, 26)),
}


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


def plan(work):
    for name, h in HEROES.items():
        os.makedirs(f'{work}/{name}', exist_ok=True)
        src, at = h['voice']
        json.dump({'frames': h.get('last', h['n']), 'u': [-1] * h['n'],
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


def ease(p):
    p = min(1, max(0, p)); return 1 - (1 - p) ** 3


def outline(shape, box, r, grow=0.0):
    y, x = np.mgrid[0:shape[0], 0:shape[1]].astype(np.float32)
    return sdf(x + 0.5, y + 0.5, [box[0] - grow, box[1] - grow, box[2] + grow, box[3] + grow], r + grow)


def compose(work, name):
    h = HEROES[name]
    os.makedirs(f'{work}/{name}/out', exist_ok=True)
    load = lambda f: np.asarray(Image.open(f).convert('RGB')).astype(np.float32)
    old_at = {}
    old = lambda f: old_at[f] if f in old_at else old_at.setdefault(f, load(f'{work}/old/{name}/{f:03d}.png'))
    first, last = h.get('redo', (0, -1))
    if first:
        shape = old(1).shape[:2]
        page = load(f'{work}/{name}/f{first:03d}.png')
        bar_m = np.clip(0.5 - outline(shape, *h['bar']), 0, 1)[..., None]
        parts = []
        for still, box, r, dy, at, n, how in h['parts']:
            d = outline(shape, box, r)
            # the part itself is laid whole; its soft shadow, outside it, as a difference from the page
            parts.append((old(still), np.clip(0.5 - d, 0, 1)[..., None], (old(still) - page) * (np.clip(1 - d / 14, 0, 1) * (d > 0))[..., None], dy, at, n, how))

    def one(f):
        src = f'{work}/{name}/f{f:03d}.png'
        if name == 'fashion' and f > h['last']:
            src = f'{work}/fashion-results/f{f - 86:03d}.png' if f >= 90 else None
        new = load(src) if src else None
        if first <= f <= last:
            img = new.copy()
            for still, m, shade, dy, at, n, how in parts:
                p = ease((f - at + 1) / n); y = 0
                if how in ('in', 'move', 'to'): y = int(round(dy * (1 - p)))
                if how == 'from': y = -int(round(175 * p))
                a = {'in': min(1, p * 2.2), 'out': 1 - p, 'move': 1, 'from': 1 - p, 'to': 1}[how]
                if a <= 0: continue
                roll = lambda v: np.roll(v, y, 0) if y else v
                img = img + roll(shade) * a
                k = roll(m) * a
                img = img * (1 - k) + roll(still) * k
            img = img * (1 - bar_m) + old(h['bar_from']) * bar_m
        else:
            img = load(f'{work}/old/{name}/{f:03d}.png')
        if src:
            box = h['clerk']
            m = mask((img.shape[1], img.shape[0]), box, 4, 8, h.get('hole'), h.get('corner', 0))
            lay = clone(img, new, [int(v) for v in box]) if name != 'electronics' else new
            img = img * (1 - m) + lay * m
        u = (f - h['hl'][0]) / h['hl'][1]
        img = highlight(img, u, h['bar'][0], h['bar'][1], h['kind'], h['color'])
        Image.fromarray(np.clip(img + 0.5, 0, 255).astype(np.uint8)).save(f'{work}/{name}/out/{f:03d}.png', compress_level=1)
    with ThreadPoolExecutor(3) as ex:
        list(ex.map(one, range(1, h['n'] + 1)))


if sys.argv[1] == 'plan':
    plan(sys.argv[2])
else:
    compose(sys.argv[2], sys.argv[3])
