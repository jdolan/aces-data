#!/usr/bin/env python3
"""Puts the struts, legs and booms that lod2blender.py drops back into an aircraft's 768 m model, as simple bars (#1367).

    lod2gen.py <aircraft> [--dry]

The -lod parts are read (the propeller's are not), each loose piece is found, and a strut, an undercarriage leg or a tail boom is made into

    a bar, for a strut, an undercarriage leg or a tail boom: one three-sided prism between its two real ends, as thick as it is,
        with the one colour of its material;
Each bar on the negative side of the centre plane is the mirror image of its twin on the positive side. The bars are added to the
-lod2.obj that lod2blender.py made from the symmetrical -lod parts, where it has nothing near the strut; lodsym.py then makes the
skins symmetrical (`lodsym.py <aircraft> --level=-lod2`). Run it with the python of ~/Coding/aces-sources/lod/venv.
"""
import collections
import ctypes
import fnmatch
import glob
import os
import sys

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import lod as L
import lodsym as S

TYRES = ('rubber*', 'tyre*', 'tire*')
SMALL = 0.15             # metres: a loose piece no larger than this, every way, is under a pixel at 768 m
SIDES = 8
ERROR = 0.15            # metres: how far a simplified skin may lie from the one it stands for


def fnm(name, pats):
    import fnmatch
    return any(fnmatch.fnmatchcase(name.split('/')[-1], p) for p in pats)


def pca(T):
    pts = T.reshape(-1, 3)
    c = (pts.min(0) + pts.max(0)) / 2
    _, _, vt = np.linalg.svd(pts - pts.mean(0), full_matrices=False)
    q = (pts - c) @ vt.T
    e = q.max(0) - q.min(0)
    mid = (q.max(0) + q.min(0)) / 2
    return vt, e, c + mid @ vt          # axes (rows), extents along them, the centre of the box in those axes


PIPE = 0.07       # an exhaust pipe's thickness, metres


def bar(vt, e, c, material, uv):
    a, b, d = vt
    r = max(0.016, (e[1] + e[2]) / 4 * 1.15)
    ang = [np.pi / 2 + k * 2 * np.pi / 3 for k in range(3)]
    ring = [b * np.cos(t) * r + d * np.sin(t) * r for t in ang]
    A, B = c - a * e[0] / 2, c + a * e[0] / 2
    V = [A + x for x in ring] + [B + x for x in ring]
    tris = []
    for k in range(3):
        j = (k + 1) % 3
        tris += [(k, j, 3 + j), (k, 3 + j, 3 + k)]
    tris += [(0, 2, 1), (3, 4, 5)]
    return tris_to_soup(np.array(V), tris, material, uv)


def prism(vt, e, c, material, uv):
    """a wheel: the axis is the least extent"""
    order = np.argsort(e)
    ax, u, v = vt[order[0]], vt[order[2]], vt[order[1]]
    w, r = e[order[0]], max(e[order[1]], e[order[2]]) / 2
    ang = [k * 2 * np.pi / SIDES for k in range(SIDES)]
    ring = [u * np.cos(t) * r + v * np.sin(t) * r for t in ang]
    A, B = c - ax * w / 2, c + ax * w / 2
    V = [A + x for x in ring] + [B + x for x in ring] + [A, B]
    tris = []
    for k in range(SIDES):
        j = (k + 1) % SIDES
        tris += [(k, j, SIDES + j), (k, SIDES + j, SIDES + k), (2 * SIDES, j, k), (2 * SIDES + 1, SIDES + k, SIDES + j)]
    return tris_to_soup(np.array(V), tris, material, uv)


def tris_to_soup(V, tris, material, uv):
    T = np.array([[V[i] for i in t] for t in tris])
    cen = V.mean(0)
    N, keep = [], []
    for k, t in enumerate(T):
        n = np.cross(t[1] - t[0], t[2] - t[0])
        if np.dot(n, t.mean(0) - cen) < 0:            # outward
            T[k] = t[[0, 2, 1]]
            n = -n
        N.append([n / (np.linalg.norm(n) or 1.0)] * 3)
    return S.Soup(T, np.tile(np.array(uv, float), (len(T), 3, 1)), np.array(N), [material] * len(T))


