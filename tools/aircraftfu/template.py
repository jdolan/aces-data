#!/usr/bin/env python3
"""Livery templates: the UV unwrap of each sheet a livery may paint, with each part in a colour of its own.

    template.py NAME [--aircraft FOLDER] [--out FOLDER] [--models FOLDER] [--sheet MATERIAL ...] [--shipped]

Per sheet, in FOLDER (default build/templates/NAME of this checkout), at the sheet's own size:
  NAME-SHEET-template.png  each part's islands filled in a flat colour, the triangles' edges thin over them, the islands'
                           outlines bold, the part's name on each island that has room, an arrow on each large island (toward the
                           nose; toward up on a side), and hatching where two parts share texels (what is painted there shows on both)
  NAME-SHEET-lines.png     the edges and outlines alone on a clear ground, to lay over a livery as a layer
  NAME-SHEET-key.png       the colours and their names, apart from the sheet

A sheet is a material that a livery's .skin replaces; an aircraft without .skin files takes its two materials with the most area. A sheet
of under 512 texels, with no .skin to name it, has nothing to paint and is left out.
The wireframe is the unthinned set in aces-data-private where there is one (a thinned model has holes in its islands), else the shipped
models; the names and the hatching are from the shipped models, which hold only the faces that can be seen: a wall's inside, which lies on
the texels of its outside and faces the other way, is not a part. It says which set it read. Reads only. Needs numpy and Pillow; run it
with Python's -I.
"""
import collections, colorsys, glob, os, re, sys
import numpy as np
from PIL import Image, ImageDraw, ImageFont

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.normpath(os.path.join(HERE, '..', '..'))
SS = 2                                        # drawn at this multiple, then scaled down, so that the lines are clean
LEVEL_GAP = 0.3                               # metres between one wing's height and the next's

PART_WORDS = {'aileron-left': 'left aileron', 'aileron-right': 'right aileron', 'elevator': 'elevator', 'rudder': 'rudder',
              'wheels': 'wheels', 'propeller': 'propeller', 'propeller-hub': 'cowl and spinner', 'cowl': 'cowl'}
LEVELS = {1: [''], 2: ['upper ', 'lower '], 3: ['upper ', 'middle ', 'lower '], 4: ['top ', 'upper middle ', 'lower middle ', 'bottom ']}


def read_obj(path):
    v, vt, faces = [], [], []
    mtl = None
    for line in open(path, encoding='latin-1'):
        if line.startswith('v '):
            v.append([float(a) for a in line.split()[1:4]])
        elif line.startswith('vt '):
            p = line.split()
            vt.append([float(p[1]), float(p[2])])
        elif line.startswith('usemtl '):
            mtl = line.split()[1].strip()
        elif line.startswith('f '):
            ix = []
            for tok in line.split()[1:]:
                p = tok.split('/')
                ix.append((int(p[0]) - 1, int(p[1]) - 1 if len(p) > 1 and p[1] else -1))
            for i in range(1, len(ix) - 1):
                faces.append((mtl, ix[0], ix[i], ix[i + 1]))
    return np.array(v), np.array(vt), faces


def read_faces(directory):
    """Every face of every OBJ in the folder: a dict of its part file, material, UVs, normal, centre and directions in the sheet."""
    out = []
    bounds = {}
    for path in sorted(glob.glob(os.path.join(directory, '*.obj'))):
        stem = os.path.splitext(os.path.basename(path))[0]
        v, vt, faces = read_obj(path)
        if len(v):
            bounds[stem] = (v.min(axis=0), v.max(axis=0))
        for m, a, b, c in faces:
            if a[1] < 0 or b[1] < 0 or c[1] < 0:
                continue
            pa, pb, pc = v[a[0]], v[b[0]], v[c[0]]
            n = np.cross(pb - pa, pc - pa)
            ln = np.linalg.norm(n)
            if ln < 1e-12:
                continue
            uv = np.array([vt[a[1]], vt[b[1]], vt[c[1]]])
            e = np.array([uv[1] - uv[0], uv[2] - uv[0]])
            det = np.linalg.det(e)
            if abs(det) < 1e-14:
                continue
            grad = np.linalg.solve(e, np.array([pb - pa, pc - pa]))     # rows: d position / d u, d position / d v
            out.append(dict(stem=stem, mtl=m, uv=uv, n=n / ln, at=(pa + pb + pc) / 3, area=ln / 2, pos=np.array([pa, pb, pc]),
                            
                            nose=np.array([grad[0][0], grad[1][0]]), up=np.array([grad[0][1], grad[1][1]]),
                            key=(stem, m) + tuple(sorted(map(tuple, np.round(uv, 5))))))
    return out, bounds


