#!/usr/bin/env python3
"""Makes the distant models of an aircraft exactly symmetrical about its centre plane (#1367).

    lodsym.py <aircraft> ... [--dry]

The aircraft's forward axis is x, up is y, and the wings run along z. In each -lod.obj of the aircraft (the propeller's are
left alone) every loose piece is either

    across the plane (a fuselage, a tail): the vertices of its negative half are moved onto the mirror image of its positive half;
    on one side, with a partner on the other (a wing, a wheel, an aileron, a gun): the vertices of the negative one are moved onto
        the mirror image of the positive one's surface;
    on one side alone (an exhaust, a gun that has no twin): left as it is, and listed.

Only positions move. Each triangle keeps its own material and texture coordinates, so that a serial, a letter or a two-sided
livery is not reversed, and what was joined stays joined. The two sides are the same surface, not the same triangles. Run it with the python of ~/Coding/aces-sources/lod/venv, or any with numpy and scipy.
"""
import collections
import glob
import os
import sys

import numpy as np
from scipy.spatial import cKDTree

ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..', '..', 'target', 'aces', 'models', 'aircraft')
EPS = 0.02           # metres: a piece that reaches no further than this past the plane is on one side
WELD = 0.001


class Soup:
    """Triangles: T (n,3,3) positions, U (n,3,2) texture coordinates, N (n,3,3) normals, M (n,) material names."""

    def __init__(self, T, U, N, M, C=None):
        self.T, self.U, self.N, self.M = T, U, N, np.asarray(M, object)
        self.C = np.ones_like(T) if C is None else C        # the shade of each corner, the r g b after a position

    def __len__(self):
        return len(self.T)

    def take(self, idx):
        return Soup(self.T[idx], self.U[idx], self.N[idx], self.M[idx], self.C[idx])

    @staticmethod
    def cat(soups):
        soups = [s for s in soups if len(s)]
        if not soups:
            return Soup(np.zeros((0, 3, 3)), np.zeros((0, 3, 2)), np.zeros((0, 3, 3)), [])
        return Soup(np.concatenate([s.T for s in soups]), np.concatenate([s.U for s in soups]),
                    np.concatenate([s.N for s in soups]), np.concatenate([s.M for s in soups]), np.concatenate([s.C for s in soups]))


def read(path):
    v, vc, vt, vn, T, U, N, M, C = [], [], [], [], [], [], [], [], []
    mat = ''
    for line in open(path, errors='replace'):
        w = line.split()
        if not w:
            continue
        if w[0] == 'v':
            v.append([float(x) for x in w[1:4]])
            vc.append([float(x) for x in w[4:7]] if len(w) >= 7 else [1.0, 1.0, 1.0])
        elif w[0] == 'vt':
            vt.append([float(x) for x in w[1:3]])
        elif w[0] == 'vn':
            vn.append([float(x) for x in w[1:4]])
        elif w[0] == 'usemtl':
            mat = w[1]
        elif w[0] == 'f':
            cs = []
            for c in w[1:]:
                p = c.split('/')
                cs.append((int(p[0]) - 1, int(p[1]) - 1 if len(p) > 1 and p[1] else -1, int(p[2]) - 1 if len(p) > 2 and p[2] else -1))
            for i in range(1, len(cs) - 1):
                tri = (cs[0], cs[i], cs[i + 1])
                P = np.array([v[c[0]] for c in tri])
                fn = np.cross(P[1] - P[0], P[2] - P[0])
                fn = fn / (np.linalg.norm(fn) or 1.0)
                T.append(P)
                C.append([vc[c[0]] for c in tri])
                U.append([vt[c[1]] if c[1] >= 0 else [0, 0] for c in tri])
                N.append([vn[c[2]] if c[2] >= 0 else fn for c in tri])
                M.append(mat)
    return Soup(np.array(T, float).reshape(-1, 3, 3), np.array(U, float).reshape(-1, 3, 2), np.array(N, float).reshape(-1, 3, 3), M, np.array(C, float).reshape(-1, 3, 3))


