#!/usr/bin/env python3
"""Deepens the red of Richthofen's 425/17 (Jay, 31 December 2026).

    python3 -I -B scripts/aces/aircraft/fokker-dr1/red.py [directory]

The model's own red was a bright signal red, and in the sun it washed out toward pink. The fabric of 425/17 that
survives (Australian War Memorial) is a deep red, near that of venous blood, which may have darkened with age: this is
between the two. Only the red paint changes, its shade and wear kept; the crosses, the white, the airscrew's wood and
the instruments stay. After relief.py, whose stamp it carries on; run again it changes nothing.
"""
import hashlib, json, os, sys
import numpy as np
from PIL import Image

DIRECTORY = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..', '..', '..',
                         'target', 'aces', 'models', 'aircraft', 'fokker-dr1')
SKIN = 'dr1-richthofen'
WAS, RED = np.array((165.0, 37.0, 36.0)), np.array((120.0, 22.0, 20.0))    # the paint's middle value, before and after


def digest(path):
    with open(path, 'rb') as f:
        return hashlib.sha1(f.read()).hexdigest()


def main():
    directory = sys.argv[1] if len(sys.argv) > 1 else DIRECTORY
    path, stamp_path = os.path.join(directory, SKIN + '.jpg'), os.path.join(directory, 'relief.json')
    stamp = json.load(open(stamp_path)) if os.path.exists(stamp_path) else {}
    was = digest(path)
    if stamp.get('red') == was:
        return
    img = np.asarray(Image.open(path).convert('RGB')).astype(np.float32)
    r, g, b = np.moveaxis(img, -1, 0)
    # how red a texel is: wholly where green is under half of it, and not where green and blue part, as in wood
    top = np.maximum(r, 1.0)
    red = np.clip((0.72 - g / top) / 0.25, 0, 1) * np.clip((0.24 - np.abs(g - b) / top) / 0.08, 0, 1) * (b < 0.8 * top)
    out = img * (1 + red[..., None] * (RED / WAS - 1))
    Image.fromarray(np.clip(out + 0.5, 0, 255).astype(np.uint8)).save(path, quality=95, subsampling=0)
    stamp['red'] = digest(path)
    if stamp.get(SKIN) == was:
        stamp[SKIN] = stamp['red']
    with open(stamp_path, 'w') as f:
        json.dump(stamp, f, indent=1, sort_keys=True)
        f.write('\n')


if __name__ == '__main__':
    main()
