#!/usr/bin/env python3
"""
Gives the small fittings on the Sopwith Camel's nose the paint of the panel they lie on, in the shipped OBJ: the
cartridge chutes, a duct from each gun down to its mouth on the side, and the air intakes, a pipe through the
fuselage whose ends show on its sides. FlightGear maps the chutes over the whole of the cowl's island and the
intakes over the undertray's, at a third to a half of their scale, which no one sees while the nose is one metal.
Under a livery that paints the nose in a pattern they wear the cowl's pattern in small.

Each of their faces that lies on the nose's skin, a mouth or a rim, takes the skin's own texture coordinates
beneath it. The rest of a fitting, which runs within the fuselage, takes one point of them, where it comes
nearest the skin: it is one colour, its mouth's, and holds no texel of the sheet. A face that holds one gives the
texel its place, and the liveries paint by place.

    fittings.py [OBJ]

Run with Python's -I, after nose.py; needs numpy and scipy. Run it again and nothing moves.
"""
import os
import sys

import numpy as np
from scipy.sparse import coo_matrix
from scipy.sparse.csgraph import connected_components

PATH = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..', '..', '..', 'target', 'aces', 'models',
                    'aircraft', 'sopwith-camel', 'sopwith-camel.obj')
NOSE = 'aircraft/sopwith-camel/camel_nose'
# each fitting: its name, and the box that holds all of it, in metres (x forward, y up, z to the left)
FITTINGS = [('cartridge chute', (1.92, 0.11, -0.51), (2.00, 0.59, 0.51)),
            ('air intake', (1.71, -0.02, -0.50), (1.93, 0.23, 0.50))]
SKIN = 300              # a part of the nose's skin has at least this many faces, and is no fitting
ON = 0.04               # a face lies on the skin when each of its corners is within this of it, in metres


def components(faces, key):
    """The faces in groups that share a `key` of a corner: {group: [face, ...]}."""
    ids, rows, cols = {}, [], []
    corners = [[ids.setdefault(k, len(ids)) for k in key(f)] for f in faces]
    for c in corners:
        rows += [c[0]] * (len(c) - 1)
        cols += c[1:]
    n = len(ids)
    _, label = connected_components(coo_matrix((np.ones(len(rows)), (rows, cols)), shape=(n, n)), directed=False)
    out = {}
    for f, c in zip(faces, corners):
        out.setdefault(int(label[c[0]]), []).append(f)
    return out


def nearest(p, a, b, c):
    """The point of each triangle (a, b, c) nearest to p, as weights of its corners, and its distance: Ericson's
    closest point on a triangle, for arrays of triangles."""
    ab, ac, ap = b - a, c - a, p - a
    d1, d2 = (ab * ap).sum(1), (ac * ap).sum(1)
    bp = p - b
    d3, d4 = (ab * bp).sum(1), (ac * bp).sum(1)
    cp = p - c
    d5, d6 = (ab * cp).sum(1), (ac * cp).sum(1)
    va, vb, vc = d3 * d6 - d5 * d4, d5 * d2 - d1 * d6, d1 * d4 - d3 * d2
    total = np.where(np.abs(va + vb + vc) > 1e-18, va + vb + vc, 1.0)
    v, w = vb / total, vc / total                                   # within the face
    safe = lambda q: np.where(np.abs(q) > 1e-18, q, 1.0)
    on_ab = (vc <= 0) & (d1 >= 0) & (d3 <= 0)
    v, w = np.where(on_ab, d1 / safe(d1 - d3), v), np.where(on_ab, 0.0, w)
    on_ac = (vb <= 0) & (d2 >= 0) & (d6 <= 0)
    v, w = np.where(on_ac, 0.0, v), np.where(on_ac, d2 / safe(d2 - d6), w)
    on_bc = (va <= 0) & (d4 - d3 >= 0) & (d5 - d6 >= 0)
    t = (d4 - d3) / safe((d4 - d3) + (d5 - d6))
    v, w = np.where(on_bc, 1 - t, v), np.where(on_bc, t, w)
    at_a = (d1 <= 0) & (d2 <= 0)
    v, w = np.where(at_a, 0.0, v), np.where(at_a, 0.0, w)
    at_b = (d3 >= 0) & (d4 <= d3)
    v, w = np.where(at_b, 1.0, v), np.where(at_b, 0.0, w)
    at_c = (d6 >= 0) & (d5 <= d6)
    v, w = np.where(at_c, 0.0, v), np.where(at_c, 1.0, w)
    weights = np.stack([1 - v - w, v, w], 1)
    q = weights[:, :1] * a + weights[:, 1:2] * b + weights[:, 2:] * c
    return weights, np.linalg.norm(q - p, axis=1)


