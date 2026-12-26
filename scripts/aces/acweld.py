#!/usr/bin/env python3
"""
Closes the hairline cracks in an aircraft's skin where its source left neighbouring vertices apart (Jay, 26 December,
of the Sopwith Triplane): each vertex on an open edge of the skin is drawn to the others close by, and one that lies
along another's open edge onto that edge. The source also left many faces with no place on their sheet, so that they
showed its white corner wherever a seam still parts: each takes the paint of the surface it backs, above or below. No
face or normal changes.

    acweld.py AIRCRAFT

Run it after an aircraft's other steps and before acocclusion.py, with Python's -I; needs numpy and scipy. Run it
again and it finds next to nothing to move.
"""
import glob, os, sys
import numpy as np
from PIL import Image
from scipy import ndimage
from scipy.spatial import cKDTree

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from rewood import MODELS
import acmaterials as am

# each aircraft's skin materials, by the last part of their names; how far apart two vertices of open edges are welded,
# and how near another's open edge a vertex is drawn onto it, in metres
WELDS = {
    'sopwith-triplane': dict(materials=('wings',), weld=0.008, onto=0.005,
                             # the faces left at (0, 0): the texel of the dope above, and of the linen below
                             blank={'wings': ((0.4883, 0.8828), (0.4883, 0.6719))},
                             # the sheets whose white margin, which tiled and edge coordinates sample, takes paint
                             margin={'wings': ((909, 573, 98), (756, 804, 98))},
                             # inner faces of the linen show through the dope at the ribs: what stays pale, the
                             # roundels' discs on the sheet at 1024 and the bare metal below a line, and the dope's texel
                             under={'wings': (((909, 573, 98), (756, 804, 98)), 918, (0.4883, 0.8828))},
                             # the materials whose seam walls and turned faces take their surface's normal
                             smooth=('wings',)),
}


def weld(path, cfg):
    lines = open(path).read().split('\n')
    at = [i for i, s in enumerate(lines) if s.startswith('v ')]
    v = np.array([[float(a) for a in lines[i].split()[1:4]] for i in at])
    key, node = np.unique(np.round(v, 5), axis=0, return_inverse=True)

    material, count, skin = None, {}, set()
    edges = set()
    for s in lines:
        if s.startswith('usemtl '):
            material = s.split()[1].split('/')[-1]
        elif s.startswith('f '):
            ids = [int(node[int(c.split('/')[0]) - 1]) for c in s.split()[1:]]
            if material in cfg['materials']:
                skin.update(ids)
            for a, b in zip(ids, ids[1:] + ids[:1]):
                if a != b:
                    e = (a, b) if a < b else (b, a)
                    count[e] = count.get(e, 0) + 1
                    edges.add(e)
    open_edges = np.array([e for e, n in count.items() if n == 1 and e[0] in skin and e[1] in skin])
    if not len(open_edges):
        return 0, 0
    nodes = np.unique(open_edges)
    pos = key.copy()

    # weld, nearest first: never two that share an edge, which would fold a face away, nor a chain wider than the weld
    tree = cKDTree(key[nodes])
    pairs = sorted(tree.query_pairs(cfg['weld']), key=lambda p: np.linalg.norm(key[nodes[p[0]]] - key[nodes[p[1]]]))
    group = {int(n): [int(n)] for n in nodes}
    of = {int(n): int(n) for n in nodes}
    for i, j in pairs:
        a, b = of[int(nodes[i])], of[int(nodes[j])]
        if a == b:
            continue
        joined = group[a] + group[b]
        p = key[joined]
        if np.linalg.norm(p.max(0) - p.min(0)) > cfg['weld']:
            continue
        if any(((x, y) if x < y else (y, x)) in edges for x in group[a] for y in group[b]):
            continue
        group[a] = joined
        for n in group.pop(b):
            of[n] = a
    welded = 0
    for members in group.values():
        if len(members) > 1:
            pos[members] = key[members].mean(0)
            welded += len(members)

    # draw those still alone onto an open edge that passes close by them
    alone = [m[0] for m in group.values() if len(m) == 1]
    a, b = pos[open_edges[:, 0]], pos[open_edges[:, 1]]
    steps = np.maximum((np.linalg.norm(b - a, axis=1) / (cfg['onto'] * 0.5)).astype(int), 1)
    samples, owner = [], []
    for k, n in enumerate(steps):
        for s in np.linspace(0.0, 1.0, n + 1):
            samples.append(a[k] + (b[k] - a[k]) * s)
            owner.append(k)
    owner = np.array(owner)
    near = cKDTree(samples)
    drawn = 0
    for n in alone:
        best, to = cfg['onto'], None
        for j in near.query_ball_point(pos[n], cfg['onto'] * 1.3):
            k = owner[j]
            x, y = int(open_edges[k, 0]), int(open_edges[k, 1])
            if n in (x, y) or ((n, x) if n < x else (x, n)) in edges or ((n, y) if n < y else (y, n)) in edges:
                continue
            d = b[k] - a[k]
            t = np.clip(np.dot(pos[n] - a[k], d) / max(d @ d, 1e-12), 0.0, 1.0)
            p = a[k] + d * t
            gap = np.linalg.norm(pos[n] - p)
            if gap < best:
                best, to = gap, p
        if to is not None and best > 1e-5:
            pos[n] = to
            drawn += 1

    moved = np.linalg.norm(pos - key, axis=1) > 1e-5
    for k, i in enumerate(at):
        n = node[k]
        if moved[n]:
            word = lines[i].split()
            word[1:4] = ['%.5f' % c for c in pos[n]]
            lines[i] = ' '.join(word)
    with open(path, 'w') as f:
        f.write('\n'.join(lines))
    return welded, drawn


