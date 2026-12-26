#!/usr/bin/env python3
"""
Gives the SVA.5's flat maps their relief (Jay, 25 December: its normal maps had next to none): the plywood its
joints, pins and grain, where plywood.py draws them, the pale aluminium under the nose and the tail and the cowl's
sheet their waves, seams and rivets, and the cockpit and the airscrew what their pictures draw. Only texels whose
maps are flat take it, so the wings' ribs stay, and a second run changes nothing.

    relief.py

Run with Python's -I after acdetail.py build, which writes these maps afresh; needs numpy, scipy, Pillow and OpenCV,
and the sources (ACES_SOURCES), as plywood.py does.
"""
import os, sys
import numpy as np
from PIL import Image
from scipy import ndimage

HERE = os.path.dirname(os.path.abspath(__file__))
SCRIPTS = os.path.dirname(os.path.dirname(HERE))
sys.path[:0] = [HERE, SCRIPTS, os.path.join(SCRIPTS, 'surfaces')]
import acrelief, plywood

FOLDER = os.path.normpath(os.path.join(SCRIPTS, '..', '..', 'target', 'aces', 'models', 'aircraft', 'ansaldo-sva5'))
PLY_TPM = 500                                   # the sheet's texels a metre of fuselage
COWL_TPM = 1024                                 # the cowl's tile is half a metre

def picture(name):
    return np.asarray(Image.open(os.path.join(FOLDER, name + '.jpg')).convert('RGB'), float)


def main():
    colour = picture('texture')
    fuselage = plywood.fuselage()
    r, g, b = colour[..., 0], colour[..., 1], colour[..., 2]
    amber = fuselage & (r > 60) & (r > b * 1.35) & (g < r * 0.85)
    pale = fuselage & (np.abs(colour - plywood.ALUMINIUM).max(-1) < 14)
    pale = ndimage.binary_opening(pale, iterations=4)
    joints = [plywood.PANEL * k + 1 for k in range(plywood.SIZE // plywood.PANEL + 1)]
    ply = acrelief.plywood(colour.shape[:2], PLY_TPM, along=joints,
                           pins=(9, np.arange(1, plywood.SIZE, plywood.PINS)))
    norm = os.path.join(FOLDER, 'texture_norm.jpg')
    done = [acrelief.compose(norm, ply, amber)]
    done.append(acrelief.compose(norm, acrelief.sheet_metal(colour.shape[:2], PLY_TPM, seam=0.45), pale))
    cowl = picture('cowl')
    everywhere = np.ones(cowl.shape[:2], bool)
    done.append(acrelief.compose(os.path.join(FOLDER, 'cowl_norm.jpg'),
                                 acrelief.sheet_metal(cowl.shape[:2], COWL_TPM, seam=0.25), everywhere))
    for name in ('interior', 'propeller'):
        sheet = picture(name)
        height = acrelief.figure(sheet) + acrelief.paint(sheet.shape[:2], 600) * 0.5
        done.append(acrelief.compose(os.path.join(FOLDER, name + '_norm.jpg'), height, sheet.mean(-1) > 8))
    print('%d maps given relief' % sum(done) if any(done) else 'the maps have their relief')


if __name__ == '__main__':
    main()
