#!/usr/bin/env python3
"""
Bleeds the Fokker Dr.I's painted skins out past the faces that wear them. A livery paints the texels whose
middles lie in a face, so that along each face's edge the engine samples a row of what lies beneath, which
shows as a zipper down the seams. Every texel within REACH of a face, and in none, takes the colour of the
nearest that is well inside one. Run after acdetail.py builds the skins.

    pad_skins.py

Run with Python's -I; needs numpy, scipy and Pillow.
"""
import glob, os, sys
import numpy as np
from PIL import Image, ImageDraw
from scipy import ndimage

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..'))
import acmaterials as am

DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..', '..', '..', 'target', 'aces',
                   'models', 'aircraft', 'fokker-dr1')
SKIN = 'aircraft/fokker-dr1/dr1'
REACH = 8           # texels of the 2048 sheet


def coverage(size):
    """The texels of a sheet `size` square that the faces of the airframe's skin lie over."""
    mask = Image.new('L', (size, size), 0)
    draw = ImageDraw.Draw(mask)
    for path in glob.glob(os.path.join(DIR, '*.obj')):
        vt, material = [], None
        for line in open(path):
            if line.startswith('vt '):
                vt.append(tuple(float(a) for a in line.split()[1:3]))
            elif line.startswith('usemtl '):
                material = line.split()[1]
            elif line.startswith('f ') and material == SKIN:
                uv = [vt[int(c.split('/')[1]) - 1] for c in line.split()[1:]]
                draw.polygon([((u % 1.0) * size - 0.5, (1.0 - v % 1.0) * size - 0.5) for u, v in uv], fill=255)
    return np.array(mask) > 0


def main():
    skins = sorted(glob.glob(os.path.join(DIR, 'dr1.jpg')) + glob.glob(os.path.join(DIR, 'dr1-*.jpg')))
    size = Image.open(skins[0]).width
    k = size // 2048
    covered = coverage(size)
    inside = ndimage.binary_erosion(covered, iterations=k)
    away, (iy, ix) = ndimage.distance_transform_edt(~inside, return_indices=True)
    fill = ~inside & (away <= REACH * k)
    for path in skins:
        a = np.array(Image.open(path).convert('RGB'))
        a[fill] = a[iy[fill], ix[fill]]
        am.save_jpeg(Image.fromarray(a), path)
    print('bled %d skins by up to %d texels' % (len(skins), REACH))


if __name__ == '__main__':
    main()
