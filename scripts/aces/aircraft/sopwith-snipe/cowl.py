#!/usr/bin/env python3
"""
Tones the Sopwith Snipe's cowl and forward panels down to bare aluminium, and darkens its cockpit's wood, in its
clean skins. The maker's palette gives the sheet metal almost the aluminium dope's own tone, and in the game the nose
reads as one white with the fabric. The RAF Museum's E6655, which ours is, has a cowl and panels of bare brushed
aluminium, satin and a shade darker than the doped fabric behind them (photos/sopwith-snipe/hendon-detail-a.jpg,
hendon-2025.jpg); acdetail.py takes a grey this pale on sheet metal for aluminium, and gives it the metal's shine.

    cowl.py

Run it after mgg8.py and before acsurfaces.py build. It changes only the pale grey texels of the band of the
fuselage's skin that holds the sheet metal, and only while that band is still pale: run again it changes nothing.
Run with Python's -I; needs numpy and Pillow.
"""
import json, os, sys
import numpy as np
from PIL import Image
from scipy import ndimage

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.normpath(os.path.join(HERE, '..', '..', '..', '..'))
sys.path.insert(0, os.path.join(ROOT, 'scripts', 'aces'))
import acmaterials as am

CLEAN = os.path.join(ROOT, 'src', 'aces', 'aircraft', 'sopwith-snipe')
SHIPPED = os.path.join(ROOT, 'target', 'aces', 'models', 'aircraft', 'sopwith-snipe')
GREY = (134.0, 136.0, 139.0)        # darker than the metal looks: the sun is strong
LINES = 0.35                        # how much of their darkness the fabric's drawn lines keep
PALE = 150.0                        # the maker's sheet metal is paler than this
WOOD = (104.0, 72.0, 38.0)          # the cockpit's wood, varnished
ORANGE = 130.0                      # the maker's is redder than this


def main():
    atlas = json.load(open(os.path.join(CLEAN, 'atlas.json')))['fuselage']
    x0, y0, x1, y1 = atlas['metal']
    image = np.array(Image.open(os.path.join(CLEAN, 'fuselage.jpg')).convert('RGB')).astype(float)
    band = image[y0:y1, x0:x1]
    metal = (np.ptp(band, axis=-1) < 14) & (band.mean(-1) > 90)         # grey, and no marking or louvre's shadow
    done = 0
    if np.median(band[metal].mean(-1)) > PALE:
        tone = band[metal].mean(-1, keepdims=True) / np.median(band[metal].mean(-1))
        band[metal] = np.array(GREY) * tone                             # the maker's panel lines and shading, kept
        # the fabric's frames, stringers and lacing, which the maker drew as a dark grid: on E6655 they are soft
        # ridges in the dope (hendon-f2.jpg), so they keep a third of their darkness; the markings are left alone
        fx0, fy0, fx1, fy1 = atlas['fabric']
        cloth = image[fy0:fy1, fx0:fx1]
        light = cloth.mean(-1)
        marking = ndimage.binary_dilation((np.ptp(cloth, axis=-1) > 24) | (light < 60), iterations=4)
        around = ndimage.median_filter(light, 31)
        line = ~marking & (light < around - 6)
        cloth[line] += ((around - light) * (1 - LINES))[line][:, None]
        out = Image.fromarray(np.clip(image, 0, 255).round().astype(np.uint8))
        for folder in (CLEAN, SHIPPED):
            am.save_jpeg(out, os.path.join(folder, 'fuselage.jpg'))
        done = int(metal.sum())
    print('%d texels of the cowl and panels toned to bare aluminium' % done)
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