def write(path, s, header):
    key, V, VT, VN, out = {}, [], [], [], []
    ik = lambda d, k, a, f: d.setdefault(k, len(a)) if k in d else (a.append(f) or d.setdefault(k, len(a) - 1))
    dv, dt, dn = {}, {}, {}
    area = np.linalg.norm(np.cross(s.T[:, 1] - s.T[:, 0], s.T[:, 2] - s.T[:, 0]), axis=1)
    first = {}
    for m in s.M:
        first.setdefault(m, len(first))
    order = sorted((i for i in range(len(s)) if area[i] > 1e-9), key=lambda i: (first[s.M[i]], i))      # the materials in the order they came, and each one's faces as they were
    cur = None
    faces = []
    for i in order:
        c = []
        for k in range(3):
            nk = s.N[i, k] / (np.linalg.norm(s.N[i, k]) or 1.0)
            # a place is one vertex with its picture and its normal: a face of the other winding at the same place stays another face
            a = ik(dv, tuple(np.round(np.concatenate([s.T[i, k], s.C[i, k], s.U[i, k], nk]), 5)), V, np.concatenate([s.T[i, k], s.C[i, k]]))
            b = ik(dt, tuple(np.round(s.U[i, k], 6)), VT, s.U[i, k])
            n = s.N[i, k] / (np.linalg.norm(s.N[i, k]) or 1.0)
            d = ik(dn, tuple(np.round(n, 4)), VN, n)
            c.append('%d/%d/%d' % (a + 1, b + 1, d + 1))
        if s.M[i] != cur:
            cur = s.M[i]
            faces.append('usemtl ' + cur)
        faces.append('f ' + ' '.join(c))
    with open(path, 'w') as f:
        f.write(header)
        f.writelines('v %.5f %.5f %.5f %.2f %.2f %.2f\n' % tuple(p) for p in V)
        f.writelines('vt %.5f %.5f\n' % tuple(p) for p in VT)
        f.writelines('vn %.5f %.5f %.5f\n' % tuple(p) for p in VN)
        f.write('\n'.join(faces) + '\n')


def components(T):
    """-> list of index arrays: the triangles joined by places that agree to a millimetre"""
    keys = np.round(T.reshape(-1, 3) / WELD).astype(np.int64)
    parent = list(range(len(T)))

    def find(a):
        while parent[a] != a:
            parent[a] = parent[parent[a]]
            a = parent[a]
        return a
    seen = {}
    for i, k in enumerate(map(tuple, keys)):
        t = i // 3
        if k in seen:
            parent[find(t)] = find(seen[k])
        else:
            seen[k] = t
    g = collections.defaultdict(list)
    for t in range(len(T)):
        g[find(t)].append(t)
    return [np.array(v) for v in g.values()]


def mirror(s):
    """the triangles reflected in z = 0, winding kept outward"""
    T = s.T * [1, 1, -1]
    N = s.N * [1, 1, -1]
    U = s.U.copy()
    sw = [0, 2, 1]
    return Soup(T[:, sw], U[:, sw], N[:, sw], s.M, s.C[:, sw])


def clip_positive(s):
    """the part of the triangles on z >= 0, cut exactly at the plane"""
    T, U, N, M = [], [], [], []
    for t in range(len(s)):
        P, UV, NN = s.T[t], s.U[t], s.N[t]
        z = P[:, 2]
        if z.min() >= 0:
            T.append(P); U.append(UV); N.append(NN); M.append(s.M[t])
            continue
        if z.max() <= 0:
            continue
        poly = []
        for i in range(3):
            j = (i + 1) % 3
            if z[i] >= 0:
                poly.append((P[i], UV[i], NN[i]))
            if (z[i] > 0 and z[j] < 0) or (z[i] < 0 and z[j] > 0):
                f = z[i] / (z[i] - z[j])
                poly.append((P[i] + f * (P[j] - P[i]), UV[i] + f * (UV[j] - UV[i]), NN[i] + f * (NN[j] - NN[i])))
        for k in range(1, len(poly) - 1):
            for q in (0, k, k + 1):
                pass
            tri = [poly[0], poly[k], poly[k + 1]]
            T.append(np.array([x[0] for x in tri])); U.append(np.array([x[1] for x in tri])); N.append(np.array([x[2] for x in tri]))
            M.append(s.M[t])
    out = Soup(np.array(T).reshape(-1, 3, 3), np.array(U).reshape(-1, 3, 2), np.array(N).reshape(-1, 3, 3), M)
    on = np.abs(out.T[..., 2]) < 1e-9
    out.T[..., 2][on] = 0.0
    out.N[..., 2][on] = 0.0
    return out


