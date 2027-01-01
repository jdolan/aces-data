#!/usr/bin/env python3
"""Puts back the struts and undercarriage legs that lod2blender.py leaves out of a 768 m model (#1367).

    lodstruts.py <aircraft> ...

lod2blender.py keeps a piece by its material, so a strut made of a skin's material (a leg in the cowl's, a wing strut in the
paint's) is collapsed away with the skin, and the wheels hang in the air. This adds, from each <part>-lod.obj, every loose piece
that is a strut or a leg by its shape (a rod 2 to 15 cm thick and over half a metre long), as it is, unless the -lod2.obj has a
piece there already. A wire is thinner, and lodwires.py takes it out. It reads the full model's parts (AIRCRAFT, or the names given). Run it after
lod.py and lod2blender.py, with the python of
~/Coding/aces-sources/lod/venv.
"""
import collections
import fnmatch
import glob
import os
import sys

import numpy as np

ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..', '..', 'target', 'aces', 'models', 'aircraft')
LONG, THIN, THICK = 0.5, 0.02, 0.15


def load(path):
    V, T, N, F, mat = [], [], [], [], ''
    for l in open(path, errors='replace'):
        p = l.split()
        if not p:
            continue
        if p[0] == 'v':
            V.append([float(x) for x in p[1:4]])
        elif p[0] == 'vt':
            T.append(l)
        elif p[0] == 'vn':
            N.append(l)
        elif p[0] == 'usemtl':
            mat = l.strip()
        elif p[0] == 'f':
            F.append(([tuple(int(i) - 1 if i else -1 for i in (t.split('/') + ['', ''])[:3]) for t in p[1:]], mat))
    return np.array(V), T, N, F


def pieces(path):
    """-> [(faces, extents, centre)] of each loose piece, its faces joined by places that agree to a millimetre"""
    V, T, N, F = load(path)
    if not F:
        return V, T, N, []
    key = {}
    idx = [key.setdefault(tuple(np.round(v, 3)), len(key)) for v in V]
    parent = list(range(len(key)))

    def find(a):
        while parent[a] != a:
            parent[a] = parent[parent[a]]
            a = parent[a]
        return a
    for q, _ in F:
        for t in q[1:]:
            parent[find(idx[t[0]])] = find(idx[q[0][0]])
    groups = collections.defaultdict(list)
    for f in F:
        groups[find(idx[f[0][0][0]])].append(f)
    P = np.array(list(key))
    out = []
    for fs in groups.values():
        ids = sorted({idx[t[0]] for q, _ in fs for t in q})
        X = P[ids]
        c = X.mean(0)
        _, _, vt = np.linalg.svd(X - c, full_matrices=False)
        out.append((fs, np.sort(np.ptp((X - c) @ vt.T, axis=0))[::-1], c))
    return V, T, N, out


# an undercarriage's legs are joined to the fuselage, so no loose piece finds them: the faces of the body below this height (the
# model's up axis is y, in metres) are the legs and the axle. Set by eye, for each aircraft whose 768 m wheels hang in the air.
# those whose 768 m legs and struts were lost and are put back; a fleet-wide run adds too much (and twice over), so the rest are
# judged by eye and named here one at a time
AIRCRAFT = ['siemens-d4', 'bristol-scout', 'aeg-g4']
SKIP = ['gun*', 'spandau*', 'lewis*', 'vickers*', 'jacket*', 'engine*', 'cylinder*', 'cockpit*', 'leather*', 'interior*', 'propeller*',
        'prop*', 'gunsteel*', 'wire*', 'rigging*', 'cable*', 'thread*', 'string*']      # rods that are not struts or legs


def add(name, suffix):
    d = os.path.join(ROOT, name)
    target = os.path.join(d, name + suffix + '.obj')
    if not os.path.exists(target):
        return 0
    have = pieces(target)[3]
    V2, T2, N2, F2 = load(target)
    text, added = [], 0
    for src in sorted(glob.glob(os.path.join(d, '*.obj'))):       # the full model's parts: lod.py's simplifying lost these
        if 'lod' in os.path.basename(src) or os.path.basename(src).startswith(('propeller', 'wheels', 'aileron', 'elevator', 'rudder')):
            continue
        V, T, N, ps = pieces(src)
        for fs, e, c in ps:
            if not (e[0] > LONG and THIN <= e[1] <= THICK and e[2] <= THICK):
                continue
            if any(fnmatch.fnmatchcase(fs[0][1].split('/')[-1], q) for q in SKIP):
                continue
            if any(np.linalg.norm(c - hc) < 0.15 and abs(e[0] - he[0]) < 0.25 for _, he, hc in have):
                continue
            vi = sorted({t[0] for q, _ in fs for t in q})
            ti = sorted({t[1] for q, _ in fs for t in q if t[1] >= 0})
            ni = sorted({t[2] for q, _ in fs for t in q if t[2] >= 0})
            text.append((V[vi], [T[i] for i in ti], [N[i] for i in ni], fs, vi, ti, ni))
            added += sum(len(q) - 2 for q, _ in fs)
    if not text:
        return 0
    nv = len(open(target).read().split('\nv ')) - 1
    lines = open(target).read().split('\n')
    counts = [sum(1 for l in lines if l.startswith(p + ' ')) for p in ('v', 'vt', 'vn')]
    out = []
    for vs, ts, ns, fs, vi, ti, ni in text:
        for v in vs:
            out.append('v %.6f %.6f %.6f' % tuple(v))
        out += [l.rstrip('\n') for l in ts] + [l.rstrip('\n') for l in ns]
        mv = {o: counts[0] + k + 1 for k, o in enumerate(vi)}
        mt = {o: counts[1] + k + 1 for k, o in enumerate(ti)}
        mn = {o: counts[2] + k + 1 for k, o in enumerate(ni)}
        counts = [counts[0] + len(vi), counts[1] + len(ti), counts[2] + len(ni)]
        # the new v lines have to come before their faces, and the numbers of the older ones stand: the faces go after all
        cur = ''
        for q, m in fs:
            if m != cur:
                out.append(m)
                cur = m
            out.append('f ' + ' '.join('%d/%s/%s' % (mv[t[0]], mt.get(t[1], ''), mn.get(t[2], '')) if t[1] >= 0 or t[2] >= 0
                                        else str(mv[t[0]]) for t in q))
    with open(target, 'a') as f:
        f.write('\n'.join(out) + '\n')
    return added


if __name__ == '__main__':
    for n in sys.argv[1:] or AIRCRAFT:
        print(n, 'struts added to -lod and -lod2, triangles:', add(n, '-lod'), add(n, '-lod2'))
