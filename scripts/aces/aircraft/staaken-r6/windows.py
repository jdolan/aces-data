#!/usr/bin/env python3
"""
Opens the Zeppelin-Staaken R.VI's hull behind its cabin's panes, for cabin.py, which calls opened().

The source's fuselage runs unbroken behind every pane of its glass: from the pilots' seats every pane showed the
hull's own inside, and from outside the skin behind the glass. Here, for each pane (the glass's pieces, nine: three
down each side and three in the windscreen), the hull's skin within its outline is cut away, along the pane's own
normal, and the faces are split along the outline, so that the opening's edges are straight. cabin.py stands a pane
in each opening and a frame round it.

Needs numpy and scipy.
"""
import numpy as np
from scipy.spatial import ConvexHull

MARK = '# staaken-r6/windows.py: the cabin windows opened'
CUT = 'aircraft/staaken-r6/fuselage'    # the skin, which closes the windows
INSIDE, OUTSIDE = 0.15, 0.10            # how far behind and before a pane a face may lie and still be cut, in metres
FACING = 0.35                           # and how nearly it must face the pane's way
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


class Pane:
    """A pane's mid plane (its origin and outward normal), the plane's axes, and its outline in them, anticlockwise."""

    def __init__(self, points):
        self.origin = points.mean(0)
        axes = np.linalg.svd(points - self.origin)[2]
        self.normal = axes[2] if (self.origin - CABIN) @ axes[2] > 0 else -axes[2]
        self.axes = axes[:2]
        flat = self.flat(points)
        self.outline = flat[ConvexHull(flat).vertices]           # anticlockwise in (axes[0], axes[1])

    def flat(self, p):
        q = np.asarray(p) - self.origin
        return np.stack([q @ self.axes[0], q @ self.axes[1]], -1)

    def side(self, i, q):
        """How far q (flat) lies inside the outline's edge i, positive within."""
        a, b = self.outline[i], self.outline[(i + 1) % len(self.outline)]
        e = b - a
        return (e[0] * (q[..., 1] - a[1]) - e[1] * (q[..., 0] - a[0])) / np.linalg.norm(e)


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


def opened(lines, panes):
    """An OBJ's lines with the skin cut away within each pane's outline. `panes` are the panes' corners' places."""
    v, vc, vt, vn = parse(lines)
    glass = [Pane(p) for p in panes]
    lines = list(lines)
    new_v, new_vt, new_vn = [], [], []

    def add(at):
        new_v.append('v %.5f %.5f %.5f %.3f %.3f %.3f' % tuple(at[:6]))
        new_vt.append('vt %.5f %.5f' % tuple(at[6:8]))
        n = at[8:11] / max(np.linalg.norm(at[8:11]), 1e-9)
        new_vn.append('vn %.4f %.4f %.4f' % tuple(n))
        return len(v) + len(new_v), len(vt) + len(new_vt), len(vn) + len(new_vn)

    material, cut = None, 0
    for k, line in enumerate(lines):
        if line.startswith('usemtl '):
            material = line.split()[1]
            continue
        if not line.startswith('f ') or material != CUT:
            continue
        cs = corners(line)
        p = v[[c[0] for c in cs]]
        centre = p.mean(0)
        normal = np.cross(p[1] - p[0], p[2] - p[0])
        normal /= max(np.linalg.norm(normal), 1e-12)
        polys = [[dict(at=np.concatenate([v[a], vc[a], vt[b], vn[c]]), index=(a + 1, b + 1, c + 1)) for a, b, c in cs]]
        touched = False
        for pane in glass:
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
    # the new corners go after the file's last of each kind, so that no index before them moves
    for prefix, extra in (('v ', new_v), ('vt ', new_vt), ('vn ', new_vn)):
        last = max(i for i, l in enumerate(lines) if l is not None and l.startswith(prefix))
        lines = lines[:last + 1] + extra + lines[last + 1:]
    print('%d panes: %d faces of the skin cut round them' % (len(glass), cut))
    return '\n'.join(l for l in lines if l is not None).split('\n') + [MARK]