def closest(p, a, b, c):
    """-> the barycentric coordinates (u, v, w) of the point of triangle abc nearest to p (Ericson, Real-Time Collision Detection)"""
    ab, ac, ap = b - a, c - a, p - a
    d1, d2 = ab @ ap, ac @ ap
    if d1 <= 0 and d2 <= 0:
        return 1.0, 0.0, 0.0
    bp = p - b
    d3, d4 = ab @ bp, ac @ bp
    if d3 >= 0 and d4 <= d3:
        return 0.0, 1.0, 0.0
    vc = d1 * d4 - d3 * d2
    if vc <= 0 and d1 >= 0 and d3 <= 0:
        v = d1 / (d1 - d3 or 1e-30)
        return 1 - v, v, 0.0
    cp = p - c
    d5, d6 = ab @ cp, ac @ cp
    if d6 >= 0 and d5 <= d6:
        return 0.0, 0.0, 1.0
    vb = d5 * d2 - d1 * d6
    if vb <= 0 and d2 >= 0 and d6 <= 0:
        w = d2 / (d2 - d6 or 1e-30)
        return 1 - w, 0.0, w
    va = d3 * d6 - d5 * d4
    if va <= 0 and (d4 - d3) >= 0 and (d5 - d6) >= 0:
        w = (d4 - d3) / ((d4 - d3) + (d5 - d6) or 1e-30)
        return 0.0, 1 - w, w
    den = 1.0 / ((va + vb + vc) or 1e-30)
    v, w = vb * den, vc * den
    return 1 - v - w, v, w


def reproject(target, source):
    """gives each corner of `target` the texture coordinates of the nearest point of `source`'s surface that is made of the same
    material and faces the same way (of any material, when the source has none of it)"""
    if not len(source) or not len(target):
        return target
    U = target.U.copy()
    tnorm = np.cross(target.T[:, 1] - target.T[:, 0], target.T[:, 2] - target.T[:, 0])
    snorm = np.cross(source.T[:, 1] - source.T[:, 0], source.T[:, 2] - source.T[:, 0])
    scen = source.T.mean(axis=1)
    allidx = np.arange(len(source))
    alltree = cKDTree(scen)
    groups, trees = {}, {}
    for m in set(source.M):
        groups[m] = np.nonzero(source.M == m)[0]
        trees[m] = cKDTree(scen[groups[m]])
    cen = target.T.mean(axis=1)
    M = target.M.copy()
    for t in range(len(target)):
        # the material of the triangle, if the real side has it close by facing the same way; else that of the nearest face
        _, near = alltree.query(cen[t], k=min(24, len(source)))
        near = np.atleast_1d(near)
        facing = [c for c in near if np.dot(snorm[c], tnorm[t]) > 0]
        same = [c for c in facing if source.M[c] == target.M[t]]
        pick = same[0] if same else (facing[0] if facing else near[0])
        m = source.M[pick]
        M[t] = m
        # one face of the real side gives the whole triangle its picture: its own map of the surface is carried on past its edges
        best = pick
        a, b, c_ = source.T[best]
        e1, e2 = b - a, c_ - a
        g = np.array([[e1 @ e1, e1 @ e2], [e1 @ e2, e2 @ e2]])
        ua = source.U[best]
        for i in range(3):
            d = target.T[t, i] - a
            st = np.linalg.solve(g, np.array([d @ e1, d @ e2])) if abs(np.linalg.det(g)) > 1e-16 else np.zeros(2)
            st = np.clip(st, -6, 7)
            U[t, i] = ua[0] + st[0] * (ua[1] - ua[0]) + st[1] * (ua[2] - ua[0])
    # where the corners reached different islands of the picture the triangle is stretched over them: keep what it had
    c2 = lambda x, t: abs((x[t, 1, 0] - x[t, 0, 0]) * (x[t, 2, 1] - x[t, 0, 1]) - (x[t, 1, 1] - x[t, 0, 1]) * (x[t, 2, 0] - x[t, 0, 0])) / 2
    new = np.array([c2(U, t) for t in range(len(U))])
    old = np.array([c2(target.U, t) for t in range(len(U))])
    bad = (new > 2.5 * old + 1e-9) | (new < 0.4 * old - 1e-9)
    U[bad] = target.U[bad]
    M[bad] = target.M[bad]
    return Soup(target.T, U, target.N, M)


