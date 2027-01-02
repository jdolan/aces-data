#!/usr/bin/env python3
"""Gives an aircraft's wheels legs in its -lod and -lod2 models: a wheel must be joined to the airframe.

    lodlegs.py <aircraft> ... [--check] [--level=-lod|-lod2]

A wheel of the distant models (a tyre piece) that touches nothing that reaches the airframe hangs in the air. The full model's
undercarriage is followed from the tyre: the tubes that join it, touching one another, are made into three-sided bars
(as lod2gen.py makes them) and added to the model; a leg on the negative side of the centre plane is the mirror image of its twin. Where
the full model has no such tube, a bar runs from the wheel's centre to the nearest airframe that is above it. `--check` only lists the
wheels that hang, and exits 1 if any does. Run with the python of ~/Coding/aces-sources/lod/venv (numpy, scipy).
"""
import collections
import fnmatch
import glob
import os
import sys

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import lod2gen as G
import lodsym as S

TOUCH = 0.08        # metres: pieces this close touch
HOLD = 0.06         # metres: a tube of the full model this close to a leg joins it
TYRE = ('rubber*', 'tyre*', 'tire*')
LEVELS = ('-lod', '-lod2')
SKIP = ('zeppelin-l30',)        # an airship has no wheels; its `rubber` is something else


def surface(T, h=TOUCH):
    """points on the triangles' surface, no further than h/2 apart -> (points, triangle index)"""
    pts, who = [], []
    e = np.maximum.reduce([np.linalg.norm(T[:, (i + 1) % 3] - T[:, i], axis=1) for i in range(3)])
    n = np.maximum(1, np.ceil(e / h).astype(int))
    for k in np.unique(n):
        idx = np.nonzero(n == k)[0]
        for a in range(k + 1):
            for b in range(k + 1 - a):
                w = np.array([a, b, k - a - b], float) / k
                pts.append(np.einsum('i,nij->nj', w, T[idx]))
                who.append(idx)
    return np.vstack(pts), np.concatenate(who)


def joined(soup):
    """-> (component of each triangle after touching pieces are merged, the weld's first-pass components)"""
    comps = S.components(soup.T)
    lab = np.zeros(len(soup), int)
    for c, idx in enumerate(comps):
        lab[idx] = c
    parent = list(range(len(comps)))

    def find(a):
        while parent[a] != a:
            parent[a] = parent[parent[a]]
            a = parent[a]
        return a
    P, who = surface(soup.T)
    cl = lab[who]
    cell = np.floor(P / TOUCH).astype(np.int64)
    at = collections.defaultdict(set)
    for k, c in set(zip(map(tuple, cell), cl)):
        at[k].add(c)
    offs = [(i, j, k) for i in (-1, 0, 1) for j in (-1, 0, 1) for k in (-1, 0, 1)]
    for k, cs in list(at.items()):
        for o in offs:
            for c in at.get((k[0] + o[0], k[1] + o[1], k[2] + o[2]), ()):
                for d in cs:
                    if c != d:
                        parent[find(c)] = find(d)
    return np.array([find(l) for l in lab]), lab


def wheels_of(soup):
    """-> triangle index arrays, one per tyre piece (a tyre of the soup, as it was made)"""
    out = []
    for idx in S.components(soup.T):
        if np.mean([G.fnm(m, TYRE) for m in soup.M[idx]]) > 0.3:
            _, e, _ = G.pca(soup.T[idx])
            if np.sort(e)[-1] > 0.25:
                out.append(idx)
    return out


def hanging(soup):
    """-> the tyre pieces that do not reach the airframe (the largest thing, by area, once pieces that touch are one)"""
    who, _ = joined(soup)
    area = np.linalg.norm(np.cross(soup.T[:, 1] - soup.T[:, 0], soup.T[:, 2] - soup.T[:, 0]), axis=1) / 2
    tot = collections.Counter()
    for c, a in zip(who, area):
        tot[c] += a
    body = max(tot, key=tot.get)
    return [w for w in wheels_of(soup) if who[w[0]] != body], body, who


def full_rods(name):
    d = os.path.join(S.ROOT, name)
    files = [f for f in sorted(glob.glob(os.path.join(d, '*.obj'))) if '-lod' not in os.path.basename(f) and not os.path.basename(f).startswith('propeller')]
    s = S.Soup.cat([S.read(f) for f in files])
    rods, tyres = [], []
    for idx in S.components(s.T):
        c = s.take(idx)
        vt, e, ctr = G.pca(c.T)
        srt = np.sort(e)[::-1]
        if srt[0] > 0.2 and 0.011 <= srt[1] <= 0.16 and srt[2] > 0.3 * srt[1] and srt[1] < 0.4 * srt[0]:
            mat = collections.Counter(c.M).most_common(1)[0][0]
            rods.append(dict(T=c.T, axes=vt, e=e, centre=ctr, mat=mat, uv=c.U.reshape(-1, 2).mean(0)))
        elif G.fnm(collections.Counter(c.M).most_common(1)[0][0], TYRE) and srt[0] > 0.25:
            tyres.append(c)
    return rods, tyres


