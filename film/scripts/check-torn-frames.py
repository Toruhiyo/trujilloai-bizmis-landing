"""Frames that break and heal at once (a browser tile not painted): unlike both neighbours, which match each other.

  uv run -q --with numpy python film/scripts/check-torn-frames.py <video> [first frame's number]

Fast moves and the sea's drift pass the test too, so run it on the last released cut as well and compare: only the frames
that are new in the list, and not where the picture was meant to change, are broken.
"""
import subprocess, sys
import numpy as np
W, H, B = 480, 270, 15
raw = subprocess.Popen(['ffmpeg', '-v', 'error', '-i', sys.argv[1], '-vf', f'scale={W}:{H}:flags=area', '-f', 'rawvideo', '-pix_fmt', 'gray', '-'], stdout=subprocess.PIPE)
first = int(sys.argv[2]) if len(sys.argv) > 2 else 0
blocks = lambda d: np.abs(d).reshape(H // B, B, W // B, B).mean((1, 3))
a = b = None; n = 0; found = []
while True:
    buf = raw.stdout.read(W * H)
    if len(buf) < W * H: break
    c = np.frombuffer(buf, np.uint8).reshape(H, W).astype(np.float32)
    if a is not None:
        out = np.minimum(blocks(b - a), blocks(b - c)); same = blocks(a - c)
        bad = int(((out > 10) & (same < out * 0.35)).sum())
        if bad >= 3: found.append((first + n - 1, bad))
    a, b = b, c; n += 1
print(f'{sys.argv[1].split("/")[-1]}: {n} frames, suspicious: {found}')