CAP = 0.06           # metres: a corner that would have to move further than this stays where it is, and is listed
NEAR = 0.05          # metres: a corner this close to the mirror image is left alone; at 256 m nobody sees less


def smooth_normals(s, rows):
    """the normals of the corners of `rows`: the faces that meet at a place and lean less than 50 degrees apart are averaged"""
    fn = np.cross(s.T[:, 1] - s.T[:, 0], s.T[:, 2] - s.T[:, 0])
    ln = np.linalg.norm(fn, axis=1)
    fn = fn / np.where(ln > 0, ln, 1)[:, None]
    at = collections.defaultdict(list)
    for t in rows:
        for i in range(3):
            at[tuple(np.round(s.T[t, i] / WELD).astype(np.int64))].append(t)
    for t in rows:
        for i in range(3):
            m = np.zeros(3)
            for o in at[tuple(np.round(s.T[t, i] / WELD).astype(np.int64))]:
                if fn[o] @ fn[t] > 0.64:
                    m += fn[o] * ln[o]
            m = m / (np.linalg.norm(m) or 1.0)
            s.N[t, i] = m if m @ s.N[t, i] >= 0 else -m          # it keeps the side the file had it on


def snap(s, rows, ref):
    """moves each vertex of the triangles `rows` of `s` to the nearest place on the mirror image of the surface `ref`, among the
    faces that lean the same way, unless it is within NEAR of it already or would move further than CAP. A place that several
    triangles share goes to the one place, so that what was joined stays joined; the normals are made again.
    -> the number of vertices that stayed for being too far from anything"""
    pts = s.T[rows].reshape(-1, 3)
    X = pts - pts.mean(0)
    if len(pts) >= 3:
        ex = np.sort(np.ptp(X @ np.linalg.svd(X, full_matrices=False)[2].T, axis=0))[::-1]
        if ex[2] < 0.05 and ex[1] < 0.6:
            return 0                  # a strip or a plate sits on a skin by a centimetre or two: move it and it goes under, or stands off
    if not len(rows) or not len(ref):
        return 0
    mir = ref.T[:, [0, 2, 1]] * [1, 1, -1]
    mn = np.cross(mir[:, 1] - mir[:, 0], mir[:, 2] - mir[:, 0])
    mn = mn / np.maximum(np.linalg.norm(mn, axis=1), 1e-12)[:, None]
    tree = cKDTree(mir.mean(axis=1))
    nsum = collections.defaultdict(lambda: np.zeros(3))
    ncount = collections.Counter()
    for r in rows:
        for i in range(3):
            nsum[tuple(np.round(s.T[r, i] / WELD).astype(np.int64))] += s.N[r, i]
            ncount[tuple(np.round(s.T[r, i] / WELD).astype(np.int64))] += 1
    moved, far = {}, 0
    for r in rows:
        for i in range(3):
            p = s.T[r, i]
            k = tuple(np.round(p / WELD).astype(np.int64))
            if k in moved:
                continue
            if abs(p[2]) < 1e-4:
                moved[k] = np.array([p[0], p[1], 0.0])
                continue
            # a place where faces of both windings meet (a thin skin drawn twice) has no side to match: the nearest will do
            ambiguous = np.linalg.norm(nsum[k]) < 0.5 * ncount[k]
            nv = nsum[k] / (np.linalg.norm(nsum[k]) or 1.0)
            _, near = tree.query(p, k=min(16, len(mir)))
            best, bd = None, None
            for c in np.atleast_1d(near):
                if not ambiguous and mn[c] @ nv < 0.2:
                    continue
                a, b, c_ = mir[c]
                w = closest(p, a, b, c_)
                q = w[0] * a + w[1] * b + w[2] * c_
                d = np.linalg.norm(q - p)
                if bd is None or d < bd:
                    best, bd = q, d
            if best is None or bd > CAP:
                moved[k] = p
                far += 1
            else:
                moved[k] = p if bd < NEAR else best
    # a corner that turns its triangle inside out, or squeezes it to nothing, stays; so do its neighbours' shares of it
    orig = {}
    for r in rows:
        for i in range(3):
            orig.setdefault(tuple(np.round(s.T[r, i] / WELD).astype(np.int64)), s.T[r, i].copy())
    for _ in range(4):
        bad = set()
        for r in rows:
            ks = [tuple(np.round(s.T[r, i] / WELD).astype(np.int64)) for i in range(3)]
            a = np.cross(s.T[r, 1] - s.T[r, 0], s.T[r, 2] - s.T[r, 0])
            b = np.cross(moved[ks[1]] - moved[ks[0]], moved[ks[2]] - moved[ks[0]])
            if np.linalg.norm(a) > 1e-9 and (a @ b <= 0.1 * np.linalg.norm(a) * np.linalg.norm(b) or np.linalg.norm(b) < 0.2 * np.linalg.norm(a)):
                bad.update(ks)
        if not bad:
            break
        for k in bad:
            moved[k] = orig[k]
    before = {}
    for r in rows:
        before[r] = np.cross(s.T[r, 1] - s.T[r, 0], s.T[r, 2] - s.T[r, 0])
    changed = set()
    for r in rows:
        for i in range(3):
            q = moved[tuple(np.round(s.T[r, i] / WELD).astype(np.int64))]
            if np.any(q != s.T[r, i]):
                s.T[r, i] = q
                changed.add(r)
    # the normals turn with their faces, by the turn that the face made, so that a smooth surface stays as smooth as it was
    for r in changed:
        a = before[r]
        b = np.cross(s.T[r, 1] - s.T[r, 0], s.T[r, 2] - s.T[r, 0])
        na, nb = np.linalg.norm(a), np.linalg.norm(b)
        if na < 1e-12 or nb < 1e-12:
            continue
        a, b = a / na, b / nb
        ax = np.cross(a, b)
        sn, cs = np.linalg.norm(ax), a @ b
        if sn < 0.05:
            continue
        k = ax / sn
        for i in range(3):
            v = s.N[r, i]
            s.N[r, i] = v * cs + np.cross(k, v) * sn + k * (k @ v) * (1 - cs)
    return far


