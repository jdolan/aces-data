#!/usr/bin/env python3
"""
Paints the Gotha G.V's two Mercedes D.IVa engines again. Their sheet (engine.jpg) is seven swatches of flat colour,
each one part of the engine, and each was blotched with brown like a cow: cream, ochre, white and orange blobs on
black cylinders. Every swatch keeps its place, so no face moves, and takes the metal or the paint that the engine
wore: black enamel on the cylinders' jackets and heads, cast aluminium on the crankcase, steel on the camshaft's
housing and the rocker gear, a dull copper on the pipes. All far darker than they look in a photograph, since the
sun is strong, and near neutral, since a dark metal that is a little blue reads navy in shade.

    engine.py

Every texel is computed. Run it after acsurfaces.py and acdetail.py, which would paint the blotches back. Run with
Python's -I; needs numpy, scipy and Pillow. Run it again and the same files are written. The .mat keeps the values
that Jay saved from the viewer.
"""
import os, sys
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(os.path.dirname(HERE)))
from acmaps import noise, write_material

FOLDER = os.path.normpath(os.path.join(HERE, '..', '..', '..', '..', 'target', 'aces', 'models', 'aircraft', 'gotha-g5'))
M = 'aircraft/gotha-g5/'
NAME = 'engine'
SIZE = 2048
FINISH = (3.0, 1.0, 3.0)        # roughness, hardness, specularity, as engine.mat had them

# A swatch: what wears it, its left, top, right and bottom as fractions of the sheet, its colour, its specular
# colour and gloss, how far its fine grain and its oil darken it, and its relief. The later lie over the earlier.
SWATCHES = (
    ('cylinder heads and the bar along them, black enamel (was red brown)',
     (0.0, 0.7305, 1.0, 1.0), (40, 40, 41), 42, 120, 0.015, 0.05, 0.0),
    ('crankcase and sump, cast aluminium (was cream)',
     (0.0, 0.0, 0.5, 0.2441), (128, 124, 110), 44, 85, 0.035, 0.06, 0.06),
    ('cylinder barrels, black enamel (was ochre)',
     (0.0, 0.2441, 0.5, 0.4746), (40, 40, 41), 42, 120, 0.015, 0.05, 0.0),
    ('camshaft housing, its bearings and caps, black enamel as the photographs show (was grey)',
     (0.0, 0.4746, 0.5, 0.7305), (30, 30, 32), 52, 100, 0.02, 0.05, 0.03),
    ('blocks and the body beneath, black iron (was black)',
     (0.5, 0.0, 1.0, 0.4746), (38, 38, 39), 34, 95, 0.02, 0.04, 0.03),
    ('pipes and rods, black enamelled tube as the photographs show (was orange)',
     (0.5, 0.4746, 1.0, 0.605), (40, 39, 38), 54, 110, 0.02, 0.06, 0.0),
    ('rocker gear, stubs and spheres, steel (was white)',
     (0.5, 0.605, 1.0, 0.855), (86, 78, 68), 64, 125, 0.02, 0.05, 0.0),
)


def paint():
    h = w = SIZE
    cloud = noise((h, w), 70, 1917).astype(np.float32)          # broad and faint: dust and handling
    oil = np.clip(noise((h, w), 28, 1918), 0.6, None).astype(np.float32) - 0.6     # a few soft darker stains
    fine = noise((h, w), 2.5, 1919).astype(np.float32)          # the casting's grain, the paint's dust
    colour = np.zeros((h, w, 3), np.float32)
    shine, gloss, height = (np.zeros((h, w), np.float32) for _ in range(3))
    for label, (l, t, r, b), rgb, s, g, grain, stain, relief in SWATCHES:
        area = (slice(int(round(t * h)), int(round(b * h))), slice(int(round(l * w)), int(round(r * w))))
        tone = 1 + 0.015 * cloud[area] + grain * fine[area] - stain * oil[area]
        colour[area] = np.array(rgb, np.float32)[None, None] * tone[..., None]
        shine[area] = s * (1 + 0.04 * cloud[area] + 0.10 * oil[area])      # oil shines a little
        gloss[area] = g
        height[area] = relief * fine[area]
    stale = os.path.join(FOLDER, NAME + '_spec.jpg')
    if os.path.exists(stale):
        os.remove(stale)
    write_material(FOLDER, M, NAME, colour, height, np.dstack((np.round(shine / 2) * 2,) * 3), gloss, FINISH)
    with open(os.path.join(FOLDER, NAME + '.mat'), 'w') as f:
        f.write('{\n\tdiffusemap %s%s\n\troughness %g\n\thardness %g\n\tspecularity %g\n\tnormalmap %s%s_norm\n'
                '\tspecularmap %s%s_spec\n}\n' % ((M, NAME) + FINISH + (M, NAME, M, NAME)))


def main():
    if len(sys.argv) > 1:
        sys.exit('engine.py takes no argument: no face moves, so there is no --obj step')
    paint()
    print('the engines are painted')


if __name__ == '__main__':
    main()
