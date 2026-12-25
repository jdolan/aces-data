#!/usr/bin/env python3
"""
Clears the centre line of the D.Va's upper wing, where the centre section's halves meet and a line showed. The rib comb
of surfaces/albatros-d5.py lays a rib there, and its two halves, on charts of their own, did not match; so the normal map
is flattened about the line (lozenge.py leaves off the tape there). And the texels between the halves' charts, which the
engine samples along both edges, take the cloth from just inside each half. Run after acdetail.py builds the skins; run
again it changes nothing that shows.

Run with Python's -I; needs numpy, scipy and Pillow.
"""
import os, sys
import numpy as np
from PIL import Image
from scipy import ndimage

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, '..', '..'))
import acmaterials as am

FOLDER = os.path.normpath(os.path.join(HERE, '..', '..', '..', '..', 'target', 'aces', 'models', 'aircraft', 'albatros-d5'))
SHEET = 'wings_right'           # the whole centre section wears the right wing's skin, both halves
FLAT, FADE = 0.08, 0.17         # metres from the centre line: the relief is flat within, and as it was beyond
REACH = 8                       # texels of a 2048 sheet about each edge that are filled


def centre(size):
    """For the upper wing's centre section: each texel's distance from the centre line in metres, where a face covers
    the texel's middle (else infinity), and the texels that lie about the halves' edges."""
    lines = open(os.path.join(FOLDER, 'albatros-d5.obj')).read().split('\n')
    v = np.array([[float(a) for a in l.split()[1:4]] for l in lines if l.startswith('v ')])
    vt = np.array([[float(a) for a in l.split()[1:3]] for l in lines if l.startswith('vt ')])
    off = np.full((size, size), np.inf)
    edges = np.ones((size, size), bool)
    material = None
    for line in lines:
        if line.startswith('usemtl '):
            material = line.split()[1].rsplit('/', 1)[1]
        elif line.startswith('f ') and material == SHEET:
            corners = [c.split('/') for c in line.split()[1:]]
            p = v[[int(c[0]) - 1 for c in corners]]
            if p[:, 1].mean() < 0.5 or np.abs(p[:, 2]).min() > FADE:        # the upper wing's, near the line
                continue
            q = vt[[int(c[1]) - 1 for c in corners]] * (size, -size) + (0, size)
            on = np.nonzero(np.abs(p[:, 2]) < 0.004)[0]
            if len(on) == 2:                                                # an edge along the line
                for s in np.linspace(0, 1, 2 * size):
                    x, y = q[on[0]] * (1 - s) + q[on[1]] * s
                    edges[min(int(y), size - 1), min(int(x), size - 1)] = False
            for i in range(1, len(corners) - 1):
                t, z = q[[0, i, i + 1]], p[[0, i, i + 1], 2]
                lo = np.clip(np.floor(t.min(0)).astype(int), 0, size - 1)
                hi = np.clip(np.ceil(t.max(0)).astype(int), 0, size - 1)
                ys, xs = np.mgrid[lo[1]:hi[1] + 1, lo[0]:hi[0] + 1]
                m = np.array((t[1] - t[0], t[2] - t[0])).T
                if abs(np.linalg.det(m)) < 1e-9:
                    continue
                b = np.einsum('ij,...j->...i', np.linalg.inv(m), np.stack((xs + 0.5, ys + 0.5), -1) - t[0])
                inside = (b[..., 0] >= 0) & (b[..., 1] >= 0) & (b.sum(-1) <= 1)
                off[ys[inside], xs[inside]] = np.abs(z[0] + b[inside] @ (z[1:] - z[0]))
    return off, ndimage.distance_transform_edt(edges) <= REACH * size / 2048


def main():
    paths = {tail: os.path.join(FOLDER, SHEET + tail) for tail in ('.jpg', '_norm.jpg', '_spec.png')}
    size = Image.open(paths['.jpg']).width
    off, about = centre(size)
    covered = np.isfinite(off)
    inside = ndimage.binary_erosion(covered, iterations=2)
    _, (row, column) = ndimage.distance_transform_edt(~inside, return_indices=True)
    fill = about & ~ndimage.binary_erosion(covered)
    flat = np.where(covered, np.clip((FADE - np.where(covered, off, FADE)) / (FADE - FLAT), 0, 1), 0)
    for tail, path in paths.items():
        image = Image.open(path)
        a = np.array(image)
        if tail == '_norm.jpg':
            a = a.astype(np.float32)
            a[..., :2] += (np.array((128, 128), np.float32) - a[..., :2]) * flat[..., None].astype(np.float32)
            a = np.round(a).astype(np.uint8)
        a[fill] = a[row[fill], column[fill]]
        if path.endswith('.jpg'):
            am.save_jpeg(Image.fromarray(a), path)
        else:
            Image.fromarray(a, image.mode).save(path, optimize=True)
    print('cleared the centre line of %s: %d texels filled between the halves' % (SHEET, fill.sum()))


if __name__ == '__main__':
    main()
