#!/usr/bin/env python3
"""Deepens the red of Richthofen's Albatros D.III and D.Va (Jay, 1 January 2027), as red.py does his Dr.I's.

    python3 -I -B scripts/aces/aircraft/albatros-d3/red.py [aircraft directory]

The model's red was a bright signal red that washed out toward pink in the sun. The fabric of the Dr.I 425/17 that
survives (Australian War Memorial) is a deep red: the same value is used here. Only the red paint changes, its shade
and wear kept; crosses, white, wood and the rest stay. The D.III's wheel covers, on int-wood-richthofen.jpg, take the
same red. Run last among the painters of the two sheets; run again it
changes nothing (red.json beside each sheet holds the sha1 of what it made).
"""
import hashlib, json, os, sys
import numpy as np
from PIL import Image

ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..', '..', '..', 'target', 'aces', 'models', 'aircraft')
SHEETS = ['albatros-d3/fuse-richthofen.jpg', 'albatros-d5/fuselage-richthofen.jpg', 'albatros-d3/int-wood-richthofen.jpg']
# of a sheet that holds more than the paint, the part that is painted: the D.III's wheel cover (finishes.py's COVER),
# as a box of texels in a picture 2048 across
ONLY = {'albatros-d3/int-wood-richthofen.jpg': (870, 1206, 1336, 1672)}
WAS, RED = np.array((165.0, 37.0, 36.0)), np.array((120.0, 22.0, 20.0))    # the paint's middle value, before and after


def digest(path):
    with open(path, 'rb') as f:
        return hashlib.sha1(f.read()).hexdigest()


def main():
    root = sys.argv[1] if len(sys.argv) > 1 else ROOT
    for sheet in SHEETS:
        path = os.path.join(root, sheet)
        stamp_path = os.path.join(os.path.dirname(path), 'red.json')
        stamp = json.load(open(stamp_path)) if os.path.exists(stamp_path) else {}
        was = digest(path)
        if stamp.get(os.path.basename(sheet)) == was:
            continue
        img = np.asarray(Image.open(path).convert('RGB')).astype(np.float32)
        r, g, b = np.moveaxis(img, -1, 0)
        top = np.maximum(r, 1.0)
        red = np.clip((0.72 - g / top) / 0.25, 0, 1) * np.clip((0.24 - np.abs(g - b) / top) / 0.08, 0, 1) * (b < 0.8 * top)
        if sheet in ONLY:
            k = img.shape[1] / 2048.0
            x0, y0, x1, y1 = (int(round(v * k)) for v in ONLY[sheet])
            within = np.zeros(red.shape, bool)
            within[y0:y1, x0:x1] = True
            red = red * within
        out = img * (1 + red[..., None] * (RED / WAS - 1))
        Image.fromarray(np.clip(out + 0.5, 0, 255).astype(np.uint8)).save(path, quality=95, subsampling=0)
        stamp[os.path.basename(sheet)] = digest(path)
        with open(stamp_path, 'w') as f:
            json.dump(stamp, f, indent=1, sort_keys=True)
            f.write('\n')
        print('deepened', sheet)


if __name__ == '__main__':
    main()
