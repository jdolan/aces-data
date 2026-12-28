#!/usr/bin/env python3
"""
Closes the hairline cracks in an aircraft's skin where its source left neighbouring vertices apart (Jay, 26 December,
of the X-Plane Sopwith Triplane, since replaced): each vertex on an open edge of the skin is drawn to the others close by, and one that lies
along another edge of the skin onto that edge, but never so that a face turns over. A face drawn from both sides counts
once, or the edges of the source's two-sided wings would not show as open. The source also left many faces with no place
on their sheet, so that they showed its white corner wherever a seam still parts: each takes the paint of the surface it
backs, above or below. And the narrow faces of the millimetre folds along the chord, and the slivers that stand in a
seam, take the normals of the surface about them, or they'd be lit as black ticks and hairlines.

    acweld.py AIRCRAFT

Run it after an aircraft's other steps and before acocclusion.py, with Python's -I; needs numpy and scipy. An OBJ
welded once is marked, and isn't welded again.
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

# Each aircraft's skin, by these keys. The X-Plane Sopwith Triplane, which this was written for, has given way to
# another model.
#   materials  the skin's materials, by the last part of their names
#   weld, onto how far apart two vertices of open edges are welded, and how near another's open edge a vertex is
#              drawn onto it, in metres
#   least      the least length of a piece of the skin that is welded, in metres, if given: a shorter piece, as a
#              marking that stands proud of the skin, is left as it is
#   parts      the OBJs that hold the skin, if given: the others are left as they are
#   blank      {material: (uv above, uv below)}: the texel that a face left at (0, 0) takes, of the dope above and
#              of the linen below
#   margin     {material: discs}: the sheets whose white margin, which tiled and edge coordinates sample, takes paint
#   under      {material: (discs, row, uv)}: inner faces of the linen show through the dope at the ribs: what stays
#              pale, the roundels' discs and the bare metal below a row of the sheet, and the dope's texel
#   smooth     the materials whose seam walls and turned faces take their surface's normal
#   fold       how narrow a face is that is shaded as the surface about it where it folds, in metres
PLAIN = dict(blank={}, margin={}, under={}, smooth=())    # a skin that is welded, and nothing repainted or reshaded

WELDS = {
    # mgg8's hull is three sheets, a middle and two flanks, whose edges lie 0.1 to 2 mm apart along its four corners
    # and up its nose: lines of sky from below, in the game (the Orchestrator, 28 December). The airframe holds 18 m
    # of them and the tail the last 3.7 m. Its crosses, proud of their white, and its gunners' wells are shorter
    # pieces, and are left.
    'staaken-r6': dict(PLAIN, materials=('fuselage',), weld=0.002, onto=0.002, least=3.0),

    # mgg8's other fuselages are built as the Staaken's is, and finer: sheets 0.1 to 0.8 mm apart along the corners,
    # 5 to 13 m of it an aircraft that shows the sky from close by (the survey of 28 December). The fuselage is in
    # the airframe and the tail; the wings and their ailerons showed none, and are left. `least` keeps each to its
    # sheets: the tail's are the shortest of them, and the crosses on the AEG's and the Rumpler's flanks, and the
    # fairings at the Strutter's wing roots, are shorter still.
    'aeg-g4': dict(PLAIN, materials=('fuselage',), parts=('aeg-g4.obj', 'tail.obj'),
                   weld=0.001, onto=0.001, least=1.5),
    'rumpler-c4': dict(PLAIN, materials=('fuselage', 'spinner', 'cowl'), parts=('rumpler-c4.obj', 'tail.obj'),
                       weld=0.001, onto=0.001, least=1.0),
    'sopwith-dolphin': dict(PLAIN, materials=('fuselage', 'nose'), parts=('sopwith-dolphin.obj', 'tail.obj'),
                            weld=0.001, onto=0.001, least=0.5),
    # the Pup's 'wings' in its airframe are the centre section's three sheets, over the fuselage
    'sopwith-pup': dict(PLAIN, materials=('fuselage', 'wings', 'cowl', 'deck'), parts=('sopwith-pup.obj', 'tail.obj'),
                        weld=0.001, onto=0.001, least=0.5),
    'sopwith-snipe': dict(PLAIN, materials=('fuselage', 'nose'), parts=('sopwith-snipe.obj', 'tail.obj'),
                          weld=0.001, onto=0.001, least=0.5),
    'sopwith-strutter': dict(PLAIN, materials=('fuselage',), parts=('sopwith-strutter.obj', 'tail.obj'),
                             weld=0.001, onto=0.001, least=0.7),
    'sopwith-triplane': dict(PLAIN, materials=('fuselage', 'cowl'), parts=('sopwith-triplane.obj', 'tail.obj'),
                             weld=0.001, onto=0.001, least=0.5),
}


WELDED = '# acweld.py: welded'


def weld(path, cfg):
    lines = open(path).read().split('\n')
    if WELDED in lines:                # a second pass would draw on from where the first stopped
        return 0, 0
    at = [i for i, s in enumerate(lines) if s.startswith('v ')]
    v = np.array([[float(a) for a in lines[i].split()[1:4]] for i in at])
    key, node = np.unique(np.round(v, 5), axis=0, return_inverse=True)

    material, count, skin, seen = None, {}, set(), set()
    edges, lips, sheets = set(), set(), []
    for s in lines:
        if s.startswith('usemtl '):
            material = s.split()[1].split('/')[-1]
        elif s.startswith('f '):
            ids = [int(node[int(c.split('/')[0]) - 1]) for c in s.split()[1:]]
            if material in cfg['materials']:
                skin.update(ids)
                sheets.append(ids)
            if frozenset(ids) in seen:        # a face drawn from both sides is one, or its open edges would not be
                continue
            seen.add(frozenset(ids))
            for a, b in zip(ids, ids[1:] + ids[:1]):
                if a != b:
                    e = (a, b) if a < b else (b, a)
                    count[e] = count.get(e, 0) + 1
                    edges.add(e)
                    if material in cfg['materials']:
                        lips.add(e)
    if cfg.get('least'):               # the skin's pieces, its faces that share vertices: the short ones are left
        piece = {n: n for n in skin}

        def root(n):
            while piece[n] != n:
                piece[n] = n = piece[piece[n]]
            return n

        for ids in sheets:
            for n in ids[1:]:
                piece[root(n)] = root(ids[0])
        low, high = {}, {}
        for n in skin:
            low[root(n)] = np.minimum(low.get(root(n), key[n]), key[n])
            high[root(n)] = np.maximum(high.get(root(n), key[n]), key[n])
        skin = {n for n in skin if (high[root(n)] - low[root(n)]).max() >= cfg['least']}
        lips = {e for e in lips if e[0] in skin and e[1] in skin}
    open_edges = np.array([e for e, n in count.items() if n == 1 and e[0] in skin and e[1] in skin])
    if not len(open_edges):
        return 0, 0
    nodes = np.unique(open_edges)
    lips = np.array(sorted(lips))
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

    # draw those still alone onto an edge of the skin that passes close by them: the other lip of a groove, which may
    # be closed on its own side
    alone = [m[0] for m in group.values() if len(m) == 1]
    a, b = pos[lips[:, 0]], pos[lips[:, 1]]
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
            x, y = int(lips[k, 0]), int(lips[k, 1])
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

    # no face may be turned over, which the game would cull and so show the inside: its corners stay where they were
    tris = np.array([(ids[0], ids[k], ids[k + 1]) for ids in
                     ([int(node[int(c.split('/')[0]) - 1]) for c in s.split()[1:]] for s in lines if s.startswith('f '))
                     for k in range(1, len(ids) - 1)])
    turn = lambda p: np.cross(p[tris[:, 1]] - p[tris[:, 0]], p[tris[:, 2]] - p[tris[:, 0]])
    before = turn(key)
    for _ in range(20):
        over = ((turn(pos) * before).sum(1) < 0) & (np.linalg.norm(before, axis=1) > 2e-6)
        if not over.any():
            break
        pos[tris[over].ravel()] = key[tris[over].ravel()]

    moved = np.linalg.norm(pos - key, axis=1) > 1e-5
    if not moved.any():                # nothing is written, nor marked
        return 0, 0
    for k, i in enumerate(at):
        n = node[k]
        if moved[n]:
            word = lines[i].split()
            word[1:4] = ['%.5f' % c for c in pos[n]]
            lines[i] = ' '.join(word)
    lines.insert(1 if lines and lines[0].startswith('#') else 0, WELDED)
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
    # the narrow faces of the millimetre folds where rib meets rib and trailing edge, which shade as black ticks
    # a fold runs along the chord; a narrow face along the span is an edge of the wing, and is shaded as it is
    narrow = (double / np.maximum(lengths.max(1), 1e-9) < cfg['fold']) & (np.abs(longest[:, 0]) > np.abs(longest[:, 2]))
    bad = turned | wall
    # the surface about each place: its broad faces, above and below apart
    broad = ~bad & ~narrow & (np.abs(face[:, 1]) > 0.7)
    sums = np.zeros((2, node.max() + 1, 3))
    for side, mask in enumerate((broad & (face[:, 1] > 0), broad & (face[:, 1] < 0))):
        for k in range(3):
            np.add.at(sums[side], node[c[mask, k, 0]], cross[mask])
    for j in np.where(narrow & ~bad)[0]:
        total = sums[0 if face[j, 1] >= -0.1 else 1, node[c[j, :, 0]]].sum(0)
        bad[j] = total @ face[j] < 0.87 * np.linalg.norm(total)         # tilted more than 30 degrees from about it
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
        part = os.path.basename(path)
        if 'propeller' in part or ('parts' in WELDS[name] and part not in WELDS[name]['parts']):
            continue
        welded, drawn = weld(path, WELDS[name])
        painted = paint_blank(path, WELDS[name])
        painted += paint_under(path, WELDS[name])
        painted += shade_seams(path, WELDS[name])
        if welded or drawn or painted:
            print('%s: %d welded, %d drawn onto an edge, %d faces repainted or reshaded' % (part, welded, drawn, painted))
