#!/usr/bin/env python3
"""
Measures an aircraft's model against the points of the polish checklist that a file can answer, and lists what it
finds, a count a point, so that before and after can be compared.

    acaudit.py AIRCRAFT ...         one report each
    acaudit.py --table [AIRCRAFT ...]   one line each, the worst first; with none, every aircraft

The counts are leads, not verdicts: a viewer's picture decides. The table's score only orders the work and compares
an aircraft with itself, before and after: the N.28, the bar, scores worse than some that fall well short of it.
Sharpness is given in texels a metre, the N.28's beside it. A "skin" is a material that covers a tenth of the
model or more, the fabric or a whole painted sheet. A "rod" is a part 0.35 m long or more and an eighth of that
across or less: a strut, a spar, a pipe or a wire. Run with Python's -I; needs numpy, scipy and Pillow.
"""
import collections, glob, os, re, subprocess, sys
import numpy as np
from PIL import Image
from scipy import ndimage

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..', 'tools', 'aircraftfu', 'convert'))
import acjson
from acmaps import block, image

# a worktree's data may be named in ACES_DATA, its target/aces, so that one copy of this script measures any
MODELS = os.path.join(os.environ.get('ACES_DATA', os.path.join(HERE, '..', '..', 'target', 'aces')), 'models')
SHARP = 150         # texels a metre: below this a surface reads as blurred from the viewer's nearest
STRETCH = 3.0       # a texel drawn this many times longer one way than the other
PALE = (165, 0.14)  # a part's mean colour this bright and this grey reads as white
ACROSS = 35.0       # degrees between a rod and the grain drawn on it
pictures = {}


def picture(path):
    if path not in pictures:
        with Image.open(path) as i:
            pictures[path] = np.asarray(i.convert('RGBA'))
    return pictures[path]


class Material:
    def __init__(self, name):
        self.name = name
        keys = block(MODELS, name)
        self.keys = keys
        stem = keys.get('diffusemap', name)
        self.diffuse = image(MODELS, stem) or image(MODELS, name)
        self.normal = self.map(name, stem, 'normalmap', '_norm')
        self.specular = self.map(name, stem, 'specularmap', '_spec')
        self.glass = 'surface' in keys and 'blend' in keys['surface']
        self.size = picture(self.diffuse).shape[1::-1] if self.diffuse else (1, 1)

    def map(self, name, stem, key, suffix):
        named = self.keys.get(key)
        if named:
            return image(MODELS, named if '/' in named else os.path.join(os.path.dirname(name), named) + suffix) \
                or image(MODELS, os.path.join(os.path.dirname(name), named))
        return image(MODELS, name + suffix) or image(MODELS, stem + suffix)


def read_obj(path):
    """A file's faces as triangles: their corners, their texture coordinates, their shade and their material."""
    v, shade, vt, faces, material = [], [], [], [], None
    for line in open(path):
        s = line.split()
        if not s:
            continue
        if s[0] == 'v':
            v.append([float(a) for a in s[1:4]])
            shade.append(np.mean([float(a) for a in s[4:7]]) if len(s) > 6 else 1.0)
        elif s[0] == 'vt':
            vt.append([float(a) for a in s[1:3]])
        elif s[0] == 'usemtl':
            material = s[1]
        elif s[0] == 'f':
            corners = [c.split('/') for c in s[1:]]
            for i in range(1, len(corners) - 1):
                faces.append(([corners[0], corners[i], corners[i + 1]], material))
    if not faces:
        return None
    at = np.array([[int(c[0]) - 1 for c in f] for f, _ in faces])
    uv = np.array([[int(c[1]) - 1 if len(c) > 1 and c[1] else 0 for c in f] for f, _ in faces])
    vt = np.array(vt or [[0.0, 0.0]])
    return np.array(v)[at], vt[uv], np.array(shade)[at].mean(1), np.array([m for _, m in faces])


def parts(p):
    """Which connected part each triangle belongs to, by the corners that it shares."""
    _, weld = np.unique(np.round(p.reshape(-1, 3), 3), axis=0, return_inverse=True)
    weld = weld.reshape(-1, 3)
    parent = np.arange(weld.max() + 1)

    def root(i):
        while parent[i] != i:
            parent[i] = parent[parent[i]]
            i = parent[i]
        return i

    for a, b, c in weld:
        for x in (b, c):
            i, j = root(a), root(x)
            if i != j:
                parent[j] = i
    return np.unique([root(a) for a in weld[:, 0]], return_inverse=True)[1]


