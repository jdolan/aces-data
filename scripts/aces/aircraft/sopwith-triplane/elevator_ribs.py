#!/usr/bin/env python3
"""Lines the Sopwith Triplane's elevator ribs up with its tailplane's.

    python3 -I elevator_ribs.py [AIRCRAFT_DIR]

X-Plane's model gives each half of the elevator three ribs, strips of their own 3.7 cm wide and 6 mm
proud, 0.47, 0.73 and 0.99 m off the centre line, where the tailplane's ribs lie 0.19, 0.55 and
0.83 m off it, and its tip beyond them is a fairing with none: so no elevator rib went on from a
tailplane rib, and Jay saw the tail's ribs break at the hinge. This moves each half's ribs, inmost
first, onto the tailplane's ribs that the elevator spans (those more than 0.3 m off the centre
line: the elevator's root is cut away about the rudder), and takes away the one that no tailplane
rib meets, so that the elevator's ribs, as the tailplane's, are 0.55 and 0.83 m off the centre line
and its tip is a bay of its own, as the tailplane's.

The tailplane's ribs are measured from tail.obj: its top-facing corners whose normals lean
spanwise, the flanks of its rib strips, clustered across the span. The elevator's are its
connected pieces narrower than 5 cm across the span and longer than 30 cm along the chord. A
second run finds each rib on its station and changes nothing. Positions are in the OBJ's own axes:
x toward the nose, y up, z toward the left wing.
"""
import os, sys
import numpy as np
from scipy.sparse import coo_matrix
from scipy.sparse.csgraph import connected_components

HERE = os.path.dirname(os.path.abspath(__file__))
DEFAULT = os.path.normpath(os.path.join(HERE, '..', '..', '..', '..', 'target', 'aces', 'models', 'aircraft',
                                        'sopwith-triplane'))
ROOT_CUT = 0.3          # metres off the centre line within which the elevator has no rib


def read_obj(path):
    return open(path).read().split('\n')


def tailplane_stations(lines):
    """The tailplane's ribs' places across the span (z), and its centre line's."""
    v, vn, corners, cur = [], [], set(), None
    for line in lines:
        if line.startswith('v '):
            v.append([float(x) for x in line.split()[1:4]])
        elif line.startswith('vn '):
            vn.append([float(x) for x in line.split()[1:4]])
        elif line.startswith('usemtl'):
            cur = line.split()[1]
        elif line.startswith('f ') and cur.endswith('/wings'):
            for c in line.split()[1:]:
                p = c.split('/')
                corners.add((int(p[0]) - 1, int(p[2]) - 1))
    C = np.array(sorted(corners))
    P, N = np.array(v)[C[:, 0]], np.array(vn)[C[:, 1]]
    k = (P[:, 0] > -2.42) & (P[:, 0] < -1.6) & (N[:, 1] > 0.3) & (np.abs(N[:, 2]) > 0.4) & (P[:, 1] < 0.385)
    z = np.sort(P[k, 2])
    groups = [g for g in np.split(z, np.nonzero(np.diff(z) > 0.01)[0] + 1) if len(g) >= 20]
    middles = np.array([g.mean() for g in groups])
    # the centre line's strips are the pair nearest the middle; the rest are ribs, in pairs
    order = np.argsort(np.abs(middles - np.median(middles)))
    centre = float(middles[order[:2]].mean())
    ribs = sorted(float(m) for i, m in enumerate(middles) if i not in order[:2])
    return ribs, centre


def pieces(lines):
    """The faces' connected pieces: (piece of each face line index, vertex positions)."""
    v, faces = [], []
    for i, line in enumerate(lines):
        if line.startswith('v '):
            v.append([float(x) for x in line.split()[1:4]])
        elif line.startswith('f '):
            faces.append((i, [int(c.split('/')[0]) - 1 for c in line.split()[1:]]))
    v = np.array(v)
    rows = [f for f, (_, idx) in enumerate(faces) for _ in idx]
    cols = [len(faces) + k for _, idx in faces for k in idx]
    n = len(faces) + len(v)
    _, lab = connected_components(coo_matrix((np.ones(len(rows)), (rows, cols)), shape=(n, n)), directed=False)
    return faces, lab[:len(faces)], v