def ray_hits(origin, direction, tris, lo, hi, reach=4.0):
    """True if the ray meets any of the triangles (Moller-Trumbore) within reach metres, past a small step. lo and hi are the triangles'
    own bounding boxes: only those the ray's box touches are tested exactly."""
    end = origin + direction * reach
    a, b = np.minimum(origin, end), np.maximum(origin, end)
    near = np.all((hi >= a) & (lo <= b), axis=1)
    if not near.any():
        return False
    tris = tris[near]
    e1 = tris[:, 1] - tris[:, 0]
    e2 = tris[:, 2] - tris[:, 0]
    p = np.cross(direction, e2)
    det = np.einsum('ij,ij->i', e1, p)
    ok = np.abs(det) > 1e-12
    inv = np.where(ok, 1.0 / np.where(ok, det, 1.0), 0.0)
    t_vec = origin - tris[:, 0]
    u = np.einsum('ij,ij->i', t_vec, p) * inv
    q = np.cross(t_vec, e1)
    v = (q @ direction) * inv
    t = np.einsum('ij,ij->i', e2, q) * inv
    return bool(np.any(ok & (u >= 0) & (v >= 0) & (u + v <= 1) & (t > 1e-4) & (t < reach)))


def drop_doubles(faces):
    """A surface of two sides is written once facing each way (ac2obj.py), the two on the same three positions, the same texels. Of each
    such pair the face that has the open air before it (a ray from it along its normal meets nothing) is the outside's and is kept; the
    other looks into the part, and is not a part to paint. (The texture's handedness does not tell: the fuselage's left wall is mapped
    mirrored.) Of a pair that is open on both sides, a thin sheet, the first is kept.
    -> the faces without the inner ones."""
    seen = {}
    for i, f in enumerate(faces):
        seen.setdefault(tuple(sorted(tuple(np.round(p, 4)) for p in f['pos'])), []).append(i)
    by_stem = {}
    for f in faces:
        by_stem.setdefault(f['stem'], []).append(f['pos'])
    meshes = {k: np.array(v) for k, v in by_stem.items()}
    boxes = {k: (v.min(axis=1), v.max(axis=1)) for k, v in meshes.items()}
    pairs = [ids for ids in seen.values() if len(ids) == 2 and np.dot(faces[ids[0]]['n'], faces[ids[1]]['n']) <= -0.9]
    # The choice belongs to a whole surface, not to a triangle: faces of the pairs that meet along an edge and lean the same way are one
    # surface, and a few rays from its biggest faces say whether it looks into the part. Where they split closely, more rays decide.
    member = {i for ids in pairs for i in ids}
    parent = {i: i for i in member}

    def find(i):
        while parent[i] != i:
            parent[i] = parent[parent[i]]
            i = parent[i]
        return i
    edges = {}
    for i in member:
        pos = [tuple(np.round(p, 4)) for p in faces[i]['pos']]
        for k in range(3):
            e = tuple(sorted((pos[k], pos[(k + 1) % 3])))
            for j in edges.setdefault((faces[i]['stem'], e), []):
                if np.dot(faces[i]['n'], faces[j]['n']) > 0.5:
                    parent[find(i)] = find(j)
            edges[(faces[i]['stem'], e)].append(i)
    groups = {}
    for i in member:
        groups.setdefault(find(i), []).append(i)
    score = {}
    for root, ids in groups.items():
        ids.sort(key=lambda i: -faces[i]['area'])
        stem = faces[ids[0]]['stem']
        blocked, shots = 0, 0
        for count in (9, 40):
            for i in (ids[:count] if count == 9 else ids[9:count]):
                blocked += ray_hits(faces[i]['at'], faces[i]['n'], meshes[stem], *boxes[stem])
                shots += 1
            if shots < 9 or not 0.3 < blocked / shots < 0.7:
                break
        score[root] = blocked / max(shots, 1)
    gone = set()
    for a_, b_ in pairs:
        gone.add(a_ if score[find(a_)] > score[find(b_)] else b_)       # the more blocked looks into the part; a tie is a thin sheet: the second goes
    return [f for i, f in enumerate(faces) if i not in gone]


