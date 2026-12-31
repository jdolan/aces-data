#!/usr/bin/env python3
"""Check an aircraft's -lod and -lod2 models (#1367): no face may point against the full model's surface.

    checklod.py <aircraft>
    checklod.py --render <aircraft> ...      the pictures' verdict (lodrender.py, in Blender): what decides

For every face of every -lod*.obj, the twelve nearest faces of the full part (and of the control surfaces fused into it) within 0.3 m are found by their
centroids; the face is 'against' when its normal, from its winding, points the way of none of them. Prints the number
against and the number of faces, per part, and exits 1 if more than 2% of a part's faces are against.
Run with the python of ~/Coding/aces-sources/lod/venv (numpy, scipy).
"""
import os
import sys

import numpy as np
from scipy.spatial import cKDTree

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))


def tris_of(path):
    v, f = [], []
    for l in open(path):
        w = l.split()
        if not w:
            continue
        if w[0] == 'v':
            v.append([float(x) for x in w[1:4]])
        elif w[0] == 'f':
            ids = [int(c.split('/')[0]) - 1 for c in w[1:]]
            for i in range(1, len(ids) - 1):
                f.append([ids[0], ids[i], ids[i + 1]])
    v = np.array(v, np.float64)
    f = np.array(f, np.int64).reshape(-1, 3)
    return v, f


def face_normals(v, f):
    n = np.cross(v[f[:, 1]] - v[f[:, 0]], v[f[:, 2]] - v[f[:, 0]])
    ln = np.linalg.norm(n, axis=1)
    return n / np.maximum(ln[:, None], 1e-12), ln / 2


AREA = (0.70, 1.20)      # the low model's silhouette over the full one's, per view: wires, guns and struts are in the full's
DIFF_VIEW = 25           # mean colour difference (0 to 255) over the pixels of either, per view
DIFF_MEAN = 12
WRONG = 0.06             # share of the drawn pixels of a view that differ by over 80: a piece gone, a mark smeared           # and over the six views


def path_check(name):
    """A game path under target/aces is cut at 63 bytes without a word: never loaded, never updated. -> list of faults"""
    here = os.path.dirname(os.path.abspath(__file__))
    root = os.path.join(here, '..', '..', '..', 'target', 'aces')
    d = os.path.join(root, 'models', 'aircraft', name)
    faults = []
    for f in sorted(os.listdir(d)):
        rel = 'models/aircraft/%s/%s' % (name, f)
        if len(rel.encode()) > 63:
            faults.append('%s is %d bytes: over 63' % (rel, len(rel.encode())))
    return faults


def shade_check(name):
    """The baked occlusion in the v lines (v x y z r g b): no vertex of a low model darker than the full model's darkest, and
    the mean no more than 0.15 below. -> list of faults"""
    here = os.path.dirname(os.path.abspath(__file__))
    d = os.path.join(here, '..', '..', '..', 'target', 'aces', 'models', 'aircraft', name)

    def shades(files):
        out = []
        for f in files:
            for line in open(f):
                if line.startswith('v '):
                    w = line.split()
                    out.append(float(w[4]) if len(w) >= 7 else 1.0)
        return out
    allobj = [f for f in sorted(os.listdir(d)) if f.endswith('.obj')]
    full = shades([os.path.join(d, f) for f in allobj if not f.endswith(('-lod.obj', '-lod2.obj'))])
    faults = []
    if not full:
        return faults
    least, mean = min(full), sum(full) / len(full)
    for suffix in ('-lod', '-lod2'):
        low = shades([os.path.join(d, f) for f in allobj if f.endswith(suffix + '.obj')])
        if not low:
            continue
        if min(low) < least - 1e-6:
            faults.append('%s: a vertex at %.2f, the full model\'s darkest is %.2f' % (suffix, min(low), least))
        if sum(low) / len(low) < mean - 0.15:
            faults.append('%s: mean shade %.2f against %.2f' % (suffix, sum(low) / len(low), mean))
    return faults


