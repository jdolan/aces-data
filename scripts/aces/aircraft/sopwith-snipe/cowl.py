#!/usr/bin/env python3
"""
Paints the Sopwith Snipe's cowl and forward panels light grey, and darkens its cockpit's wood, in its clean skins. The maker's palette gives the sheet
metal almost the aluminium dope's own tone, and in the game the nose reads as one white with the fabric. On the
Smithsonian's E8082 and the airworthy F2367 the cowl, the panels behind it and the struts are one light grey paint
(photos/sopwith-snipe/nasm-10192.jpg, f2367-wb-1.jpg).

    cowl.py

Run it after mgg8.py and before acsurfaces.py build. It changes only the pale grey texels of the band of the
fuselage's skin that holds the sheet metal, and only while that band is still pale: run again it changes nothing.
Run with Python's -I; needs numpy and Pillow.
"""
import json, os, sys
import numpy as np
from PIL import Image

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.normpath(os.path.join(HERE, '..', '..', '..', '..'))
sys.path.insert(0, os.path.join(ROOT, 'scripts', 'aces'))
import acmaterials as am

CLEAN = os.path.join(ROOT, 'src', 'aces', 'aircraft', 'sopwith-snipe')
SHIPPED = os.path.join(ROOT, 'target', 'aces', 'models', 'aircraft', 'sopwith-snipe')
GREY = (126.0, 131.0, 137.0)        # darker than the paint looks: the sun is strong
PALE = 150.0                        # the maker's sheet metal is paler than this
WOOD = (104.0, 72.0, 38.0)          # the cockpit's wood, varnished
ORANGE = 130.0                      # the maker's is redder than this


def main():
    x0, y0, x1, y1 = json.load(open(os.path.join(CLEAN, 'atlas.json')))['fuselage']['metal']
    image = np.array(Image.open(os.path.join(CLEAN, 'fuselage.jpg')).convert('RGB')).astype(float)
    band = image[y0:y1, x0:x1]
    metal = (np.ptp(band, axis=-1) < 14) & (band.mean(-1) > 90)         # grey, and no marking or louvre's shadow
    done = 0
    if np.median(band[metal].mean(-1)) > PALE:
        tone = band[metal].mean(-1, keepdims=True) / np.median(band[metal].mean(-1))
        band[metal] = np.array(GREY) * tone                             # the maker's panel lines and shading, kept
        out = Image.fromarray(np.clip(image, 0, 255).round().astype(np.uint8))
        for folder in (CLEAN, SHIPPED):
            am.save_jpeg(out, os.path.join(folder, 'fuselage.jpg'))
        done = int(metal.sum())
    print('%d texels of the cowl and panels painted grey' % done)
    # the cockpit's wood, which the palette gives a bright orange: varnished spruce and ply, far darker in the sun
    x0, y0, x1, y1 = json.load(open(os.path.join(CLEAN, 'atlas.json')))['fittings']['interior']
    image = np.array(Image.open(os.path.join(CLEAN, 'fittings.jpg')).convert('RGB')).astype(float)
    band = image[y0:y1, x0:x1]
    wood = (band[..., 0] > band[..., 2] + 40) & (band[..., 0] > 100)
    done = 0
    if wood.any() and np.median(band[wood][:, 0]) > ORANGE:
        band[wood] *= np.array(WOOD) / np.median(band[wood], axis=0)
        out = Image.fromarray(np.clip(image, 0, 255).round().astype(np.uint8))
        for folder in (CLEAN, SHIPPED):
            am.save_jpeg(out, os.path.join(folder, 'fittings.jpg'))
        done = int(wood.sum())
    print('%d texels of the cockpit\'s wood darkened' % done)


if __name__ == '__main__':
    main()
