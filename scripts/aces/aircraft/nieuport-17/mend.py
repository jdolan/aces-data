#!/usr/bin/env python3
"""
Mends four faults of the converted Nieuport 17, in the shipped OBJ.

- The centre section's window, celluloid that X-Plane draws a third opaque, came out solid black in the JPEG skin:
  it takes the windscreen's glass.
- The foot step on each side, a shadow that X-Plane draws all but clear over the fuselage's skin, came out solid
  black likewise: it takes a material of its own, shade, which darkens what lies under it.
- The control wires ran a few centimetres under the holes painted for them: their fore ends move to the holes.
- The lower wing's centre section stood up to 4 cm proud of the wing panels that run under it, each side of the
  fuselage: its raised faces go.

    mend.py

Run with Python's -I; needs numpy, scipy and Pillow. Run it again and nothing moves.
"""
import collections, os
import numpy as np
from PIL import Image
from scipy.sparse import coo_matrix
from scipy.sparse.csgraph import connected_components

FOLDER = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..', '..', '..', 'target', 'aces', 'models',
                      'aircraft', 'nieuport-17')
M = 'aircraft/nieuport-17/'
# the holes painted on the fuselage, (nose, up) by the wire's side: the port is +, upper and lower
HOLES = {1: ((-0.479, 0.360), (-0.488, 0.148)), -1: ((-0.467, 0.378), (-0.474, 0.153))}


def shade():
    """A black nearly two thirds clear, which only darkens: no shine."""
    Image.new('RGBA', (16, 16), (0, 0, 0, 90)).save(os.path.join(FOLDER, 'shade.png'))
    open(os.path.join(FOLDER, 'shade.mat'), 'w').write(
        '{\n\tdiffusemap %sshade\n\troughness 0\n\thardness 0\n\tspecularity 1\n\tsurface "blend_100"\n}\n' % M)


def within(p, lo, hi):
    """Whether a face's middle lies in the box, taking either side of the aircraft."""
    mid = p.mean(0)
    mid[2] = abs(mid[2])
    return (mid >= lo).all() and (mid <= hi).all()


def main():
    shade()
    path = os.path.join(FOLDER, 'nieuport-17.obj')
    lines = open(path).read().split('\n')
    at = [k for k, l in enumerate(lines) if l.startswith('v ')]
    v = np.array([[float(a) for a in lines[k].split()[1:4]] for k in at])
    vt = np.array([[float(a) for a in l.split()[1:3]] for l in lines if l.startswith('vt ')])
    skins = {name: np.array(Image.open(os.path.join(FOLDER, name + '.jpg')).convert('L'), float)
             for name in ('ali', 'fuso')}

    def black(name, t):
        skin = skins[name]
        h, w = skin.shape
        u, q = vt[t].mean(0) % 1.0
        return skin[int((1 - q) * h) % h, int(u * w) % w] < 30

    faces, material = [], None                      # (material, line, vertex indices, uv indices)
    for k, line in enumerate(lines):
        if line.startswith('usemtl '):
            material = line.split()[1]
        elif line.startswith('f '):
            c = [q.split('/') for q in line.split()[1:]]
            faces.append((material, k, [int(q[0]) - 1 for q in c], [int(q[1]) - 1 for q in c]))

    moved = {M + 'screen_glass': [], M + 'shade': []}
    for material, k, f, t in faces:
        if material == M + 'ali' and within(v[f], (1.79, 0.99, 0.0), (1.98, 1.11, 0.04)) and black('ali', t):
            moved[M + 'screen_glass'].append(k)
        elif material == M + 'fuso' and within(v[f], (0.77, -0.35, 0.29), (0.93, -0.21, 0.37)) and black('fuso', t):
            moved[M + 'shade'].append(k)

    # the wires: the long thin pieces of the wing's material aft of the cockpit, along each side
    weld = np.unique(np.round(v, 4), axis=0, return_inverse=True)[1].ravel()
    ali = [f for m, _, f, _ in faces if m == M + 'ali']
    r = [weld[a] for f in ali for a in f]
    c = [weld[b] for f in ali for b in f[1:] + f[:1]]
    n = weld.max() + 1
    label = connected_components(coo_matrix((np.ones(len(r)), (r, c)), (n, n)), directed=False)[1]
    pieces = collections.defaultdict(set)
    for f in ali:
        pieces[label[weld[f[0]]]].update(f)
    wires = collections.defaultdict(list)
    for ids in pieces.values():
        ids = np.array(sorted(ids))
        p = v[ids]
        lo, hi = p.min(0), p.max(0)
        if lo[0] < -1.9 and -0.55 < hi[0] < -0.38 and 0.18 < abs(p[:, 2].mean()) < 0.22 and len(ids) < 200:
            wires[int(np.sign(p[:, 2].mean()))].append(ids[p[:, 0] > hi[0] - 0.012])
    shifted = 0
    for side, ends in wires.items():
        if len(ends) != 2:
            continue
        ends.sort(key=lambda ids: -v[ids, 1].mean())               # the upper first
        for ids, (x, up) in zip(ends, HOLES[side]):
            middle = v[ids].mean(0)
            if middle[0] < x + 0.02:
                continue                                            # already there
            step = np.array((x + 0.004 - middle[0], up - middle[1], side * 0.207 - middle[2]))
            for i in ids:
                s = lines[at[i]].split()
                lines[at[i]] = ' '.join(['v'] + ['%.5f' % (float(a) + d) for a, d in zip(s[1:4], step)] + s[4:])
            shifted += 1

    raised = [k for material, k, f, _ in faces if material == M + 'ali'
              and v[f, 0].min() > 0.95 and v[f, 0].max() < 1.26 and np.abs(v[f, 2]).max() < 0.62
              and -0.36 < v[f, 1].mean() < -0.27 and v[f, 1].max() > -0.31]

    gone = {k for ks in moved.values() for k in ks} | set(raised)
    kept = [l for k, l in enumerate(lines) if k not in gone]
    while kept and not kept[-1]:
        kept.pop()
    for name, ks in moved.items():
        if ks:
            kept += ['usemtl ' + name] + [lines[k] for k in ks]
    open(path, 'w').write('\n'.join(kept) + '\n')
    print('%d faces to glass, %d to shade, %d wires moved to their holes, %d raised faces of the wing root gone' % (
        len(moved[M + 'screen_glass']), len(moved[M + 'shade']), shifted, len(raised)))


if __name__ == '__main__':
    main()
