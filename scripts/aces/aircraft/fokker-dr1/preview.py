#!/usr/bin/env python3
"""
Paints the Fokker Dr.I's liveries over its clean skin as acdetail.py will, without the weathering: seconds, where
a build takes minutes and a turn in the queue. Look at the picture before you build.

    cd scripts/aces && python3 -I -B aircraft/fokker-dr1/preview.py OUT_FOLDER factory [richthofen ...]

Writes OUT_FOLDER/prev-<livery>.png. What it cannot show: the weathering's layers, and what a `regions` rectangle
of the detail recipe does to the places (a marking that tests P['y'] vanished in the build, not here).
"""
import os, sys
import numpy as np
from PIL import Image

sys.path.insert(0, '.')
import acsurfaces as S, aclivery as L

out_folder, names = sys.argv[1], sys.argv[2:]
surfaces = S.load_recipe('surfaces/fokker-dr1.py')
recipe = S.load_recipe('liveries/fokker-dr1.py')
folder = os.path.normpath('../../target/aces/models/aircraft/fokker-dr1')
image = Image.open('../../src/aces/aircraft/fokker-dr1/dr1.jpg').convert('RGB')
w, h = image.size
rgb = np.asarray(image, np.float32) / 255
painter = L.Painter('fokker-dr1', surfaces, 'dr1', folder, w, h)
for name in names:
    out = painter.apply(rgb, recipe.LIVERIES[name]['dr1'])
    Image.fromarray(np.round(out * 255).astype(np.uint8)).save(os.path.join(out_folder, 'prev-%s.png' % name))
