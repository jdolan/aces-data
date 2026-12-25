#!/usr/bin/env python3
"""
Paints the Rumpler C.IV's struts, wires and ring pale-grey texels in dark olive-grey paint, in its clean skin. The
source's palette gives them #abb5bf, which in the sun reads as white; the Deutsches Museum's C.IV has them in a dull
grey-green. Run it after mgg8.py, before acsurfaces.py build. It changes only the pale texels of the skin's strut band,
and only while they are a twentieth of it or more: run again it changes nothing. The AEG's struts.py, for another palette.

    struts.py          Run with Python's -I; needs numpy and Pillow.
"""
import json, os, sys
import numpy as np
from PIL import Image

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.normpath(os.path.join(HERE, '..', '..', '..', '..'))
sys.path.insert(0, os.path.join(ROOT, 'scripts', 'aces'))
import acmaterials as am

CLEAN = os.path.join(ROOT, 'src', 'aces', 'aircraft', 'rumpler-c4')
SHIPPED = os.path.join(ROOT, 'target', 'aces', 'models', 'aircraft', 'rumpler-c4')
PALE = 120.0                                            # a texel brighter than this, in the strut band, is the pale grey
PAINT = (74.0, 78.0, 66.0)                              # far darker than the paint looks: the sun is strong
PALE_MEAN = 172.0                                       # the palette's #abb5bf, its mean


def main():
    x0, y0, x1, y1 = json.load(open(os.path.join(CLEAN, 'atlas.json')))['fittings']['strut']
    image = np.array(Image.open(os.path.join(CLEAN, 'fittings.jpg')).convert('RGB')).astype(float)
    band = image[y0:y1, x0:x1]
    pale = band.mean(-1) > PALE
    n = int(pale.sum())
    if pale.mean() > 0.05:
        tone = np.clip(band[pale].mean(-1, keepdims=True) / PALE_MEAN, 0.6, 1.25)    # the conversion's mottle, kept
        band[pale] = np.array(PAINT) * tone
        out = Image.fromarray(np.clip(image, 0, 255).round().astype(np.uint8))
        for folder in (CLEAN, SHIPPED):
            am.save_jpeg(out, os.path.join(folder, 'fittings.jpg'))
    print('%d texels of the struts painted' % (n if pale.mean() > 0.05 else 0))


if __name__ == '__main__':
    main()
