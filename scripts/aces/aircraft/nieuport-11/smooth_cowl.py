#!/usr/bin/env python3
"""
Smooths the Nieuport 11's cowling: the source's ring is coarse, and its vertices each carry normals of the faces
about them, so that the light shows its facets. Each cowl face takes, at each corner, the average of the normals of
the cowl's faces that share the corner's place, but where the faces differ by more than 50 degrees (the rim, the
louvres), where it keeps its own. Written into the shipped OBJs; run it again and nothing moves.

    smooth_cowl.py

Run with Python's -I, after finishes.py; needs numpy.
"""
import glob, os
import numpy as np

DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..', '..', '..', 'target', 'aces', 'models',
                   'aircraft', 'nieuport-11')
COWL = 'aircraft/nieuport-11/cowl'
HARD = np.cos(np.radians(50))


def main():
    moved = 0
    for path in sorted(glob.glob(os.path.join(DIR, '*.obj'))):
        lines = open(path).read().split('\n')
        v = np.array([[float(a) for a in l.split()[1:4]] for l in lines if l.startswith('v ')])
        vn = [[float(a) for a in l.split()[1:4]] for l in lines if l.startswith('vn ')]
        faces, material = [], None
        for k, line in enumerate(lines):
            if line.startswith('usemtl '):
                material = line.split()[1]
            elif line.startswith('f ') and material == COWL:
                faces.append((k, [[int(a) - 1 for a in c.split('/')] for c in line.split()[1:]]))
        if not faces:
            continue
        sums, face_normal = {}, {}
        for k, face in faces:
            old = np.mean([vn[c[2]] for c in face], 0)
            p = v[[c[0] for c in face]]
            n = np.cross(p[1] - p[0], p[2] - p[0])
            if np.linalg.norm(n) < 1e-12:
                continue
            n = n / np.linalg.norm(n) * (1 if n @ old >= 0 else -1)
            face_normal[k] = n
            area = np.linalg.norm(np.cross(p[1] - p[0], p[2] - p[0]))
            for c in face:
                key = tuple(np.round(v[c[0]], 4))
                sums.setdefault(key, []).append((n, area))
        fresh, index = [], {}
        for k, face in faces:
            if k not in face_normal:
                continue
            out = []
            for c in face:
                key = tuple(np.round(v[c[0]], 4))
                near = [(n, a) for n, a in sums[key] if n @ face_normal[k] > HARD]
                mean = sum(n * a for n, a in near)
                mean = mean / np.linalg.norm(mean)
                tag = tuple(np.round(mean, 4))
                if tag not in index:
                    index[tag] = len(vn) + len(fresh)
                    fresh.append('vn %.5f %.5f %.5f' % tuple(mean))
                out.append('%d/%d/%d' % (c[0] + 1, c[1] + 1, index[tag] + 1))
            line = 'f ' + ' '.join(out)
            if line != lines[k]:
                lines[k] = line
                moved += 1
        if fresh:
            last = max(k for k, l in enumerate(lines) if l.startswith('vn '))
            lines[last + 1:last + 1] = fresh
            open(path, 'w').write('\n'.join(lines))
    print('%d faces of the cowl smoothed' % moved if moved else 'the cowl is smooth')


if __name__ == '__main__':
    main()
