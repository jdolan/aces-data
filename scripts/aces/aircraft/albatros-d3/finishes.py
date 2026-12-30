#!/usr/bin/env python3
"""
Gives the parts of the Albatros D.III that are neither plywood nor linen materials of their own, in the shipped OBJs:

- the Mercedes: `engine`, its own picture, the engine's quarter of the fuselage sheet toned down to black enamel and
  dark steel (the fuselage skin's liveries no longer reach it);
- the exhaust manifold: `exhaust`, which shape.py rounds and gives the shared casting, dark burnt steel, as the
  D.Va's;
- the interplane, centre-section and undercarriage struts, the axle and its fairing: `greygreen`, the grey-green paint
  of the nose's metal, the D.Va's (aircraft/albatros-d5/finishes.py), which this makes with its maps;
- the tyres: the shared rubber. The wheel covers stay on int-wood, which a livery may paint;
- the bracing wires: the author's are ribbons 73 mm wide that a texture cuts to a line 8 mm wide, teal, and nothing
  edge on. Each becomes a rod of four sides, 7 mm across, in the shared casting, which reads as grey steel;
- the fittings at the struts' ends, the tanks in the engine bay, the gun sight: the shared casting and gunsteel.

    finishes.py

Which part a face is of is read from the source model, by the texture coordinates of the face's corners, or from the
material it wore. Run with Python's -I; needs numpy, scipy and Pillow, and the sources (ACES_SOURCES). Run after the
conversion and before acsurfaces.py; run again, it moves nothing and writes the same maps.
"""
import collections, glob, os, subprocess, sys
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
SCRIPTS = os.path.dirname(os.path.dirname(HERE))
sys.path[:0] = [SCRIPTS]
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..', '..', '..', 'tools', 'aircraftfu', 'convert'))
import ac2obj

_ROOT = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..', '..', '..'))
sys.path.insert(0, os.path.join(_ROOT, 'tools', 'aircraftfu'))
from original import original   # the originals: the public folder, then aces-data-private
FOLDER = os.path.abspath(os.path.join(SCRIPTS, '..', '..', 'target', 'aces', 'models', 'aircraft', 'albatros-d3'))
A = 'aircraft/albatros-d3/'
# the source's parts that leave each skin, and the material that each takes here
PARTS = {
    'fuse': {'engine': 'engine', 'pipe': 'exhaust'},      # shape.py rounds the exhaust, then gives it the casting
    'int-wood': {p: 'greygreen' for p in ('VstrutL', 'VstrutR', 'NstrutsL', 'NstrutsR', 'LG-struts', 'wheelaxle')},
}
WHEELS = ('leftwheel', 'rightwheel')
COVER = (1102.7 / 2048, 1 - 1438.7 / 2048, 220.0 / 2048)    # the wheel cover on int-wood: its centre and radius, as UVs
SHARED = {'_casting': 'casting', '_gunsteel': 'gunsteel', '_rubber': 'rubber'}
GREYGREEN = (78, 88, 74)        # the D.Va's, as its two surviving machines wear it
ROD = 0.0035                    # half of a wire's width, in metres
TILE = 0.25                     # metres to a repeat of the grey-green's picture


def parts_at(texture):
    """The source's parts that have a corner at each texture coordinate of `texture`, to a texel of 2048."""
    mats, world = ac2obj.read_ac(original('albatros-d3', 'Models/albatros_diii.ac'), 'albatros_diii')
    at = collections.defaultdict(set)

    def visit(o):
        if o.texture and os.path.basename(o.texture) == texture:
            for flags, mat, refs in o.surfs:
                for r in refs:
                    at[texel(r[1] * o.texrep[0] + o.texoff[0], r[2] * o.texrep[1] + o.texoff[1])].add(o.name)
        for k in o.kids:
            visit(k)
    visit(world)
    return at


def texel(u, v):
    return int(round((u % 1) * 2048)), int(round((v % 1) * 2048))