def fill_margin(folder, sheet, discs):
    """Spreads a sheet's paint over its white margin, the white that reaches its edge: a roundel's white is held by its
    blue, and its band within its disc is left. Returns the texels painted."""
    path = os.path.join(folder, sheet + '.jpg')
    a = np.array(Image.open(path).convert('RGB'))
    k = max(a.shape[0] // 1024, 1)
    low = a.min(2).astype(int)
    white, _ = ndimage.label(low > 232)
    edge = np.unique(np.concatenate((white[0], white[-1], white[:, 0], white[:, -1])))
    margin = np.isin(white, edge[edge > 0])
    # and the soft rim that the margin leaves against the paint
    margin |= ndimage.binary_dilation(margin, iterations=2 * k) & (low > 200)
    # about a roundel, the margin is its white band
    y, x = np.indices(margin.shape)
    for cx, cy, r in discs:
        margin &= (x - cx * k) ** 2 + (y - cy * k) ** 2 > (r * k) ** 2
    if margin.sum() < 500 * k * k:
        return 0
    _, (row, column) = ndimage.distance_transform_edt(margin, return_indices=True)
    a[margin] = a[row[margin], column[margin]]
    am.save_jpeg(Image.fromarray(a), path)
    return int(margin.sum())


def paint_under(path, cfg):
    """Gives each face that shows from above or in a seam but samples pale paint, the linen below or the sheet's own
    white, the place of the dope above. A roundel's white is left."""
    lines = open(path).read().rstrip('\n').split('\n')
    v = [[float(a) for a in s.split()[1:4]] for s in lines if s.startswith('v ')]
    vt = [[float(a) for a in s.split()[1:3]] for s in lines if s.startswith('vt ')]
    material, painted, added, fresh, sheets = None, 0, {}, [], {}
    for i, s in enumerate(lines):
        if s.startswith('usemtl '):
            material = s.split()[1].split('/')[-1]
            continue
        if not s.startswith('f ') or material not in cfg['under']:
            continue
        discs, metal, place = cfg['under'][material]
        if material not in sheets:
            sheets[material] = np.array(Image.open(os.path.join(os.path.dirname(path), material + '.jpg')).convert('RGB'))
        sheet = sheets[material]
        h, w = sheet.shape[:2]
        corners = [c.split('/') for c in s.split()[1:]]
        if any(int(c[1]) > len(vt) for c in corners):
            continue
        uv = [vt[int(c[1]) - 1] for c in corners]
        at = [(u % 1.0 * 1024, (1.0 - t % 1.0) * 1024) for u, t in uv + [np.mean(uv, 0)]]
        # pale at its middle or a corner, but for what is meant to be: a roundel, or the sheet's strip of bare metal
        if not any(sheet[min(int(y * h / 1024), h - 1), min(int(x * w / 1024), w - 1)].min() > 120 for x, y in at) \
                or any((x - cx) ** 2 + (y - cy) ** 2 <= r * r for cx, cy, r in discs for x, y in at) \
                or all(y >= metal for x, y in at):
            continue
        p = np.array([v[int(c[0]) - 1] for c in corners[:3]])          # x forward, up, left
        n = np.cross(p[1] - p[0], p[2] - p[0])
        if n[1] <= -0.3 * np.linalg.norm(n):
            continue
        if place not in added:
            added[place] = len(vt) + len(fresh) + 1
            fresh.append('vt %.6f %.6f' % place)
        for c in corners:
            c[1] = str(added[place])
        lines[i] = 'f ' + ' '.join('/'.join(c) for c in corners)
        painted += 1
    if painted:
        with open(path, 'w') as f:
            f.write('\n'.join(lines + fresh) + '\n')
    return painted


def shade_seams(path, cfg):
    """Gives the slivers that stand in a seam, along the chord, and the faces whose normals point through them, the
    normal of the surface about them, so that neither is lit as a black line."""
    lines = open(path).read().rstrip('\n').split('\n')
    v = np.array([[float(a) for a in s.split()[1:4]] for s in lines if s.startswith('v ')])
    vn = np.array([[float(a) for a in s.split()[1:4]] for s in lines if s.startswith('vn ')])
    _, node = np.unique(np.round(v, 4), axis=0, return_inverse=True)
    material, rows, corners = None, [], []
    for i, s in enumerate(lines):
        if s.startswith('usemtl '):
            material = s.split()[1].split('/')[-1]
        elif s.startswith('f ') and material in cfg['smooth']:
            c = [x.split('/') for x in s.split()[1:]]
            if len(c) == 3:
                rows.append(i)
                corners.append([[int(a) - 1 for a in x] for x in c])
    if not rows:
        return 0
    c = np.array(corners)
    p = v[c[:, :, 0]]                                                  # x forward, up, left
    cross = np.cross(p[:, 1] - p[:, 0], p[:, 2] - p[:, 0])
    double = np.linalg.norm(cross, axis=1)
    face = cross / np.maximum(double, 1e-12)[:, None]
    edges = p[:, [1, 2, 0]] - p
    lengths = np.linalg.norm(edges, axis=2)
    longest = edges[np.arange(len(p)), lengths.argmax(1)]
    given = vn[c[:, :, 2]]
    given = given / np.maximum(np.linalg.norm(given, axis=2), 1e-9)[..., None]
    turned = (given * face[:, None, :]).sum(2).min(1) < 0.2
    wall = (double / np.maximum(lengths.max(1), 1e-9) < 0.004) & (np.abs(face[:, 1]) < 0.7) \
        & (np.abs(longest[:, 0]) > np.abs(longest[:, 2]))
    bad = turned | wall
    # the surface about each place: its broad faces, above and below apart
    broad = ~bad & (np.abs(face[:, 1]) > 0.7)
    sums = np.zeros((2, node.max() + 1, 3))
    for side, mask in enumerate((broad & (face[:, 1] > 0), broad & (face[:, 1] < 0))):
        for k in range(3):
            np.add.at(sums[side], node[c[mask, k, 0]], cross[mask])
    added, fresh, changed = {}, [], 0
    for j in np.where(bad)[0]:
        side = 0 if face[j, 1] >= -0.1 else 1
        words = lines[rows[j]].split()[1:]
        moved = False
        for k in range(3):
            total = sums[side, node[c[j, k, 0]]]
            length = np.linalg.norm(total)
            if length < 1e-12:
                continue
            key = tuple(np.round(total / length, 3))
            if key not in added:
                added[key] = len(vn) + len(fresh) + 1
                fresh.append('vn %.3f %.3f %.3f' % key)
            part = words[k].split('/')
            part[2] = str(added[key])
            words[k] = '/'.join(part)
            moved = True
        if moved:
            lines[rows[j]] = 'f ' + ' '.join(words)
            changed += 1
    if changed:
        with open(path, 'w') as f:
            f.write('\n'.join(lines + fresh) + '\n')
    return changed


def paint_blank(path, cfg):
    """Gives each face of a material whose corners are all at (0, 0) the place of its upper or lower paint."""
    lines = open(path).read().rstrip('\n').split('\n')
    v = [[float(a) for a in s.split()[1:4]] for s in lines if s.startswith('v ')]
    vt = [[float(a) for a in s.split()[1:3]] for s in lines if s.startswith('vt ')]
    material, painted, added = None, 0, {}
    fresh = []
    for i, s in enumerate(lines):
        if s.startswith('usemtl '):
            material = s.split()[1].split('/')[-1]
            continue
        if not s.startswith('f ') or material not in cfg['blank']:
            continue
        corners = [c.split('/') for c in s.split()[1:]]
        if any(abs(a) > 1e-5 for c in corners for a in vt[int(c[1]) - 1]):
            continue
        p = np.array([v[int(c[0]) - 1] for c in corners[:3]])          # x forward, up, left
        upward = np.cross(p[1] - p[0], p[2] - p[0])[1] >= 0
        place = cfg['blank'][material][0 if upward else 1]
        if place not in added:
            added[place] = len(vt) + len(fresh) + 1
            fresh.append('vt %.6f %.6f' % place)
        for c in corners:
            c[1] = str(added[place])
        lines[i] = 'f ' + ' '.join('/'.join(c) for c in corners)
        painted += 1
    if painted:
        with open(path, 'w') as f:
            f.write('\n'.join(lines + fresh) + '\n')
    return painted


if __name__ == '__main__':
    name = sys.argv[1]
    for sheet, discs in WELDS[name]['margin'].items():
        painted = fill_margin(os.path.join(MODELS, 'aircraft', name), sheet, discs)
        if painted:
            print('%s.jpg: %d texels of its margin painted' % (sheet, painted))
    for path in sorted(glob.glob(os.path.join(MODELS, 'aircraft', name, '*.obj'))):
        if 'propeller' in os.path.basename(path):
            continue
        welded, drawn = weld(path, WELDS[name])
        painted = paint_blank(path, WELDS[name])
        painted += paint_under(path, WELDS[name])
        painted += shade_seams(path, WELDS[name])
        if welded or drawn or painted:
            print('%s: %d welded, %d drawn onto an edge, %d faces repainted or reshaded' % (
                os.path.basename(path), welded, drawn, painted))
