#!/usr/bin/env python3
"""
Straightens a material's edge that ends in teeth.

An aircraft's finishes give each face of a part to one material or another whole: by its middle, or by the paint
there. Where a row of the model's faces straddles the place where a material ends, a face is in and the next is out,
and the edge between the two is a sawtooth as deep as the row is wide: the Sopwith Pup's plywood decking against its
cowl, the rim of the plate behind the Snipe's airscrew.

A face with the material's faces on two of its sides is a tooth. It goes to the material, and that is done again until
no tooth is left. No point moves and no face is added: only the faces' material changes, and their texture coordinates
where the material is laid otherwise.

Where the model's maker chose the faces of a panel along a line that its rows do not follow, no face is a tooth
and the edge is ragged all the same, a step at each row: the Sopwith Snipe's metal nose against its canvas, which
lies within 23 mm of one plane, a slanted one, all round the fuselage. level() ends the one material and begins the
other along that plane: the faces that it crosses are cut along it, and each piece on the wrong side goes to the
other material, and wears the paint of the face that it lies against there.

An aircraft's own mend.py says which material, which faces may go to it and how they are laid there:

    acteeth.straighten(path, to, of, mark, may=None, lay=None, report=False)
    acteeth.level(path, ahead, behind, normal, at, mark, reach=0.05, report=False)

Run it after the aircraft's finishes and before acocclusion.py and acthin.py. A thinned OBJ is mended as well, and
stays marked as thinned: nothing is seen or hidden that was not. An OBJ mended once is marked, and isn't mended again.

Run by itself it mends nothing, and lists the edges between two materials that go in steps, the worst first:

    acteeth.py [aircraft ...]           every aircraft, without a name

An edge is where a face of one material has a face of another across a side, and the two lie in one surface, within
FOLD: an edge at a fold is the model's shape, a fitting that stands on a skin. A step is a side of that edge, no
longer than STEP, at whose two ends the edge turns by TURN or more, one way and then the other. A straight edge has
none, nor a curved one, nor a panel's square corner, where the edge turns the same way twice. What is listed for each
pair of materials in a file: the edge's length, its steps, their length together, the longest, how far apart the two
materials' paint is where they meet (the mean difference of red, green and blue, of 255), whether their .mat files
give them one finish, and where the steps are. The order is by the steps' length, less where the paint is alike: steps
between two materials that are painted alike show in the finish alone, and where that is the same as well, as on the
Rumpler C.IV's nose, they do not show at all, and are listed last.
"""
import glob, os, re, sys
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..', 'tools', 'aircraftfu', 'convert'))
import acthin, acmend


def sides(mesh):
    """Each triangle's neighbours across its three edges: the triangles that share both of an edge's points."""
    points = mesh.points()
    key = np.sort(np.stack([points, np.roll(points, -1, axis=1)], axis=2), axis=2).reshape(-1, 2)
    triangle = np.repeat(np.arange(len(points)), 3)
    order = np.lexsort((key[:, 1], key[:, 0]))
    key, triangle = key[order], triangle[order]
    same = np.nonzero((key[1:] == key[:-1]).all(axis=1))[0]
    return triangle[same], triangle[same + 1]


