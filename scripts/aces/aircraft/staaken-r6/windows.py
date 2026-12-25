#!/usr/bin/env python3
"""
Opens the Zeppelin-Staaken R.VI's cabin windows. The source's fuselage runs unbroken behind every pane, and its
glass stands a few centimetres outside it, flat where the hull's side leans in: from the pilots' seats every pane
showed the cabin's own lining, and from outside the skin behind the glass. Here, for each pane (the glass's
pieces, nine: three down each side and three in the windscreen), the hull's skin and the cabin's lining within its
outline are cut away, the faces split along the outline so that the opening's edges are straight, and a reveal
closes the opening's sides from the glass to the lining, in the cabin's ply, so that no gap shows round a pane.

    windows.py [airframe.obj]

Run it after cabin.py and before acocclusion.py. A file whose windows are open is left as it is. Run with Python's
-I; needs numpy and scipy.
"""
import os, sys
import numpy as np
from scipy.spatial import ConvexHull

HERE = os.path.dirname(os.path.abspath(__file__))
AIRCRAFT = 'staaken-r6'
FOLDER = os.path.normpath(os.path.join(HERE, '..', '..', '..', '..', 'target', 'aces', 'models', 'aircraft', AIRCRAFT))
M = 'aircraft/%s/' % AIRCRAFT
MARK = '# staaken-r6/windows.py: the cabin windows opened'
CUT = (M + 'fuselage', M + 'cabin')     # the skin and the lining that close the windows
INSIDE, OUTSIDE = 0.15, 0.10            # how far behind and before a pane a face may lie and still be cut, in metres
FACING = 0.35                           # and how nearly it must face the pane's way
INSET = 0.008                           # the lining's depth inside the skin (mgg8.py's line())
TILE = 1.0                              # cabin.py's tile, in metres
CABIN = (8.5, -0.5, 0.0)                # a point inside the cabin, which says which way is out


def parse(lines):
    v, vc, vt, vn = [], [], [], []
    for line in lines:
        if line.startswith('v '):
            a = [float(x) for x in line.split()[1:]]
            v.append(a[:3])
            vc.append(a[3:6] if len(a) >= 6 else [1.0, 1.0, 1.0])
        elif line.startswith('vt '):
            vt.append([float(x) for x in line.split()[1:3]])
        elif line.startswith('vn '):
            vn.append([float(x) for x in line.split()[1:4]])
    return np.array(v), np.array(vc), np.array(vt), np.array(vn)


def corners(line):
    return [tuple(int(a) - 1 for a in c.split('/')) for c in line.split()[1:]]


def panes(lines, v):
    """The glass's pieces, each as its corners' places."""
    material, faces = None, []
    for line in lines:
        if line.startswith('usemtl '):
            material = line.split()[1]
        elif line.startswith('f ') and material == M + 'glass':
            faces.append([c[0] for c in corners(line)])
    parent = {}

    def find(a):
        while parent.setdefault(a, a) != a:
            parent[a] = parent[parent[a]]
            a = parent[a]
        return a
    key = lambda i: tuple(np.round(v[i], 4))
    for f in faces:
        for i in f[1:]:
            parent[find(key(i))] = find(key(f[0]))
    pieces = {}
    for f in faces:
        pieces.setdefault(find(key(f[0])), []).extend(f)
    return [v[sorted(set(p))] for p in pieces.values()]


class Pane:
    """A pane's mid plane (its origin and outward normal), the plane's axes, and its outline in them, anticlockwise."""

    def __init__(self, points):
        self.origin = points.mean(0)
        axes = np.linalg.svd(points - self.origin)[2]
        self.normal = axes[2] if (self.origin - CABIN) @ axes[2] > 0 else -axes[2]
        self.axes = axes[:2]
        flat = self.flat(points)
        hull = ConvexHull(flat)
        self.outline = flat[hull.vertices]                       # anticlockwise in (axes[0], axes[1])

    def flat(self, p):
        q = np.asarray(p) - self.origin
        return np.stack([q @ self.axes[0], q @ self.axes[1]], -1)

    def side(self, i, q):
        """How far q (flat) lies inside the outline's edge i, positive within."""
        a, b = self.outline[i], self.outline[(i + 1) % len(self.outline)]
        e = b - a
        return (e[0] * (q[..., 1] - a[1]) - e[1] * (q[..., 0] - a[0])) / np.linalg.norm(e)

    def place(self, q, depth):
        """The place at flat q, depth metres behind the mid plane."""
        return self.origin + q[0] * self.axes[0] + q[1] * self.axes[1] - depth * self.normal


def clip(poly, keep):
    """Sutherland and Hodgman: the part of a convex polygon (a list of attribute vectors) where keep(vector) >= 0,
    each new corner a blend of its edge's two ends. A corner that is one of the old ones keeps its indices."""
    out = []
    for k in range(len(poly)):
        p, q = poly[k], poly[(k + 1) % len(poly)]
        sp, sq = keep(p), keep(q)
        if sp >= 0:
            out.append(p)
        if (sp >= 0) != (sq >= 0):
            t = sp / (sp - sq)
            out.append(dict(at=p['at'] + t * (q['at'] - p['at']), index=None))
    return out


def area(poly, pane):
    if len(poly) < 3:
        return 0.0
    q = pane.flat(np.array([c['at'][:3] for c in poly]))
    return 0.5 * abs(np.sum(q[:, 0] * np.roll(q[:, 1], -1) - np.roll(q[:, 0], -1) * q[:, 1]))


