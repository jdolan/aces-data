#!/usr/bin/env python3
"""
Darns the AEG G.IV's nose cap, in its shipped skin. The source maps four small faces on each shoulder of the cap to
a chart of their own, some eighty texels: too few for acdetail.py's paint, so each shows as a flat grey diamond on
the cap, where the survivor's nose is one even shell (Ottawa,
AEG_GIV_57418_2011-10-08_Andre_Gerwing_Collection_ID_000005.jpg).

    darn.py

Run it after acdetail.py build, since it mends what that paints. Each texel of such a chart, and of the edge bled
around it, takes the colour, normal and shine of the texel nearest it on the model that lies well inside a full
chart. A chart that matches its neighbours already is left: run again it changes nothing.
Run with Python's -I; needs numpy, scipy and Pillow.
"""
import os, sys
import numpy as np
from PIL import Image, ImageDraw
from scipy import ndimage
from scipy.spatial import cKDTree

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import metals, nose
import acmaterials as am

SMALL = 200                 # a chart of the cap with fewer texels than this is one of the diamonds
BLEED, INSIDE = 3, 3        # its bled edge, and how far inside a full chart a texel is copied from, in texels
REACH = 0.15                # copied from no farther than this on the model, in metres
OFF = 3.0                   # a diamond whose texels are, on average, this near what they would be given is mended


def mask_of(chart, size):
    mask = Image.new('1', (size, size))
    draw = ImageDraw.Draw(mask)
    for _, uv in chart:
        draw.polygon([(u * size, (1 - t) * size) for u, t in uv], fill=1, outline=1)
    return np.array(mask)


def main():
    maps = {name: os.path.join(nose.SHIPPED, 'fuselage' + name) for name in ('.jpg', '_norm.jpg', '_spec.png')}
    images = {name: np.array(Image.open(path)) for name, path in maps.items()}
    size = images['.jpg'].shape[0]
    charts = nose.charts()
    masks = [mask_of(chart, size) for chart in charts]
    small = [i for i, chart in enumerate(charts) if masks[i].sum() < SMALL
             and np.concatenate([p for p, _ in chart])[:, 0].mean() > nose.CAP]
    if not small:
        sys.exit('darn.py: found no small chart on the nose cap')
    full = [i for i in range(len(charts)) if masks[i].sum() >= SMALL]
    covered = np.any(masks, axis=0)
    inside = ndimage.binary_erosion(np.any([masks[i] for i in full], axis=0), iterations=INSIDE)
    pos, _ = metals.raster(size, [uv for i in full for _, uv in charts[i]], [p for i in full for p, _ in charts[i]])
    rows, cols = np.nonzero(inside)
    middle = np.mean([p.mean(0) for i in small for p, _ in charts[i]], axis=0)
    near = np.linalg.norm(pos[rows, cols] - middle * [1, 1, 0], axis=1) < 1.0   # either shoulder
    rows, cols = rows[near], cols[near]
    tree = cKDTree(pos[rows, cols])
    mended = 0
    for i in small:
        here, _ = metals.raster(size, [uv for _, uv in charts[i]], [p for p, _ in charts[i]])
        target = ndimage.binary_dilation(masks[i], iterations=BLEED) & (masks[i] | ~covered)
        r, c = np.nonzero(target)
        distance, k = tree.query(here[r, c])
        if distance.max() > REACH:
            sys.exit('darn.py: a small chart of the cap lies %.2f m from any full one' % distance.max())
        diffuse = images['.jpg']
        if np.abs(diffuse[r, c].astype(float) - diffuse[rows[k], cols[k]]).mean() < OFF:
            continue
        for image in images.values():
            image[r, c] = image[rows[k], cols[k]]
        mended += 1
    if mended:
        for name, path in maps.items():
            if name.endswith('.png'):
                Image.fromarray(images[name]).save(path)
            else:
                am.save_jpeg(Image.fromarray(images[name]), path)
    print('%d of the nose cap\'s %d small charts darned' % (mended, len(small)))


if __name__ == '__main__':
    main()
