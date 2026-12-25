#!/usr/bin/env python3
"""
Carries the headrest fairing's dope past its two spine edges. The build leaves the texels that lie on an edge in the
sheet's mustard, and acbleed.py, which takes them for the face's own, carried that outward in saw teeth: fine yellow
stripes down the fairing. No face draws the texels beyond either edge, so each takes the colour that lies three texels
inside, straight across the edge. Run after acbleed.py; run again it changes nothing that shows.

Run with Python's -I; needs numpy and Pillow.
"""
import glob, os, sys
import numpy as np
from PIL import Image

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, '..', '..'))
import acmaterials as am

FOLDER = os.path.normpath(os.path.join(HERE, '..', '..', '..', '..', 'target', 'aces', 'models', 'aircraft', 'raf-se5a'))
# each spine edge, from the fairing's tail to its head, and a point of its face, in texture coordinates
SPINES = (((0.288, 0.739), (0.400, 0.772), (0.400, 0.750)),
          ((0.585, 0.925), (0.474, 0.958), (0.474, 0.940)))
IN, OUT, FROM = 1.5, 10, 3      # texels: how far inside and outside the edge are filled, and whence


def band(spine, size):
    """The texels beside a spine edge, and for each the texel that it takes, as rows and columns."""
    a, b, inward = (np.array((u * size, (1 - v) * size)) for u, v in spine)
    along = b - a
    length = np.linalg.norm(along)
    along /= length
    out = np.array((-along[1], along[0]))
    if out @ (inward - a) > 0:
        out = -out
    row, column = np.mgrid[0:size, 0:size]
    at = np.stack((column + 0.5 - a[0], row + 0.5 - a[1]), -1)
    t, d = at @ along, at @ out
    k = size / 2048
    mine = (t >= 0) & (t <= length) & (d >= -IN * k) & (d <= OUT * k)
    source = a + t[mine][:, None] * along - FROM * k * out
    return np.nonzero(mine), (source[:, 1].astype(int), source[:, 0].astype(int))


def main():
    named = lambda *tails: sorted(p for tail in tails for p in glob.glob(os.path.join(FOLDER, 'texture' + tail)))
    paths = named('.jpg', '-*.jpg', '_spec.png', '-*_spec.png', '_norm.jpg')
    size = Image.open(paths[0]).width
    bands = [band(spine, size) for spine in SPINES]
    for path in paths:
        image = Image.open(path)
        a = np.array(image)
        if a.shape[0] != size:
            continue
        was = a.copy()
        for mine, source in bands:
            a[mine] = was[source]
        if path.endswith('.jpg'):
            am.save_jpeg(Image.fromarray(a), path)
        else:
            Image.fromarray(a, image.mode).save(path, optimize=True)
    print('the headrest fairing\'s spine edges carried out in %d files' % len(paths))


if __name__ == '__main__':
    main()