def smooth_normals(s):
    """normals of a piece: the faces that meet at a place and lean less than 50 degrees apart are averaged"""
    fn = np.cross(s.T[:, 1] - s.T[:, 0], s.T[:, 2] - s.T[:, 0])
    ln = np.linalg.norm(fn, axis=1)
    fn = fn / np.where(ln > 0, ln, 1)[:, None]
    at = collections.defaultdict(list)
    for t in range(len(s)):
        for i in range(3):
            at[tuple(np.round(s.T[t, i] / 0.001).astype(np.int64))].append(t)
    N = s.N.copy()
    for t in range(len(s)):
        for i in range(3):
            m = np.zeros(3)
            for o in at[tuple(np.round(s.T[t, i] / 0.001).astype(np.int64))]:
                if fn[o] @ fn[t] > 0.64:
                    m += fn[o] * ln[o]
            N[t, i] = m / (np.linalg.norm(m) or 1.0)
    return S.Soup(s.T, s.U, N, s.M)


def simplify(s, target):
    """a piece reduced to about `target` triangles, its pictures kept where they are"""
    if len(s) <= target:
        return s
    key, P, A, idx = {}, [], [], []
    for t in range(len(s)):
        for i in range(3):
            k = (tuple(np.round(s.T[t, i] / 0.001).astype(np.int64)), tuple(np.round(s.U[t, i], 3)))
            if k not in key:
                key[k] = len(P)
                P.append(s.T[t, i])
                A.append([1, 1, 1, s.U[t, i, 0], s.U[t, i, 1], 0, 0, 0])
            idx.append(key[k])
    P = np.array(P, np.float32)
    A = np.array(A, np.float32)
    idx = np.array(idx, np.uint32)
    mats = np.array([0] * len(idx))
    W = np.array([0.02, 0.02, 0.02, L.UV_WEIGHT, L.UV_WEIGHT, 0, 0, 0], np.float32)
    seam = {}
    for n, k in enumerate(key):
        seam.setdefault(k[0], set()).add(k[1])
    lock = np.array([1 if len(seam[k[0]]) > 1 else 0 for k in key], np.uint8)
    out = np.zeros_like(idx)
    err = ctypes.c_float(0)
    Pt = ctypes.POINTER
    n = L._f(out.ctypes.data_as(Pt(ctypes.c_uint)), idx.ctypes.data_as(Pt(ctypes.c_uint)), len(idx),
             P.ctypes.data_as(Pt(ctypes.c_float)), len(P), 12, A.ctypes.data_as(Pt(ctypes.c_float)), A.shape[1] * 4,
             W.ctypes.data_as(Pt(ctypes.c_float)), len(W), lock.ctypes.data_as(Pt(ctypes.c_ubyte)), target * 3, ERROR, 4, ctypes.byref(err))
    tris = out[:n].reshape(-1, 3)
    # the triangles of the source that the result stands on: each keeps its material from the source triangle it sits on
    from scipy.spatial import cKDTree
    tree = cKDTree(s.T.mean(axis=1))
    Tn = P[tris]
    Un = A[tris][..., 3:5]
    _, near = tree.query(Tn.mean(axis=1))
    return S.Soup(Tn.astype(float), Un.astype(float), np.zeros_like(Tn, float), s.M[near])


def pieces(name):
    d = os.path.join(S.ROOT, name)
    files = [f for f in sorted(glob.glob(os.path.join(d, '*-lod.obj'))) if not os.path.basename(f).startswith('propeller')]
    parts = {f: S.read(f) for f in files}
    out = []
    for f, s in parts.items():
        for idx in S.components(s.T):
            c = s.take(idx)
            z = c.T[..., 2]
            area = np.linalg.norm(np.cross(c.T[:, 1] - c.T[:, 0], c.T[:, 2] - c.T[:, 0]), axis=1).sum() / 2
            vt, e, ctr = pca(c.T)
            mat = collections.Counter(c.M).most_common(1)[0][0]
            uv = c.U.reshape(-1, 2).mean(0)
            out.append(dict(part=f, soup=c, zmin=z.min(), zmax=z.max(), area=area, axes=vt, e=e, centre=ctr, mat=mat, uv=uv))
    return out


def classify(p):
    e = p['e']
    srt = np.sort(e)[::-1]
    if srt[0] < SMALL:
        return 'gone'
    if fnm(p['mat'], TYRES) and srt[0] < 1.2 and srt[1] > 0.6 * srt[0] and srt[2] < 0.6 * srt[0]:
        return 'tyre'
    if srt[0] > 0.3 and 0.015 <= srt[1] <= 0.25 and srt[2] > 0.2 * srt[1] and srt[1] < 0.35 * srt[0]:
        return 'rod'
    return 'skin'