def parts_of(at, uv):
    """The parts that every corner of a face may belong to: the left and the right of a pair share their texels, and
    the cockpit's interior has faces mapped over most of int-wood.png."""
    found = []
    for u, v in uv:
        x, y = texel(u, v)
        here = set()
        for dx, dy in ((0, 0), (1, 0), (-1, 0), (0, 1), (0, -1)):
            here |= at.get((x + dx, y + dy), set())
        found.append(here)
    both = set.intersection(*found) if found else set()
    if len(both) > 1:
        both.discard('interior')
    return both


def wire_of(p):
    """The two ends of the wire that a ribbon's triangle is half of, or None for any other triangle."""
    e = [(np.linalg.norm(p[i] - p[j]), i, j) for i, j in ((0, 1), (1, 2), (2, 0))]
    short, i, j = min(e)
    if not (0.06 < short < 0.085 and max(e)[0] > 0.25):
        return None
    k = 3 - i - j
    a, b = (p[i], p[j]) if np.linalg.norm(p[k] - p[i]) < np.linalg.norm(p[k] - p[j]) else (p[j], p[i])
    return (a + b) / 2, p[k] + (b - a) / 2


def rod(a, b, flip):
    """A wire from a to b as a rod of four sides: its vertices, its normals, and its faces as (vertex, normal)."""
    d = (b - a) / np.linalg.norm(b - a)
    u = np.cross(d, (0.0, 1.0, 0.0) if abs(d[1]) < 0.9 else (1.0, 0.0, 0.0))
    u /= np.linalg.norm(u)
    w = np.cross(d, u)
    ring = [u * ROD + w * ROD, w * ROD - u * ROD, -u * ROD - w * ROD, u * ROD - w * ROD]
    verts = [a + r for r in ring] + [b + r for r in ring]
    normals = [w, -u, -w, u]
    faces = []
    for k in range(4):
        m = (k + 1) % 4
        for tri in ((k, m, 4 + m), (k, 4 + m, 4 + k)):
            faces.append([(t, k) for t in (tri[::-1] if flip else tri)])
    return verts, normals, faces


def winding(lines, v, vn):
    """Whether the file's faces wind against their normals (the conversion's do)."""
    for line in lines:
        if line.startswith('f '):
            c = [x.split('/') for x in line.split()[1:4]]
            if all(len(x) == 3 and x[2] for x in c):
                p = [np.array(v[int(x[0]) - 1]) for x in c]
                n = np.cross(p[1] - p[0], p[2] - p[0])
                if np.linalg.norm(n) > 1e-9:
                    return float(n @ np.array(vn[int(c[0][2]) - 1])) < 0
    return True


