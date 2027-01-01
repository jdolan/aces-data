#!/usr/bin/env python3
"""
Mends four faults of the converted Nieuport 17, in the shipped OBJ.

- The centre section's window, celluloid that X-Plane draws a third opaque, came out solid black in the JPEG skin:
  it takes the windscreen's glass.
- The foot step on each side, a shadow that X-Plane draws all but clear over the fuselage's skin, came out solid
  black likewise: it takes a material of its own, shade, which darkens what lies under it.
- The control wires ran a few centimetres under the holes painted for them: their fore ends move to the holes.
- The top of the lower centre section aft of its crest shares its texels with the outer wing, a metre out, and
  so wore that cleaner paint, as a pale patch at each root: it takes the paint of the panel that lies under it.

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
    Image.new('L', (8, 8), 0).save(os.path.join(FOLDER, 'shade_spec.png'))  # a black specularmap: no highlight
    open(os.path.join(FOLDER, 'shade.mat'), 'w').write(
        '{\n\tdiffusemap %sshade\n\troughness 0\n\tspecularity 1\n\tsurface "blend_100"\n}\n' % M)


def within(p, lo, hi):
    """Whether a face's middle lies in the box, taking either side of the aircraft."""
    mid = p.mean(0)
    mid[2] = abs(mid[2])
    return (mid >= lo).all() and (mid <= hi).all()


def rooted(lines, faces, v, vt):
    """The centre section's top aft of its crest, mapped where the panel under it is."""
    top = [(k, f, t) for material, k, f, t in faces if material == M + 'ali'
           and v[f, 0].min() > 0.95 and v[f, 0].max() < 1.26 and np.abs(v[f, 2]).max() < 0.62
           and -0.36 < v[f, 1].mean() < -0.27 and v[f, 1].max() > -0.31]
    under = []                                  # the panels' upper faces there: (x, left) and uv
    for name in ('wing-left.obj', 'wing-right.obj'):
        wing = open(os.path.join(FOLDER, name)).read().split('\n')
        wv = np.array([[float(a) for a in l.split()[1:4]] for l in wing if l.startswith('v ')])
        wt = np.array([[float(a) for a in l.split()[1:3]] for l in wing if l.startswith('vt ')])
        wn = np.array([[float(a) for a in l.split()[1:4]] for l in wing if l.startswith('vn ')])
        material = None
        for line in wing:
            if line.startswith('usemtl '):
                material = line.split()[1]
            elif line.startswith('f ') and material == M + 'ali':
                c = [[int(a) - 1 for a in q.split('/')] for q in line.split()[1:]]
                p = wv[[q[0] for q in c]]
                if (wn[[q[2] for q in c], 1].mean() > 0.5 and -0.36 < p[:, 1].mean() < -0.31
                        and np.abs(p[:, 2]).mean() < 0.9 and 0.9 < p[:, 0].mean() < 1.3):
                    under.append((p[:3, ::2], wt[[q[1] for q in c[:3]]]))

    def mapped(point):
        """The uv of the panel at (x, left): of the triangle that holds it, or else the nearest, carried on."""
        best = None
        for p, uv in under:
            a = np.array((p[1] - p[0], p[2] - p[0])).T
            if abs(np.linalg.det(a)) < 1e-9:
                continue
            b = np.linalg.solve(a, point - p[0])
            w = np.array((1 - b.sum(), *b))
            off = -min(w.min(), 0.0), np.linalg.norm(p.mean(0) - point)
            if best is None or off < best[0]:
                best = off, w @ uv
        return best[1]

    new, count = [], 0
    for k, f, t in top:
        uv = [mapped(v[i, ::2]) for i in f]
        if np.abs(uv - vt[t]).max() < 1e-3:
            continue                            # already there
        parts = [q.split('/') for q in lines[k].split()[1:]]
        for q, at_uv in zip(parts, uv):
            new.append('vt %.6f %.6f' % tuple(at_uv))
            q[1] = str(len(vt) + len(new))
        lines[k] = 'f ' + ' '.join('/'.join(q) for q in parts)
        count += 1
    if new:
        last = max(i for i, l in enumerate(lines) if l.startswith('vt '))
        lines[last + 1:last + 1] = new
    return count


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

    gone = {k for ks in moved.values() for k in ks}
    kept = [l for k, l in enumerate(lines) if k not in gone]
    while kept and not kept[-1]:
        kept.pop()
    for name, ks in moved.items():
        if ks:
            kept += ['usemtl ' + name] + [lines[k] for k in ks]
    open(path, 'w').write('\n'.join(kept) + '\n')

    # the wing root, once the groups are in their places
    lines = open(path).read().split('\n')
    vt = np.array([[float(a) for a in l.split()[1:3]] for l in lines if l.startswith('vt ')])
    faces, material = [], None
    for k, line in enumerate(lines):
        if line.startswith('usemtl '):
            material = line.split()[1]
        elif line.startswith('f '):
            c = [q.split('/') for q in line.split()[1:]]
            faces.append((material, k, [int(q[0]) - 1 for q in c], [int(q[1]) - 1 for q in c]))
    remapped = rooted(lines, faces, v, vt)
    open(path, 'w').write('\n'.join(lines).rstrip('\n') + '\n')
    print('%d faces of the wing root mapped as their panel' % remapped)
    print('%d faces to glass, %d to shade, %d wires moved to their holes' % (
        len(moved[M + 'screen_glass']), len(moved[M + 'shade']), shifted))


if __name__ == '__main__':
    main()