def measure(p, uv, size):
    """Each triangle's area in square metres, the texels a metre along its most and least sharp ways."""
    e1, e2 = p[:, 1] - p[:, 0], p[:, 2] - p[:, 0]
    area = np.linalg.norm(np.cross(e1, e2), axis=1) / 2
    x = e1 / np.maximum(np.linalg.norm(e1, axis=1), 1e-9)[:, None]
    y = e2 - x * np.sum(e2 * x, 1)[:, None]
    y /= np.maximum(np.linalg.norm(y, axis=1), 1e-9)[:, None]
    world = np.stack([np.stack([np.sum(e1 * x, 1), np.sum(e2 * x, 1)], 1),
                      np.stack([np.sum(e1 * y, 1), np.sum(e2 * y, 1)], 1)], 1)
    texel = np.stack([uv[:, 1] - uv[:, 0], uv[:, 2] - uv[:, 0]], 2) * np.array(size)[:, :, None]
    det = world[:, 0, 0] * world[:, 1, 1] - world[:, 0, 1] * world[:, 1, 0]
    good = np.abs(det) > 1e-10
    inverse = np.zeros_like(world)
    inverse[good] = np.linalg.inv(world[good])
    s = np.linalg.svd(texel @ inverse, compute_uv=False)
    return np.where(good, area, 0), s[:, 0], s[:, 1]


def colours(material, uv, shade):
    """The diffuse's colour at each triangle's middle and about it, shaded as its corners are."""
    if not material.diffuse:
        return np.full((len(uv), 3), 128.0)
    a = picture(material.diffuse)
    h, w = a.shape[:2]
    total = np.zeros((len(uv), 3))
    for weights in ((1 / 3, 1 / 3, 1 / 3), (0.6, 0.2, 0.2), (0.2, 0.6, 0.2), (0.2, 0.2, 0.6)):
        t = np.tensordot(uv, np.array(weights), axes=([1], [0]))
        total += a[((1 - t[:, 1] % 1) * h).astype(int) % h, ((t[:, 0] % 1) * w).astype(int) % w, :3]
    return total / 4 * shade[:, None]


def grain(material, p, uv, axis):
    """The angle between a rod's length and the grain drawn on it, in degrees; None where no grain is drawn."""
    w, h = material.size
    t = uv.reshape(-1, 2) * (w, h)
    along = p.reshape(-1, 3) @ axis
    fit = np.linalg.lstsq(np.stack([along, np.ones(len(along))], 1), t, rcond=None)[0][0]
    low, high = t.min(0), t.max(0)
    if np.any(high - low > (w, h)):
        low, high = np.zeros(2), np.array((w, h))
    a = picture(material.diffuse)
    cols = (np.arange(int(low[0]), int(max(high[0], low[0] + 8)) + 1)) % w
    rows = (h - 1 - np.arange(int(low[1]), int(max(high[1], low[1] + 8)) + 1)) % h
    patch = a[np.ix_(rows[:512], cols[:512])][..., :3].mean(2)
    if patch.std() < 4:
        return None
    patch = ndimage.gaussian_filter(patch, 0.7)
    gx, gy = ndimage.sobel(patch, 1), -ndimage.sobel(patch, 0)      # in texture coordinates, v up
    jxx, jyy, jxy = (gx * gx).sum(), (gy * gy).sum(), (gx * gy).sum()
    if np.hypot(jxx - jyy, 2 * jxy) / max(jxx + jyy, 1e-9) < 0.25 or np.linalg.norm(fit) < 1e-6:
        return None
    lines = 0.5 * np.arctan2(2 * jxy, jxx - jyy) + np.pi / 2       # the grain runs across the gradient
    difference = lines - np.arctan2(fit[1], fit[0])
    return float(np.degrees(np.abs((difference + np.pi / 2) % np.pi - np.pi / 2)))


def relief(material):
    """The steepest slope that a material's normal map is drawn with, in degrees: the 98th in a hundred of those
    that are not flat, its roughness applied. On a ribbed skin it is its ribs' flanks, a few degrees more where
    the weave lies over them."""
    if not material.normal:
        return 0.0
    n = picture(material.normal)[..., :3].astype(np.float32) / 127.5 - 1
    s = np.hypot(n[..., 0], n[..., 1]) / np.maximum(n[..., 2], 0.05) * float(material.keys.get('roughness', 1))
    s = s[s > 0.05]
    return float(np.degrees(np.arctan(np.percentile(s, 98)))) if s.size else 0.0