def split(path, at):
    text = open(path).read()
    # a comment between a usemtl and its faces (acleather.py's '#was f') makes the group look empty to
    # materials.py --assign, which would drop its usemtl: the comments go first
    lines = [l for l in text.split('\n') if not l.startswith('#was ')]
    changed = len(lines) != text.count('\n') + 1
    v = [[float(a) for a in l.split()[1:4]] for l in lines if l.startswith('v ')]
    vt = [[float(a) for a in l.split()[1:3]] for l in lines if l.startswith('vt ')]
    vn = [[float(a) for a in l.split()[1:4]] for l in lines if l.startswith('vn ')]
    flip = winding(lines, v, vn)
    nv, nvt, nvn = len(v), len(vt), len(vn)
    fresh, moved, wires, kept, material = [], collections.defaultdict(list), {}, [], None

    def remapped(corners, scale):
        """The face with texture coordinates of its own, the old ones times `scale`."""
        nonlocal nvt
        out = []
        for c in corners:
            u, w = vt[int(c[1]) - 1]
            fresh.append('vt %.5f %.5f' % (u * scale, w * scale))
            nvt += 1
            out.append('%s/%d/%s' % (c[0], nvt, c[2] if len(c) > 2 else ''))
        return 'f ' + ' '.join(out)

    def planar(corners):
        """The face mapped across itself at the paint's tile, as materials.py --assign does."""
        nonlocal nvt
        p = np.array([v[int(c[0]) - 1] for c in corners])
        n = np.abs(np.cross(p[1] - p[0], p[2] - p[0]))
        i, j = [k for k in range(3) if k != int(np.argmax(n))]
        out = []
        for c, q in zip(corners, p):
            fresh.append('vt %.5f %.5f' % (q[i] / TILE, q[j] / TILE))
            nvt += 1
            out.append('%s/%d/%s' % (c[0], nvt, c[2] if len(c) > 2 else ''))
        return 'f ' + ' '.join(out)

    for line in lines:
        if line.startswith('usemtl '):
            material = line.split()[1]
        if not line.startswith('f ') or not (material or '').startswith(A):
            kept.append(line)
            continue
        name = material[len(A):]
        corners = [c.split('/') for c in line.split()[1:]]
        p = np.array([v[int(c[0]) - 1] for c in corners])
        to = None
        if name in PARTS:
            uv = [vt[int(c[1]) - 1] for c in corners]
            parts = parts_of(at[name], uv)
            tos = {PARTS[name].get(part) for part in parts}
            to = next(iter(tos)) if len(tos) == 1 else None
            if parts and parts <= set(WHEELS) and \
                    all(np.hypot(u - COVER[0], w - COVER[1]) > 0.985 * COVER[2] for u, w in uv):
                to = '_rubber'
        elif name == 'albd2_f':
            to = 'greygreen'                                    # the axle's fairing
        elif name == 'colorsint':
            to = '_gunsteel'                                    # the sight's bead
        elif name == 'palette':
            y = p[:, 1].mean()
            to = '_gunsteel' if y > 0.7 else 'greygreen' if y < -1.0 else '_casting'    # sight, axle, tanks
        elif name == 'arame_1':
            wire = wire_of(p)
            if wire is None:
                to = '_casting'                                 # the fittings at the struts' ends
            else:
                key = tuple(sorted(tuple(np.round(e, 3)) for e in wire))
                wires.setdefault(key, wire)
                continue
        if to is None:
            kept.append(line)
        elif to == 'engine':
            moved[to].append(remapped(corners, 2.0))            # the engine's quarter of the sheet, as a sheet
        elif to == 'greygreen':
            moved[to].append(planar(corners))
        else:
            moved[to].append(line)
    for a, b in wires.values():
        verts, normals, faces = rod(np.array(a), np.array(b), flip)
        fresh.extend('v %.5f %.5f %.5f 1.00 1.00 1.00' % tuple(q) for q in verts)
        fresh.extend('vn %.5f %.5f %.5f' % tuple(q) for q in normals)
        fresh.append('vt 0.00000 0.00000')
        nvt += 1
        for f in faces:
            moved['_casting'].append('f ' + ' '.join('%d/%d/%d' % (nv + 1 + t, nvt, nvn + 1 + k) for t, k in f))
        nv, nvn = nv + len(verts), nvn + len(normals)
    if not moved and not changed:
        return collections.Counter()
    kept = [l for i, l in enumerate(kept)                        # no group is left empty
            if not l.startswith('usemtl ') or next((x for x in kept[i + 1:] if x[:2] == 'f ' or x[:7] == 'usemtl '), '')[:2] == 'f ']
    while kept and not kept[-1]:
        kept.pop()
    kept += fresh
    for to in sorted(moved):
        kept += ['usemtl ' + A + to] + moved[to]
    open(path, 'w').write('\n'.join(kept) + '\n')
    count = collections.Counter({to: len(f) for to, f in moved.items()})
    count['wires'] = len(wires)
    return count


def paint():
    """The grey-green paint's material and its maps: an even coat, faintly mottled, with a satin sheen. The D.Va's."""
    from PIL import Image
    from scipy import ndimage
    rng = np.random.default_rng(5)
    size = 256
    mottle = ndimage.gaussian_filter(rng.standard_normal((size, size)), 12, mode='wrap')
    mottle += 0.35 * ndimage.gaussian_filter(rng.standard_normal((size, size)), 2, mode='wrap') * 4
    mottle /= np.abs(mottle).max()
    rgb = np.clip(np.array(GREYGREEN)[None, None] * (1 + 0.07 * mottle[..., None]), 0, 255)
    base = os.path.join(FOLDER, 'greygreen')
    Image.fromarray(np.round(rgb).astype(np.uint8), 'RGB').save(base + '.jpg', quality=92)
    flat = np.zeros((size, size, 3), np.uint8)
    flat[:] = (128, 128, 255)
    Image.fromarray(flat, 'RGB').save(base + '_norm.jpg', quality=92)
    spec = np.zeros((size, size, 4), np.uint8)
    spec[..., :3] = np.round(96 + 14 * mottle)[..., None]
    spec[..., 3] = 150
    Image.fromarray(spec, 'RGBA').save(base + '_spec.png')
    open(base + '.mat', 'w').write('{\n\tdiffusemap %sgreygreen\n\troughness 1\n\thardness 1.5\n\tspecularity 3\n'
                                   '\tnormalmap %sgreygreen_norm\n\tspecularmap %sgreygreen_spec\n}\n' % (A, A, A))