def legs_for(wheel, rods, body_pts):
    """the tubes of the full model that run from a wheel to the airframe, as bars"""
    c = wheel.T.reshape(-1, 3)
    centre = (c.min(0) + c.max(0)) / 2
    reach = np.linalg.norm(c - centre, axis=1).max() * 1.05
    seen, queue, got = set(), [], []
    for i, r in enumerate(rods):
        if np.linalg.norm(r['T'].reshape(-1, 3) - centre, axis=1).min() < reach + HOLD:
            queue.append(i); seen.add(i)
    while queue:
        i = queue.pop()
        got.append(i)
        a = rods[i]['T'].reshape(-1, 3)
        for j, r in enumerate(rods):
            if j not in seen and np.linalg.norm(r['T'].reshape(-1, 3)[:, None] - a[None, ::4], axis=2).min() < HOLD:
                seen.add(j); queue.append(j)
    return [rods[i] for i in got]


def run(name, level, check=False):
    d = os.path.join(S.ROOT, name)
    if level == '-lod2':
        files = [os.path.join(d, name + '-lod2.obj')]
        target = files[0]
    else:
        files = sorted(f for f in glob.glob(os.path.join(d, '*-lod.obj')) if not os.path.basename(f).startswith('propeller'))
        target = os.path.join(d, 'wheels-lod.obj') if os.path.exists(os.path.join(d, 'wheels-lod.obj')) else os.path.join(d, name + '-lod.obj')
    have = S.Soup.cat([S.read(f) for f in files])
    hang, body, who = hanging(have)
    if check or not hang:
        return len(hang), 0
    rods, _ = full_rods(name)
    pos = []
    for w in hang:
        c = have.T[w].reshape(-1, 3)
        if (c.min(0)[2] + c.max(0)[2]) / 2 >= -S.EPS:
            pos.append((c.min(0) + c.max(0)) / 2)
    new = []
    for w in hang:
        c = have.T[w].reshape(-1, 3)
        centre = (c.min(0) + c.max(0)) / 2
        if centre[2] < -S.EPS and any(abs(centre[2] + q[2]) < 0.3 and abs(centre[0] - q[0]) < 0.3 for q in pos):
            continue                                  # its twin on the positive side hangs too: the twin's legs are mirrored below
        for r in legs_for(have.take(w), rods, None):
            new.append(G.bar(r['axes'], np.array([r['e'][0], max(r['e'][1], 0.045), max(r['e'][2], 0.045)]), r['centre'], r['mat'], r['uv']))
    new += [S.mirror(x) for x in list(new) if x.T[..., 2].min() >= -S.EPS and any(abs(x.T[..., 2].mean() + q[2]) < 1.5 for q in pos)]
    soup = S.Soup.cat([have] + new)
    hang2, body, who = hanging(soup)
    extra = []
    if hang2:                                        # no tubes to follow: a bar from the wheel's centre to the airframe above it
        P, wh = surface(soup.T)
        bodypts = P[who[wh] == body]
        mat = collections.Counter(m for m in soup.M if not G.fnm(m, TYRE)).most_common(1)[0][0]
        pos2 = [(soup.T[w].reshape(-1, 3).min(0) + soup.T[w].reshape(-1, 3).max(0)) / 2 for w in hang2]
        pos2 = [q for q in pos2 if q[2] >= -S.EPS]
        for w in hang2:
            c = soup.T[w].reshape(-1, 3)
            centre = (c.min(0) + c.max(0)) / 2
            if centre[2] < -S.EPS and any(abs(centre[2] + q[2]) < 0.3 and abs(centre[0] - q[0]) < 0.3 for q in pos2):
                continue
            up = bodypts[(bodypts[:, 1] > centre[1] + 0.1) & (np.abs(bodypts[:, 0] - centre[0]) < 1.5) & (np.abs(bodypts[:, 2]) < abs(centre[2]) + 0.1)]
            if not len(up):
                continue
            top = up[np.argmin(np.linalg.norm(up - centre, axis=1))]
            ln = np.linalg.norm(top - centre)
            ax = (top - centre) / ln
            tmp = np.cross(ax, [0, 0, 1.0])
            if np.linalg.norm(tmp) < 0.1:
                tmp = np.cross(ax, [1.0, 0, 0])
            b = tmp / np.linalg.norm(tmp)
            extra.append(G.bar(np.array([ax, b, np.cross(ax, b)]), np.array([ln, 0.05, 0.05]), (top + centre) / 2, mat, (0.5, 0.5)))
        extra += [S.mirror(x) for x in list(extra) if x.T[..., 2].min() >= -S.EPS and any(abs(x.T[..., 2].mean() + q[2]) < 0.3 for q in pos2)]
    add = S.Soup.cat(new + extra)
    soup = S.Soup.cat([S.read(target), add])
    hang2, _, _ = hanging(S.Soup.cat([have, add]))
    S.write(target, soup, '# with legs for its wheels\n')
    return len(hang2), len(new)


if __name__ == '__main__':
    names = [a for a in sys.argv[1:] if not a.startswith('--')]
    levels = [a.split('=')[1] for a in sys.argv[1:] if a.startswith('--level=')] or list(LEVELS)
    if '--all' in sys.argv:
        names = sorted(os.listdir(S.ROOT))
    status = 0
    for n in names:
        if n in SKIP or not os.path.exists(os.path.join(S.ROOT, n, n + '-lod2.obj')):
            continue
        for lv in levels:
            left, made = run(n, lv, '--check' in sys.argv)
            print('%-20s %-6s wheels hanging: %d  bars added: %d' % (n, lv, left, made))
            status |= bool(left)
    sys.exit(status)
