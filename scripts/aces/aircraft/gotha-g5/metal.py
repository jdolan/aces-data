#!/usr/bin/env python3
"""
Gives the bare cast crankcases of the Gotha G.V's two Mercedes engines a material of their own, `engine-metal`, which
mirrors the sky (acmetal.py). engine.py lays each part of the engine out in pieces of its own (engine-layout.json), so
a face is a crankcase's if it lies in a crankcase's piece. The black enamel of the jackets, the camshaft housing and
the pipes, and the browned steel of the rocker gear, stay `engine`. Both materials wear the same pictures.

The sheet's specularmap said of the crankcase what paint reflects. In the crankcase's pieces it now holds what cast
aluminium does where the casting is clean, and what oil does where engine.py ran oil down it and drew the flange's
shadow: that is read from the picture, where such a texel is darker than the casting.

    metal.py

Run it last (rebuild.sh): engine.py paints the specularmap whole. Run with Python's -I; needs numpy and Pillow. Run it
again and the same files are written. The `-lod` models keep `engine` throughout.
"""
import json, os, sys
import numpy as np
from PIL import Image

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(os.path.dirname(HERE)))
import acmetal

FOLDER = os.path.normpath(os.path.join(HERE, '..', '..', '..', '..', 'target', 'aces', 'models', 'aircraft', 'gotha-g5'))
M = 'aircraft/gotha-g5/'
SIZE = 2048
OIL = (56, 56, 56)              # a film of oil is a dielectric: 0.04
OIL_GLOSS = 175                 # and smoother than the sand-cast metal under it
PIECES = [p['rect'] for p in json.load(open(os.path.join(HERE, 'engine-layout.json')))['pieces'] if p['part'] == 'crankcase']


def pick(xyz, uv):
    u, v = uv[..., 0].mean(1) * SIZE, (1 - uv[..., 1].mean(1)) * SIZE
    out = np.zeros(len(u), bool)
    for l, t, r, b in PIECES:
        out |= (u >= l) & (u < r) & (v >= t) & (v < b)
    return out


def linear(c):
    return (np.asarray(c, np.float32) / 255) ** 2.2


def main():
    rows = [(name, *acmetal.split(os.path.join(FOLDER, name + '.obj'), M + 'engine', M + 'engine-metal', pick))
            for name in ('wing-left', 'wing-right')]
    acmetal.shares(rows + [('both engines', np.concatenate([r[1] for r in rows]), np.concatenate([r[2] for r in rows]))])
    acmetal.material(FOLDER, 'engine', 'engine-metal', M)
    path = os.path.join(FOLDER, 'engine_spec.png')
    spec = np.array(Image.open(path).convert('RGBA'))
    lum = np.asarray(Image.open(os.path.join(FOLDER, 'engine.jpg')).convert('L')).astype(np.float32)
    metal, gloss = linear(acmetal.ENCODED['cast aluminium']), acmetal.GLOSS['cast aluminium']
    for l, t, r, b in PIECES:
        box = (slice(t, b), slice(l, r))
        rel = lum[box] / np.median(lum[box])
        clean = np.clip((rel - 0.55) / 0.35, 0, 1)
        clean = (clean * clean * (3 - 2 * clean))[..., None]         # 0 under oil and in the flange's shadow
        mixed = linear(OIL) + (metal - linear(OIL)) * clean
        spec[box][..., :3] = np.round(255 * mixed ** (1 / 2.2))
        spec[box][..., 3] = np.round(OIL_GLOSS + (gloss - OIL_GLOSS) * clean[..., 0])
    Image.fromarray(spec).save(path, optimize=True)


if __name__ == '__main__':
    main()
