#!/usr/bin/env python3
"""
Paints the source's V with a bird, one pilot's own marking, out of the SPAD VII's upscaled skin, so that the default
is a plain French machine and no livery's relief or shine keeps its ghost: build/aircraft/spad-s7/texture_plain.png,
which surfaces/spad-s7.py names as the skin's diffuse.

    plain.py

The marking's texels are found by their colours (its blue, yellow, white and black, none of them the camouflage's)
within the two boxes that liveries/spad-s7.py names, and filled from the paint about them. Run with Python's -I;
needs numpy, scipy, Pillow and OpenCV, and the sources (ACES_SOURCES).
"""
import os
import cv2
import numpy as np
from PIL import Image
from scipy import ndimage

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.normpath(os.path.join(HERE, '..', '..', '..', '..'))
SOURCE = os.path.join(os.environ.get('ACES_SOURCES', os.path.expanduser('~/Coding/aces-sources')), 'up', 'spad7_texture.png')
OUT = os.path.join(ROOT, 'build', 'aircraft', 'spad-s7', 'texture_plain.png')
# the marking's boxes, in texels of a 2048 sheet (liveries/spad-s7.py's OLD_V), with a margin
RED = (150.0, 34.0, 30.0)           # the cockades' red and blue, by the Le Bourget machine's tail
BLUE = (40.0, 70.0, 124.0)
BOXES = [(1200, 240, 1402, 404), (638, 564, 842, 734)]


def main():
    a = np.asarray(Image.open(SOURCE).convert('RGB')).copy()
    k = a.shape[0] // 2048
    f = a.astype(float)
    r, b = f[..., 0], f[..., 2]
    marked = (b > r + 6) | ((r - b > 95) & (r > 150)) | (f.min(-1) > 172) | (f.max(-1) < 46)
    mask = np.zeros(a.shape[:2], bool)
    for x0, y0, x1, y1 in BOXES:
        mask[y0 * k:y1 * k, x0 * k:x1 * k] = marked[y0 * k:y1 * k, x0 * k:x1 * k]
    mask = ndimage.binary_dilation(ndimage.binary_opening(mask, iterations=1), iterations=7 * k)
    small = cv2.inpaint(a, mask.astype(np.uint8) * 255, 12 * k, cv2.INPAINT_TELEA).astype(float)
    # the source's paint is flat colour: the fill needs no grain, only its edge softened
    smooth = np.stack([ndimage.gaussian_filter(small[..., c], 1.5 * k) for c in range(3)], -1)
    soft = ndimage.gaussian_filter(mask.astype(float), 2 * k)[..., None]
    out = f * (1 - soft) + smooth * soft
    # the cockades' and the rudder's red and blue: the source's are a washed pink and a pale teal with soft edges;
    # bourget-s254-tail.jpg shows a full red and a clear mid blue, hard-edged. Each takes its colour whole, by a
    # mask of its hue, keeping half of its own light and dark.
    r, g, b = out[..., 0], out[..., 1], out[..., 2]
    light = out.mean(-1)
    for hue, colour in (((r > 120) & (r - g > 40) & (r - b > 30), RED), ((b > r + 15) & (b > g), BLUE)):
        hue = ndimage.binary_closing(ndimage.binary_opening(hue, iterations=k), iterations=2 * k)
        out[hue] = np.array(colour) * (light[hue] / np.median(light[hue]))[:, None] ** 0.5
    os.makedirs(os.path.dirname(OUT), exist_ok=True)
    Image.fromarray(np.clip(out, 0, 255).round().astype(np.uint8)).save(OUT)
    print('%d texels of the marking painted out' % mask.sum())


if __name__ == '__main__':
    main()
