#!/usr/bin/env python3
"""
Gives the bare metal of the Caproni Ca.3's three engines a material of its own, `engine-metal`, which mirrors the sky
(acmetal.py). The engines' sheet is seven swatches, each one material (swatches.py), and a face lies wholly in one:
the cast aluminium crankcase, the steel, the copper pipes and the aluminium covers go to the metal; the enamelled
cylinders, the black iron and the rubber hoses and leads stay `engine`. Both materials wear the same pictures.

The sheet's specularmap said of every swatch what paint reflects. In the four metal swatches it now holds what each
metal does, and the copper its colour; the other three are left as they were.

    metal.py

Run it last (rebuild.sh): swatches.py paints the specularmap whole. Run with Python's -I; needs numpy and Pillow.
Run it again and the same files are written. The `-lod` models keep `engine` throughout.
"""
import os, sys
import numpy as np
from PIL import Image

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(os.path.dirname(HERE)))
sys.path.insert(0, HERE)
import acmetal
from swatches import SHEETS, FOLDER, M

METALS = {
    'crankcase, cast aluminium': 'cast aluminium',
    'steel': 'steel',
    'copper pipes': 'copper',
    'covers, aluminium': 'aluminium',
}
SWATCHES = [(label, box) for label, box, *_ in SHEETS['engine'][2]]


def pick(xyz, uv):
    u, v = uv[..., 0].mean(1), 1 - uv[..., 1].mean(1)
    out = np.zeros(len(u), bool)
    for label, (l, t, r, b) in SWATCHES:                # the later ones lie over the earlier, as they are painted
        out[(u >= l) & (u <= r) & (v >= t) & (v <= b)] = label in METALS
    return out


def main():
    rows = []
    for name in ('caproni-ca3', 'wing-left', 'wing-right'):
        rows.append((name, *acmetal.split(os.path.join(FOLDER, name + '.obj'), M + 'engine', M + 'engine-metal', pick)))
    acmetal.shares(rows + [('all three engines', np.concatenate([r[1] for r in rows]), np.concatenate([r[2] for r in rows]))])
    acmetal.material(FOLDER, 'engine', 'engine-metal', M)
    path = os.path.join(FOLDER, 'engine_spec.png')
    spec = np.array(Image.open(path).convert('RGBA'))
    h, w = spec.shape[:2]
    for label, (l, t, r, b) in SWATCHES:
        if label in METALS:
            area = spec[int(t * h):int(b * h), int(l * w):int(r * w)]
            area[..., :3] = acmetal.ENCODED[METALS[label]]
            area[..., 3] = acmetal.GLOSS[METALS[label]]
    Image.fromarray(spec).save(path, optimize=True)


if __name__ == '__main__':
    main()
