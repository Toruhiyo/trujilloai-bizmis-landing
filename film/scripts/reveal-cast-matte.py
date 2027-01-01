"""The reveal carousel's stills from capture-reveal-cast.sh's passes: alpha = 1 - (on white - on black), cropped to the
clerk's canvas, so a still laid over the live canvas matches it pixel for pixel.
  python film/scripts/reveal-cast-matte.py <work dir> public/promo/reveal-cast
"""
import json, sys
from pathlib import Path
import numpy as np
from PIL import Image

work, out = Path(sys.argv[1]), Path(sys.argv[2])
out.mkdir(parents=True, exist_ok=True)
load = lambda p: np.asarray(Image.open(p).convert('RGB')).astype(float) / 255
# the clerk's canvas in the 1920x1080 frame (getBoundingClientRect at frame 180: 926.66, 32.5, 1007.5 x 1130); it ends past
# the frame's edges, where there is nothing to cut
x0, y0, x1, y1 = 926, 32, 1934, 1162
load = lambda p, load=load: np.pad(load(p), ((0, y1 - 1080), (0, x1 - 1920), (0, 0)), constant_values=1. if p.stem.endswith('white') else 0.)
bounds = {}
for white in sorted(work.glob('*-white.png')):
    who = white.stem[:-6]
    w, b = load(white)[y0:y1, x0:x1], load(work / f'{who}-black.png')[y0:y1, x0:x1]
    a = np.clip(1 - (w - b).mean(axis=2), 0, 1)
    a[a < .012] = 0
    rgb = np.where(a[..., None] > 0, b / np.maximum(a[..., None], 1e-3), 0)
    img = Image.fromarray((np.dstack([np.clip(rgb, 0, 1), a]) * 255).round().astype('uint8'), 'RGBA')
    img.save(out / f'{who}.webp', quality=92, method=6)
    yy, xx = np.where(a > .1)
    bounds[who] = [int(xx.min()), int(yy.min()), int(xx.max()), int(yy.max())]
print(json.dumps({'canvas': [int(v) for v in (x0, y0, x1, y1)], 'ink': bounds}))
