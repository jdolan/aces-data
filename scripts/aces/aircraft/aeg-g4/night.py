#!/usr/bin/env python3
"""
Darkens the AEG G.IV's night finish, and turns it toward blue, in its clean skins. The source paints its lozenge and its nose a mid grey;
the survivor's are blue grey to black, its nose near black (Ottawa, AEG_GIV_57418_2011-10-08_Andre_Gerwing_
Collection_ID_000008.jpg from above, ..._000005.jpg from ahead). The markings' white keeps its strength.

    night.py

Run it after mgg8.py and nose.py, and before acsurfaces.py build. It works on a skin only while that skin's paint has
the source's hue: run again it changes nothing. Run with Python's -I; needs numpy and Pillow.
"""
import glob, os, sys
import numpy as np
from PIL import Image

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.normpath(os.path.join(HERE, '..', '..', '..', '..'))
sys.path.insert(0, os.path.join(ROOT, 'scripts', 'aces'))
import acmaterials as am
sys.path.insert(0, HERE)
import metals

CLEAN = os.path.join(ROOT, 'src', 'aces', 'aircraft', 'aeg-g4')
SHIPPED = os.path.join(ROOT, 'target', 'aces', 'models', 'aircraft', 'aeg-g4')
SKINS = ('fuselage', 'wings', 'tail')
DARK = 0.85                 # the paint's brightness, of the source's: the lozenge must still show at a distance
# and its hue: the survivor is blue black, navy on its fin and sides, where the source's greys lean brown
HUE = (0.90, 0.98, 1.12)
# The wings' rib tapes, where the source paints them: every 0.34 m from 0.17 m off the centre line (the surfaces
# recipe's RIBS). The source's are three texels of its paint, soft at this size; a crisp core laid over each, two
# centimetres wide, as the survivor's tapes are (Ottawa, AEG_GIV_57418_2011-10-08_Andre_Gerwing_Collection_ID_000008.jpg)
RIBS, TAPE, EDGE, PALER = (0.34, 0.17), 0.009, 0.004, 0.30
PAINT, WHITE = 90.0, 150.0  # a texel darker than the first is paint; one brighter than the second, a marking's white
BLUE = 1.3                  # a skin whose paint is bluer than this, blue over red at its middle, is done already


def tapes(size):
    """How much of a rib tape's core each texel of the wings' skin is, 0 to 1, by its place along the span."""
    faces = [f for path in sorted(glob.glob(os.path.join(SHIPPED, '*.obj'))) for f in metals.faces_of(path, 'wings')]
    pos, _ = metals.raster(size, [uv for _, uv in faces], [p for p, _ in faces])
    along = (np.abs(pos[..., metals.ACROSS]) - RIBS[1]) % RIBS[0]
    return np.clip((TAPE - np.minimum(along, RIBS[0] - along)) / EDGE, 0, 1)


def main():
    for skin in SKINS:
        image = np.array(Image.open(os.path.join(CLEAN, skin + '.jpg')).convert('RGB')).astype(float)
        value = image.mean(-1)
        paint = (value > 24) & (value < PAINT)          # not the markings' black, nor the atlas's empty black
        middle = np.median(value[paint])
        red, _, blue = np.median(image[paint], axis=0)
        if blue / red > BLUE:
            print('%s: dark already, %.0f at its middle' % (skin, middle))
            continue
        factor = DARK + (1 - DARK) * np.clip((value - PAINT) / (WHITE - PAINT), 0, 1)
        if skin == 'wings':
            image *= (1 + PALER * tapes(image.shape[0]) * paint)[..., None]
        out = Image.fromarray(np.clip(image * factor[..., None] * (1 + (np.array(HUE) - 1) * (factor[..., None] < 1)), 0, 255).round().astype(np.uint8))
        for folder in (CLEAN, SHIPPED):
            am.save_jpeg(out, os.path.join(folder, skin + '.jpg'))
        print('%s: darkened, from %.0f at its middle to %.0f' % (skin, middle, middle * DARK))


if __name__ == '__main__':
    main()
