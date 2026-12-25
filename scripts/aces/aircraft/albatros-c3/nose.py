#!/usr/bin/env python3
"""
Paints the Albatros C.III's nose bowl plain, on the fuselage's sheet. The source maps the bowl's sides from above,
from below and from ahead, three to six times as many texels one way as the other, so that the mottle painted on its
metal smears into streaks. Where a face is stretched so, its texels take the metal's own colour about them, blurred
until nothing is left to smear: a plain coat stretches unseen.

    nose.py

Reads the upscales $ACES_SOURCES/albatros-c3/up/albatros_ciii_F.png and ciii1359-16F.png and the shipped
albatros-c3.obj, and writes albatros_ciii_F-nose.png and ciii1359-16F-nose.png beside the upscales, which
surfaces/albatros-c3.py and liveries/albatros-c3.py take. Run with Python's -I, before acsurfaces.py; needs numpy,
scipy and Pillow. Run it again and it writes the same.
"""
import os
import numpy as np
from PIL import Image, ImageDraw
from scipy import ndimage

HERE = os.path.dirname(os.path.abspath(__file__))
UP = os.path.join(os.path.expanduser(os.environ.get('ACES_SOURCES', '~/Coding/aces-sources')), 'albatros-c3', 'up')
OBJ = os.path.join(HERE, '..', '..', '..', '..', 'target', 'aces', 'models', 'aircraft', 'albatros-c3',
                   'albatros-c3.obj')
SKIN = 'aircraft/albatros-c3/albatros_ciii_f'
NOSE = 3.3                      # the bowl and its panels lie ahead of this, in metres
STRETCH = 2.2                   # a face with this many texels one way to one the other is smeared
BLUR = 14.0                     # texels


def stretched():
    """The texture coordinates of the nose's stretched faces."""
    v, vt, out, material = [], [], [], None
    for line in open(OBJ):
        if line.startswith('v '):
            v.append([float(a) for a in line.split()[1:4]])
        elif line.startswith('vt '):
            vt.append([float(a) for a in line.split()[1:3]])
        elif line.startswith('usemtl '):
            material = line.split()[1]
        elif line.startswith('f ') and material == SKIN:
            corners = [c.split('/') for c in line.split()[1:]]
            p = np.array([v[int(c[0]) - 1] for c in corners])
            uv = np.array([vt[int(c[1]) - 1] for c in corners])
            if p[:, 0].mean() < NOSE:
                continue
            e1, e2 = p[1] - p[0], p[2] - p[0]
            a = e1 / max(np.linalg.norm(e1), 1e-9)
            b = e2 - (e2 @ a) * a
            if np.linalg.norm(b) < 1e-9:
                continue
            b /= np.linalg.norm(b)
            flat = np.array([[e1 @ a, e2 @ a], [0, e2 @ b]])
            s = np.linalg.svd(np.array([uv[1] - uv[0], uv[2] - uv[0]]).T @ np.linalg.inv(flat), compute_uv=False)
            if s[1] > 0 and s[0] / s[1] > STRETCH:
                out.append(uv)
    return out


def paint(name, faces):
    image = Image.open(os.path.join(UP, name + '.png')).convert('RGB')
    a = np.asarray(image, float)
    h, w = a.shape[:2]
    mask = Image.new('L', (w, h), 0)
    draw = ImageDraw.Draw(mask)
    for uv in faces:
        draw.polygon([(u % 1 * w, (1 - t % 1) * h) for u, t in uv], fill=255)
    mask = np.asarray(mask) > 0
    # only the paint: what is as bright and as grey as the faces' own middle colour, not a slot or a latch's shadow
    middle = np.median(a[mask], axis=0)
    paint_ = np.abs(a - middle).max(2) < 40
    mask &= paint_
    weight = ndimage.gaussian_filter(paint_.astype(float), BLUR)
    plain = np.dstack([ndimage.gaussian_filter(a[..., k] * paint_, BLUR) for k in range(3)]) / \
        np.maximum(weight, 1e-3)[..., None]
    soft = ndimage.gaussian_filter(ndimage.binary_dilation(mask, iterations=2).astype(float), 2.0)[..., None]
    soft = soft * ndimage.binary_dilation(paint_, iterations=1)[..., None]
    out = a * (1 - soft) + plain * soft
    Image.fromarray(np.clip(out, 0, 255).round().astype(np.uint8)).save(os.path.join(UP, name + '-nose.png'))
    return int(mask.sum())


def main():
    faces = stretched()
    for name in ('albatros_ciii_F', 'ciii1359-16F'):
        print('%s: %d faces, %d texels painted plain' % (name, len(faces), paint(name, faces)))


if __name__ == '__main__':
    main()