def main():
    path = sys.argv[1] if len(sys.argv) > 1 else PATH
    lines = open(path).read().split('\n')
    v = np.array([[float(a) for a in l.split()[1:4]] for l in lines if l.startswith('v ')])
    vt = np.array([[float(a) for a in l.split()[1:3]] for l in lines if l.startswith('vt ')])
    faces, material = [], None                      # (line, its corners' v, their vt)
    for i, line in enumerate(lines):
        if line.startswith('usemtl '):
            material = line.split()[1]
        elif line.startswith('f ') and material == NOSE:
            corners = [c.split('/') for c in line.split()[1:]]
            faces.append((i, tuple(int(c[0]) - 1 for c in corners), tuple(int(c[1]) - 1 for c in corners)))
    if not faces:
        sys.exit('no face wears %s: run nose.py first' % NOSE)
    parts = list(components(faces, lambda f: [tuple(np.round(v[k], 4)) for k in f[1]]).values())
    skin = [f for part in parts if len(part) >= SKIN for f in part]
    fittings = []
    for name, low, high in FITTINGS:
        found = [part for part in parts if len(part) < SKIN * 2
                 and all((v[list(f[1])] >= low).all() and (v[list(f[1])] <= high).all() for f in part)]
        if not found:
            sys.exit('no %s where it is looked for' % name)
        fittings += [(name, part) for part in found]
    held = {f[0] for _, part in fittings for f in part}
    skin = [f for f in skin if f[0] not in held]
    # the skin as triangles, each with its island of the sheet: the faces that share a texture coordinate
    island = {}
    for label, part in components(skin, lambda f: list(f[2])).items():
        for f in part:
            island[f[0]] = label
    tri, tri_uv, tri_island = [], [], []
    for f in skin:
        for k in range(1, len(f[1]) - 1):
            tri.append(v[[f[1][0], f[1][k], f[1][k + 1]]])
            tri_uv.append(vt[[f[2][0], f[2][k], f[2][k + 1]]])
            tri_island.append(island[f[0]])
    tri, tri_uv, tri_island = np.array(tri), np.array(tri_uv), np.array(tri_island)
    a, b, c = tri[:, 0], tri[:, 1], tri[:, 2]

    def beneath(p, among=None):
        """The skin's texture coordinates nearest to p, the distance, and the island they are of."""
        pick = np.arange(len(tri)) if among is None else np.nonzero(tri_island == among)[0]
        weights, distance = nearest(p, a[pick], b[pick], c[pick])
        k = int(np.argmin(distance))
        return (weights[k][:, None] * tri_uv[pick[k]]).sum(0), float(distance[k]), int(tri_island[pick[k]])

    new_vt, changed = {}, 0                 # each new 'vt' line, and the number it has in the file
    for name, part in fittings:
        on = 0
        found = []
        for line, corners, uvs in part:
            _, _, of = beneath(v[list(corners)].mean(0))
            found.append([beneath(v[k], of) for k in corners])
        mouth = min((t for face in found for t in face), key=lambda t: t[1])[0]
        for (line, corners, uvs), face in zip(part, found):
            if max(d for _, d, _ in face) <= ON:
                want = [uv for uv, _, _ in face]
                on += 1
            else:
                want = [mouth] * len(corners)
            if np.abs(np.array(want) - vt[list(uvs)]).max() < 1e-5:
                continue
            changed += 1
            parts_of = [c.split('/') for c in lines[line].split()[1:]]
            for corner, uv in zip(parts_of, want):
                corner[1] = str(new_vt.setdefault('vt %.6f %.6f' % (uv[0], uv[1]), len(vt) + len(new_vt) + 1))
            lines[line] = 'f ' + ' '.join('/'.join(corner) for corner in parts_of)
        print('%s: %d faces on the skin, %d within the fuselage' % (name, on, len(part) - on))
    if not changed:
        print('the fittings wear the skin beneath them')
        return
    last = max(i for i, l in enumerate(lines) if l.startswith('vt '))
    lines[last + 1:last + 1] = list(new_vt)
    open(path, 'w').write('\n'.join(lines))
    print('%d faces of the fittings to the skin beneath them' % changed)


if __name__ == '__main__':
    main()