def run(name, dry=False):
    """puts a bar for each strut, leg and boom of the -lod parts that the -lod2.obj has none near, mirrored from its twin"""
    d = os.path.join(S.ROOT, name)
    target = os.path.join(d, name + '-lod2.obj')
    have = S.read(target)
    # an exhaust is a pipe, and one bar as thick as the pipe is enough: from the -lod parts, the long ones on the positive side, and mirrored
    pipes = []
    keep = np.ones(len(have), bool)
    for idx in S.components(have.T):
        if fnmatch.fnmatchcase(have.M[idx[0]].split('/')[-1], 'exhaust*'):
            keep[idx] = False
    for p in pieces(name):
        if fnmatch.fnmatchcase(p['mat'].split('/')[-1], 'exhaust*') and p['e'][0] > 1.0 and p['zmin'] >= -S.EPS:
            pipes.append(bar(p['axes'], np.array([p['e'][0], PIPE, PIPE]), p['centre'], p['mat'], p['uv']))
    # a wheel is an eight-sided prism on its axle, from the -lod parts' tyres, where the collapse left it in shreds
    # (lod2blender does it itself for an aircraft with a `wheels` part)
    tyres = [] if os.path.exists(os.path.join(d, 'wheels-lod.obj')) else [p for p in pieces(name) if classify(p) == 'tyre']
    if tyres:
        for idx in S.components(have.T):
            if fnmatch.fnmatchcase(have.M[idx[0]].split('/')[-1], 'rubber*') or fnmatch.fnmatchcase(have.M[idx[0]].split('/')[-1], 'tyre*'):
                keep[idx] = False
        wheels = [prism(p['axes'], p['e'], p['centre'], p['mat'], p['uv']) for p in tyres]
    else:
        wheels = []
    removed = int((~keep).sum())
    have = have.take(np.nonzero(keep)[0])
    hc = [(pca(have.take(i).T)[2], np.sort(pca(have.take(i).T)[1])[::-1]) for i in S.components(have.T)]
    ps = pieces(name)
    E = S.EPS
    rods = [p for p in ps if classify(p) == 'rod' and not fnmatch.fnmatchcase(p['mat'].split('/')[-1], 'exhaust*')]      # a pipe is made below
    for p in rods:
        p['side'] = 'both' if (p['zmin'] < -E and p['zmax'] > E) else ('neg' if p['zmax'] <= E and p['zmin'] < -E else 'pos')
    free = [p for p in rods if p['side'] == 'pos']
    twin, left = {}, []
    for n in [p for p in rods if p['side'] == 'neg']:
        best, bd = None, None
        for q in free:
            dd = np.linalg.norm(q['centre'] * [1, 1, -1] - n['centre'])
            if dd < 0.25 and abs(q['e'][0] - n['e'][0]) < 0.3 * q['e'][0] + 0.05 and (bd is None or dd < bd):
                best, bd = q, dd
        if best is None:
            left.append('%s: a bar on the negative side with no twin, at %s' % (os.path.basename(n['part']), np.round(n['centre'], 2)))
            continue
        free = [q for q in free if q is not best]
        twin[id(n)] = best
    for q in free:
        left.append('%s: a bar on the positive side with no twin, at %s' % (os.path.basename(q['part']), np.round(q['centre'], 2)))
    new, present = [], lambda p: any(np.linalg.norm(p['centre'] - c) < 0.25 and abs(p['e'][0] - e[0]) < 0.35 * e[0] + 0.1 for c, e in hc)
    made = {}
    for p in rods:
        if id(p) in twin or p['side'] == 'neg' and id(p) not in twin and False:
            continue
        if present(p) and p['side'] != 'neg':
            continue
        made[id(p)] = bar(p['axes'], p['e'], p['centre'], p['mat'], p['uv'])
        new.append(made[id(p)])
    for p in rods:
        if id(p) in twin and id(twin[id(p)]) in made:
            new.append(S.mirror(made[id(twin[id(p)])]))
        elif p['side'] == 'neg' and id(p) not in twin and not present(p):
            new.append(bar(p['axes'], p['e'], p['centre'], p['mat'], p['uv']))
    new += pipes + [S.mirror(x) for x in pipes] + wheels
    n = sum(len(x) for x in new)
    if (new or removed) and not dry:
        S.write(target, S.Soup.cat([have] + new), '# far version for 768 m\n')
    return n, len(new), left


if __name__ == '__main__':
    for n in [a for a in sys.argv[1:] if not a.startswith('--')]:
        tri, bars, left = run(n, '--dry' in sys.argv)
        print('%-20s bars added: %d, %d triangles' % (n, bars, tri))
        for l in left:
            print('   left as it is:', l)