def rib_limit(model):
    """The aircraft's RIB_LIMIT: its recipe's own, else surfaces/common.py's."""
    for name in (model, 'common'):
        path = os.path.join(HERE, 'surfaces', name + '.py')
        if os.path.exists(path):
            found = re.search(r'^RIB_LIMIT = (\S+)', open(path).read(), re.M)
            if found:
                return float(found.group(1))


def audit(name):
    folder = os.path.join(MODELS, 'aircraft', name)
    with open(os.path.join(folder, 'aircraft.json')) as f:
        data = acjson.loads(f.read()) if hasattr(acjson, 'loads') else acjson.load(f)
    model = data.get('model', name)
    shape = os.path.join(MODELS, 'aircraft', model)

    meshes, surfaces = [], 0
    for path in sorted(glob.glob(os.path.join(shape, '*.obj'))):
        read = read_obj(path)
        if read:
            if os.path.basename(path).endswith(('-gun.obj', '-post.obj')):     # a gunner's, at 64 units to the metre
                read = (read[0] / 64,) + read[1:]
            meshes.append((os.path.basename(path)[:-4],) + read)
            surfaces = max(surfaces, len(set(read[3])))
    p = np.concatenate([m[1] for m in meshes])
    uv = np.concatenate([m[2] for m in meshes])
    shade = np.concatenate([m[3] for m in meshes])
    material = np.concatenate([m[4] for m in meshes])
    spun = np.concatenate([np.full(len(m[1]), m[0].startswith('propeller')) for m in meshes])
    part = np.zeros(len(p), int)
    at = 0
    for m in meshes:
        ids = parts(m[1])
        part[at:at + len(ids)] = ids + (part[:at].max() + 1 if at else 0)
        at += len(ids)

    materials = {n: Material(n) for n in sorted(set(material))}
    size = np.array([materials[n].size for n in material])
    area, sharp_most, sharp_least = measure(p, uv, size)
    total = area.sum()
    solid = np.array([not materials[n].glass for n in material])
    share = {n: area[material == n].sum() / total for n in materials}
    skins = {n for n, s in share.items() if s >= 0.1}
    colour = np.zeros((len(p), 3))
    for n, mat in materials.items():
        mine = material == n
        colour[mine] = colours(mat, uv[mine], shade[mine])

    engine = next((b for b in data.get('hitBoxes', []) if b.get('zone') == 'engine'), None)
    muzzles = [g['muzzle'] for g in data.get('guns', []) if 'muzzle' in g]
    rods, on_skin, pale, across, plain = [], collections.Counter(), [], [], 0
    order = np.argsort(part, kind='stable')
    for faces in np.split(order, np.flatnonzero(np.diff(part[order])) + 1):
        a = area[faces].sum()
        if a < 2e-4 or not solid[faces].all():
            continue
        points = p[faces].reshape(-1, 3)
        middle = points.mean(0)
        _, axes = np.linalg.eigh(np.cov((points - middle).T))
        extent = np.ptp((points - middle) @ axes, axis=0)[::-1]
        most = collections.Counter(material[faces]).most_common(1)[0][0]
        rod = extent[0] >= 0.35 and extent[1] <= extent[0] / 8 and not spun[faces[0]]
        if rod:
            axis = axes[:, 2]
            rods.append(faces)
            if most in skins:
                on_skin['rods'] += 1
            mine = faces[material[faces] == most]
            if materials[most].diffuse and extent[1] > 0.012:       # a wire has no grain to see
                angle = grain(materials[most], p[mine], uv[mine], axis)
                if angle is None:
                    plain += 1
                elif angle > ACROSS:
                    across.append((angle, most))
        # .obj corners are x forward, up, left; aircraft.json is x forward, y left, z up
        where = np.array((middle[0], middle[2], middle[1]))
        if most in skins and not spun[faces[0]] and extent[0] < 0.8:
            if engine and np.all(where >= engine['mins']) and np.all(where <= engine['maxs']):
                on_skin['engine'] += 1
            for m in muzzles:
                if where[0] <= m[0] + 0.05 and where[0] >= m[0] - 1.1 and np.hypot(*(where[1:] - m[1:])) < 0.12:
                    on_skin['gun'] += 1
                    break
        mean = (colour[faces] * area[faces][:, None]).sum(0) / a
        if mean.mean() > PALE[0] and np.ptp(mean) / max(mean.max(), 1) < PALE[1] and extent[0] > 0.04:
            pale.append((a, most))

    missing, wrong = [], []
    for n, mat in materials.items():
        for kind, path in (('normal', mat.normal), ('specular', mat.specular)):
            if not path:
                missing.append('%s %s' % (n.split('/')[-1], kind))
            elif mat.diffuse and picture(path).shape[:2] != picture(mat.diffuse).shape[:2]:
                wrong.append('%s %s' % (n.split('/')[-1], kind))

    glare = []
    for n, mat in materials.items():
        if mat.specular and mat.diffuse and not mat.glass:
            hard = float(mat.keys.get('hardness', 1))
            bright = (min(np.median(picture(mat.specular)[..., :3].mean(2)) * hard / 255, 1.5)) ** 2.2
            tone = np.median(colour[material == n].mean(1))
            if bright > 0.3 and tone > 110 and n not in skins:
                glare.append(n.split('/')[-1])

    textured = solid & (area > 0)
    one = textured & (sharp_most * np.sqrt(np.maximum(area, 1e-12)) < 2)
    drawn = textured & ~one
    low = drawn & (np.sqrt(sharp_most * sharp_least) < SHARP)
    stretched = drawn & (sharp_most > STRETCH * np.maximum(sharp_least, 1e-6))
    order = np.argsort(sharp_most[drawn])
    density = np.sqrt(sharp_most * sharp_least)[drawn]
    by = np.argsort(density)
    median = density[by][np.searchsorted(np.cumsum(area[drawn][by]), area[drawn].sum() / 2)]

    def worst(mask, n=3):
        c = collections.Counter()
        for i in np.flatnonzero(mask):
            c[material[i].split('/')[-1]] += area[i]
        return ', '.join('%s %.1f m2' % (k, v) for k, v in c.most_common(n))

    liveries, broken = sorted(glob.glob(os.path.join(shape, '*.skin'))), []
    for path in liveries:
        for line in open(path):
            if ',' in line and not line.startswith('#'):
                target = line.strip().split(',')[1]
                if not Material(target).diffuse:
                    broken.append(os.path.basename(path))
                    break

    # acaxes reads the data beside itself: run the copy that lies beside the data measured
    check = os.path.join(MODELS, '..', '..', '..', 'scripts', 'aces', 'acaxes.py')
    axes = subprocess.run([sys.executable, '-I', '-B', check, model],
                          capture_output=True, text=True).stdout.strip().split('\n')
    off = [l for l in axes if l.strip()]
    used = {f for n, m in materials.items() for f in (m.diffuse, m.normal, m.specular) if f}
    megabytes = sum(os.path.getsize(f) for f in used) / 1e6

    # the nose's metal left in the wings' picture: what the engine's box holds, of a material that also covers
    # the wings out past 1.5 m
    wings = {n for n in materials if area[(material == n) & (np.abs(p[:, :, 2]).min(1) > 1.5)].sum() > 1.0}
    nose = 0.0
    if engine:
        middles = p.mean(1)[:, [0, 2, 1]]
        inside = np.all(middles >= engine['mins'], 1) & np.all(middles <= engine['maxs'], 1) & ~spun
        nose = float(area[inside & np.isin(material, list(wings))].sum())

    # whether a recipe draws its ribs, which the limit then governs: an artist's own maps are left as they are
    recipe = os.path.join(HERE, 'surfaces', model + '.py')
    drawn = os.path.exists(recipe) and 'ribs=' in open(recipe).read()

    n_rods = len(rods)
    ribs = max((relief(materials[n]) for n in skins), default=0.0)
    report = {
        'ribs': ribs, 'nose m2': nose, 'drawn ribs': float(drawn), 'limit': rib_limit(model),
        'texels/m': median,
        'rods on a skin': on_skin['rods'], 'engine on a skin': on_skin['engine'], 'gun on a skin': on_skin['gun'],
        'maps': len(missing) + len(wrong), 'pale': len(pale), 'glare': len(glare), 'grain across': len(across),
        'no grain': plain, 'blurred %': 100 * area[low].sum() / total,
        'stretched %': 100 * area[stretched].sum() / total, 'one texel %': 100 * area[one].sum() / total,
        'off axis': len(off), 'broken liveries': len(broken),
    }
    text = [
        '%s%s' % (name, '' if model == name else '  (the model of %s)' % model),
        '1 materials  %d of 64 surfaces; skins: %s' % (surfaces, ', '.join(sorted(s.split('/')[-1] for s in skins))),
        '             parts that wear a skin: %d of %d rods, %d of the engine\'s, %d of the guns\''
        % (on_skin['rods'], n_rods, on_skin['engine'], on_skin['gun']),
        '             the nose wears the wings\' picture over %.1f m2' % nose,
        '2 maps       %d missing, %d of the wrong size  %s' % (len(missing), len(wrong), ', '.join(missing + wrong)[:200]),
        '3 stark      %d parts read as white (%.2f m2: %s); may glare: %s'
        % (len(pale), sum(a for a, _ in pale),
           ', '.join(sorted({m.split('/')[-1] for _, m in pale}))[:120] or '-', ', '.join(glare)[:160] or '-'),
        '4 wood       of %d rods, %d have their grain across and %d show none  %s'
        % (n_rods, len(across), plain, ', '.join(sorted({m.split('/')[-1] for _, m in across}))[:100]),
        "5 sharpness  median %.0f texels/m (the N.28's: {bar}); under %d: %.0f%% of the area (%s)"
        % (median, SHARP, report['blurred %'], worst(low) or '-'),
        '             stretched past %g to 1: %.0f%% (%s); on one texel: %.0f%% (%s)'
        % (STRETCH, report['stretched %'], worst(stretched) or '-', report['one texel %'], worst(one) or '-'),
        '6 ribs       the steepest relief on the skins is %.0f degrees (the rib limit is %.0f, ribs alone)'
        % (ribs, rib_limit(model)),
        '7 shape      %s' % ('; '.join(off)[:300] or 'round parts are on their axes'),
        '9 liveries   %d, %d broken %s' % (len(liveries), len(broken), ', '.join(broken)),
        'size         %.1f MB of textures; %d triangles' % (megabytes, len(p)),
    ]
    return '\n'.join(text), report


