#!/usr/bin/env python3
"""
Bleeds an aircraft's painted skin out past the faces that wear it. acdetail.py paints the texels whose middles
lie in a face, so that along each face's edge the engine samples a row of what lies beneath, which shows as a
zipper down a seam, or as saw teeth along a wing's rim. Every texel within REACH of a face, and in none, or
at its very edge, takes the colour of the nearest that is well inside one. Run after acdetail.py builds the
skins: the skin, its liveries, their specular maps and the normal map.

    acbleed.py AIRCRAFT SKIN [REACH]

SKIN names the material, as dr1; REACH is in texels of a 2048 sheet, 8 unless given. Run with Python's -I;
needs numpy, scipy and Pillow.
"""
import glob, os, re, sys
import numpy as np
from PIL import Image, ImageDraw
from scipy import ndimage

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import acmaterials as am

MODELS = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..', 'target', 'aces', 'models', 'aircraft')


def wearers(folder, material):
    """`material`, and every other of the folder's whose .mat draws the same sheet, as the nose's panels that keep it:
    their faces' texels are theirs to keep."""
    draws = re.compile(r'diffusemap\s+%s\s' % re.escape(material))
    others = {material.rsplit('/', 1)[0] + '/' + os.path.basename(p)[:-4]
              for p in glob.glob(os.path.join(folder, '*.mat')) if draws.search(open(p).read())}
    return others | {material}


def coverage(folder, materials, size):
    """The texels of a sheet `size` square that the faces of `materials` lie over."""
    mask = Image.new('L', (size, size), 0)
    draw = ImageDraw.Draw(mask)
    for path in glob.glob(os.path.join(folder, '*.obj')):
        lines, using = open(path).read().split('\n'), None
        vt = [tuple(float(a) for a in line.split()[1:3]) for line in lines if line.startswith('vt ')]    # some follow faces
        for line in lines:
            if line.startswith('usemtl '):
                using = line.split()[1]
            elif line.startswith('f ') and using in materials:
                uv = [vt[int(c.split('/')[1]) - 1] for c in line.split()[1:]]
                draw.polygon([((u % 1.0) * size - 0.5, (1.0 - v % 1.0) * size - 0.5) for u, v in uv], fill=255)
    return np.array(mask) > 0


def main():
    if len(sys.argv) not in (3, 4):
        sys.exit('usage: acbleed.py AIRCRAFT SKIN [REACH]')
    aircraft, skin = sys.argv[1:3]
    reach = int(sys.argv[3]) if len(sys.argv) > 3 else 8
    folder = os.path.join(MODELS, aircraft)
    named = lambda *tails: sorted(p for tail in tails for p in glob.glob(os.path.join(folder, skin + tail)))
    paths = named('.jpg', '-*.jpg', '_spec.png', '-*_spec.png', '_norm.jpg')
    if not paths:
        sys.exit('acbleed: no skin %s in %s' % (skin, folder))
    size = Image.open(paths[0]).width
    k = max(size // 2048, 1)
    covered = coverage(folder, wearers(folder, 'aircraft/%s/%s' % (aircraft, skin)), size)
    inside = ndimage.binary_erosion(covered, iterations=k)
    away, (row, column) = ndimage.distance_transform_edt(~inside, return_indices=True)
    fill = ~inside & (away <= reach * k)
    for path in paths:
        image = Image.open(path)
        a = np.array(image)
        if a.shape[0] != size:
            continue
        a[fill] = a[row[fill], column[fill]]
        if path.endswith('.jpg'):
            am.save_jpeg(Image.fromarray(a), path)
        else:
            Image.fromarray(a, image.mode).save(path, optimize=True)
    print('bled %d files of %s/%s by up to %d texels' % (len(paths), aircraft, skin, reach))


if __name__ == '__main__':
    main()