def engine():
    """The engine's picture and maps: its quarter of the upscaled fuselage sheet. The author's black is kept, a
    little off black, his greys are brought down to dark steel (a mid grey reads white in the sun), and the relief
    is his own drawing's, faint."""
    from PIL import Image
    from scipy import ndimage
    sheet = Image.open(original('albatros-d3', 'prepared/albatros-d3/up/basefuses.png')).convert('RGB').resize((2048, 2048),
                                                                                                    Image.LANCZOS)
    rgb = np.asarray(sheet.crop((0, 1024, 1024, 2048)), np.float32)
    L = rgb @ np.array([0.299, 0.587, 0.114], np.float32)
    grey = (rgb.max(-1) - rgb.min(-1)) < 30
    tone = np.where(grey, 0.50, 0.62)[..., None]
    out = np.maximum(rgb * tone, np.array((25.0, 24.0, 23.0), np.float32))
    fine = (L - ndimage.gaussian_filter(L, 3)) / 255
    base = os.path.join(FOLDER, 'engine')
    Image.fromarray(np.clip(out, 0, 255).round().astype(np.uint8), 'RGB').save(base + '.jpg', quality=92)
    height = fine * 2.0
    dx, dy = ndimage.sobel(height, axis=1) / 8, ndimage.sobel(height, axis=0) / 8
    n = np.dstack((-dx, dy, np.ones(L.shape)))
    n /= np.linalg.norm(n, axis=2)[..., None]
    Image.fromarray(np.clip((n * 0.5 + 0.5) * 255, 0, 255).round().astype(np.uint8), 'RGB').save(base + '_norm.jpg',
                                                                                                 quality=92)
    shine = np.clip(48 + 0.16 * ndimage.gaussian_filter(L, 1.5), 0, 255)
    spec = np.dstack((shine, shine, shine, np.full(L.shape, 170.0)))
    Image.fromarray(spec.round().astype(np.uint8), 'RGBA').save(base + '_spec.png')
    open(base + '.mat', 'w').write('{\n\tdiffusemap %sengine\n\troughness 1\n\thardness 1.5\n\tspecularity 2\n'
                                   '\tnormalmap %sengine_norm\n\tspecularmap %sengine_spec\n}\n' % (A, A, A))


def main():
    at = {'fuse': parts_at('fuse.png'), 'int-wood': parts_at('int-wood.png')}
    total = collections.Counter()
    for path in sorted(glob.glob(os.path.join(FOLDER, '*.obj'))):
        total += split(path, at)
    print(', '.join('%d %s' % (n, to) for to, n in sorted(total.items())) or 'the parts have their materials')
    paint()
    engine()
    for name, shared in sorted(SHARED.items()):
        subprocess.check_call([sys.executable, '-I', '-B', os.path.join(SCRIPTS, 'materials.py'), '--assign',
                               'albatros-d3', A + name, shared])
    # the small textures that nothing wears now
    used = set()
    for path in glob.glob(os.path.join(FOLDER, '*.obj')):
        used |= {l.split()[1] for l in open(path) if l.startswith('usemtl ')}
    for name in ('arame_1', 'palette', 'albd2_f', 'colorsint'):
        if A + name not in used:
            for f in glob.glob(os.path.join(FOLDER, name + '.*')) + glob.glob(os.path.join(FOLDER, name + '_*.*')):
                os.remove(f)


if __name__ == '__main__':
    main()
