#!/usr/bin/env python3
"""
skin.py AIRCRAFT_DIRECTORY: which of an aircraft's materials are skin, for acthin.py's SKIN.

A skin is sheets whose edges meet without sharing their corners: hairlines. Where each sheet has an inner face upon
it (a twin: the same three points, wound the other way) its edges read as closed, the hairlines are hidden by the
inner faces, and they open when acthin.py takes the inner faces away. This counts, for each material over all the
aircraft's parts: its triangles, how many are twins, and the metres of open edge that lie within 2 mm of another
open edge sharing no corner with it, once each pair of twins is one sheet. A material with metres of it is skin.
A closed body that stands a millimetre from another has no open edge, counts nothing here, and is not skin.
"""
import collections, glob, os, sys
import numpy as np
from scipy.spatial import cKDTree
sys.path.insert(0, os.environ.get('ACES_SCRIPTS', os.path.join(os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..', '..'), 'tools', 'aircraftfu', 'convert')))
import acthin

directory = sys.argv[1].rstrip('/')
rows = collections.defaultdict(lambda: [0, 0, 0.0, 0.0, set()])     # triangles, twins, open metres, hairline metres, parts
for path in sorted(glob.glob(os.path.join(directory, '*.obj'))):
    if path.endswith('-gun.obj'):
        continue
    mesh = acthin.Mesh(path)
    key = np.round(mesh.v / 1e-6).astype(np.int64)
    uniq, node = np.unique(key, axis=0, return_inverse=True)
    node, places = node.reshape(-1), uniq * 1e-6
    tri = node[mesh.f[:, :, 0]]
    names = [mesh.material(g).split('/')[-1] for g in range(len(mesh.groups))]
    for g in np.unique(mesh.group):
        t = tri[mesh.group == g]
        t = t[(t[:, 0] != t[:, 1]) & (t[:, 1] != t[:, 2]) & (t[:, 0] != t[:, 2])]
        row = rows[names[g]]
        row[0] += len(t)
        row[4].add(os.path.basename(path)[:-4])
        if not len(t):
            continue
        sheets, count = np.unique(np.sort(t, axis=1), axis=0, return_counts=True)       # each pair of twins once
        row[1] += int(len(t) - len(sheets))
        edges = np.sort(np.concatenate([sheets[:, [0, 1]], sheets[:, [1, 2]], sheets[:, [0, 2]]]), axis=1)
        edges, uses = np.unique(edges, axis=0, return_counts=True)
        edges = edges[uses == 1]
        if not len(edges):
            continue
        a, b = places[edges[:, 0]], places[edges[:, 1]]
        length = np.linalg.norm(b - a, axis=1)
        row[2] += float(length.sum())
        steps = np.maximum(2, np.ceil(length / 0.002).astype(int))
        whose = np.repeat(np.arange(len(edges)), steps)
        along = (np.concatenate([np.arange(n) for n in steps]) + 0.5) / steps[whose]
        pts = a[whose] + along[:, None] * (b[whose] - a[whose])
        pairs = cKDTree(pts).query_pairs(0.002, output_type='ndarray')
        if not len(pairs):
            continue
        e, f = edges[whose[pairs[:, 0]]], edges[whose[pairs[:, 1]]]
        apart = (e[:, 0] != f[:, 0]) & (e[:, 0] != f[:, 1]) & (e[:, 1] != f[:, 0]) & (e[:, 1] != f[:, 1])
        beside = np.zeros(len(pts), bool)
        beside[pairs[apart].reshape(-1)] = True
        row[3] += float((length[whose] / steps[whose])[beside].sum()) / 2

print('%s: material, triangles, twins, metres of open edge, metres of hairline (open edges within 2 mm of one another)' % os.path.basename(directory))
for name, (count, twins, opened, hair, where) in sorted(rows.items(), key=lambda r: -r[1][3]):
    print('  %-22s %7d %5.0f%% twins %7.1f m open %7.2f m hairline%s   %s' % (
        name, count, 100.0 * twins / max(count, 1), opened, hair, '  <- look' if hair >= 3.0 else '',
        ' '.join(sorted(where))[:70]))