def straighten(path, to, of, mark, may=None, lay=None, report=False):
    """Gives the material `to` each face of the materials `of` that has its faces on two sides, and returns how many.
    Materials go by the last part of their names. `may(mesh, material)` says which faces may go, given each face's
    material: all, without it. `lay(places)` gives the texture coordinates of the faces at those places, three corners
    each: without it they keep their own, as on a skin that both materials draw."""
    mesh = acthin.Mesh(path)
    if mark in mesh.head or not len(mesh.f):
        return 0
    material = np.array([mesh.material(g).split('/')[-1] for g in range(len(mesh.groups))])
    goal = np.nonzero(material == to)[0]
    if not len(goal):
        return 0
    a, b = sides(mesh)
    group = mesh.group.copy()
    allowed = np.isin(material[group], of) & (True if may is None else may(mesh, material[group]))
    teeth = []
    for _ in range(16):
        now = material[group]
        beside = np.zeros(len(group), int)                      # the material's faces on each face's sides
        np.add.at(beside, a[now[b] == to], 1)
        np.add.at(beside, b[now[a] == to], 1)
        more = np.nonzero(allowed & (now != to) & (beside >= 2))[0]
        if not len(more):
            break
        group[more] = goal[0]
        teeth += list(more)
    if not teeth:
        return 0
    was = material[mesh.group[teeth]]
    places = mesh.v[mesh.points()[teeth]]
    print('%s: %d teeth to the %s (%s), %.0f cm2, x %.2f to %.2f' % (
        os.path.basename(path), len(teeth), to, ', '.join('%d of the %s' % ((was == t).sum(), t) for t in of if (was == t).any()),
        mesh.normals()[1][teeth].sum() / 2 * 1e4, places[:, :, 0].min(), places[:, :, 0].max()))
    if report:
        return len(teeth)
    if lay is not None:
        start = len(mesh.vt)
        mesh.vt = np.concatenate([mesh.vt, np.array(lay(places), float).reshape(-1, 2)])
        mesh.f[teeth, :, 1] = start + np.arange(3 * len(teeth)).reshape(-1, 3)
    mesh.group = group
    if acthin.thinned(path):
        mesh.head.append(mark)
        mesh.write()
    else:
        acmend.write(mesh, mark)
    return len(teeth)


EDGE = 0.0005           # a point this near the plane is on it, in metres: no edge is cut so near its end
SQUASH = 0.25           # how far into the face beside it a piece's paint is taken from, of the piece's own depth


