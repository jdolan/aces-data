#!/usr/bin/env python3
"""The Ansaldo SVA.5's cockpit, as the pilot sees it: a walnut instrument board and a clear windscreen.

    cockpit.py board [ACES_SOURCES]     before acsurfaces.py: writes sva5/up/panel_plain.png
    cockpit.py glass                    after the build: the shipped glass, clear

The package's board is a dark red burl with orange flames, which the engine's sun turns to red lacquer: here every
red texel of its sheet is walnut, a quiet brown that keeps a third of the sheet's own figure. The windscreen's and
the interior's glass wear the sheet's blue swatches, which the engine draws as a blue film over the pilot's view:
they keep their size and how far they are seen through, in a white that is barely cool (as aircraft/fokker-e3's).
Run with Python's -I; needs numpy and Pillow. A rerun writes the same bytes.
"""
import os, sys
import numpy as np
from PIL import Image

HERE = os.path.dirname(os.path.abspath(__file__))
FOLDER = os.path.normpath(os.path.join(HERE, '..', '..', '..', '..', 'target', 'aces', 'models', 'aircraft',
                                       'ansaldo-sva5'))
WALNUT = np.array((66.0, 44.0, 27.0))


def board(sources):
    src = os.path.join(sources, 'sva5/dl/x/Ansaldo-SVA5/Models/Interior/Panel/panel.png')
    a = np.asarray(Image.open(src).convert('RGB'), float)
    red = a[..., 0] > 2.0 * np.maximum(a[..., 1], 1)
    # the board's swatch is the picture's upper right quarter: all of it, the burl's few orange texels too
    h, w = red.shape
    red[:h // 2, w // 2:] = True
    tone = a.mean(2)
    tone = 1 + 0.33 * (tone / max(tone[red].mean(), 1) - 1)
    out = np.where(red[..., None], WALNUT[None, None] * np.clip(tone, 0.8, 1.15)[..., None], a)
    path = os.path.join(sources, 'sva5/up/panel_plain.png')
    Image.fromarray(np.clip(out, 0, 255).round().astype(np.uint8)).save(path)
    print('%s: %d texels to walnut' % (path, red.sum()))


def glass():
    for name in ('texture_glass', 'interior_glass'):
        path = os.path.join(FOLDER, name + '.png')
        a = np.array(Image.open(path).convert('RGBA'))
        a[..., :3] = (238, 242, 244)
        Image.fromarray(a).save(path, optimize=True)


if __name__ == '__main__':
    if sys.argv[1:2] == ['glass']:
        glass()
    else:
        board(os.path.expanduser(sys.argv[2] if len(sys.argv) > 2 else
                                 os.environ.get('ACES_SOURCES', '~/Coding/aces-sources')))