def render_check(names, span=400):
    """The check that decides: pictures, by lodrender.py in Blender. -> True if every aircraft and level passes."""
    import collections
    import subprocess
    here = os.path.dirname(os.path.abspath(__file__))
    blender = os.environ.get('BLENDER', '/Applications/Blender.app/Contents/MacOS/Blender')
    ok = True
    for name in names:
        for fault in path_check(name):
            print('%-22s PATH FAIL %s' % (name, fault))
            ok = False
        for fault in shade_check(name):
            print('%-22s SHADE FAIL %s' % (name, fault))
            ok = False
        env = dict(os.environ, LODRENDER_SPAN=str(span), LODRENDER_TMP='/tmp/lodrender' + ('' if span == 400 else str(span)))
        out = subprocess.run([blender, '-b', '-P', os.path.join(here, 'lodrender.py'), '--', name],
                             capture_output=True, text=True, env=env).stdout
        rows = collections.defaultdict(list)
        lit = {}
        for line in out.splitlines():
            w = line.split()
            if w[:1] == ['LODLIT']:
                lit[w[2]] = float(w[3])
            if w[:1] == ['LODCHECK']:
                rows[w[2]].append((w[3], float(w[4]), float(w[5]), float(w[6])))
        if not rows:
            print('%-22s no pictures made' % name)
            ok = False
        for level, views in sorted(rows.items()):
            if span != 400 and level != '-lod2':
                continue        # a smaller picture is the far level's: the finer one is seen at 400
            if span != 400:         # the far level, seen at about 80 pixels: an edge-on wing is a pixel thick, so only four sides count
                views = [x for x in views if x[0] in ('above', 'below', 'left', 'right')]
                bad = [v for v, a, d, w in views if not 0.80 <= a <= 1.10 or w > 0.12]
                mean = sum(d for _, _, d, _ in views) / len(views)
                good = not bad and mean <= 15
            else:
                bad = [v for v, a, d, w in views if not AREA[0] <= a <= AREA[1] or d > DIFF_VIEW or w > WRONG]
                mean = sum(d for _, _, d, _ in views) / len(views)
                good = not bad and mean <= DIFF_MEAN
            if level in lit and abs(lit[level] - 1) > 0.25:       # lit from above, its mean brightness within 25% of the full model's
                good = False
                bad.append('lit %.2f' % lit[level])
            ok = ok and good
            print('%-22s %-5s %s  area %.2f-%.2f  diff mean %.1f max %.1f  wrong max %.3f  %s' % (
                name, level, 'ok  ' if good else 'FAIL', min(a for _, a, _, _ in views), max(a for _, a, _, _ in views), mean,
                max(d for _, _, d, _ in views), max(w for _, _, _, w in views), ('bad views: ' + ' '.join(bad)) if bad else ''), flush=True)
    return ok


def main():
    import json
    if sys.argv[1] == '--render':
        span = 400
        names = []
        for a in sys.argv[2:]:
            if a.startswith('--span='):
                span = int(a.split('=')[1])
            else:
                names.append(a)
        sys.exit(0 if render_check(names, span) else 1)
    name = sys.argv[1]
    d = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..', '..', 'target', 'aces', 'models', 'aircraft', name)
    aj = json.loads(''.join(l for l in open(os.path.join(d, 'aircraft.json')) if not l.strip().startswith('//')))
    fused = {name: [name + '.obj']}

    def walk(part, into):
        for c in part.get('parts', []):
            fused[into].append(c['model']); walk(c, into)
    for p in aj.get('parts', []):
        fused[p['model'][:-4]] = [p['model']]; walk(p, p['model'][:-4])
    for p in aj.get('propellers', []):
        fused[p['model']] = [p['model'] + '.obj']
        fused[p['model'] + '-hub'] = [p['model'] + '-hub.obj']
    bad = 0
    for base, files in fused.items():
        full = [tris_of(os.path.join(d, f)) for f in files if os.path.exists(os.path.join(d, f))]
        if not full:
            continue
        cen = np.vstack([v[f].mean(axis=1) for v, f in full if len(f)])
        nor = np.vstack([face_normals(v, f)[0] for v, f in full if len(f)])
        tree = cKDTree(cen)
        for suffix in ('-lod', '-lod2'):
            path = os.path.join(d, base + suffix + '.obj')
            if not os.path.exists(path):
                continue
            v, f = tris_of(path)
            n, area = face_normals(v, f)
            dist, j = tree.query(v[f].mean(axis=1), k=min(12, len(cen)), distance_upper_bound=0.3)
            j = np.where(j >= len(cen), 0, j)
            agree = (np.einsum('fd,fkd->fk', n, nor[j]) > 0.2) & (dist < 0.3)     # some neighbour faces the same way
            against = int(np.sum(~agree.any(axis=1) & (area > 1e-5)))
            print('%-22s %-24s %5d of %5d against' % (name, base + suffix, against, len(f)))
            if against > 0.02 * len(f):
                bad = 1
    sys.exit(bad)


main()
