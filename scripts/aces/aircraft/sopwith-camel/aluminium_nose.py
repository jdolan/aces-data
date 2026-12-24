#!/usr/bin/env python3
"""
Paints the Sopwith Camel's cowling and the metal panels about its nose as brushed aluminium, in its upscaled
side skin, where FlightGear paints them flat white. Run after upscale.sh, before acsurfaces.py.

    aluminium_nose.py

Run with Python's -I; needs numpy, scipy and Pillow. The upscale is kept beside as <name>.orig.png, from
which it is painted again.
"""
import os, shutil, sys
import numpy as np
from PIL import Image, ImageDraw
from scipy import ndimage

HERE = os.path.dirname(os.path.abspath(__file__))
SCRIPTS = os.path.dirname(os.path.dirname(HERE))
sys.path.insert(0, SCRIPTS)
sys.path.insert(0, os.path.join(SCRIPTS, 'surfaces'))
import acsurfaces

SKIN = os.path.join(os.environ.get('ACES_SOURCES', os.path.expanduser('~/Coding/aces-sources')), 'camel', 'up',
                    'camel_side.png')
# the metal about the nose, by the source's objects
METAL = ('cowl', 'fuselage-cover-plate-P', 'fuselage-cover-plate-S', 'engine-air-intake', 'fuselage-duct',
         'cartridge-chute', 'tank-fuel', 'fuselage')
NOSE = 500          # columns of the 2048 sheet that hold the nose's art
ALUMINIUM = np.array((150.0, 150.0, 146.0))


def mask(size):
    """The texels of the sheet, size square, that the nose's metal objects map."""
    recipe = acsurfaces.load_recipe(os.path.join(SCRIPTS, 'surfaces', 'sopwith-camel.py'))
    image = Image.new('L', (size, size), 0)
    draw = ImageDraw.Draw(image)
    for path, tris in acsurfaces.source_objects(recipe, 'camel_side.png').items():
        name = path.split('/')[-1]
        if name not in METAL or (name == 'fuselage' and '/nose/' not in path):
            continue
        for t in tris:
            draw.polygon([((u % 1.0) * size, (1.0 - v % 1.0) * size) for u, v in t], fill=255)
    return np.array(image) > 0


def main():
    orig = os.path.splitext(SKIN)[0] + '.orig.png'
    if not os.path.exists(orig):
        shutil.copyfile(SKIN, orig)
    a = np.array(Image.open(orig).convert('RGB'), float)
    size = a.shape[0]
    k = size // 2048
    white = (a.min(-1) > 205) & (a.max(-1) - a.min(-1) < 30)
    paint = ndimage.binary_dilation(mask(size), iterations=3 * k) & white
    paint[:, NOSE * k:] = False

    # brushed: fine streaks along, over broad soft unevenness; the source's own shading and lines kept
    rng = np.random.default_rng(1917)
    streaks = ndimage.gaussian_filter(rng.random(a.shape[:2]), (0.6 * k, 7 * k))
    streaks = (streaks - streaks.mean()) / streaks.std()
    broad = ndimage.gaussian_filter(rng.random(a.shape[:2]), 40 * k)
    broad = (broad - broad.mean()) / broad.std()
    shade = np.clip(a.mean(-1) / 250.0, 0.8, 1.04)
    metal = ALUMINIUM[None, None] * (shade * (1 + 0.022 * streaks + 0.04 * broad))[..., None]
    a[paint] = np.clip(metal[paint], 0, 255)
    Image.fromarray(a.round().astype(np.uint8)).save(SKIN)
    print('painted %d texels of the nose aluminium' % paint.sum())


if __name__ == '__main__':
    main()