def score(r):
    """A rough order of which aircraft need the work most. Ribs count by their degrees over the limit, with 5
    allowed for the weave that lies over them."""
    return (5 * r['drawn ribs'] * max(0.0, r['ribs'] - r['limit'] - 5) + 30 * r['nose m2'] + r['rods on a skin'] + 2 * r['engine on a skin'] + 2 * r['gun on a skin'] + 5 * r['maps'] + 3 * r['pale']
            + 3 * r['glare'] + 2 * r['grain across'] + r['no grain'] + 2 * r['blurred %'] + 2 * r['stretched %']
            + r['one texel %'] + 3 * r['off axis'] + 10 * r['broken liveries'])


def main():
    every = sorted(os.path.basename(os.path.dirname(f))
                   for f in glob.glob(os.path.join(MODELS, 'aircraft', '*', 'aircraft.json')))
    names = [a for a in sys.argv[1:] if not a.startswith('-')]
    wrong = [a for a in sys.argv[1:] if a.startswith('-') and a != '--table'] + [n for n in names if n not in every]
    if wrong or not sys.argv[1:]:
        sys.exit(__doc__.strip() + ('\n\nunknown: %s' % ', '.join(wrong) if set(wrong) - {'-h', '--help'} else ''))
    if '--table' not in sys.argv:
        bar = '%.0f' % audit('nieuport-28')[1]['texels/m']
        for name in names:
            print(audit(name)[0].replace('{bar}', bar))
        return
    rows = []
    for name in names or every:
        report = audit(name)[1]
        rows.append((score(report), name, report))
        pictures.clear()
    keys = [k for k in rows[0][2] if k not in ('blurred %', 'drawn ribs', 'limit')]
    print('%-20s %6s  %s' % ('aircraft', 'score', '  '.join(keys)))
    for total, name, r in sorted(rows, reverse=True):
        print('%-20s %6.0f  %s' % (name, total, '  '.join('%*.0f' % (len(k), r[k]) for k in keys)))


if __name__ == '__main__':
    main()