def symmetrise(parts):
    """parts: {name: Soup}, changed where it stands. -> [what was left as it is]"""
    comps = []
    for name, s in parts.items():
        for idx in components(s.T):
            z = s.T[idx][..., 2]
            area = np.linalg.norm(np.cross(s.T[idx][:, 1] - s.T[idx][:, 0], s.T[idx][:, 2] - s.T[idx][:, 0]), axis=1) / 2
            pts = s.T[idx].reshape(-1, 3)
            comps.append(dict(part=name, idx=idx, zmin=z.min(), zmax=z.max(), area=area.sum(),
                              centre=(s.T[idx].mean(axis=1) * area[:, None]).sum(0) / (area.sum() or 1.0),
                              lo=pts.min(0), hi=pts.max(0)))
    left = []
    pos = [c for c in comps if c['zmin'] >= -EPS and c['zmax'] > EPS]
    neg = [c for c in comps if c['zmax'] <= EPS and c['zmin'] < -EPS]
    both = [c for c in comps if c['zmin'] < -EPS and c['zmax'] > EPS]
    for c in both:
        s = parts[c['part']]
        if abs(c['zmin'] + c['zmax']) > 0.35 * (c['zmax'] - c['zmin']):
            left.append('%s: a piece across the plane but lopsided, %d triangles' % (os.path.basename(c['part']), len(c['idx'])))
            continue
        cz = s.T[c['idx']].mean(axis=1)[:, 2]
        posrows = c['idx'][cz >= 0]
        negrows = c['idx'][cz < 0]
        far = snap(s, negrows, s.take(posrows))
        if far:
            left.append('%s: %d corners of a piece across the plane stayed, too far from the mirror image' % (os.path.basename(c['part']), far))
    free = list(pos)
    for n in neg:
        best, bd = None, None
        for p in free:
            d = np.linalg.norm(p['centre'] * [1, 1, -1] - n['centre'])
            ext = np.maximum(p['hi'] - p['lo'], n['hi'] - n['lo']).max()
            ratio = (p['area'] + 1e-9) / (n['area'] + 1e-9)
            if d < max(0.12, 0.25 * ext) and 0.4 < ratio < 2.5 and (bd is None or d < bd):
                best, bd = p, d
        if best is None:
            left.append('%s: a piece on the negative side with no twin, %d triangles, at %s' % (os.path.basename(n['part']), len(n['idx']), np.round(n['centre'], 2)))
            continue
        free = [p for p in free if p is not best]
        far = snap(parts[n['part']], n['idx'], parts[best['part']].take(best['idx']))
        if far:
            left.append('%s: %d corners of a piece at %s stayed, too far from the mirror image' % (os.path.basename(n['part']), far, np.round(n['centre'], 2)))
    for p in free:
        left.append('%s: a piece on the positive side with no twin, %d triangles, at %s' % (os.path.basename(p['part']), len(p['idx']), np.round(p['centre'], 2)))
    return left


