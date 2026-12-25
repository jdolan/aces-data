#!/usr/bin/env python3
"""
Evens the paint of the AEG G.IV's nose cap, in its clean skin. The source paints the cap's upper charts a few levels
lighter and pinker than the charts beside them: on paint so dark it shows as a pale patch with a hard edge, where
the survivor's nose is one even surface (Ottawa, AEG_GIV_57418_2011-10-08_Andre_Gerwing_Collection_ID_000005.jpg).

    nose.py

Run it after mgg8.py, before night.py and acsurfaces.py build. It shifts each chart of the cap whose middle colour is two
levels or more from the cap's own to that colour, keeping its detail; and only while the cap is as bright as the source's: run again it changes nothing.
Run with Python's -I; needs numpy, scipy and Pillow.
"""
import os, sys
import numpy as np
from PIL import Image, ImageDraw
from scipy import ndimage

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.normpath(os.path.join(HERE, '..', '..', '..', '..'))
sys.path.insert(0, os.path.join(ROOT, 'scripts', 'aces'))
import acmaterials as am

CLEAN = os.path.join(ROOT, 'src', 'aces', 'aircraft', 'aeg-g4')
SHIPPED = os.path.join(ROOT, 'target', 'aces', 'models', 'aircraft', 'aeg-g4')
CAP = 4.6                   # a chart of the fuselage whose middle is ahead of this, in metres, is of the nose cap
OFF = 2.0                   # a chart this many levels from the cap's colour, in any channel, is shifted to it
SOURCE = 36.0               # a cap darker than this is no longer the source's: night.py has darkened it
MARGIN, NEAR = 3, 6.0       # with the texels this far around it that are this near its colour: its bled edge


def charts():
    """The fuselage's faces in the airframe, as charts: (the corners' places, their texture coordinates) of each
    set of faces that share texture coordinates."""
    v, vt, faces, material = [], [], [], None
    for line in open(os.path.join(SHIPPED, 'aeg-g4.obj')):
        if line.startswith('v '):
            v.append([float(a) for a in line.split()[1:4]])
        elif line.startswith('vt '):
            vt.append([float(a) for a in line.split()[1:3]])
        elif line.startswith('usemtl '):
            material = line.split()[1]
        elif line.startswith('f ') and material == 'aircraft/aeg-g4/fuselage':
            corners = [c.split('/') for c in line.split()[1:]]
            faces.append(([int(c[0]) - 1 for c in corners], [int(c[1]) - 1 for c in corners]))
    v, vt = np.array(v), np.array(vt)
    chart = {}
    def find(a):
        while chart.setdefault(a, a) != a:
            chart[a] = chart[chart[a]]
            a = chart[a]
        return a
    for _, t in faces:
        for a in t[1:]:
            chart[find(a)] = find(t[0])
    out = {}
    for p, t in faces:
        out.setdefault(find(t[0]), []).append((v[p], vt[t]))
    return list(out.values())


def main():
    path = os.path.join(CLEAN, 'fuselage.jpg')
    image = np.array(Image.open(path).convert('RGB')).astype(float)
    h, w = image.shape[:2]
    masks = []
    for chart in charts():
        if np.concatenate([p for p, _ in chart])[:, 0].mean() < CAP:
            continue
        mask = Image.new('1', (w, h))
        draw = ImageDraw.Draw(mask)
        for _, uv in chart:
            draw.polygon([(u * w, (1 - t) * h) for u, t in uv], fill=1, outline=1)
        mask = np.array(mask)
        if mask.sum() >= 16:
            masks.append(mask)
    if not masks:
        sys.exit('nose.py: found no chart of the nose cap')
    cap = np.median(image[np.any(masks, axis=0)], axis=0)
    if cap.mean() < SOURCE:                             # night.py has been: the cap was evened before it
        print('the nose cap is evened already')
        return
    shifted = 0
    for mask in masks:
        middle = np.median(image[mask], axis=0)
        if np.abs(middle - cap).max() < OFF:
            continue
        near = ndimage.binary_dilation(mask, iterations=MARGIN) & (np.abs(image - middle).max(-1) < NEAR)
        image[mask | near] += cap - middle
        shifted += 1
    if shifted:
        out = Image.fromarray(np.clip(image, 0, 255).round().astype(np.uint8))
        for folder in (CLEAN, SHIPPED):
            am.save_jpeg(out, os.path.join(folder, 'fuselage.jpg'))
    print('%d charts of the nose cap brought to its colour %s' % (shifted, tuple(int(c) for c in cap)))


if __name__ == '__main__':
    main()