def wing_levels(faces):
    """The heights of the wings: the horizontal faces of the wing files, in groups a LEVEL_GAP apart, those with at least a fifth
    of the biggest group's area. -> (low, high, mean) of each, from the top down."""
    pts = sorted((f['at'][1], f['area']) for f in faces if 'wing' in f['stem'] and abs(f['n'][1]) > 0.7)
    if not pts:
        return []
    groups = [[pts[0]]]
    for p in pts[1:]:
        if p[0] - groups[-1][-1][0] > LEVEL_GAP:
            groups.append([])
        groups[-1].append(p)
    total = [sum(a for _, a in g) for g in groups]
    levels = [(g[0][0], g[-1][0], sum(y for y, _ in g) / len(g)) for g, t in zip(groups, total) if t >= 0.2 * max(total)]
    return sorted(levels, key=lambda l: -l[2])


def level_name(levels, y, slack=0.06):
    for i, (lo, hi, mean) in enumerate(levels):
        if lo - slack <= y <= hi + slack:
            words = LEVELS.get(len(levels))
            return words[i] if words else 'wing %d ' % (i + 1)
    return None


def tail_word(bounds):
    """What tail.obj holds, from its shape: a flat plane, a standing fin, or both."""
    if 'tail' not in bounds:
        return 'tailplane and fin'
    lo, hi = bounds['tail']
    height, span = hi[1] - lo[1], hi[2] - lo[2]
    if height < 0.35 * span:
        return 'tailplane'
    if span < 0.35 * height:
        return 'fin'
    return 'tailplane and fin'


def name_of(f, levels, bounds, flip=False):
    stem = f['stem']
    n = -f['n'] if flip else f['n']
    a = np.abs(n)
    horizontal = a[1] >= a[0] and a[1] >= a[2]
    facing = ('top' if n[1] > 0 else 'underside') if horizontal else None
    side = 'left side' if n[2] > 0 else 'right side'
    end = 'nose end' if n[0] > 0 else 'rear end'
    if stem in ('propeller-hub', 'cowl', 'wheels', 'propeller'):
        return PART_WORDS[stem]                                  # a round part has no sides
    if stem in PART_WORDS:
        rim = 'edge' if stem.startswith(('aileron', 'elevator')) else (side if a[2] >= a[0] else end)
        return '%s %s' % (PART_WORDS[stem], facing or rim)
    if stem == 'tail':
        return '%s %s' % (tail_word(bounds), facing or side)
    if stem.startswith('wing-'):
        lr = 'left' if stem.endswith('left') else 'right'
        return '%s%s wing %s' % (level_name(levels, f['at'][1], 0.15) or '', lr, facing or 'edge')
    # the airframe: a fuselage, until its island turns out to hold a wing (rename_wing_sections)
    if horizontal:
        return 'fuselage %s' % facing
    return 'fuselage %s' % (side if a[2] >= a[0] else end)