def level(path, ahead, behind, normal, at, mark, reach=0.05, report=False):
    """Ends the material `ahead` and begins the material `behind` along the plane through `at` whose normal,
    `normal`, points ahead. Only what lies about the edge between the two is touched: a face of either that crosses
    the plane within `reach` of that edge is cut along it, with the faces across its cut edges, whatever they are of,
    so that no edge is left with a point upon it. Then each piece of the one material that lies on the other's side
    of the plane, within `reach` of it, and joins on to the edge through such pieces, goes to the other. It takes
    its paint from the face beside it that wears the other's already: that face's own texture coordinates at the two
    corners that they share, and for the third a place just inside that face, SQUASH of the piece's depth from their
    common edge. So a piece 20 mm deep wears a strip 5 mm wide of the paint at the edge of the panel that it joins,
    and no texel from outside that panel's own part of the skin, where the skin holds nothing. Returns how many
    pieces changed their material."""
    from scipy.spatial import cKDTree
    mesh = acthin.Mesh(path)
    if mark in mesh.head or not len(mesh.f):
        return 0
    material = np.array([mesh.material(g).split('/')[-1] for g in range(len(mesh.groups))])
    if ahead not in material or behind not in material:
        return 0
    goal = {ahead: int(np.nonzero(material == ahead)[0][0]), behind: int(np.nonzero(material == behind)[0][0])}
    normal = np.array(normal, float) / np.linalg.norm(normal)
    off = lambda: (mesh.v - np.array(at, float)) @ normal            # how far ahead of the plane each point is

    # the edge as it is: where a face of the one has a face of the other across a side
    a, b = sides(mesh)
    now = material[mesh.group]
    meet = ((now[a] == ahead) & (now[b] == behind)) | ((now[a] == behind) & (now[b] == ahead))
    if not meet.any():
        return 0
    points = mesh.points()
    edge = np.unique(np.concatenate([points[a[meet]], points[b[meet]]]))
    edge = edge[(np.isin(edge, points[a[meet]]) & np.isin(edge, points[b[meet]]))]
    tree = cKDTree(mesh.v[edge])

    # cut the faces of the two that cross the plane there: each edge once, for the faces on both sides of it
    s = off()
    both = np.isin(now, (ahead, behind))
    crossing = both & (s[points].min(axis=1) < -EDGE) & (s[points].max(axis=1) > EDGE)
    close = np.array([len(found) > 0 for found in tree.query_ball_point(mesh.v[points].mean(axis=1), reach)])
    cuts = {}
    for t in np.nonzero(crossing & close)[0]:
        for i in range(3):
            p, q = int(points[t, i]), int(points[t, (i + 1) % 3])
            if (s[p] > EDGE and s[q] < -EDGE) or (s[p] < -EDGE and s[q] > EDGE):
                cuts[(min(p, q), max(p, q))] = None
    made = {}
    new_v, new_vt, new_vn, new_grey = [], [], [], []

    def corner(row_a, row_b):
        """The corner where the plane cuts the edge between two corners of a face: the edge's own point there,
        which the faces on both sides share, with this face's paint, shading and grey at it."""
        p, q = int(row_a[0]), int(row_b[0])
        t = s[p] / (s[p] - s[q])                                    # from row_a toward row_b
        key = (min(p, q), max(p, q))
        if key not in made:
            made[key] = len(mesh.v) + len(new_v)
            new_v.append(mesh.v[p] + t * (mesh.v[q] - mesh.v[p]))
        n = mesh.vn[row_a[2]] + t * (mesh.vn[row_b[2]] - mesh.vn[row_a[2]])
        new_vt.append(mesh.vt[row_a[1]] + t * (mesh.vt[row_b[1]] - mesh.vt[row_a[1]]))
        new_vn.append(n / max(np.linalg.norm(n), 1e-12))
        new_grey.append(mesh.grey[row_a[3]] + t * (mesh.grey[row_b[3]] - mesh.grey[row_a[3]]))
        return [made[key], len(mesh.vt) + len(new_vt) - 1, len(mesh.vn) + len(new_vn) - 1,
                len(mesh.grey) + len(new_grey) - 1]

    keep = np.ones(len(mesh.f), bool)
    faces, groups = [], []
    for t in range(len(mesh.f)) if cuts else ():
        rows = [list(r) for r in mesh.f[t]]
        cut = [i for i in range(3) if (min(rows[i][0], rows[(i + 1) % 3][0]), max(rows[i][0], rows[(i + 1) % 3][0])) in cuts]
        if not cut:
            continue
        keep[t] = False
        if len(cut) == 3:                                           # no plane does this: leave the face whole
            keep[t] = True
            continue
        if len(cut) == 2:
            first = cut[1] if (cut[0] + 1) % 3 == cut[1] else cut[0]    # the corner that both cut edges share
            x, y, z = rows[first], rows[(first + 1) % 3], rows[(first + 2) % 3]
            xy, zx = corner(x, y), corner(z, x)
            pieces = [(x, xy, zx), (xy, y, z), (xy, z, zx)]
        else:
            x, y, z = rows[cut[0]], rows[(cut[0] + 1) % 3], rows[(cut[0] + 2) % 3]
            xy = corner(x, y)
            pieces = [(x, xy, z), (xy, y, z)]
        faces += pieces
        groups += [mesh.group[t]] * len(pieces)
    if faces:
        mesh.v = np.concatenate([mesh.v, np.array(new_v)])
        mesh.vt = np.concatenate([mesh.vt, np.array(new_vt)])
        mesh.vn = np.concatenate([mesh.vn, np.array(new_vn)])
        mesh.grey = np.concatenate([mesh.grey, np.array(new_grey)])
        mesh.f = np.concatenate([mesh.f[keep], np.array(faces, np.int64)])
        mesh.group = np.concatenate([mesh.group[keep], np.array(groups, np.int64)])

    # the pieces on the wrong side of the plane, within reach of it, that join on to the edge through such pieces
    s = off()
    points = mesh.points()
    now = material[mesh.group]
    middle = s[points].mean(axis=1)
    wrong = (((now == ahead) & (middle < 0)) | ((now == behind) & (middle > 0))) & (np.abs(s[points]).max(axis=1) <= reach)
    wrong &= np.array([len(found) > 0 for found in tree.query_ball_point(mesh.v[points].mean(axis=1), 2 * reach)])
    a, b = sides(mesh)
    other = lambda i, j: ((now[i] == ahead) & (now[j] == behind)) | ((now[i] == behind) & (now[j] == ahead))
    going = np.zeros(len(mesh.f), bool)
    going[a[wrong[a] & other(a, b)]] = True
    going[b[wrong[b] & other(a, b)]] = True
    for _ in range(64):
        more = np.zeros(len(mesh.f), bool)
        same = now[a] == now[b]
        more[a[same & wrong[a] & going[b]]] = True
        more[b[same & wrong[b] & going[a]]] = True
        more &= ~going
        if not more.any():
            break
        going |= more
    count = {ahead: int((going & (now == behind)).sum()), behind: int((going & (now == ahead)).sum())}
    area = mesh.normals()[1] / 2
    print('%s: %d edges cut along the plane, %d faces made %d; %d pieces to the %s (%.0f cm2) and %d to the %s (%.0f cm2)' % (
        os.path.basename(path), len(made), int((~keep).sum()), len(faces), count[ahead], ahead,
        area[going & (now == behind)].sum() * 1e4, count[behind], behind, area[going & (now == ahead)].sum() * 1e4))
    if report or not (going.any() or faces):
        return int(going.sum())

    # each takes the other's paint from a face beside it that wears it, the nearest to the edge first
    target = np.where(now == ahead, behind, ahead)                  # what each going piece is to be
    wears = now.copy()                                              # what paint each face shows
    laid = ~going
    vt = list(mesh.vt)
    for _ in range(64):
        best = {}
        for i, j in zip(np.concatenate([a, b]), np.concatenate([b, a])):
            if going[i] and not laid[i] and laid[j] and wears[j] == target[i]:
                shared = [p for p in points[i] if p in points[j]]
                if len(shared) == 2:
                    length = np.linalg.norm(mesh.v[shared[0]] - mesh.v[shared[1]])
                    if i not in best or length > best[i][0]:
                        best[i] = (length, j, shared)
        if not best:
            break
        for i, (_, j, shared) in best.items():
            pa, pb = shared
            ia, ib = list(points[i]).index(pa), list(points[i]).index(pb)
            ic = 3 - ia - ib
            ja, jb = list(points[j]).index(pa), list(points[j]).index(pb)
            jd = 3 - ja - jb
            A, B, C, D = mesh.v[pa], mesh.v[pb], mesh.v[points[i, ic]], mesh.v[points[j, jd]]
            uva, uvb, uvd = vt[mesh.f[j, ja, 1]], vt[mesh.f[j, jb, 1]], vt[mesh.f[j, jd, 1]]
            ab = B - A
            along = lambda p: float((p - A) @ ab / max(ab @ ab, 1e-30))
            tc, td = float(np.clip(along(C), 0.1, 0.9)), along(D)
            hc = np.linalg.norm(C - A - along(C) * ab)
            hd = max(np.linalg.norm(D - A - td * ab), 1e-9)
            deep = min(SQUASH * hc / hd, 0.5)
            if td > 1e-6:
                deep = min(deep, 0.9 * tc / td)
            if td < 1 - 1e-6:
                deep = min(deep, 0.9 * (1 - tc) / (1 - td))
            deep = max(deep, 0.02)
            uvc = uva + tc * (uvb - uva) + deep * (uvd - uva - td * (uvb - uva))
            mesh.f[i, ia, 1], mesh.f[i, ib, 1] = mesh.f[j, ja, 1], mesh.f[j, jb, 1]
            mesh.f[i, ic, 1] = len(vt)
            vt.append(uvc)
            laid[i] = True
            wears[i] = target[i]
    mesh.vt = np.array(vt)
    left = going & ~laid
    going &= laid
    if left.any():
        print('%s: %d pieces found no face to take their paint from, and stay' % (os.path.basename(path), int(left.sum())))
    mesh.group = np.where(going, np.where(now == ahead, goal[behind], goal[ahead]), mesh.group)
    if acthin.thinned(path):
        mesh.head.append(mark)
        mesh.write()
    else:
        acmend.write(mesh, mark)
    return int(going.sum())


