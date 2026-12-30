#!/usr/bin/env python3
"""Livery templates: the UV unwrap of each sheet a livery may paint, with each part in a colour of its own.

    template.py NAME [--out FOLDER] [--models FOLDER] [--sheet MATERIAL ...] [--shipped]

Per sheet, in FOLDER (default build/templates/NAME of this checkout), at the sheet's own size:
  NAME-SHEET-template.png  each part's islands filled in a flat colour, the triangles' edges thin over them, the islands'
                           outlines bold, the part's name on each island that has room, an arrow on each large island (toward the
                           nose; toward up on a side), and hatching where two parts share texels (what is painted there shows on both)
  NAME-SHEET-lines.png     the edges and outlines alone, on a clear ground, to lay over a livery as a layer
  NAME-SHEET-key.png       the colours and their names, apart from the sheet

A sheet is a material that a livery's .skin replaces; an aircraft without .skin files takes its two materials with the most area.
The models are the aircraft's OBJs: the unthinned set in aces-data-private where there is one (a thinned model has holes in its islands),
else the shipped ones; it says which. Reads only. Needs numpy and Pillow; run it with Python's -I.
"""
import colorsys, glob, os, re, sys
import numpy as np
from PIL import Image, ImageDraw, ImageFont

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.normpath(os.path.join(HERE, '..', '..'))
SS = 2                                        # drawn at this multiple, then scaled down, so that the lines are clean

PART_WORDS = {'wing-left': 'left wing', 'wing-right': 'right wing', 'aileron-left': 'left aileron', 'aileron-right': 'right aileron',
              'elevator': 'elevator', 'rudder': 'rudder', 'tail': 'tailplane and fin', 'wheels': 'wheels',
              'propeller': 'propeller', 'propeller-hub': 'spinner', 'cowl': 'cowl', 'wing-upper': 'upper wing', 'wing-lower': 'lower wing'}


def words(stem, name):
    if stem in PART_WORDS:
        return PART_WORDS[stem]
    return 'fuselage' if stem == name or stem.startswith(name) else stem.replace('-', ' ')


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


def facing(n, stem, name):
    """Which way a face looks, in the OBJ's axes: x toward the nose, y up, z toward the left wing."""
    a = np.abs(n)
    if a[1] >= a[0] and a[1] >= a[2]:
        return 'top' if n[1] > 0 else 'underside'
    if stem != name and not stem.startswith(name):
        if any(k in stem for k in ('wing', 'aileron', 'elevator')):       # a horizontal surface: its rim is an edge
            return 'edge'
        return 'left side' if n[2] > 0 else 'right side'                 # a fin, a rudder
    if a[2] >= a[0]:
        return 'left side' if n[2] > 0 else 'right side'
    return 'nose end' if n[0] > 0 else 'rear end'


def load(aircraft, models, sheets=None):
    """-> (faces by sheet, size by sheet, which models were read). A face: (part, uv0, uv1, uv2, x-direction, y-direction)."""
    name = os.path.basename(aircraft.rstrip('/'))
    directory = models or aircraft
    objs = sorted(glob.glob(os.path.join(directory, '*.obj')))
    skins = glob.glob(os.path.join(aircraft, '*.skin'))
    named = set()
    for s in skins:
        for line in open(s):
            line = line.strip()
            if line and not line.startswith('#') and ',' in line:
                named.add(line.split(',')[0].strip())
    mats = {}
    area = {}
    for path in objs:
        stem = os.path.splitext(os.path.basename(path))[0]
        v, vt, faces = read_obj(path)
        for m, a, b, c in faces:
            if a[1] < 0 or b[1] < 0 or c[1] < 0:
                continue
            pa, pb, pc = v[a[0]], v[b[0]], v[c[0]]
            n = np.cross(pb - pa, pc - pa)
            ln = np.linalg.norm(n)
            if ln < 1e-12:
                continue
            n = n / ln
            uv = np.array([vt[a[1]], vt[b[1]], vt[c[1]]])
            # the OBJ is written (x, z, y): its second axis is up; this reads it as the file has it
            # d(position)/d(uv): which way in the sheet is the nose (x), which is up (y)
            e = np.array([uv[1] - uv[0], uv[2] - uv[0]])
            det = np.linalg.det(e)
            if abs(det) < 1e-14:
                continue
            P = np.array([pb - pa, pc - pa])
            grad = np.linalg.solve(e, P)                 # rows: d position / d u, d position / d v
            dnose = np.array([grad[0][0], grad[1][0]])   # how x changes along u and along v
            dup = np.array([grad[0][1], grad[1][1]])
            part = words(stem, name) + ' ' + facing(n, stem, name)
            mats.setdefault(m, []).append((part, uv, dnose, dup, abs(det) / 2))
            area[m] = area.get(m, 0) + ln / 2            # in square metres of the model, not of the sheet
    if sheets:
        chosen = sheets
    elif named:
        chosen = [m for m in mats if m in named]
    else:
        chosen = sorted(mats, key=lambda m: -area[m])[:2]
    return {m: mats[m] for m in chosen if m in mats}, objs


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
    """Faces joined by the UV corners they share (to a thousandth of the sheet). -> list of lists of face indices."""
    parent = list(range(len(faces)))

    def find(i):
        while parent[i] != i:
            parent[i] = parent[parent[i]]
            i = parent[i]
        return i
    seen = {}
    for i, f in enumerate(faces):
        for p in f[1]:
            k = (round(p[0] * 2000), round(p[1] * 2000), f[0])
            if k in seen:
                parent[find(i)] = find(seen[k])
            else:
                seen[k] = i
    groups = {}
    for i in range(len(faces)):
        groups.setdefault(find(i), []).append(i)
    return list(groups.values())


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