def load(aircraft, models, sheets=None):
    """-> (faces by sheet, bounds, wing levels). A face: a dict (see read_faces) with its `part`, named as it looks."""
    shipped, bounds = read_faces(aircraft)
    wire = read_faces(models)[0] if models else shipped
    wire = drop_doubles(wire)
    name = os.path.basename(aircraft.rstrip('/'))
    levels = wing_levels(shipped or wire)
    # a part that the game scales (the Rumpler's observer's gun is 85 m long as written) must not pick the sheets
    reach = {}
    for f in wire:
        r = np.ptp(f['pos'], axis=0).max()
        reach[f['stem']] = max(reach.get(f['stem'], 0), r)
    big = {k for k, r in reach.items() if r > 30}
    by = {}
    for f in wire:
        by.setdefault(f['mtl'], []).append(f)
    outside = [f for f in wire if f['stem'] not in big and (f['stem'] == name or f['stem'].startswith('wing-') or
                                                          f['stem'] in ('tail', 'elevator', 'rudder', 'aileron-left', 'aileron-right'))]
    total = sum(f['area'] for f in outside)
    carried = {}
    for f in outside:
        carried.setdefault(f['mtl'], []).append(f)

    named = set()
    for sk in glob.glob(os.path.join(aircraft, '*.skin')):
        for line in open(sk):
            line = line.strip()
            if line and not line.startswith('#') and ',' in line:
                named.add(line.split(',')[0].strip())

    def measure(m):
        """-> (the layers on average over the texels it covers, the share of its area whose UVs run beyond 0 to 1). Layers: each face goes
        on the first layer where its middle is free, so a sheet that two sides share has two, and a tiling one many."""
        fs = carried[m]                                    # the outside's faces: a hub or a gun on the sheet is not the sheet's
        a = sum(f['area'] for f in fs) or 1e-9
        beyond = sum(f['area'] for f in fs if f['uv'].min() < -0.001 or f['uv'].max() > 1.001) / a
        union = Image.new('L', (1024, 1024), 0)
        draw = ImageDraw.Draw(union)
        sheet_area = 0.0
        for f in fs:
            uv = f['uv']
            if uv.min() < -0.001 or uv.max() > 1.001:
                continue                                 # a wrapped face tiles by definition: counted by `beyond`
            sheet_area += abs((uv[1][0] - uv[0][0]) * (uv[2][1] - uv[0][1]) - (uv[2][0] - uv[0][0]) * (uv[1][1] - uv[0][1])) / 2
            draw.polygon([(float(u) * 1023, float(1 - v) * 1023) for u, v in uv], fill=1)
        covered = np.asarray(union).sum() / 1023.0 ** 2
        return (float(sheet_area / covered) if covered else 0.0), beyond
    report = []
    table = []
    if sheets:
        chosen = sheets
    else:
        chosen = []
        for m in sorted(carried, key=lambda m: -sum(f['area'] for f in carried[m])):
            share = sum(f['area'] for f in carried[m]) / total
            layers, beyond = measure(m)
            if m in named:
                verdict = 'in: a .skin names it'
            elif share < 0.05:
                verdict = 'out: under 5% of the outside'
            elif beyond > 0.5:
                verdict = 'out: %.0f%% of its area has UVs beyond 0 to 1' % (100 * beyond)
            elif layers > 4:
                verdict = 'out: %.1f layers on average' % layers
            else:
                verdict = 'in'
            if verdict.startswith('in'):
                chosen.append(m)
            table.append((name, m.split('/')[-1], share, layers, beyond, verdict))
        for label, test in (('wings', lambda f: f['stem'].startswith('wing-')), ('fuselage', lambda f: f['stem'] == name)):
            on = {m for m in chosen if any(test(f) for f in carried[m])}
            if not on and any(test(f) for f in outside):
                report.append('%s: no %s sheet: the %s are painted with %s' % (name, label, label, ', '.join(sorted({f['mtl'].split('/')[-1] for f in outside if test(f)}))[:120]))
    load.table = table
    load.report = report
    out = {}
    for m in chosen:
        if m in by:
            for f in by[m]:
                f['part'] = name_of(f, levels, bounds)
            out[m] = by[m]
    return out, bounds, levels


def sheet_size(aircraft, material):
    base = material.split('/')[-1]
    mat = os.path.join(aircraft, base + '.mat')
    if os.path.exists(mat):
        for line in open(mat):
            p = line.split()
            if len(p) == 2 and p[0] == 'diffusemap':
                for d in (aircraft, os.path.join(ROOT, 'src', 'aces', 'aircraft', os.path.basename(aircraft.rstrip('/')))):
                    for ext in ('.jpg', '.png'):
                        f = os.path.join(d, p[1].split('/')[-1] + ext)
                        if os.path.exists(f):
                            return Image.open(f).size
    for ext in ('.jpg', '.png'):
        f = os.path.join(aircraft, base + ext)
        if os.path.exists(f):
            return Image.open(f).size
    return (2048, 2048)