def main():
    path = sys.argv[1] if len(sys.argv) > 1 else os.path.join(FOLDER, AIRCRAFT + '.obj')
    lines = open(path).read().split('\n')
    if MARK in lines:
        print('the windows are open')
        return
    while lines and not lines[-1]:
        lines.pop()
    v, vc, vt, vn = parse(lines)
    glass = [Pane(p) for p in panes(lines, v)]
    if not glass:
        sys.exit('windows.py: no glass in ' + path)
    new_v, new_vt, new_vn = [], [], []

    def add(at):
        new_v.append('v %.5f %.5f %.5f %.3f %.3f %.3f' % tuple(at[:6]))
        new_vt.append('vt %.5f %.5f' % tuple(at[6:8]))
        n = at[8:11] / max(np.linalg.norm(at[8:11]), 1e-9)
        new_vn.append('vn %.4f %.4f %.4f' % tuple(n))
        return len(v) + len(new_v), len(vt) + len(new_vt), len(vn) + len(new_vn)

    material, cut, skins = None, 0, [[] for _ in glass]
    for k, line in enumerate(lines):
        if line.startswith('usemtl '):
            material = line.split()[1]
            continue
        if not line.startswith('f ') or material not in CUT:
            continue
        cs = corners(line)
        p = v[[c[0] for c in cs]]
        centre = p.mean(0)
        normal = np.cross(p[1] - p[0], p[2] - p[0])
        normal /= max(np.linalg.norm(normal), 1e-12)
        polys = [[dict(at=np.concatenate([v[a], vc[a], vt[b], vn[c]]), index=(a + 1, b + 1, c + 1)) for a, b, c in cs]]
        touched = False
        for i, pane in enumerate(glass):
            depth = (pane.origin - centre) @ pane.normal
            if not -OUTSIDE < depth < INSIDE or abs(normal @ pane.normal) < FACING:
                continue
            kept = []
            for poly in polys:
                flat = pane.flat(np.array([c['at'][:3] for c in poly]))
                if any(np.all(pane.side(e, flat) <= 0) for e in range(len(pane.outline))):
                    kept.append(poly)                            # wholly outside one edge: untouched
                    continue
                pieces, rest = [], poly
                for e in range(len(pane.outline)):
                    inside = lambda c, e=e: pane.side(e, pane.flat(c['at'][:3]))
                    pieces.append(clip(rest, lambda c, f=inside: -f(c)))
                    rest = clip(rest, inside)
                if area(rest, pane) < 1e-7:
                    kept.append(poly)                            # nothing of it within the pane
                    continue
                kept += [piece for piece in pieces if area(piece, pane) >= 1e-8]
                if material == M + 'fuselage':
                    skins[i].append(p)
                touched = True
            polys = kept
        if not touched:
            continue
        out = []
        for poly in polys:
            idx = [c['index'] or add(c['at']) for c in poly]
            for j in range(1, len(idx) - 1):
                out.append('f ' + ' '.join('%d/%d/%d' % i for i in (idx[0], idx[j], idx[j + 1])))
        lines[k] = '\n'.join(out) if out else None
        cut += 1
    # the reveals: round each opening, from the glass to the lining, in the cabin's ply, both ways
    reveal = []
    for pane, skin in zip(glass, skins):
        if not skin:
            continue
        q = np.concatenate(skin)
        c = q.mean(0)
        m = np.linalg.svd(q - c)[2][2]
        if m @ pane.normal < 0:
            m = -m
        nm = max(m @ pane.normal, 0.2)
        ring = []
        for a in pane.outline:
            t = (pane.place(a, 0) - c) @ m / nm                 # how far behind the glass the skin is, here
            ring.append((pane.place(a, min(0.0, t)), pane.place(a, max(0.0, t + INSET / nm))))
        middle = pane.origin
        for e in range(len(ring)):
            (a0, a1), (b0, b1) = ring[e], ring[(e + 1) % len(ring)]
            across = np.cross(b0 - a0, a1 - a0)
            if np.linalg.norm(across) < 1e-9:
                continue
            across /= np.linalg.norm(across)
            if across @ (middle - (a0 + b0) / 2) < 0:            # faces the opening's middle
                a0, b0, a1, b1 = b0, a0, b1, a1
                across = -across
            length = np.linalg.norm(b0 - a0)
            uv = {id(a0): (0, 0), id(b0): (length, 0), id(b1): (length, np.linalg.norm(b1 - b0)),
                  id(a1): (0, np.linalg.norm(a1 - a0))}
            for quad, n in (((a0, b0, b1, a1), across), ((a1, b1, b0, a0), -across)):
                ids = [add(np.concatenate([corner, (1.0, 1.0, 1.0), np.array(uv[id(corner)]) / TILE, n]))
                       for corner in quad]
                reveal += ['f ' + ' '.join('%d/%d/%d' % i for i in (ids[0], ids[1], ids[2])),
                           'f ' + ' '.join('%d/%d/%d' % i for i in (ids[0], ids[2], ids[3]))]
    # the new corners go after the file's last of each kind, so that no index before them moves
    for prefix, extra in (('v ', new_v), ('vt ', new_vt), ('vn ', new_vn)):
        last = max(i for i, l in enumerate(lines) if l is not None and l.startswith(prefix))
        lines = lines[:last + 1] + extra + lines[last + 1:]
    lines = [l for l in lines if l is not None] + [MARK, 'usemtl ' + M + 'cabin'] + reveal
    open(path, 'w').write('\n'.join(lines) + '\n')
    print('%d panes: %d faces of skin and lining cut round them, %d faces of reveal'
          % (len(glass), cut, len(reveal)))


if __name__ == '__main__':
    main()
