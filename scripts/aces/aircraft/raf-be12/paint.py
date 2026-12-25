#!/usr/bin/env python3
"""
The B.E.12's skins as acsurfaces.py takes them, from the upscales (upscale.sh):

- the wings', with the fin in the khaki of the wings' upper surfaces. The source paints the fin a yellow olive that
  no other part wears, so that it reads as a part of another aircraft: each texel keeps its own light and dark, and
  takes the wings' colour;
- the cockpit's two, with their wood browner and a little darker. The source paints it a saturated orange, which the
  viewer's sun turns to the orange planks of a fruit crate: varnished spruce and ash are a honey brown.

    paint.py

Writes build/aircraft/raf-be12.paint/be12_wings.png, cockpit_1.png and cockpit_2.png (or under ACES_OUT), which
surfaces/raf-be12.py names as those skins' diffuse. Run with Python's -I; needs numpy and Pillow, and the sources (ACES_SOURCES).
"""
import os
import numpy as np
from PIL import Image

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.normpath(os.path.join(HERE, '..', '..', '..', '..'))
UP = os.path.join(os.path.expanduser(os.environ.get('ACES_SOURCES', '~/Coding/aces-sources')), 'raf-be12', 'up')
OUT = os.path.join(os.environ.get('ACES_OUT', os.path.join(ROOT, 'build', 'aircraft')), 'raf-be12.paint')
FIN = (1000, 560, 2000, 780)            # the fin's two sides on the sheet: left, top, right, bottom, of 2048
WING = (100, 1150, 900, 1350)           # a stretch of the lower wing's upper surface, plain khaki


def main():
    a = np.asarray(Image.open(os.path.join(UP, 'be12_wings.png')).convert('RGB'), float)
    scale = a.shape[0] / 2048.0
    l, t, r, b = [int(round(k * scale)) for k in FIN]
    wl, wt, wr, wb = [int(round(k * scale)) for k in WING]
    khaki = np.median(a[wt:wb, wl:wr].reshape(-1, 3), axis=0)
    fin = a[t:b, l:r]
    olive = (fin[..., 0] - fin[..., 2] > 25) & (fin[..., 1] - fin[..., 2] > 25)     # not the sheet's grey ground
    light = fin.mean(-1)
    tone = light / np.median(light[olive])
    fin[olive] = np.clip(khaki[None] * tone[olive][:, None], 0, 255)
    os.makedirs(OUT, exist_ok=True)
    Image.fromarray(a.round().astype(np.uint8)).save(os.path.join(OUT, 'be12_wings.png'))
    print('the fin: %d texels to %s' % (olive.sum(), khaki.round()))
    for name in ('cockpit_1', 'cockpit_2'):
        a = np.asarray(Image.open(os.path.join(UP, name + '.png')).convert('RGB'), float)
        r, g, b = a[..., 0], a[..., 1], a[..., 2]
        # how orange a texel is: 0 for a grey or a yellow straw, 1 for the wood's full orange
        orange = np.clip((r - b) / np.maximum(r, 1) * 1.6 - 0.35, 0, 1) * np.clip((r - g) / np.maximum(r, 1) * 5, 0, 1)
        grey = a.mean(-1, keepdims=True)
        brown = (grey + (a - grey) * 0.6) * (0.86, 0.92, 0.96)          # less saturated, its red taken down most
        a = a + (brown - a) * orange[..., None]
        Image.fromarray(np.clip(a, 0, 255).round().astype(np.uint8)).save(os.path.join(OUT, name + '.png'))
        print('%s: %.0f%% of it wood, browner' % (name, 100 * (orange > 0.5).mean()))


if __name__ == '__main__':
    main()
