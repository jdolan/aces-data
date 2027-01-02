#!/usr/bin/env python3
"""Part a coincident pair of opposite faces (a rudder or a fin drawn as two sheets on one plane) in the -lod / -lod2 models.

    lodsheet.py <aircraft> ... | --all  [--check] [--lod2]

Two sheets on one plane, one facing each way, fight for the depth buffer and the one that loses shows its dark back (the Fokker E.III's rudder was
black). Each face that lies exactly on another of the opposite normal has its corners moved SEPARATION metres along their own normals. Only the
`v` lines are rewritten, in place. `--lod2` leaves the 256 m parts alone. `--check` only counts the corners, and exits 1 if there are any.
Run with the python of ~/Coding/aces-sources/lod/venv (numpy).
"""
import collections
import glob
import os
import sys

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import lodsym as S

SEPARATION = 0.0015
ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..', '..', 'target', 'aces', 'models', 'aircraft')


MIN_AREA = 0.08       # square metres: a sheet smaller than this (a strip of wood) is left alone
# only a control surface's own part, or a sheet on the centre plane (a fin, a rudder) in a body: a wing's skins meet at its edges and are not a pair


def run(path, check=False):
    surface = os.path.basename(path).startswith(('rudder', 'elevator', 'aileron', 'fin', 'stabil', 'tail', 'flap'))
    s = S.read(path)
    if not len(s):
        return 0
    fn = np.cross(s.T[:, 1] - s.T[:, 0], s.T[:, 2] - s.T[:, 0])
    ar = np.linalg.norm(fn, axis=1) / 2
    fn = fn / np.where(ar > 0, ar * 2, 1)[:, None]
    at = collections.defaultdict(list)
    for t in range(len(s)):
        if ar[t] > 1e-9:
            for k in range(3):
                at[tuple(np.round(s.T[t, k] * 1000).astype(int))].append(t)
    marked = np.zeros(len(s), bool)
    for t in range(len(s)):
        if ar[t] > 1e-9 and all(any(fn[t] @ fn[o] < -0.9 for o in at[tuple(np.round(s.T[t, k] * 1000).astype(int))]) for k in range(3)):
            marked[t] = True
    idx = np.nonzero(marked)[0]
    keep = []
    if len(idx):
        sub = s.take(idx)
        for comp in S.components(sub.T):
            if ar[idx[comp]].sum() >= MIN_AREA and (surface or np.abs(sub.T[comp][..., 2]).max() < 0.03):
                keep.extend(idx[comp])
    if keep and not check:
        keep = np.array(keep)
        s.T[keep] = s.T[keep] + fn[keep][:, None, :] * SEPARATION
        S.write(path, s, open(path).readline())
    return len(keep)


if __name__ == '__main__':
    names = [a for a in sys.argv[1:] if not a.startswith('--')]
    if '--all' in sys.argv:
        names = sorted(os.listdir(ROOT))
    status = 0
    for n in names:
        d = os.path.join(ROOT, n)
        m = sum(run(f, '--check' in sys.argv) for f in sorted(glob.glob(d + '/*-lod2.obj') if '--lod2' in sys.argv else glob.glob(d + '/*-lod.obj') + glob.glob(d + '/*-lod2.obj')) if not os.path.basename(f).startswith('propeller'))
        print('%-22s %d corners %s' % (n, m, 'to part' if '--check' in sys.argv else 'parted'))
        status |= bool(m and '--check' in sys.argv)
    sys.exit(status)