def draw_sheet(name, material, faces, size, outdir, key):
    W, H = size
    names = sorted({f[0] for f in faces})
    col = key
    big = (W * SS, H * SS)

    def px(p):
        return (p[0] * big[0], (1 - p[1]) * big[1])
    fill = Image.new('RGB', big, (235, 235, 235))
    under = Image.new('RGB', big, (235, 235, 235))
    d = ImageDraw.Draw(fill)
    du_ = ImageDraw.Draw(under)
    for part, uv, dn, du, a in faces:
        d.polygon([px(p) for p in uv], fill=col[part])
    for part, uv, dn, du, a in reversed(faces):
        du_.polygon([px(p) for p in uv], fill=col[part])
    # hatching where two parts share texels: count the parts on each texel at the sheet's own size
    cover = np.zeros((H, W), np.uint8)
    for n in names:
        m = Image.new('L', (W, H), 0)
        md = ImageDraw.Draw(m)
        for part, uv, dn, du, a in faces:
            if part == n:
                md.polygon([(p[0] * W, (1 - p[1]) * H) for p in uv], fill=255)
        cover += (np.asarray(m) > 0).astype(np.uint8)
    shared = (cover >= 2)
    lines = Image.new('RGBA', big, (0, 0, 0, 0))
    ld = ImageDraw.Draw(lines)
    thin = max(1, SS)
    bold = 3 * SS
    # triangle edges, thin
    for part, uv, dn, du, a in faces:
        pts = [px(p) for p in uv]
        ld.polygon(pts, outline=(0, 0, 0, 110), width=1)
    # island outlines, bold: the edges that one face of an island has alone
    isl = islands(faces)
    label = font(14 * SS)
    notes = []
    for members in isl:
        count = {}
        for i in members:
            uv = faces[i][1]
            for k in range(3):
                a, b = tuple(np.round(uv[k] * 4000).astype(int)), tuple(np.round(uv[(k + 1) % 3] * 4000).astype(int))
                e = (a, b) if a <= b else (b, a)
                count[e] = count.get(e, 0) + 1
        for (a, b), c in count.items():
            if c == 1:
                ld.line([px(np.array(a) / 4000.0), px(np.array(b) / 4000.0)], fill=(0, 0, 0, 255), width=bold)
        pts = np.concatenate([faces[i][1] for i in members])
        x0, y0 = pts.min(axis=0)
        x1, y1 = pts.max(axis=0)
        w, h = (x1 - x0) * W, (y1 - y0) * H
        cx, cy = (x0 + x1) / 2, (y0 + y1) / 2
        part = max(({faces[i][0] for i in members}), key=lambda n: sum(faces[i][4] for i in members if faces[i][0] == n))
        notes.append((part, w, h, cx, cy, members))
    # hatch over the fill
    if shared.any():
        yy, xx = np.nonzero(shared)
        hat = Image.new('L', (W, H), 0)
        ys, xs = np.mgrid[0:H, 0:W]
        hat = Image.fromarray((((xs + ys) % 16 < 5) & shared).astype(np.uint8) * 255)
        hat = hat.resize(big, Image.NEAREST)
        fill.paste(under, mask=hat.point(lambda v: 255 if v else 0))     # stripes in the colour of the part drawn under
    template = fill.convert('RGBA')
    template.alpha_composite(lines)
    td = ImageDraw.Draw(template)
    stacks = {}
    for note in notes:
        stacks.setdefault((round(note[3] * 40), round(note[4] * 40)), []).append(note)
    for stack in stacks.values():
        names_here = sorted({n[0] for n in stack})
        w = max(n[1] for n in stack)
        h = max(n[2] for n in stack)
        cx, cy = stack[0][3], stack[0][4]
        lw = max(td.textlength(t, font=label) for t in names_here) / SS
        if w > lw * 1.05 and h > 22 * len(names_here) + 40:
            for k, t in enumerate(names_here):
                tw = td.textlength(t, font=label)
                td.text((cx * big[0] - tw / 2, (1 - cy) * big[1] + (k - len(names_here) / 2) * 17 * SS - 20 * SS), t, fill=(0, 0, 0, 255), font=label)
    for part, w, h, cx, cy, members in notes:
        if w > 90 and h > 90:
            ww = np.array([faces[i][4] for i in members])
            side = part.endswith('side')
            dirs = np.array([faces[i][3] if side else faces[i][2] for i in members])      # up on a side, the nose elsewhere
            v = (dirs * ww[:, None]).sum(axis=0)
            # d position / d (u, v): the sheet's direction in which x (or y) grows is (v[0], v[1]); v up the picture is -y
            arrow(td, cx * big[0], (1 - cy) * big[1] + 18 * SS, v[0], -v[1], 28 * SS, (0, 0, 0, 255), 2 * SS)
    template = template.resize((W, H), Image.LANCZOS)
    lines = lines.resize((W, H), Image.LANCZOS)
    base = os.path.join(outdir, '%s-%s' % (name, material.split('/')[-1]))
    template.convert('RGB').save(base + '-template.png')
    lines.save(base + '-lines.png')
    return base, names, float(shared.mean())


