#!/usr/bin/env python3
"""
Gives the sheet metal of an aircraft that mgg8.py converted a material of its own, `nose`, in its shipped OBJs, so
that its finish can be set apart from the canvas's, as the Camel's camel_nose is. It wears the fuselage's skin and
liveries: acdetail.py writes its .mat and theirs, and the liveries' .skin lines, from the detail recipe's `also`.

    acnose.py AIRCRAFT [--line]

For an aircraft in RULES, the metal is what its rule takes of its fuselage's skin. For the rest, mgg8's, the metal is every face of the fuselage's skin that lies in the atlas's band of sheet metal, and every face that joins
on to those and is painted the metal's grey, or is a dark slot among them. Run it after the finishes and before acocclusion.py:
run again it moves nothing. Run with Python's -I; needs numpy and Pillow.

A face is metal or canvas whole, so where the metal's paint ends across a row of faces its finish ended in teeth,
a face in and a face out (Jay, 29 December, of the Dolphin's decking behind the pilot). --line cuts those faces
along the paint's edge, and gives each piece to the material that its paint is: run it after the metal has its
material and before acweld.py, acocclusion.py and acthin.py. An OBJ cut once is marked, and isn't cut again.
"""
import glob, json, os, sys
import numpy as np
from PIL import Image

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from acleather import MARK

