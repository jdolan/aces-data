#!/usr/bin/env python3
"""Part a coincident pair of opposite faces (a rudder or a fin drawn as two sheets on one plane) in the -lod / -lod2 models.

    lodsheet.py <aircraft> ... | --all

Two sheets on one plane, one facing each way, fight for the depth buffer and the one that loses shows its dark back (the Fokker E.III's rudder was
black). Each vertex that shares its place, to a millimetre, with a vertex whose normal points the other way is moved SEPARATION metres along its own
normal. Only the `v` lines are rewritten, in place.
Run with the python of ~/Coding/aces-sources/lod/venv (numpy).
"""
import glob
import os
import sys

import numpy as np

SEPARATION = 0.004
ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..', '..', 'target', 'aces', 'models', 'aircraft')


def run(path, check=False):
    lines = open(path).read().split('\n')
    vi = [i for i, l in enumerate(lines) if l.startswith('v ')]
    V = np.array([[float(x) for x in lines[i].split()[1:4]] for i in vi])
    N = [[float(x) for x in l.split()[1:4]] for l in lines if l.startswith('vn ')]
    N = np.array(N)
    vnorm = np.zeros((len(V), 3)); seen = np.zeros(len(V), bool)
    for l in lines:
        if l.startswith('f '):
            for c in l.split()[1:]:
                p = c.split('/')
                if len(p) > 2 and p[2]:
                    k = int(p[0]) - 1
                    if not seen[k]:
                        vnorm[k] = N[int(p[2]) - 1]; seen[k] = True
    keys = {}
    for k in np.nonzero(seen)[0]:
        keys.setdefault(tuple(np.round(V[k] * 1000).astype(int)), []).append(k)
    moved = 0
    for ks in keys.values():
        if len(ks) < 2:
            continue
        ns = vnorm[ks]
        if (ns @ ns.T).min() > -0.9:
            continue
        for k in ks:
            V[k] += vnorm[k] * SEPARATION
            moved += 1
    if moved and not check:
        for k, i in enumerate(vi):
            w = lines[i].split()
            lines[i] = ' '.join(['v'] + ['%.5f' % x for x in V[k]] + w[4:])
        open(path, 'w').write('\n'.join(lines))
    return moved


if __name__ == '__main__':
    names = [a for a in sys.argv[1:] if not a.startswith('--')] or sys.argv[1:]
    if names == ['--all']:
        names = sorted(os.listdir(ROOT))
    status = 0
    for n in names:
        d = os.path.join(ROOT, n)
        m = sum(run(f, '--check' in sys.argv) for f in sorted(glob.glob(d + '/*-lod.obj') + glob.glob(d + '/*-lod2.obj')) if not os.path.basename(f).startswith('propeller'))
        print('%-22s %d vertices %s' % (n, m, 'to part' if '--check' in sys.argv else 'parted'))
        status |= bool(m and '--check' in sys.argv)
    sys.exit(status)
