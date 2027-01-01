#!/usr/bin/env python3
"""
Carries the Fokker E.III's bracing and warping wires to the surfaces that they stop short of. The source ends each
at the height of the wing's spar, where its fitting would be: 4 to 10 cm above the wing's skin as the model draws
it, and 4 cm off the nose's panel, so that from near they end in the air. Each such end is moved along its own wire
until it is a centimetre under the skin, as a wire passes through the fabric to its fitting on the spar.

    wires.py

Run it after finishes.py, which gives the wires their material, with Python's -I; needs numpy. Run it again and
nothing moves: an end that is a centimetre under the first skin that its wire meets is left, and one that lies
farther in, through a thin wing's other side, is drawn back.
"""
import glob, os, sys
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(os.path.dirname(HERE)))
import rewood

FOLDER = os.path.normpath(os.path.join(HERE, '..', '..', '..', '..', 'target', 'aces', 'models', 'aircraft', 'fokker-e3'))
WIRE = 'aircraft/common/gunsteel'
SKINS = ('aircraft/fokker-e3/texture', 'aircraft/fokker-e3/cowl')
REACH = 0.15            # an end farther than this from a surface, in metres, is not one that fell short of it
UNDER = 0.01            # how far under the skin an end is carried
BACK = 0.45             # an end is drawn back this far at most: a shallow wire runs 0.4 m through the thin wing


def load(path):
    """An OBJ's lines, its vertices, and its faces by material, as vertex indices."""
    lines = open(path).read().split('\n')
    rows = [k for k, l in enumerate(lines) if l.startswith('v ')]
    v = np.array([[float(a) for a in lines[k].split()[1:4]] for k in rows])
    faces, material = {}, None
    for line in lines:
        if line.startswith('usemtl '):
            material = line.split()[1]
        elif line.startswith('f '):
            faces.setdefault(material, []).append([int(c.split('/')[0]) - 1 for c in line.split()[1:]])
    return lines, rows, v, faces


def hits(triangles, origin, way):
    """The distances along a ray to the surfaces that it crosses, ahead and behind, in order."""
    e1, e2 = triangles[:, 1] - triangles[:, 0], triangles[:, 2] - triangles[:, 0]
    h = np.cross(way, e2)
    a = (e1 * h).sum(1)
    ok = np.abs(a) > 1e-12
    f = 1 / np.where(ok, a, 1)
    s = origin - triangles[:, 0]
    u = f * (s * h).sum(1)
    q = np.cross(s, e1)
    w = f * (q @ way)
    t = (f * (e2 * q).sum(1))[ok & (u >= 0) & (w >= 0) & (u + w <= 1)]
    return np.sort(t)


def main():
    paths = sorted(glob.glob(os.path.join(FOLDER, '*.obj')))
    models = {path: load(path) for path in paths}
    triangles = np.array([v[[f[0], f[k], f[k + 1]]] for _, _, v, faces in models.values() for skin in SKINS
                          for f in faces.get(skin, []) for k in range(1, len(f) - 1)])
    moved = 0
    for path, (lines, rows, v, faces) in models.items():
        wires = [[str(i + 1) for i in f] for f in faces.get(WIRE, [])]
        changed = False
        for part in rewood.pieces(wires, v):
            index = sorted({int(c) - 1 for i in part for c in wires[i]})
            if len(index) != 12:
                continue                        # a wire is a prism of six sides: not the engine's or a fitting's
            p = v[index]
            middle = p.mean(0)
            along = (p - middle) @ np.linalg.svd(p - middle, full_matrices=False)[2][0]
            for end in (along < 0, along > 0):
                tip, other = p[end].mean(0), p[~end].mean(0)
                way = (tip - other) / np.linalg.norm(tip - other)
                # the first skin outward from the wire's middle is the one that it ends in: an end inside a thin
                # wing must not be carried on through its other side
                reach = float((tip - middle) @ way)
                crossed = hits(triangles, middle, way)
                crossed = crossed[crossed > 0]
                if not len(crossed) or not -BACK < crossed[0] - reach < REACH + 0.05:
                    continue
                gap = crossed[0] + UNDER - reach
                if abs(gap) < 0.001:
                    continue
                for i in np.array(index)[end]:
                    v[i] += way * gap
                    rest = lines[rows[i]].split()[4:]
                    lines[rows[i]] = ' '.join(['v'] + ['%.6f' % a for a in v[i]] + rest)
                moved += 1
                changed = True
        if changed:
            open(path, 'w').write('\n'.join(lines))
    print('%d wire ends carried to the skin' % moved if moved else 'the wires meet the skin')


if __name__ == '__main__':
    main()