def run(name, dry=False, level='-lod'):
    """moves the vertices in the files where they stand: only the places in the `v` lines change, so that the faces, the
    vertices they share, their order, their shades, texture coordinates and normals are as they were"""
    d = os.path.join(ROOT, name)
    files = [f for f in sorted(glob.glob(os.path.join(d, '*%s.obj' % level))) if not os.path.basename(f).startswith('propeller')]
    parts = {f: read(f) for f in files}
    before = {f: s.T.copy() for f, s in parts.items()}
    n = sum(len(s) for s in parts.values())
    left = symmetrise(parts)
    moved = 0
    for f, s in parts.items():
        new = {}
        for t in range(len(s)):
            for i in range(3):
                if np.any(s.T[t, i] != before[f][t, i]):
                    new[tuple(np.round(before[f][t, i] / WELD).astype(np.int64))] = s.T[t, i]
        if not new:
            continue
        lines = open(f, errors='replace').read().split('\n')
        for k, l in enumerate(lines):
            if l.startswith('v '):
                w = l.split()
                key = tuple(np.round(np.array([float(x) for x in w[1:4]]) / WELD).astype(np.int64))
                if key in new:
                    q = new[key]
                    lines[k] = 'v %.6f %.6f %.6f' % tuple(q) + (' ' + ' '.join(w[4:]) if len(w) > 4 else '')
                    moved += 1
        if not dry:
            open(f, 'w').write('\n'.join(lines))
    return n, moved, left


if __name__ == '__main__':
    a = [x for x in sys.argv[1:] if not x.startswith('--')]
    for n in a:
        level = '-lod2' if '--level=-lod2' in sys.argv else '-lod'
        b, moved, left = run(n, '--dry' in sys.argv, level)
        print('%-22s %7d triangles, %d vertices moved' % (n, b, moved))
        for l in left:
            print('   left as it is:', l)