def compact(lines, drop):
    """The OBJ without the face lines in `drop`, and without the vertices, texture coordinates and
    normals that no face left uses, the rest renumbered."""
    used = {'v': set(), 'vt': set(), 'vn': set()}
    kept = [l for i, l in enumerate(lines) if not (l.startswith('f ') and i in drop)]
    for l in kept:
        if l.startswith('f '):
            for c in l.split()[1:]:
                p = c.split('/')
                used['v'].add(int(p[0]))
                if len(p) > 1 and p[1]:
                    used['vt'].add(int(p[1]))
                if len(p) > 2 and p[2]:
                    used['vn'].add(int(p[2]))
    remap = {k: {} for k in used}
    count = {k: 0 for k in used}
    out = []
    for l in kept:
        tag = l.split(' ', 1)[0]
        if tag in used:
            count[tag] += 1
            if count[tag] in used[tag]:
                remap[tag][count[tag]] = len(remap[tag]) + 1
                out.append(l)
        elif tag == 'f':
            cs = []
            for c in l.split()[1:]:
                p = c.split('/')
                q = [str(remap['v'][int(p[0])])]
                if len(p) > 1:
                    q.append(str(remap['vt'][int(p[1])]) if p[1] else '')
                if len(p) > 2:
                    q.append(str(remap['vn'][int(p[2])]) if p[2] else '')
                cs.append('/'.join(q))
            out.append('f ' + ' '.join(cs))
        else:
            out.append(l)
    return out


def main():
    directory = sys.argv[1] if len(sys.argv) > 1 else DEFAULT
    stations, centre = tailplane_stations(read_obj(os.path.join(directory, 'tail.obj')))
    path = os.path.join(directory, 'elevator.obj')
    lines = read_obj(path)
    faces, lab, v = pieces(lines)
    moves, drop = {}, set()
    for side in (1, -1):
        targets = sorted((s for s in stations if (s - centre) * side > ROOT_CUT), key=lambda s: abs(s - centre))
        ribs = []
        for p in np.unique(lab):
            idx = sorted({k for (_, f), l in zip(faces, lab) if l == p for k in f})
            q = v[idx]
            mid = (q[:, 2].min() + q[:, 2].max()) / 2
            if np.ptp(q[:, 2]) < 0.05 and np.ptp(q[:, 0]) > 0.3 and (mid - centre) * side > 0:
                ribs.append((abs(mid - centre), mid, p, idx))
        ribs.sort()
        for i, (_, mid, p, idx) in enumerate(ribs):
            if i < len(targets):
                moves[p] = (targets[i] - mid, idx)
                print('rib at %+.4f -> %+.4f (%+.1f cm)' % (mid - centre, targets[i] - centre, (targets[i] - mid) * 100))
            else:
                drop |= {line for (line, _), l in zip(faces, lab) if l == p}
                print('rib at %+.4f: no tailplane rib meets it, taken away' % (mid - centre))
    shift = np.zeros(len(v))
    for dz, idx in moves.values():
        shift[idx] = dz
    out, n = [], 0
    for line in lines:
        if line.startswith('v '):
            if shift[n]:
                x, y, z = (float(t) for t in line.split()[1:4])
                line = 'v %.5f %.5f %.5f' % (x, y, z + shift[n])
            n += 1
        out.append(line)
    if drop:
        out = compact(out, drop)
    text = '\n'.join(out)
    if text != '\n'.join(lines):
        open(path, 'w').write(text)
        print('wrote', path)
    else:
        print('%s: its ribs are on the tailplane\'s already' % path)


if __name__ == '__main__':
    main()
