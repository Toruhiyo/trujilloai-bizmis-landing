"""Stills of the reveal's clerk in several styles, for choosing one: python film/scripts/probe-reveal-looks.py <looks.json> <out dir>
looks.json: [[label, character, {clothes, accessories, smile, hair, eyes, skin, colors}], ...]. Three at a time."""
import json, subprocess, sys, urllib.parse
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from PIL import Image, ImageDraw
looks, out = json.load(open(sys.argv[1])), Path(sys.argv[2]); out.mkdir(parents=True, exist_ok=True)
def shot(k):
    label, who, look = looks[k]; png = out / f'{k:02d}.png'
    q = urllib.parse.urlencode({'revealAvatar': who, 'revealLook': json.dumps(look), 'revealCast': 'none'})
    subprocess.run(['node', 'film/scripts/export-ad-1.mjs', '--cta', 'ea', '--part', 'pitch', '--resolution', '1920x1080', '--frames', '180-180', '--codec', 'h264',
        '--widget', 'local', '--url', f'http://127.0.0.1:8150/?{q}', '--out', str(out / f't{k}')], capture_output=True)
    (out / f't{k}/frames/frame-000180.png').rename(png); subprocess.run(['rm', '-r', str(out / f't{k}')])
with ThreadPoolExecutor(3) as ex: list(ex.map(shot, range(len(looks))))
W, H, cols = 480, 620, 4; rows = -(-len(looks) // cols); sheet = Image.new('RGB', (W * cols, H * rows), 'white')
for k, (label, *_ ) in enumerate(looks):
    im = Image.open(out / f'{k:02d}.png').convert('RGB').crop((1265, 310, 1645, 865)).resize((410, 599)); x, y = (k % cols) * W, (k // cols) * H
    sheet.paste(im, (x + 35, y + 20)); ImageDraw.Draw(sheet).text((x + 20, y + 14), f'{k + 1}. {label}', fill=(110, 100, 90), font_size=24)
sheet.save(out / 'sheet.png')
