"""Packs capture-reveal-gestures.sh's passes: alpha = 1 - (on white - on black), one sheet of frames per character, cropped
to what it ever covers, and cast.json with where that crop sits in the clerk's canvas (a sheet laid over it is in register).
  python film/scripts/reveal-gestures-matte.py <work dir> public/promo/reveal-cast [id ...]
"""
import json, sys
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path
import numpy as np
from PIL import Image

COLS = 8
# the clerk's canvas in the 1920x1080 frame (getBoundingClientRect: 926.66, 32.5, 1007.5 x 1130)
CANVAS = (926, 32, 1008, 1130)
LEFT = 1000   # the clerk is right of the text
work, out = Path(sys.argv[1]), Path(sys.argv[2])


def load(path):
    return np.asarray(Image.open(path).convert('RGB')).astype(np.float32)[:, LEFT:] / 255


def pack(who):
    frames = []
    for white, black in zip(sorted((work / f'{who}-white').glob('*.png')), sorted((work / f'{who}-black').glob('*.png'))):
        w, b = load(white), load(black)
        a = np.clip(1 - (w - b).mean(axis=2), 0, 1)
        a[a < .012] = 0
        rgb = np.where(a[..., None] > 0, b / np.maximum(a[..., None], 1e-3), 0)
        frames.append((np.dstack([np.clip(rgb, 0, 1), a]) * 255).round().astype('uint8'))
    ys, xs = np.where(np.max([f[..., 3] for f in frames], axis=0) > 8)
    x0, x1, y0, y1 = xs.min() - 2, xs.max() + 3, ys.min() - 2, ys.max() + 3
    w, h = int(x1 - x0), int(y1 - y0)
    sheet = Image.new('RGBA', (w * COLS, h * -(-len(frames) // COLS)))
    for k, f in enumerate(frames):
        sheet.paste(Image.fromarray(f[y0:y1, x0:x1], 'RGBA'), ((k % COLS) * w, (k // COLS) * h))
    sheet.save(out / f'{who}.webp', quality=88, method=4)
    return who, {'x': int(x0) + LEFT - CANVAS[0], 'y': int(y0) - CANVAS[1], 'w': w, 'h': h, 'frames': len(frames), 'cols': COLS}


if __name__ == '__main__':
    out.mkdir(parents=True, exist_ok=True)
    ids = sys.argv[3:] or sorted(p.name[:-6] for p in work.glob('*-white') if p.is_dir())
    with ProcessPoolExecutor(4) as ex:
        cast = dict(ex.map(pack, ids))
    (out / 'cast.json').write_text(json.dumps({'canvas': CANVAS[2:], 'cast': cast}, indent=1) + '\n')
    print(json.dumps(cast))