def write_key(path, names, col):
    f = font(22)
    img = Image.new('RGB', (640, 34 * len(names) + 20), (255, 255, 255))
    d = ImageDraw.Draw(img)
    for i, n in enumerate(names):
        d.rectangle([12, 12 + 34 * i, 56, 38 + 34 * i], fill=col[n], outline=(0, 0, 0))
        d.text((70, 14 + 34 * i), n, fill=(0, 0, 0), font=f)
    img.save(path)


def main():
    args = sys.argv[1:]
    out = None
    models = None
    sheets = []
    shipped = '--shipped' in args
    it = iter([a for a in args if a != '--shipped'])
    rest = []
    for a in it:
        if a == '--out':
            out = next(it)
        elif a == '--models':
            models = next(it)
        elif a == '--sheet':
            sheets.append(next(it))
        else:
            rest.append(a)
    if not rest:
        print(__doc__)
        return 2
    name = rest[0]
    aircraft = os.path.join(ROOT, 'target', 'aces', 'models', 'aircraft', name)
    if not os.path.isdir(aircraft):
        print('template: no aircraft %s in %s' % (name, aircraft), file=sys.stderr)
        return 1
    which = 'the shipped models'
    if models is None and not shipped:
        private = os.path.normpath(os.path.join(ROOT, '..', 'aces-data-private', 'aircraft', name, 'unthinned'))
        if os.path.isdir(private) and glob.glob(os.path.join(private, '*.obj')):
            models, which = private, 'the unthinned set in aces-data-private (%s)' % private
    elif models:
        which = models
    outdir = out or os.path.join(ROOT, 'build', 'templates', name)
    os.makedirs(outdir, exist_ok=True)
    by_sheet, objs = load(aircraft, models, sheets or None)
    print('template: %s, from %s' % (name, which))
    if not by_sheet:
        print('template: no sheet found (none of the .skin files names a material the models wear)', file=sys.stderr)
        return 1
    allnames = {f[0] for faces in by_sheet.values() for f in faces}
    col = colours(allnames)
    for material, faces in by_sheet.items():
        size = sheet_size(aircraft, material)
        base, names, shared = draw_sheet(name, material, faces, size, outdir, col)
        write_key(base + '-key.png', names, col)
        print('template: %s %dx%d: %d parts, %.1f%% of the sheet shared -> %s-template.png, -lines.png, -key.png' % (
            material.split('/')[-1], size[0], size[1], len(names), 100 * shared, base))
    return 0


if __name__ == '__main__':
    sys.exit(main())
