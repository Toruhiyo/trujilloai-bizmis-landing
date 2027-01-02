#!/usr/bin/env python3
"""The widget highlight of ad-1's stores, one drawing for every clip (Oriol 2027-01-02: "poleix-lo per a que quedi impecable").
The widget lifts a little from its docked edge, a ring in the store's colour hugs its real rounded outline, a glow breathes
around it and one soft band of light crosses it. Drawn on clean frames, so the widget's glass and bubbles stay as recorded.
  uv run --with pillow --with numpy python film/scripts/highlight.py <dir>    reads <dir>/f*.jpg and highlight.json, writes <dir>/hl/
highlight.json: { box: [x0, y0, x1, y1], radius, kind: 'card' | 'bar', color, screen: [w, h], fps, beats: [{ at, ms, strength }] }"""
import glob, json, math, os, subprocess, sys, tempfile
from concurrent.futures import ThreadPoolExecutor
import numpy as np
from PIL import Image


def rgb(color):
    return np.array([int(color[i:i + 2], 16) for i in (1, 3, 5)], np.float32)


def sdf(x, y, box, r):
    """Signed distance to a rounded box, in pixels (negative inside)."""
    qx = np.abs(x - (box[0] + box[2]) / 2) - (box[2] - box[0]) / 2 + r
    qy = np.abs(y - (box[1] + box[3]) / 2) - (box[3] - box[1]) / 2 + r
    return np.hypot(np.maximum(qx, 0), np.maximum(qy, 0)) + np.minimum(np.maximum(qx, qy), 0) - r


def scaled(box, pivot, k):
    return [pivot[i % 2] + (v - pivot[i % 2]) * k for i, v in enumerate(box)]


def highlight(img, u, box, radius, kind, color, strength=1.0, src=None, dark=None):
    """img (h, w, 3 float) with the highlight at progress u (0..1). src: the picture the lifted widget is taken from (default img)."""
    if not 0 < u < 1:
        return img
    h, w = img.shape[:2]
    src = img if src is None else src
    lift = math.sin(math.pi * u) ** 1.3          # eases in and out, no snap at either end
    bar = kind == 'bar'
    bw, bh = box[2] - box[0], box[3] - box[1]
    unit = (bh / 70 if bar else bw / 300)        # one CSS-like pixel of this clip
    ring = (3.2 if bar else 3.6) * unit * (1 + 0.35 * (strength - 1)) * lift
    if bar:   # it spans the screen: whatever it grows, its ring stays clear of both edges
        room = min(box[0], w - box[2]) - ring - 2.5 * unit
        k = 1 + min(0.05, max(0.0, room / (bw / 2))) * lift
        pivot = ((box[0] + box[2]) / 2, box[3])
    else:
        k = 1 + 0.085 * min(1.6, strength) * lift
        pivot = (box[2], box[3])
    b = scaled(box, pivot, k); r = radius * k
    reach = 46 * unit
    X0, Y0 = max(0, int(b[0] - reach)), max(0, int(b[1] - reach))
    X1, Y1 = min(w, int(b[2] + reach) + 1), min(h, int(b[3] + reach) + 1)
    y, x = np.mgrid[Y0:Y1, X0:X1].astype(np.float32); x += 0.5; y += 0.5
    d = sdf(x, y, b, r)
    c = rgb(color)
    # on a page of its own colour the ring would vanish: there it takes the tint or shade of it that stands out
    # best on the side where it stands out least
    x0, y0, x1, y1 = (int(v) for v in box); g0, g1 = int(3 * unit), int(10 * unit)
    sides = [img[max(0, y0 - g1):max(1, y0 - g0), x0 + 9:x1 - 9], img[y0 + 9:y1 - 9, max(0, x0 - g1):max(1, x0 - g0)], img[y0 + 9:y1 - 9, min(w - 1, x1 + g0):min(w, x1 + g1)]]
    worst = lambda v: min(np.abs(np.median(q.reshape(-1, 3), 0) - v).sum() for q in sides if q.size)
    if worst(c) < 110:
        c = max((c, c + (255 - c) * 0.6, c * 0.5), key=worst)
    out = img[Y0:Y1, X0:X1].copy()
    # the glow, outside the widget only
    near = np.exp(-np.maximum(d, 0) / (7 * unit)); far = np.exp(-(np.maximum(d, 0) / (22 * unit)) ** 2)
    fade = np.clip((reach - d) / (12 * unit), 0, 1)
    a = ((0.30 * near + 0.30 * far) * fade * lift * min(1.25, strength) * (d > -1))[..., None]
    out = out * (1 - a) + c * a
    # the lifted widget, its own pixels
    sx = pivot[0] + (x - pivot[0]) / k - 0.5; sy = pivot[1] + (y - pivot[1]) / k - 0.5
    x0 = np.clip(np.floor(sx).astype(int), 0, w - 2); y0 = np.clip(np.floor(sy).astype(int), 0, h - 2)
    fx = np.clip(sx - x0, 0, 1)[..., None]; fy = np.clip(sy - y0, 0, 1)[..., None]
    lifted = (src[y0, x0] * (1 - fx) + src[y0, x0 + 1] * fx) * (1 - fy) + (src[y0 + 1, x0] * (1 - fx) + src[y0 + 1, x0 + 1] * fx) * fy
    # the band of light: slanted, a smooth bell, never an edge; on a dark widget it is fainter
    p = min(1, max(0, (u - 0.08) / 0.74)); p = p * p * (3 - 2 * p)
    span = max(bw, bh); tilt = math.tan(math.radians(20))
    sigma = (0.085 if bar else 0.11) * span
    edge = 3.2 * sigma + tilt * bh / 2
    mid = b[0] - edge + (b[2] - b[0] + 2 * edge) * p
    g = np.exp(-0.5 * (((x + (y - (b[1] + b[3]) / 2) * tilt) - mid) * math.cos(math.radians(20)) / sigma) ** 2)
    if dark is None:
        q = [int(v) for v in box]; dark = float(src[q[1]:q[3], q[0]:q[2]].mean()) < 90
    g = (g * (0.24 if dark else 0.42))[..., None]
    lifted = lifted * (1 - g) + 255 * g
    m = np.clip(0.5 - d, 0, 1)[..., None]
    out = out * (1 - m) + lifted * m
    # the ring, on the widget's outline: half a pixel under it, so nothing shows between the two
    a = (np.clip(d + 1.0, 0, 1) * np.clip(ring + 0.5 - d, 0, 1) * min(1, lift * 1.6))[..., None]
    out = out * (1 - a) + c * a
    res = img.copy(); res[Y0:Y1, X0:X1] = out
    return res