FOLD = 0.94             # two faces lie in one surface when their normals' dot product is at least this: 20 degrees
TURN = 0.42             # an edge turns at a point by this or more, in radians: 24 degrees
STEP = 0.08             # a step is no longer than this, in metres
LEAST = 0.05            # the least length of steps that is listed for a pair of materials, in metres


ALIKE = 8               # two materials are painted alike when their paint is no further apart than this, of 255


def paint(mesh):
    """Each material's picture, by its .mat's diffusemap: None where it has none that is found. And its finish: its
    .mat's other lines."""
    from PIL import Image
    out, finish = [], []
    here = os.path.dirname(mesh.path)
    for g in range(len(mesh.groups)):
        name = mesh.material(g)
        text = next((open(q).read() for q in (os.path.join(acthin.MODELS, name + '.mat'),
                                              os.path.join(here, os.path.basename(name) + '.mat')) if os.path.exists(q)), '')
        picture = re.search(r'^\s*diffusemap\s+(\S+)', text, re.M)
        found = picture and next((q for q in (os.path.join(root, picture[1] + e)
                                              for root in (acthin.MODELS, os.path.dirname(acthin.MODELS), here)
                                              for e in ('', '.jpg', '.png', '.tga')) if os.path.isfile(q)), None)
        out.append(found)
        finish.append(sorted(' '.join(line.split()) for line in text.splitlines()
                             if line.strip() and line.split()[0] != 'diffusemap'))
    pictures = {q: np.asarray(Image.open(q).convert('RGB')).astype(float) for q in set(out) if q}
    return [pictures.get(q) for q in out], finish


