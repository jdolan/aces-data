#!/usr/bin/env python3
"""
Paints the stock and grip of the Albatros C.III's Parabellum in walnut. The source drew them black, with the shine of
their varnish as flesh pink.

    stock.py

Run with Python's -I; needs numpy, scipy and Pillow. Run it again and nothing moves.
"""
import os, sys
import numpy as np
from PIL import Image
from scipy import ndimage

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(os.path.dirname(HERE)))
from acmaps import noise

FOLDER = os.path.join(HERE, '..', '..', '..', '..', 'target', 'aces', 'models', 'aircraft', 'albatros-c3')
# the two sides of the stock and its grip, on the sheet
BOXES = ((0.072, 0.040, 0.418, 0.211), (0.333, 0.144, 0.418, 0.267),
         (0.483, 0.353, 0.829, 0.507), (0.483, 0.283, 0.559, 0.400))


def main():
    path = os.path.join(FOLDER, 'parabellum.jpg')
    colour = np.array(Image.open(path).convert('RGB'))
    h, w = colour.shape[:2]
    mask = np.zeros((h, w), bool)
    for x0, y0, x1, y1 in BOXES:
        box = (slice(int(y0 * h), int(y1 * h)), slice(int(x0 * w), int(x1 * w)))
        mask[box] = ndimage.binary_opening(colour[box].max(2) >= 9, iterations=4)    # the sheet about it is black
    r, g = colour[..., 0].astype(int), colour[..., 1].astype(int)
    if ((r > 130) & (r > 1.35 * g) & mask).mean() < 0.002:
        print('the stock is walnut already')
        return
    grain, fine = noise((h, w), (2.5, 70), 1927), noise((h, w), (1.0, 14), 1928)
    broad = noise((h, w), 40, 1929)
    wood = np.array((66.0, 40.0, 22.0)) * (1 + 0.16 * grain + 0.07 * fine + 0.08 * broad)[..., None]
    wood *= (0.7 + 0.3 * np.clip(ndimage.distance_transform_edt(mask) / 14.0, 0, 1))[..., None]    # rounded edges
    colour[mask] = np.clip(wood, 0, 255).round()[mask]
    Image.fromarray(colour).save(path, quality=92)

    path = os.path.join(FOLDER, 'parabellum_spec.png')
    shine = np.array(Image.open(path).convert('RGBA'))
    shine[mask, :3] = np.clip(46 * (1 + 0.1 * grain + 0.08 * fine), 0, 255).round()[mask, None]
    shine[mask, 3] = 200
    Image.fromarray(shine).save(path, optimize=True)

    path = os.path.join(FOLDER, 'parabellum_norm.jpg')
    normal = np.array(Image.open(path).convert('RGB'))
    height = 0.15 * fine
    dx = (np.roll(height, -1, 1) - np.roll(height, 1, 1)) * 0.5
    dy = (np.roll(height, -1, 0) - np.roll(height, 1, 0)) * 0.5
    n = np.dstack((-dx, dy, np.ones((h, w))))
    n /= np.linalg.norm(n, axis=2)[..., None]
    normal[mask] = ((n * 0.5 + 0.5) * 255).round()[mask]
    Image.fromarray(normal).save(path, quality=92)
    print('%d texels to walnut' % mask.sum())


if __name__ == '__main__':
    main()