def main(d):
    spec = json.load(open(f'{d}/highlight.json'))
    os.makedirs(f'{d}/hl', exist_ok=True)

    def one(f):
        i = int(os.path.basename(f)[1:-4]); t = i / spec['fps']; to = f'{d}/hl/{os.path.basename(f)}'
        beat = next((b for b in spec['beats'] if b['at'] < t < b['at'] + b['ms'] / 1000), None)
        if os.path.exists(to): os.remove(to)
        if not beat:
            return os.link(f, to)
        img = np.asarray(Image.open(f).convert('RGB')).astype(np.float32)
        img = highlight(img, (t - beat['at']) / (beat['ms'] / 1000), spec['box'], spec['radius'], spec['kind'], spec['color'], beat.get('strength', 1))
        Image.fromarray(np.clip(img + 0.5, 0, 255).astype(np.uint8)).save(to, quality=95, subsampling=0)
    with ThreadPoolExecutor(4) as ex:
        list(ex.map(one, sorted(glob.glob(f'{d}/f*.jpg'))))


def clip(src, out, width, height):
    """A recorded clip with its <name>.highlight.json beside it, scaled to the reel's size and highlighted."""
    spec = json.load(open(src[:-4] + '.highlight.json')); k = width / spec['screen'][0]
    spec.update(box=[v * k for v in spec['box']], radius=spec['radius'] * k, screen=[width, height])
    with tempfile.TemporaryDirectory() as d:
        run = lambda *a: subprocess.run(['ffmpeg', '-v', 'error', '-y', *a], check=True)
        run('-i', src, '-vf', f'fps=30,scale={width}:{height}:flags=lanczos', '-q:v', '1', '-start_number', '0', f'{d}/f%04d.jpg')
        json.dump(spec, open(f'{d}/highlight.json', 'w')); main(d)
        run('-framerate', '30', '-start_number', '0', '-i', f'{d}/hl/f%04d.jpg', '-an', '-c:v', 'libx264', '-preset', 'slow', '-crf', '18', '-pix_fmt', 'yuvj420p',
            '-color_range', 'pc', '-colorspace', 'bt470bg', '-movflags', '+faststart', out)


if __name__ == '__main__':
    if sys.argv[1] == 'clip':   # clip <recorded.mp4> <out.mp4> <width> <height>
        clip(sys.argv[2], sys.argv[3], int(sys.argv[4]), int(sys.argv[5]))
    else:
        main(sys.argv[1].rstrip('/'))
