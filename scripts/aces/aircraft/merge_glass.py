"""Adds a glass conversion's glass to the committed airframe OBJ, in the committed airframe's frame.

The new conversion (NEW.obj) is the committed airframe plus its glass, but ac2obj.py centres it on the
bounds of its parts, which may differ from the committed frame (align.py moved each airframe by up to
9 mm). The offset is found as align.py finds it. Every non-glass face of NEW.obj, moved by it, must
then be a face of the committed OBJ, and every committed face one of NEW.obj's, or this fails. The
output is the committed OBJ with the glass's v, vt and vn appended to their blocks and its faces
appended under their materials, so no committed line changes.

Faces of NEW.obj that are new but not glass, listed by --extra MATERIAL (an object that was glass
and is now opaque), are appended as glass is, under their own usemtl.

Usage: merge.py NEW.obj COMMITTED_PATH_IN_GIT OUT.obj [--rev REV] [--extra MATERIAL ...]"""
import collections, itertools, re, subprocess, sys
import numpy as np
from scipy.spatial import cKDTree

import os
Q = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..', '..'))  # the aces-data checkout
GLASS = re.compile(r'(^glass_[0-9a-f]{6}$|_glass$)')


def parse(lines):
    v, vt, vn, faces, mat = [], [], [], [], None
    for line in lines:
        if line.startswith('v '):
            v.append(' '.join(line.split()[1:4]))    # a baked model's greys are left out
        elif line.startswith('vt '):
            vt.append(line[3:])
        elif line.startswith('vn '):
            vn.append(line[3:])
        elif line.startswith('usemtl '):
            mat = line.split()[1]
        elif line.startswith('f '):
            faces.append((mat, tuple(tuple(int(x) - 1 for x in c.split('/')) for c in line.split()[1:])))
    return v, vt, vn, faces


def key(s):
    return tuple(round(float(x) * 1e5) for x in s.split())


new_path, committed, out = sys.argv[1:4]
rev, extra = 'HEAD', set()
rest = sys.argv[4:]
while rest:
    if rest[0] == '--rev':
        rev, rest = rest[1], rest[2:]
    elif rest[0] == '--extra':
        extra.add(rest[1]); rest = rest[2:]
    else:
        sys.exit('merge: unknown option %s' % rest[0])
old_lines = subprocess.run(['git', '-C', Q, 'show', rev + ':' + committed], capture_output=True, text=True,
                           check=True).stdout.split('\n')
new_lines = open(new_path).read().split('\n')
ov, ovt, ovn, ofaces = parse(old_lines)
nv, nvt, nvn, nfaces = parse(new_lines)
glass = lambda m: bool(GLASS.search(m.rsplit('/', 1)[-1]))
if any(glass(m) for m, f in ofaces):
    sys.exit('merge: %s already has glass' % committed)

# The offset, as align.py finds it.
old = np.array([[float(x) for x in s.split()] for s in ov])
new = np.array([[float(x) for x in s.split()] for s in nv])
tree = cKDTree(new)
delta = np.zeros(3)
for radius in (0.02, 0.003, 0.0005):
    d, i = tree.query(old - delta, distance_upper_bound=radius)
    ok = np.isfinite(d)
    if ok.sum() < 0.2 * len(old):
        sys.exit('merge: only %d of %d vertices match within %g m' % (ok.sum(), len(old), radius))
    delta = np.median(old[ok] - new[i[ok]], axis=0)
delta = np.round(delta, 5)

old_v = {key(s): k for k, s in enumerate(ov)}
old_vt = {s: k for k, s in enumerate(ovt)}
old_vn = {s: k for k, s in enumerate(ovn)}
moved = [tuple(round((new[k][a] + delta[a]) * 1e5) for a in range(3)) for k in range(len(nv))]


def old_position(k):
    """The committed position at new vertex k's moved position, allowing 1e-5 m of rounding per axis.
    Positions, not indices: align.py's shift left some committed positions written twice."""
    if moved[k] in old_v:
        return moved[k]
    near = [q for q in (tuple(m + d for m, d in zip(moved[k], dd)) for dd in itertools.product((-1, 0, 1), repeat=3))
            if q in old_v]
    if len(near) != 1:
        raise KeyError(k)
    return near[0]


# Every non-glass face of the new conversion must be a committed face, and the other way about.
want = collections.Counter((m, tuple((key(ov[v]), ovt[t], ovn[n]) for v, t, n in f)) for m, f in ofaces)
got, missing, keys = collections.Counter(), 0, {}
for k, (m, f) in enumerate(nfaces):
    if glass(m):
        continue
    try:
        keys[k] = (m, tuple((old_position(v), nvt[t], nvn[n]) for v, t, n in f))
        got[keys[k]] += 1
    except KeyError:
        if m in extra:
            keys[k] = (m, None)
        else:
            missing += 1
new_only, lost = got - want, want - got
stray = sum(n for (m, f), n in new_only.items() if m not in extra)
if missing or stray or lost:
    sys.exit('merge: %s: %d new faces have a corner the committed OBJ lacks, %d new faces are not committed '
             'faces, %d committed faces are not new faces' % (committed, missing, stray, sum(lost.values())))

# The glass, appended.
add_v, add_vt, add_vn = [], [], []
v_index, vt_index, vn_index = {}, {}, {}


def index(table, add, s, base, lookup):
    if s in lookup:
        return lookup[s]
    if s not in table:
        table[s] = base + len(add)
        add.append(s)
    return table[s]


glass_faces = collections.defaultdict(list)
for k, (m, f) in enumerate(nfaces):
    if not glass(m):
        if m not in extra or (keys[k][1] is not None and not new_only[keys[k]]):
            continue
        if keys[k][1] is not None:
            new_only[keys[k]] -= 1
    corners = []
    for v, t, n in f:
        p = '%.5f %.5f %.5f' % tuple(new[v][a] + delta[a] for a in range(3))
        p = ' '.join('0.00000' if x == '-0.00000' else x for x in p.split())
        k = key(p)
        a = old_v[k] if k in old_v else index(v_index, add_v, p, len(ov), {})
        b = index(vt_index, add_vt, nvt[t], len(ovt), old_vt)
        c = index(vn_index, add_vn, nvn[n], len(ovn), old_vn)
        corners.append('%d/%d/%d' % (a + 1, b + 1, c + 1))
    glass_faces[m].append('f ' + ' '.join(corners))

last = lambda prefix: max(k for k, l in enumerate(old_lines) if l.startswith(prefix))
lines = list(old_lines)
# insert from the last block back, so earlier positions hold
for prefix, add, tag in (('f ', None, None), ('vn ', add_vn, 'vn '), ('vt ', add_vt, 'vt '), ('v ', add_v, 'v ')):
    at = last(prefix) + 1
    if add is None:
        block = []
        for m in sorted(glass_faces, key=lambda m: (not glass(m), m)):
            block += ['usemtl ' + m] + glass_faces[m]
        lines[at:at] = block
    else:
        lines[at:at] = [tag + s for s in add]
open(out, 'w').write('\n'.join(lines))
n = sum(len(x) for x in glass_faces.values())
print('%s: offset (game x y z) %+.5f %+.5f %+.5f; all %d committed faces matched; %d triangles added, glass and any listed extra '
      '(%s); %d v, %d vt, %d vn added' % (committed, delta[0], delta[2], delta[1], len(ofaces), n,
                                         ', '.join('%s %d' % (m.rsplit('/', 1)[-1], len(x)) for m, x in sorted(glass_faces.items())),
                                         len(add_v), len(add_vt), len(add_vn)))
