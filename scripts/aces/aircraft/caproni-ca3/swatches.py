#!/usr/bin/env python3
"""
Paints the Caproni Ca.3's engines and its instrument board again (its cockpits' faces finishes.py takes to woods and steel). Each of their sheets is a few swatches, each one
material: the metals of the Isotta Fraschini V.4B, blotched with rust that read as camouflage on a crankcase and as
white noise on the pale ones; and the cockpits' woods, cloth and steel, the walls planks with black gashes, the
gunners' rails near white and the gun rings one flat black. Every swatch keeps its place, so no face moves, and takes
one plain material: far darker than it looks, since the sun is strong, with broad faint clouding. The metals have no
relief, as their faces lie each their own way on them; the woods a fine grain along the sheet, as the old ones had.
Each .mat keeps the values that Jay saved from the viewer.

    swatches.py

Every texel is computed. Run it after acsurfaces.py and acdetail.py, which would paint the blotches back. Run with
Python's -I; needs numpy, scipy and Pillow. Run it again and the same files are written.
"""
import os, sys
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(os.path.dirname(HERE)))
from acmaps import noise, write_material

FOLDER = os.path.normpath(os.path.join(HERE, '..', '..', '..', '..', 'target', 'aces', 'models', 'aircraft', 'caproni-ca3'))
M = 'aircraft/caproni-ca3/'
# Each sheet: its size, the finish that Jay saved (roughness and specularity), and its swatches. A swatch: its
# left, top, right and bottom as fractions of the sheet, its colour, its specular colour and gloss, and its grain.
# What each sheet's shine is multiplied by, with the exponent that its gloss gives, to make its specularmap's reflectance.
GAIN = {'engine': 1.0, 'panel': 2.0}
SHEETS = {
    'engine': ((2048, 2048), (2.5, 3.0), (
        ('crankcase, cast aluminium', (0.0, 0.0, 0.5, 0.245), (120, 123, 126), 46, 95, 0),
        ('cylinders, black enamel', (0.0, 0.245, 0.5, 0.475), (66, 66, 68), 40, 120, 0),
        ('steel', (0.0, 0.475, 0.5, 0.73), (86, 88, 91), 44, 110, 0),
        ('hoses and leads, dark red rubber', (0.0, 0.73, 1.0, 1.0), (38, 20, 18), 16, 60, 0),
        ('black iron', (0.5, 0.0, 1.0, 0.475), (58, 58, 60), 34, 100, 0),
        ('copper pipes', (0.5, 0.475, 1.0, 0.605), (104, 58, 34), 60, 120, 0),
        ('covers, aluminium', (0.5, 0.605, 1.0, 0.87), (96, 98, 99), 50, 100, 0),
    )),
    'panel': ((1024, 1024), (2.5, 1.5), (
        ('frames, spruce', (0.0, 0.0, 0.5, 0.5), (128, 92, 52), 12, 90, 1),
        ('the board, walnut', (0.5, 0.0, 1.0, 0.5), (88, 58, 36), 12, 90, 1),
        ('steel', (0.0, 0.5, 0.5, 1.0), (44, 46, 48), 22, 105, 0),
        ('levers, painted steel', (0.5, 0.5, 1.0, 1.0), (56, 58, 58), 20, 95, 0),
    )),
}


def sheet(name):
    (w, h), finish, swatches = SHEETS[name]
    cloud = noise((h, w), 60, 1916).astype(np.float32)
    fine = noise((h, w), 6, 1917).astype(np.float32)
    grain = noise((h, w), (1.2, 70), 1918).astype(np.float32)     # along the sheet, as the old woods' ran
    colour = np.zeros((h, w, 3), np.float32)
    shine, gloss, height = (np.zeros((h, w), np.float32) for _ in range(3))
    for label, (l, t, r, b), rgb, s, g, wood in swatches:           # the later ones lie over the earlier
        area = (slice(int(t * h), int(b * h)), slice(int(l * w), int(r * w)))
        tone = 1 + 0.05 * cloud[area] + 0.02 * fine[area] + wood * 0.06 * grain[area]
        colour[area] = np.array(rgb, np.float32)[None, None] * tone[..., None]
        shine[area] = s * (1 + 0.04 * cloud[area])
        gloss[area] = g
        height[area] = wood * 0.12 * grain[area]
    stale = os.path.join(FOLDER, name + '_spec.jpg')              # the conversion's, which the .png replaces
    if os.path.exists(stale):
        os.remove(stale)
    shine = np.round(shine / 2) * 2 * GAIN[name] * (8 / ((1 + finish[1] * gloss / 255) ** 4 + 2)) ** (1 / 2.2)
    write_material(FOLDER, M, name, colour, height, np.dstack((shine,) * 3), gloss, finish)
    with open(os.path.join(FOLDER, name + '.mat'), 'w') as f:
        f.write('{\n\tdiffusemap %s%s\n\troughness %g\n\tspecularity %g\n\tnormalmap %s%s_norm\n'
                '\tspecularmap %s%s_spec\n}\n' % ((M, name) + finish + (M, name, M, name)))


def main():
    for name in SHEETS:
        sheet(name)
    print('the engines and the cockpits are painted')


if __name__ == '__main__':
    main()
