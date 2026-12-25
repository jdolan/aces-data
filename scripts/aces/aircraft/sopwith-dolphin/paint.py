#!/usr/bin/env python3
"""
Repaints the Sopwith Dolphin's nose and forward fuselage, in its clean skin. The source paints the engine's panels,
the decking about the cockpit and the fuselage's sides under it one pale grey, mottled brown: in the game they are
chalk white, stained, from the airscrew to behind the pilot. The RAF Museum's C3988 has them in a smooth light grey
paint (photos/sopwith-dolphin/hendon-nose-detail.jpg, hendon-front-fuselage-detail.jpg): they take that grey, as
the engine's cover has (finishes.py), with no mottle; the source's panel lines, rivets and lacing, which are far
darker than its mottle, are kept.

    paint.py

Run it after mgg8.py and before acsurfaces.py build. It changes only texels of that pale grey, which are neither
the underside's cream nor the markings' white: run again it changes nothing. Run with Python's -I; needs numpy,
scipy and Pillow.
"""
import os, sys
import numpy as np
from PIL import Image
from scipy import ndimage

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.normpath(os.path.join(HERE, '..', '..', '..', '..'))
sys.path.insert(0, os.path.join(ROOT, 'scripts', 'aces'))
import acmaterials as am
from acmaps import noise

CLEAN = os.path.join(ROOT, 'src', 'aces', 'aircraft', 'sopwith-dolphin')
SHIPPED = os.path.join(ROOT, 'target', 'aces', 'models', 'aircraft', 'sopwith-dolphin')
GREY = (84.0, 88.0, 88.0)       # the nose's paint, as finishes.py's cowl: far darker than it looks, the sun is strong
LINE = 0.86                     # a texel this much darker than the paint about it is a line, a rivet or a lace


def main():
    image = np.array(Image.open(os.path.join(CLEAN, 'fuselage.jpg')).convert('RGB')).astype(float)
    mean = image.mean(-1)
    pale = (np.abs(image[..., 0] - image[..., 2]) < 9) & (mean > 120) & (mean < 216)
    if pale.mean() < 0.01:
        print('the nose is painted already')
        return
    # the paint about each texel, among the pale ones alone
    weight = ndimage.gaussian_filter(pale.astype(float), 10)
    about = ndimage.gaussian_filter(np.where(pale, mean, 0.0), 10) / np.maximum(weight, 1e-6)
    lines = np.clip(mean / np.maximum(about, 1.0), 0.45, 1.0)
    lines = np.where(lines < LINE, lines, 1.0)
    cloud = 1 + 0.035 * noise(mean.shape, 40, 1918) + 0.012 * noise(mean.shape, 5, 1919)
    image[pale] = (np.array(GREY) * (lines * cloud)[..., None])[pale]
    out = Image.fromarray(np.clip(image, 0, 255).round().astype(np.uint8))
    am.save_jpeg(out, os.path.join(CLEAN, 'fuselage.jpg'))
    print('%d texels of the nose and decking painted grey' % pale.sum())


if __name__ == '__main__':
    main()