def ragged(path):
    """The edges between two materials in a file that go in steps: a row for each pair of materials, as the
    module's own words have it."""
    mesh = acthin.Mesh(path)
    if not len(mesh.f):
        return []
    material = np.array([mesh.material(g).split('/')[-1] for g in range(len(mesh.groups))])
    points = mesh.points()
    normal, area = mesh.normals()
    a, b = sides(mesh)
    flat = (mesh.group[a] != mesh.group[b]) & ((normal[a] * normal[b]).sum(axis=1) >= FOLD)
    a, b = a[flat], b[flat]
    if not len(a):
        return []
    pictures = None
    rows = []
    pair = np.sort(np.stack([mesh.group[a], mesh.group[b]], axis=1), axis=1)
    for g, h in np.unique(pair, axis=0):
        mine = np.nonzero((pair == (g, h)).all(axis=1))[0]
        # each side's two points, and the points' neighbours along the edge
        ends = np.array([[p for p in points[a[i]] if p in points[b[i]]][:2] for i in mine])
        if ends.shape != (len(mine), 2):
            continue
        beside, faces = {}, {}
        for (p, q), i in zip(ends, mine):
            beside.setdefault(p, []).append(q)
            beside.setdefault(q, []).append(p)
            faces.setdefault(p, []).append(i)
            faces.setdefault(q, []).append(i)
        turn = {}
        for p, near in beside.items():
            if len(near) != 2:
                continue
            before, after = mesh.v[p] - mesh.v[near[0]], mesh.v[near[1]] - mesh.v[p]
            cross = np.cross(before, after)
            up = normal[a[faces[p]]].sum(axis=0) + normal[b[faces[p]]].sum(axis=0)
            angle = np.arctan2(np.linalg.norm(cross), before @ after)
            turn[p] = (angle if cross @ up >= 0 else -angle, near[0])
        length = np.linalg.norm(mesh.v[ends[:, 0]] - mesh.v[ends[:, 1]], axis=1)
        steps = []
        for k, (p, q) in enumerate(ends):
            if length[k] > STEP or p not in turn or q not in turn:
                continue
            # the turn at each end as the edge is walked from p to q: a point's own turn is from its first
            # neighbour to its second
            at_p = turn[p][0] if turn[p][1] != q else -turn[p][0]
            at_q = turn[q][0] if turn[q][1] == p else -turn[q][0]
            if abs(at_p) >= TURN and abs(at_q) >= TURN and at_p * at_q < 0:
                steps.append(k)
        if not steps or length[steps].sum() < LEAST:
            continue
        if pictures is None:
            pictures, finish = paint(mesh)
        apart = None
        if pictures[g] is not None and pictures[h] is not None:
            colours = []
            for face in (a[mine], b[mine]):
                uv = mesh.vt[mesh.f[face][:, :, 1]].mean(axis=1) % 1.0
                rgb = np.zeros((len(face), 3))
                for group in (g, h):
                    of = mesh.group[face] == group
                    high, wide = pictures[group].shape[:2]
                    rgb[of] = pictures[group][np.minimum(((1 - uv[of, 1]) * high).astype(int), high - 1),
                                              np.minimum((uv[of, 0] * wide).astype(int), wide - 1)]
                colours.append(rgb)
            apart = float(np.abs(colours[0] - colours[1]).mean())
        where = mesh.v[ends[steps]].reshape(-1, 3)
        middles = mesh.v[ends[steps]].mean(axis=1)
        rows.append({'file': os.path.basename(path), 'materials': (material[g], material[h]), 'edge': float(length.sum()),
                     'steps': len(steps), 'length': float(length[steps].sum()), 'longest': float(length[steps].max()),
                     'apart': apart, 'finish': finish[g] == finish[h], 'low': where.min(axis=0), 'high': where.max(axis=0),
                     'places': middles, 'lengths': length[steps]})
    return rows