def colours(names):
    out = {}
    for i, n in enumerate(sorted(names)):
        h = (i * 0.618033988) % 1.0
        r, g, b = colorsys.hsv_to_rgb(h, 0.55 + 0.25 * ((i // 5) % 2), 0.95 - 0.2 * ((i // 3) % 2))
        out[n] = (int(r * 255), int(g * 255), int(b * 255))
    return out


def font(size):
    for f in ('/System/Library/Fonts/Helvetica.ttc', '/System/Library/Fonts/Supplemental/Arial.ttf', '/Library/Fonts/Arial.ttf'):
        if os.path.exists(f):
            return ImageFont.truetype(f, size)
    return ImageFont.load_default()


def islands(faces):
    """Faces joined by the UV corners they share (to a half-thousandth of the sheet). -> list of lists of face indices."""
    parent = list(range(len(faces)))

    def find(i):
        while parent[i] != i:
            parent[i] = parent[parent[i]]
            i = parent[i]
        return i
    seen = {}
    for i, f in enumerate(faces):
        for p in f['uv']:
            k = (round(p[0] * 2000), round(p[1] * 2000))
            if k in seen:
                parent[find(i)] = find(seen[k])
            else:
                seen[k] = i
    groups = {}
    for i in range(len(faces)):
        groups.setdefault(find(i), []).append(i)
    return list(groups.values())


def rename_wing_sections(faces, isl, levels):
    """The airframe's horizontal faces at a wing's height, on an island that holds a wing's own faces, are that wing's centre section or
    its roots: the sheet runs on from the wing into them. An island that is mostly fuselage has none."""
    for members in isl:
        wing = sum(faces[i]['area'] for i in members if faces[i]['stem'].startswith('wing-'))
        total = sum(faces[i]['area'] for i in members)
        if wing < 0.1 * total:
            continue
        for i in members:
            f = faces[i]
            if f['part'] in ('fuselage top', 'fuselage underside'):
                level = level_name(levels, f['at'][1])
                if level is not None:
                    upper = level.strip() in ('upper', 'top', '')
                    side = 'top' if f['part'] == 'fuselage top' else 'underside'
                    f['part'] = '%swing, %s, %s' % (level, 'centre' if upper and abs(f['at'][2]) < 0.6 else 'root', side)


def smooth_names(faces, isl):
    """A small patch of one name that another name encloses, on an island, takes the enclosing name (a few stray faces of a hollow,
    a hinge's sliver). Faces are neighbours where they share a UV edge."""
    for members in isl:
        edge_faces = {}
        for i in members:
            uv = faces[i]['uv']
            for k in range(3):
                a, b = tuple(np.round(uv[k] * 4000).astype(int)), tuple(np.round(uv[(k + 1) % 3] * 4000).astype(int))
                edge_faces.setdefault((a, b) if a <= b else (b, a), []).append(i)
        near = {i: set() for i in members}
        for ids in edge_faces.values():
            for x in ids:
                for y in ids:
                    if x != y:
                        near[x].add(y)
        # patches: connected faces of one name
        patch, count = {}, 0
        for i in members:
            if i in patch:
                continue
            stack = [i]
            patch[i] = count
            while stack:
                x = stack.pop()
                for y in near[x]:
                    if y not in patch and faces[y]['part'] == faces[x]['part']:
                        patch[y] = count
                        stack.append(y)
            count += 1
        size = {}
        for i in members:
            size[patch[i]] = size.get(patch[i], 0) + faces[i]['area']
        total = sum(size.values())
        for p in range(count):
            if size[p] > 0.06 * total:
                continue
            ids = [i for i in members if patch[i] == p]
            around = {}
            for i in ids:
                for y in near[i]:
                    if patch[y] != p:
                        around[faces[y]['part']] = around.get(faces[y]['part'], 0) + 1
            if around and len(around) == 1:
                for i in ids:
                    faces[i]['part'] = next(iter(around))


def label_names(names):
    """One label for each part on an island; the name of a wing's rim goes where the island has the wing's top or underside."""
    names = sorted(names)
    kept = [n for n in names if not (n.endswith(' edge') and any(m != n and m.startswith(n[:-5]) for m in names))]
    return kept or names


def arrow(d, x, y, dx, dy, length, colour, width):
    n = (dx * dx + dy * dy) ** 0.5
    if n < 1e-9:
        return
    dx, dy = dx / n, dy / n
    x1, y1 = x + dx * length, y + dy * length
    d.line([(x, y), (x1, y1)], fill=colour, width=width)
    for s in (-1, 1):
        a = (x1 - dx * length * 0.3 - s * dy * length * 0.2, y1 - dy * length * 0.3 + s * dx * length * 0.2)
        d.line([(x1, y1), a], fill=colour, width=width)


def draw_sheet(name, material, faces, isl, size, outdir, col):
    W, H = size
    big = (W * SS, H * SS)
    names = sorted({f['part'] for f in faces})

    def px(p):
        return (p[0] * big[0], (1 - p[1]) * big[1])
    fill = Image.new('RGB', big, (235, 235, 235))
    under = Image.new('RGB', big, (235, 235, 235))
    d = ImageDraw.Draw(fill)
    du_ = ImageDraw.Draw(under)
    for f in faces:
        d.polygon([px(p) for p in f['uv']], fill=col[f['part']])
    for f in reversed(faces):
        du_.polygon([px(p) for p in f['uv']], fill=col[f['part']])
    # hatching where two parts share texels, counted over the faces that can be seen
    cover = np.zeros((H, W), np.uint8)
    for n in names:
        m = Image.new('L', (W, H), 0)
        md = ImageDraw.Draw(m)
        for f in faces:
            if f['part'] == n:
                md.polygon([(p[0] * W, (1 - p[1]) * H) for p in f['uv']], fill=255)
        cover += (np.asarray(m) > 0).astype(np.uint8)
    shared = (cover >= 2)
    lines = Image.new('RGBA', big, (0, 0, 0, 0))
    ld = ImageDraw.Draw(lines)
    for f in faces:
        ld.polygon([px(p) for p in f['uv']], outline=(0, 0, 0, 110), width=1)
    # outlines: the edges that one face of the sheet has alone, whatever the names (the borders of the UV islands)
    count = {}
    for f in faces:
        uv = f['uv']
        for k in range(3):
            a, b = tuple(np.round(uv[k] * 4000).astype(int)), tuple(np.round(uv[(k + 1) % 3] * 4000).astype(int))
            e = (a, b) if a <= b else (b, a)
            count[e] = count.get(e, 0) + 1
    for (a, b), c in count.items():
        if c == 1:
            ld.line([px(np.array(a) / 4000.0), px(np.array(b) / 4000.0)], fill=(0, 0, 0, 255), width=3 * SS)
    # a label for each name that has a fair share of an island: at the middle of its faces
    notes = []
    for members in isl:
        by_part = {}
        for i in members:
            by_part.setdefault(faces[i]['part'], []).append(i)
        total = sum(faces[i]['area'] for i in members)
        for part, ids in by_part.items():
            if part.endswith(' edge'):
                continue                                  # a rim is not labelled: it is a hair's breadth wide
            share = sum(faces[i]['area'] for i in ids)
            pts = np.concatenate([faces[i]['uv'] for i in ids])
            x0, y0 = pts.min(axis=0)
            x1, y1 = pts.max(axis=0)
            # a name with a fair share of its island, or a patch big enough to show a label (an island may run on through several parts)
            if share < 0.15 * total and not ((x1 - x0) * W > 160 and (y1 - y0) * H > 80 and share > 0.01 * total):
                continue
            centre = np.average([faces[i]['uv'].mean(axis=0) for i in ids], axis=0, weights=[faces[i]['area'] for i in ids])
            notes.append(dict(main=part, parts={part}, w=(x1 - x0) * W, h=(y1 - y0) * H, cx=centre[0], cy=centre[1], members=ids))
    if shared.any():
        ys, xs = np.mgrid[0:H, 0:W]
        hat = Image.fromarray((((xs + ys) % 16 < 5) & shared).astype(np.uint8) * 255).resize(big, Image.NEAREST)
        fill.paste(under, mask=hat)                     # stripes in the colour of the part drawn under
    template = fill.convert('RGBA')
    template.alpha_composite(lines)
    td = ImageDraw.Draw(template)
    label = font(14 * SS)
    stacks = {}
    for note in notes:
        stacks.setdefault((round(note['cx'] * 40), round(note['cy'] * 40)), []).append(note)
    for stack in stacks.values():
        here = label_names({p for n in stack for p in n['parts']})
        w = max(n['w'] for n in stack)
        h = max(n['h'] for n in stack)
        cx, cy = stack[0]['cx'], stack[0]['cy']
        lw = max(td.textlength(t, font=label) for t in here) / SS
        room = w > lw * 1.05 and h > 22 * len(here) + 10
        big_island = w > 90 and h > 90
        top = (1 - cy) * big[1] - len(here) * 8.5 * SS - (14 * SS if big_island else 0)
        if room:
            for k, t in enumerate(here):
                tw = td.textlength(t, font=label)
                td.text((cx * big[0] - tw / 2, top + k * 17 * SS), t, fill=(0, 0, 0, 255), font=label)
        for n in stack:
            if n['w'] > 90 and n['h'] > 90:
                ww = np.array([faces[i]['area'] for i in n['members']])
                side = n['main'].endswith('side')
                dirs = np.array([faces[i]['up'] if side else faces[i]['nose'] for i in n['members']])
                v = (dirs * ww[:, None]).sum(axis=0)
                below = top + len(here) * 17 * SS + 16 * SS if room else (1 - n['cy']) * big[1]
                arrow(td, n['cx'] * big[0], below, v[0], -v[1], 28 * SS, (0, 0, 0, 255), 2 * SS)
    template = template.resize((W, H), Image.LANCZOS)
    lines = lines.resize((W, H), Image.LANCZOS)
    base = os.path.join(outdir, '%s-%s' % (name, material.split('/')[-1]))
    template.convert('RGB').save(base + '-template.png')
    lines.save(base + '-lines.png')
    return base, names, float(shared.mean())


def mixed_sides(faces, isl):
    """The lines for the key: a patch of the sheet (islands that touch) that holds the left side of one part and the right side of
    another paints both, and a painter would take it for a mistake. -> sorted, each once."""
    corner = {}
    for k, members in enumerate(isl):
        for i in members:
            for c in faces[i]['uv']:
                corner.setdefault(tuple(np.floor(c * 300).astype(int)), set()).add(k)
    parent = list(range(len(isl)))

    def find(k):
        while parent[k] != k:
            parent[k] = parent[parent[k]]
            k = parent[k]
        return k
    for ks in corner.values():
        ks = sorted(ks)
        for k in ks[1:]:
            parent[find(k)] = find(ks[0])
    patches = {}
    for k, members in enumerate(isl):
        patches.setdefault(find(k), []).extend(members)
    notes = set()
    for members in patches.values():
        total = sum(faces[i]['area'] for i in members)
        share = {}
        for i in members:
            share[faces[i]['part']] = share.get(faces[i]['part'], 0) + faces[i]['area']
        big = [n for n, a in share.items() if a >= 0.15 * total]
        lefts = sorted(n[:-len(' left side')] for n in big if n.endswith(' left side'))
        rights = sorted(n[:-len(' right side')] for n in big if n.endswith(' right side'))
        if lefts and rights and set(lefts) != set(rights):
            parts = ["the %s's right side" % r for r in rights] + ["the %s's left side" % l for l in lefts]
            notes.add('this patch paints ' + ' and '.join(parts))
    return sorted(notes)


def write_key(path, names, col, notes=()):
    f = font(22)
    img = Image.new('RGB', (1100 if notes else 640, 34 * (len(names) + len(notes)) + 20), (255, 255, 255))
    d = ImageDraw.Draw(img)
    for i, n in enumerate(names):
        d.rectangle([12, 12 + 34 * i, 56, 38 + 34 * i], fill=col[n], outline=(0, 0, 0))
        d.text((70, 14 + 34 * i), n, fill=(0, 0, 0), font=f)
    for k, n in enumerate(notes):
        d.text((12, 14 + 34 * (len(names) + k)), n, fill=(0, 0, 0), font=f)
    img.save(path)


def main():
    args = sys.argv[1:]
    out = None
    models = None
    folder = None
    sheets = []
    shipped = '--shipped' in args
    it = iter([a for a in args if a != '--shipped'])
    rest = []
    for a in it:
        if a == '--out':
            out = next(it)
        elif a == '--models':
            models = next(it)
        elif a == '--aircraft':
            folder = next(it)                       # an aircraft folder of its own (the importer's), not this checkout's
        elif a == '--sheet':
            sheets.append(next(it))
        else:
            rest.append(a)
    if not rest:
        print(__doc__)
        return 2
    name = rest[0]
    aircraft = folder or os.path.join(ROOT, 'target', 'aces', 'models', 'aircraft', name)
    if not os.path.isdir(aircraft):
        print('template: no aircraft %s in %s' % (name, aircraft), file=sys.stderr)
        return 1
    json = os.path.join(aircraft, 'aircraft.json')
    m = re.search(r'"model"\s*:\s*"([^"]+)"', open(json).read()) if os.path.exists(json) else None
    skins = glob.glob(os.path.join(aircraft, '*.skin'))
    if m and not glob.glob(os.path.join(aircraft, '*.obj')):
        aircraft = os.path.join(os.path.dirname(aircraft), m.group(1))           # a variant wears its model's
    which = 'the shipped models'
    if models is None and not shipped:
        private = os.path.normpath(os.path.join(ROOT, '..', 'aces-data-private', 'aircraft', os.path.basename(aircraft), 'unthinned'))
        if os.path.isdir(private) and glob.glob(os.path.join(private, '*.obj')):
            models, which = private, 'wireframe from the unthinned set in aces-data-private, names and hatching from the shipped models'
    elif models:
        which = models
    skins = skins or glob.glob(os.path.join(aircraft, '*.skin'))
    outdir = out or os.path.join(ROOT, 'build', 'templates', name)
    os.makedirs(outdir, exist_ok=True)
    by_sheet, bounds, levels = load(aircraft, models, sheets or None)
    print('template: %s, %s; wing levels %s' % (name, which, ['%.2f m' % l[2] for l in levels]))
    keep = {}
    for material, faces in by_sheet.items():
        size = sheet_size(aircraft, material)
        if min(size) < 512 and not skins and not sheets:
            print('template: %s %dx%d: nothing to paint, left out' % (material.split('/')[-1], size[0], size[1]))
            continue
        isl = islands(faces)
        rename_wing_sections(faces, isl, levels)
        smooth_names(faces, isl)
        keep[material] = (faces, isl, size)
    col = colours({f['part'] for faces, _, _ in keep.values() for f in faces})
    for material, (faces, isl, size) in keep.items():
        base, names, shared = draw_sheet(name, material, faces, isl, size, outdir, col)
        write_key(base + '-key.png', names, col, mixed_sides(faces, isl))
        print('template: %s %dx%d: %d parts, %.1f%% of the sheet shared -> %s-template.png, -lines.png, -key.png' % (
            material.split('/')[-1], size[0], size[1], len(names), 100 * shared, base))
    tablefile = os.environ.get('TEMPLATE_TABLE')
    if tablefile:
        with open(tablefile, 'a') as tf:
            for r in getattr(load, 'table', []):
                tf.write('%-22s %-18s %5.1f%% %6.1f %5.0f%%  %s\n' % (r[0], r[1], 100 * r[2], r[3], 100 * r[4], r[5]))
    for line in getattr(load, 'report', []):
        print('template: ' + line)
    if not keep:
        print('template: %s painted with plain materials: no skin to template' % name)
        return 0
    return 0


if __name__ == '__main__':
    sys.exit(main())
