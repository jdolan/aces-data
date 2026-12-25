#!/usr/bin/env python3
"""
Smooths the Albatros B.II's cowl, and gives its fin the fabric's material.

The cowl's faces carry a normal each, so that the sun lights it as facets: every corner takes the mean of the normals
of the cowl's faces that meet at it, those within 50 degrees of its own (a crease stays a crease). The fin is fabric
(Malmen's Sk 1), but lies on the fuselage's part of the sheet and so took the fuselage's material: its faces, those of
tail.obj's fuselage material that stand above the fuselage, go to the tail's.

    smooth.py

Run it after shared.py, with Python's -I; needs numpy. Run again it changes nothing.
"""
import glob, os
import numpy as np

FOLDER = os.path.normpath(os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..', '..', '..',
                                       'target', 'aces', 'models', 'aircraft', 'albatros-b2'))
COWL = 'aircraft/albatros-b2/cowl'
FUSELAGE, TAIL = 'aircraft/albatros-b2/texture_fuselage', 'aircraft/albatros-b2/texture_tail'
CREASE = np.cos(np.radians(50.0))
MARK = '# acleather.py'


def smooth(path):
    lines = open(path).read().split('\n')
    end = next((i for i, l in enumerate(lines) if l.startswith(MARK)), len(lines))
    v = np.array([[float(a) for a in l.split()[1:4]] for l in lines if l.startswith('v ')])
    vn = np.array([[float(a) for a in l.split()[1:4]] for l in lines if l.startswith('vn ')])
    faces, material = [], None                      # (line, corners) of the cowl
    for i, l in enumerate(lines[:end]):
        if l.startswith('usemtl '):
            material = l.split()[1]
        elif l.startswith('f ') and material == COWL:
            faces.append((i, [c.split('/') for c in l.split()[1:]]))
    if not faces or not len(vn):
        return 0
    normals, at = [], {}
    for k, (i, c) in enumerate(faces):
        q = v[[int(a[0]) - 1 for a in c]]
        n = np.cross(q[1] - q[0], q[2] - q[0])
        own = vn[int(c[0][2]) - 1]
        n = n if n @ own >= 0 else -n               # the faces wind either way: the face's own normal says which
        normals.append(n)                           # its length is twice the face's area: the mean is weighted by it
        for a in c:
            at.setdefault(tuple(np.round(v[int(a[0]) - 1], 4)), []).append(k)
    normals = np.array(normals)
    unit = normals / np.maximum(np.linalg.norm(normals, axis=1, keepdims=True), 1e-12)
    fresh, changed = [], 0
    for k, (i, c) in enumerate(faces):
        for a in c:
            near = [j for j in at[tuple(np.round(v[int(a[0]) - 1], 4))] if unit[j] @ unit[k] > CREASE]
            n = normals[near].sum(0)
            n = n / max(np.linalg.norm(n), 1e-12)
            if np.abs(vn[int(a[2]) - 1] - n).max() > 2e-4:
                fresh.append('vn %.4f %.4f %.4f' % tuple(n))
                a[2] = str(len(vn) + len(fresh))
                changed += 1
        lines[i] = 'f ' + ' '.join('/'.join(a) for a in c)
    if fresh:
        last = max(i for i, l in enumerate(lines[:end]) if l.startswith('vn ')) + 1
        lines[last:last] = fresh
        open(path, 'w').write('\n'.join(lines))
    return changed


def fin(path):
    """tail.obj's faces of the fuselage's material above the fuselage, to the tail's material, in place."""
    lines = open(path).read().split('\n')
    v = [[float(a) for a in l.split()[1:4]] for l in lines if l.startswith('v ')]
    out, material, wearing, moved = [], None, None, 0
    for l in lines:
        if l.startswith('usemtl '):
            material = wearing = l.split()[1]
            out.append(l)
            continue
        if l.startswith('f ') and material in (FUSELAGE, TAIL):
            up = np.mean([v[int(c.split('/')[0]) - 1][1] for c in l.split()[1:]])
            want = TAIL if (material == TAIL or up > 0.45) else FUSELAGE
            if want != wearing:
                out.append('usemtl ' + want)
                wearing = want
                moved += material != want
        out.append(l)
    if moved:
        open(path, 'w').write('\n'.join(out))
    return moved


def main():
    n = sum(smooth(p) for p in sorted(glob.glob(os.path.join(FOLDER, '*.obj'))))
    print("%d corners of the cowl smoothed, %d faces of the fin to the tail's material"
          % (n, fin(os.path.join(FOLDER, 'tail.obj'))))


if __name__ == '__main__':
    main()