def main():
    names = [x for x in sys.argv[1:] if not x.startswith('--')]
    root = os.path.join(acthin.MODELS, 'aircraft')
    folders = [os.path.join(root, n) for n in names] or sorted(glob.glob(os.path.join(root, '*')))
    rows = []
    for folder in folders:
        for path in sorted(glob.glob(os.path.join(folder, '*.obj'))):
            for row in ragged(path):
                rows.append(dict(row, aircraft=os.path.basename(folder)))
    def weight(row):
        """The steps' length; a quarter of it and more as the paint differs, up to 30 of 255; nothing where the
        paint and the finish are both alike."""
        if row['apart'] is None:
            return row['length']
        if row['apart'] <= ALIKE and row['finish']:
            return row['length'] * 1e-6
        return row['length'] * min(1.0, 0.25 + row['apart'] / 40)

    rows.sort(key=lambda row: -weight(row))
    print('%-20s %-24s %-24s %7s %5s %8s %8s %5s %-6s  %s' % ('aircraft', 'file', 'materials', 'edge m', 'steps', 'steps cm',
                                                          'longest', 'paint', 'finish', 'where: x, y (up), z (left)'))
    for row in rows:
        print('%-20s %-24s %-24s %7.2f %5d %8.1f %6.0f mm %5s %-6s  x %.2f..%.2f y %.2f..%.2f z %.2f..%.2f' % (
            row['aircraft'], row['file'][:24], '/'.join(row['materials'])[:24], row['edge'], row['steps'], row['length'] * 100,
            row['longest'] * 1000, '-' if row['apart'] is None else '%.0f' % row['apart'], 'same' if row['finish'] else 'other',
            row['low'][0], row['high'][0], row['low'][1], row['high'][1], row['low'][2], row['high'][2]))


if __name__ == '__main__':
    main()