ROOT = os.path.normpath(os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..'))

# An aircraft whose metal is where the source paints it: its fuselage's skin, how far ahead of its middle the metal
# begins, and how low the fuselage goes. The metal is every face of that skin ahead of there, but the pieces that
# reach lower: the SPAD S.XIII's undercarriage legs and its wheels' covers, which are fabric.
RULES = {'spad-s13': ('fuso', 1.5, -0.45)}


LINE = '# acnose.py: cut along the paint line'
CUT = (0.12, 0.88)      # an edge is cut no nearer its ends than this, of its length: nearer, the paint ends at the corner
STEPS = 64              # the texels looked at along an edge


def grey(rgb):
    """Whether texels of the clean skin are the metal's paint: the olive is redder, the linen redder still."""
    r, g, b = rgb[..., 0], rgb[..., 1], rgb[..., 2]
    light = (r + g + b) / 3
    return (60 < light) & (light < 200) & (b > r - 4) & (np.abs(g - r) < 16)


def read(path, skin):
    """A file's lines, and each fuselage face's line, corners' places and texture coordinates."""
    lines = open(path).read().split('\n')
    v = np.array([[float(a) for a in l.split()[1:4]] for l in lines if l.startswith('v ')])
    vt = np.array([[float(a) for a in l.split()[1:3]] for l in lines if l.startswith('vt ')])
    faces, material = [], None
    for k, line in enumerate(lines):
        if line.startswith('usemtl '):
            material = line.split()[1]
        elif line.startswith('f ') and material and material.endswith('/' + skin):
            corners = [c.split('/') for c in line.split()[1:]]
            faces.append((k, v[[int(c[0]) - 1 for c in corners]], vt[[int(c[1]) - 1 for c in corners]]))
    return lines, faces


def ahead(files, start, low):
    """The faces ahead of `start`, by their file and line, but those of pieces that reach below `low`."""
    faces = [(path, k, places) for path, (_, its) in files.items() for k, places, _ in its if places[:, 0].mean() > start]
    corners = [[tuple(np.round(q, 4)) for q in places] for _, _, places in faces]
    parent = {}

    def find(a):
        while parent.setdefault(a, a) != a:
            parent[a] = parent[parent[a]]
            a = parent[a]
        return a

    for face in corners:
        for c in face[1:]:
            parent[find(c)] = find(face[0])
    bottom = {}
    for face, (_, _, places) in zip(corners, faces):
        piece = find(face[0])
        bottom[piece] = min(bottom.get(piece, np.inf), places[:, 1].min())
    return {(path, k) for face, (path, k, _) in zip(corners, faces) if bottom[find(face[0])] > low}


def split(aircraft, files):
    """The metal faces of an aircraft that mgg8.py converted, by their file and line."""
    clean = os.path.join(ROOT, 'src', 'aces', 'aircraft', aircraft)
    band = json.load(open(os.path.join(clean, 'atlas.json')))['fuselage']['metal']
    skin = np.array(Image.open(os.path.join(clean, 'fuselage.jpg')).convert('RGB')).astype(float)
    h, w = skin.shape[:2]
    def texel(uv):
        u, v = uv.mean(0) % 1.0
        return min(int((1 - v) * h), h - 1), min(int(u * w), w - 1)

    in_band = lambda uv: band[1] <= texel(uv)[0] < band[3]
    aft = np.percentile([p[:, 0].mean() for _, faces in files.values() for _, p, uv in faces if in_band(uv)], 1)

    def painted(places, uv):
        at = skin[texel(uv)]
        return bool(grey(at)) or (at.mean() <= 60 and places[:, 0].mean() > aft)    # a slot in the nose

    # from the band's faces, on to whatever joins them and is painted so: a grey speck elsewhere joins nothing
    corners = lambda places: [tuple(np.round(q, 4)) for q in places]
    metal = {(path, k) for path, (_, faces) in files.items() for k, _, uv in faces if in_band(uv)}
    reached = {c for path, (_, faces) in files.items() for k, p, _ in faces if (path, k) in metal for c in corners(p)}
    others = [(path, k, corners(p)) for path, (_, faces) in files.items() for k, p, uv in faces
              if (path, k) not in metal and painted(p, uv)]
    while True:
        joined = [(path, k, cs) for path, k, cs in others if (path, k) not in metal and reached.intersection(cs)]
        if not joined:
            break
        for path, k, cs in joined:
            metal.add((path, k))
            reached.update(cs)
    return metal


def line(aircraft):
    """Cuts the faces that the metal's paint line crosses, along it. Only faces at the meeting of the metal and the
    canvas are looked at: a corner is painted or not by its own texel, an edge whose ends differ is cut where the
    paint ends along it, once for the faces on both sides of it, and each piece goes to the material that most of
    its texels are."""
    sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..', 'tools', 'aircraftfu', 'convert'))
    import acthin, acmend
    folder = aircraft if os.sep in aircraft else os.path.join(ROOT, 'target', 'aces', 'models', 'aircraft', aircraft)
    aircraft = os.path.basename(os.path.normpath(folder))
    clean = os.path.join(ROOT, 'src', 'aces', 'aircraft', aircraft)
    skin = np.array(Image.open(os.path.join(clean, 'fuselage.jpg')).convert('RGB')).astype(float)
    h, w = skin.shape[:2]
    painted = lambda uv: grey(skin[np.minimum(((1 - uv[..., 1] % 1.0) * h).astype(int), h - 1),
                                   np.minimum(((uv[..., 0] % 1.0) * w).astype(int), w - 1)])
    inside = np.random.default_rng(1918).dirichlet((1, 1, 1), 48)
    for path in sorted(glob.glob(os.path.join(folder, '*.obj'))):
        mesh = acthin.Mesh(path)
        names = [mesh.material(g).split('/')[-1] if mesh.groups[g].startswith('usemtl ') else '' for g in range(len(mesh.groups))]
        if 'nose' not in names or 'fuselage' not in names or not len(mesh.f):
            continue
        if LINE in mesh.head:
            print('%s: cut along the paint line already' % os.path.basename(path))
            continue
        if acthin.thinned(path):
            sys.exit('%s is thinned: bring back the OBJs from before the thinning, cut them, and thin again' % path)
        metal, canvas = names.index('nose'), names.index('fuselage')
        kind = np.array(names)[mesh.group]
        is_metal, is_canvas = kind == 'nose', kind == 'fuselage'
        on = np.zeros((2, len(mesh.v)), bool)
        on[0][mesh.f[is_metal][:, :, 0]] = True
        on[1][mesh.f[is_canvas][:, :, 0]] = True
        meeting = on[0] & on[1]
        near = (is_metal | is_canvas) & meeting[mesh.f[:, :, 0]].any(axis=1)
        # each point there: painted or not, by the first corner that uses it
        label = {}
        for t in np.nonzero(near)[0]:
            for point, vt in mesh.f[t][:, :2]:
                if point not in label:
                    label[point] = bool(painted(mesh.vt[vt]))
        # each edge there whose ends differ: where the paint ends along it, from its lesser point to its greater
        cuts = {}
        for t in np.nonzero(near)[0]:
            for i in range(3):
                (a, ta), (b, tb) = mesh.f[t][i, :2], mesh.f[t][(i + 1) % 3, :2]
                if label[a] == label[b] or (min(a, b), max(a, b)) in cuts:
                    continue
                if a > b:
                    a, b, ta, tb = b, a, tb, ta
                along = (np.arange(STEPS) + 0.5) / STEPS
                is_a = painted(mesh.vt[ta] + along[:, None] * (mesh.vt[tb] - mesh.vt[ta])) == label[a]
                # the step that fits them best: like a before it, like b after
                wrong = np.concatenate([[0], np.cumsum(~is_a)]) + (is_a.sum() - np.concatenate([[0], np.cumsum(is_a)]))
                k = int(np.argmin(wrong))
                cuts[(a, b)] = k / STEPS if wrong[k] <= STEPS // 4 and CUT[0] <= k / STEPS <= CUT[1] else None
        cuts = {key: t for key, t in cuts.items() if t is not None}
        if not cuts:
            continue
        points, vts, vns, greys = [], [], [], []
        made = {}

        def corner(row_a, row_b):
            """The corner on the edge between two corners of a face, where the edge is cut: its point is the
            edge's own, shared by the faces on both sides."""
            (a, b), flip = sorted((row_a[0], row_b[0])), row_a[0] > row_b[0]
            t = 1 - cuts[(a, b)] if flip else cuts[(a, b)]             # from row_a toward row_b
            if (a, b) not in made:
                made[(a, b)] = len(mesh.v) + len(points)
                points.append(mesh.v[row_a[0]] + t * (mesh.v[row_b[0]] - mesh.v[row_a[0]]))
            n = mesh.vn[row_a[2]] + t * (mesh.vn[row_b[2]] - mesh.vn[row_a[2]])
            vts.append(mesh.vt[row_a[1]] + t * (mesh.vt[row_b[1]] - mesh.vt[row_a[1]]))
            vns.append(n / max(np.linalg.norm(n), 1e-12))
            greys.append(mesh.grey[row_a[3]] + t * (mesh.grey[row_b[3]] - mesh.grey[row_a[3]]))
            return [made[(a, b)], len(mesh.vt) + len(vts) - 1, len(mesh.vn) + len(vns) - 1, len(mesh.grey) + len(greys) - 1]

        keep = np.ones(len(mesh.f), bool)
        faces, groups, moved = [], [], 0
        uv_of = lambda row: vts[row[1] - len(mesh.vt)] if row[1] >= len(mesh.vt) else mesh.vt[row[1]]
        for t in range(len(mesh.f)):
            rows = [list(r) for r in mesh.f[t]]
            cut = [i for i in range(3) if (min(rows[i][0], rows[(i + 1) % 3][0]), max(rows[i][0], rows[(i + 1) % 3][0])) in cuts]
            if not cut:
                continue
            keep[t] = False
            if len(cut) == 2:
                # the corner that both cut edges share comes first
                first = cut[1] if (cut[0] + 1) % 3 == cut[1] else cut[0]
                a, b, c = rows[first], rows[(first + 1) % 3], rows[(first + 2) % 3]
                ab, ca = corner(a, b), corner(c, a)
                pieces = [(a, ab, ca), (ab, b, c), (ab, c, ca)]
            else:
                a, b, c = rows[cut[0]], rows[(cut[0] + 1) % 3], rows[(cut[0] + 2) % 3]
                ab = corner(a, b)
                pieces = [(a, ab, c), (ab, b, c)]
            for piece in pieces:
                group = mesh.group[t]
                if is_metal[t] or is_canvas[t]:
                    uv = inside @ np.array([uv_of(row) for row in piece])
                    group = metal if painted(uv).mean() > 0.5 else canvas
                    moved += group != mesh.group[t]
                faces.append(piece)
                groups.append(group)
        mesh.v = np.concatenate([mesh.v, np.array(points)])
        mesh.vt = np.concatenate([mesh.vt, np.array(vts)])
        mesh.vn = np.concatenate([mesh.vn, np.array(vns)])
        mesh.grey = np.concatenate([mesh.grey, np.array(greys)])
        mesh.f = np.concatenate([mesh.f[keep], np.array(faces, np.int64)])
        mesh.group = np.concatenate([mesh.group[keep], np.array(groups, np.int64)])
        acmend.write(mesh, LINE)
        print('%s: %d edges cut along the paint line, %d faces made %d, %d of them given to the other material' % (
            os.path.basename(path), len(cuts), int((~keep).sum()), len(faces), moved))


def main(aircraft):
    folder = os.path.join(ROOT, 'target', 'aces', 'models', 'aircraft', aircraft)
    nose = 'aircraft/%s/nose' % aircraft
    name, *rule = RULES.get(aircraft, ('fuselage',))
    files = {path: read(path, name) for path in sorted(glob.glob(os.path.join(folder, '*.obj')))}
    if any('usemtl ' + nose in lines for lines, _ in files.values()):
        print('the nose has its own material')
        return
    metal = ahead(files, *rule) if rule else split(aircraft, files)

    total = 0
    for path, (lines, faces) in files.items():
        moved = {k for k, _, _ in faces if (path, k) in metal}
        if not moved:
            continue
        kept = [l for k, l in enumerate(lines) if k not in moved]
        # no group is left empty: one with a line between its name and its faces is not
        at = [i for i, l in enumerate(kept) if l.startswith('usemtl ')] + [len(kept)]
        empty = {i for i, after in zip(at, at[1:]) if not any(l.startswith('f ') for l in kept[i:after])}
        kept = [l for i, l in enumerate(kept) if i not in empty]
        while kept and not kept[-1]:
            kept.pop()
        end = kept.index(MARK) if MARK in kept else len(kept)    # what follows acleather.py's mark is its own
        kept[end:end] = ['usemtl ' + nose] + [lines[k] for k in sorted(moved)]
        open(path, 'w').write('\n'.join(kept) + '\n')
        x = np.array([p[:, 0].mean() for k, p, _ in faces if k in moved])
        print('%s: %d faces of %d to %s, x %.2f to %.2f' % (os.path.basename(path), len(moved), len(faces), nose,
                                                            x.min(), x.max()))
        total += len(moved)
    print('%d faces of metal' % total)


if __name__ == '__main__':
    args = [a for a in sys.argv[1:] if not a.startswith('--')]
    if len(args) != 1:
        sys.exit(__doc__)
    line(args[0]) if '--line' in sys.argv else main(args[0])
