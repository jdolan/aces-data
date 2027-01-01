#!/usr/bin/env python3
"""Detail layers for an aces aircraft: grime, wear, metal, wood and linen, laid over its clean skins
for its default livery and every other, with a gloss for each texel. Run with Python's -I.

    acdetail.py classes RECIPE [PREVIEW_DIR]
    acdetail.py build RECIPE [SKIN ...]

A recipe, scripts/aces/detail/<aircraft>.py, says what each texel of each skin is made of, where
the engine, its exhausts and the cockpit are, and how worn the aircraft is. The sources are in
src/aces/aircraft/<aircraft>/, one set per skin:

- `<skin>.jpg` or `<skin>.png`: the clean skin, the albedo that the liveries paint over, as the
  aircraft's conversion and acsurfaces.py left it (a PNG where its alpha is alpha-tested).
- `<skin>_norm.jpg`, where the skin has one: its clean relief, acsurfaces.py's ribs, weave and
  grain, or acleather.py's grain.
- `<skin>_class.png`: what each texel is made of, an index into CLASSES (0: unused), which
  `classes` writes from the recipe's rules. It may be painted by hand; `classes` writes it afresh.

`build` writes, beside the aircraft's OBJs in target/aces/models/aircraft/<aircraft>/, for each skin
and each livery of it (scripts/aces/liveries/<aircraft>.py, painted over the clean skin by
aclivery.py's Painter):

- `<skin>[-<livery>].jpg|png`: the albedo, worn, dirtied and oiled.
- `<skin>_norm.jpg`: the clean relief and the detail's (pitting, grain, chipped paint, scuffs),
  which every livery shares: the wear lies where it lies whatever the paint.
- `<skin>[-<livery>]_spec.png`: the specular color in rgb, and the gloss in alpha, which the
  engine reads as a scale of the material's specularity: the Blinn exponent is
  (1 + specularity * gloss)^4 (material.glsl, sampleMaterialSpecular).
- each material's `specularmap`, `normalmap` (the map's color is the surface's reflectance, sRGB-encoded) and `specularity`, the sharpest highlight the skin holds; a livery's .mat and .skin; and
  acdetail.json, what it made: each skin's classes, specularity and mean shine.

A layered aircraft's clean relief is acsurfaces.py's (and acleather.py's), which write it here rather
than beside the OBJs, and no specular map; aclivery.py leaves its liveries to this script. So:
acleather.py, then acsurfaces.py build, then `classes` (once, and whenever the rules change), then
`build`.

What a class is made of, CLASSES: its specular color, and its gloss as a Blinn exponent. Each
texel's are its class's, varied by the layers that lie over it:

- shade: panels doped or painted a little unevenly, in clouds; SHADE, a recipe's or a skin's, scales it, for
  a clean light finish on which they stand out.
- grime: dirt, more in the crevices the paint draws and on lower surfaces; duller, darker.
- fade: dope that the sun has bleached, on upper surfaces.
- wear: paint chipped and worn through, at a part's edges (a UV island's edge is mostly the edge of
  a panel, a wing or a strut), most at leading edges, about the cockpit and on walkways: bare
  aluminium under a painted cowl, bare steel under a gun's blueing, raw wood under paint, dope
  scuffed toward the linen.
- scratches: fine lines, most about the cockpit.
- oil: castor oil, which a rotary throws out of its exhaust valves and the slipstream carries aft,
  in a spray of droplets and streaks, glossy where wet; and oil that weeps about any engine.
- soot: exhaust staining, streaking aft of each exhaust.
- pitting: a metal's corrosion pits, dark, dull, and dimpled in the normal map.
- grain: a wood's figure, taken from its own albedo, laid into its relief.
- heat: an exhaust pipe's temper colors near its port, rust and soot aft.

On a skin whose texels have one place each on the model (`positional`), the layers are laid by
place: noise in metres, continuous across UV seams, streaks running aft. A palette (as the X-Plane
Sopwith Triplane's was) shares each texel among many places, so its layers are laid in the texture, at its
scale, small enough not to repeat visibly, and its streaks along the axis that `streak` names.

Every noise is seeded by the aircraft, skin and layer: a rerun writes the same bytes.
Convention: tangent space, red along +u, green down the image (Quetoo's OBJ loader negates v).
Normals are written a little longer than unit, so that a JPEG's rounding does not shorten them,
which Toksvig would read as roughness and blunt a sharp highlight; the shader normalizes them.
"""
import argparse, importlib.util, json, os, re, sys, zlib
import numpy as np
from PIL import Image, ImageDraw
from scipy import ndimage

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import acmaterials as am
import acsurfaces as S

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.normpath(os.path.join(HERE, '..', '..'))
LUMA = np.array([0.2126, 0.7152, 0.0722], np.float32)

# Each class: its index in a class mask, a colour for previews, the specular color (rgb: the surface's
# reflectance at normal incidence, sRGB-encoded, as acmaterials' DIELECTRIC, STEEL and the rest), and the gloss as a Blinn exponent. The engine shines a texel at
# (1 + specularity * gloss)^4; the material's specularity is the skin's sharpest exponent's root.
CLASSES = {
    'linen': dict(index=1, colour=(230, 200, 60), spec=am.DIELECTRIC, gloss=16,
                  about='doped linen, clear or painted: a broad satin sheen'),
    'wood': dict(index=2, colour=(200, 140, 80), spec=am.DIELECTRIC, gloss=22,
                 about='painted or oiled wood and plywood: struts, panels, skids'),
    'lacquer': dict(index=3, colour=(255, 120, 0), spec=am.DIELECTRIC, gloss=320,
                    about='varnished wood: the propeller, varnished struts; a sharp sheen'),
    'paint': dict(index=4, colour=(120, 160, 120), spec=am.DIELECTRIC, gloss=70,
                  about='enamel on metal: cowls and panels painted; chips to bare metal'),
    'steel': dict(index=5, colour=(170, 170, 190), spec=am.STEEL, gloss=160,
                  about='bare steel: fittings, bolts, hubs, cables'),
    'blued': dict(index=6, colour=(60, 70, 120), spec=am.GUNMETAL, gloss=60,
                  about='blued or blackened steel: gun bodies and jackets; worn to bright steel'),
    'aluminium': dict(index=7, colour=(80, 160, 255), spec=am.ALUMINIUM, gloss=110,
                      about='bare aluminium: cowls, panels, engine-turned sheet'),
    'brass': dict(index=8, colour=(230, 190, 60), spec=tuple(am.srgb(x) for x in (0.85, 0.65, 0.30)), gloss=220,
                  about='brass and copper: fittings, pipes'),
    'leather': dict(index=9, colour=(140, 70, 40), spec=am.DIELECTRIC, gloss=20,
                    about='leather: coamings, cuffs, straps; polished where worn'),
    'rubber': dict(index=10, colour=(40, 40, 40), spec=am.DIELECTRIC, gloss=5,
                   about='rubber: tyres; dull, dusty'),
    'exhaust': dict(index=11, colour=(200, 60, 200), spec=am.STEEL, gloss=60,
                    about='exhaust pipes and stubs: heat-tinted, sooty steel'),
    'iron': dict(index=12, colour=(120, 100, 90), spec=am.CAST_IRON, gloss=70,
                 about='an engine\'s cylinders and crankcase: machined steel and iron, oily'),
    'gauge': dict(index=13, colour=(255, 255, 255), spec=am.DIELECTRIC, gloss=600,
                  about='printed instrument faces under glass: their glint'),
}
NAMES = {c['index']: n for n, c in CLASSES.items()}
NCLASS = max(NAMES) + 1

# The sharpest exponent a layer gives: oil wet on any surface, a worn metal edge.
GLOSS_OIL = 260.0
GLOSS_WORN = 420.0
SPECULARITY_MAX = 3.6       # (1 + 3.6)^4 = 448: the exponent at gloss 1, the most a skin takes

# The normals' length as written: a JPEG's rounding then rarely makes one shorter than unit.
NORMAL_MARGIN = 1.012

SIDECAR = 'acdetail.json'       # what build did, beside the OBJs


def fail(msg):
    sys.exit('acdetail: ' + msg)


def load_recipe(path):
    sys.path.insert(0, os.path.dirname(os.path.abspath(path)))
    spec = importlib.util.spec_from_file_location('detail_recipe', path)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def src_dir(aircraft):
    return os.path.join(ROOT, 'src', 'aces', 'aircraft', aircraft)


def target_dir(aircraft):
    return os.path.join(ROOT, 'target', 'aces', 'models', 'aircraft', aircraft)


def seed_of(*parts):
    return zlib.crc32('/'.join(str(p) for p in parts).encode())


def luminance(rgb):
    return rgb[..., :3] @ LUMA


def smoothstep(a, b, x):
    t = np.clip((x - a) / (b - a), 0, 1)
    return t * t * (3 - 2 * t)

# ---------------------------------------------------------------------------------------------
# Noise


def blur_wrap(a, s):
    """A Gaussian blur of a 2D array, wrapping. From a sigma of 4 texels it is done in the Fourier domain, which costs the
    same at any sigma (gaussian_filter's cost grows with it: a sigma of 300 took 5 s, this 0.007 s); the two agree to 0.0008 of the spread."""
    if max(s) < 4:
        return ndimage.gaussian_filter(a, s, mode='wrap')
    from scipy import fft
    ky = fft.fftfreq(a.shape[0])[:, None]
    kx = fft.rfftfreq(a.shape[1])[None]
    gain = np.exp(-2 * np.pi ** 2 * ((ky * s[0]) ** 2 + (kx * s[1]) ** 2))
    return fft.irfft2(fft.rfft2(a, workers=-1) * gain, a.shape, workers=-1).astype(np.float32)


def field2(shape, sigma, seed, stretch=None):
    """Smooth noise of unit spread over the texture, its features `sigma` texels across, wrapping;
    stretched `stretch` times along an axis ('u' or 'v') for streaks."""
    rng = np.random.default_rng(seed)
    a = rng.normal(size=shape).astype(np.float32)
    s = (sigma, sigma)
    if stretch:
        k, f = stretch
        s = (sigma * f, sigma) if k == 'v' else (sigma, sigma * f)
    a = blur_wrap(a, s)
    return (a - a.mean()) / max(float(a.std()), 1e-9)


def hash3(ix, iy, iz, seed):
    """A float in [0, 1) for each lattice point, from integer coordinates: a rerun gives the same."""
    h = (ix.astype(np.int64) * 73856093) ^ (iy.astype(np.int64) * 19349663) ^ (iz.astype(np.int64) * 83492791)
    h = (h ^ seed) & 0xFFFFFFFF
    h = (h ^ (h >> 16)) * 0x7FEB352D & 0xFFFFFFFF
    h = (h ^ (h >> 15)) * 0x846CA68B & 0xFFFFFFFF
    h = h ^ (h >> 16)
    return (h & 0xFFFFFF).astype(np.float32) / float(0x1000000)


def value3(p, seed):
    """Value noise on the unit lattice at points p (n, 3), smooth, in [-1, 1]."""
    i = np.floor(p)
    f = (p - i).astype(np.float32)
    f = f * f * (3 - 2 * f)
    i = i.astype(np.int64)
    out = np.zeros(len(p), np.float32)
    for dx in (0, 1):
        wx = f[:, 0] if dx else 1 - f[:, 0]
        for dy in (0, 1):
            wy = f[:, 1] if dy else 1 - f[:, 1]
            for dz in (0, 1):
                wz = f[:, 2] if dz else 1 - f[:, 2]
                out += wx * wy * wz * hash3(i[:, 0] + dx, i[:, 1] + dy, i[:, 2] + dz, seed)
    return out * 2 - 1


def fbm3(p, cell, octaves, seed, scale=(1.0, 1.0, 1.0)):
    """Fractal value noise at points p (n, 3) in metres, features `cell` metres across, each axis's
    measure divided by `scale` (a streak stretched along x takes scale (8, 1, 1)); unit spread."""
    q = p / (np.asarray(scale, np.float32) * cell)
    out = np.zeros(len(p), np.float32)
    amp = 1.0
    for o in range(octaves):
        out += amp * value3(q * (2.0 ** o) + o * 17.13, seed + o * 1013)
        amp *= 0.5
    return out / max(float(out.std()), 1e-9)


def impulses(shape, density, seed, radius=(0.6, 1.6)):
    """Sparse round dents, `density` a texel, of radius in texels: a height in [-1, 0]."""
    rng = np.random.default_rng(seed)
    h, w = shape
    n = rng.poisson(density * h * w)
    out = np.zeros(shape, np.float32)
    ys, xs = rng.integers(0, h, n), rng.integers(0, w, n)
    depth = rng.uniform(0.4, 1.0, n).astype(np.float32)
    rad = rng.uniform(*radius, n)
    # each dent's size class blurred apart
    for lo, hi in ((0, 0.9), (0.9, 1.3), (1.3, 99)):
        k = (rad >= lo) & (rad < hi)
        if not k.any():
            continue
        a = np.zeros(shape, np.float32)
        np.add.at(a, (ys[k], xs[k]), depth[k])
        s = float(np.clip(rad[k].mean(), 0.5, 3.0))
        out -= ndimage.gaussian_filter(a, s, mode='wrap') * (2 * np.pi * s * s)
    return np.clip(out, -1, 0)


def scratches(shape, count, seed, length=(6, 40), angle=None, spread=np.pi):
    """`count` fine lines, `length` texels long, at random or about `angle` radians: 0 to 1."""
    rng = np.random.default_rng(seed)
    h, w = shape
    img = Image.new('L', (w, h), 0)
    d = ImageDraw.Draw(img)
    for _ in range(int(count)):
        x, y = rng.uniform(0, w), rng.uniform(0, h)
        a = rng.uniform(0, np.pi) if angle is None else angle + rng.normal(0, spread)
        L = rng.uniform(*length)
        c = int(rng.uniform(90, 255))
        d.line((x, y, x + np.cos(a) * L, y + np.sin(a) * L), fill=c, width=1)
    return ndimage.gaussian_filter(np.asarray(img, np.float32) / 255, 0.5, mode='wrap')

# ---------------------------------------------------------------------------------------------
# Geometry


_FACES = {}


def faces_of(directory):
    if directory not in _FACES:
        _FACES[directory] = S.load_faces(directory)
    return _FACES[directory]


class Geometry:
    """One skin's texels' places on the model and their parts, as aclivery.py's Painter has them, with
    each texel's metres per texel."""

    def __init__(self, aircraft, surfaces, skin, material, w, h, max_uv_span=None):
        directory = target_dir(aircraft)
        faces = faces_of(directory)
        self.w, self.h = w, h
        if surfaces and skin in surfaces.SKINS:
            self.skin = S.Skin(surfaces, skin, w, h, faces)
            f = S.skin_faces(faces, surfaces.SKINS[skin])
        else:
            self.skin = None
            f = faces['aircraft/%s/%s' % (aircraft, material)]
        materials = ([surfaces.SKINS[skin]['material']] + surfaces.SKINS[skin].get('aliases', []) if self.skin
                     else ['aircraft/%s/%s' % (aircraft, material)])
        pos, nrm, mpp, self.used = am.places(directory, f, materials, w, h, max_uv_span)
        # the unused texels about the used take their nearest's place, so that padding is laid alike
        _, (iy, ix) = ndimage.distance_transform_edt(~self.used, return_indices=True)
        self.pos = pos[iy, ix]
        self.nrm = nrm[iy, ix]
        m = mpp[iy, ix]
        med = float(np.median(mpp[self.used])) if self.used.any() else 0.004
        self.mpp = np.where(m > 0, m, med).astype(np.float32)
        self.median_mpp = med
        self.P = {'x': self.pos[..., 0], 'y': self.pos[..., 1], 'z': self.pos[..., 2], 'mpp': self.mpp,
                  'used': self.used}
        self.N = {'x': self.nrm[..., 0], 'y': self.nrm[..., 1], 'z': self.nrm[..., 2]}

    def texels(self, rule, rgb):
        """The texels a class rule takes: aclivery.py's tests, `surf` (a class of the surfaces
        recipe's) and `rect` (x0, y0, x1, y1)."""
        m = np.ones((self.h, self.w), bool)
        if 'select' in rule:
            m &= np.asarray(rule['select'](rgb), bool)
        if 'parts' in rule:
            if self.skin is None:
                fail('a rule names parts of a skin that no surfaces recipe has')
            m &= self.skin.objects(rule['parts'])
        if 'not_parts' in rule:
            m &= ~self.skin.objects(rule['not_parts'])
        if 'any_parts' in rule:
            # the objects whose path matches, if any do: a pattern a family of models shares
            pat = re.compile(rule['any_parts'])
            any_m = np.zeros_like(m)
            for p, pm in (self.skin.masks.items() if self.skin else []):
                if pat.search(p):
                    any_m |= pm
            m &= any_m
        if 'surf' in rule:
            if self.skin is None:
                fail('a rule names a surfaces class of a skin that no surfaces recipe has')
            # a class the surfaces recipe has not (from_surfaces names them all) takes no texels
            m &= self.skin.mask(rule['surf']) if rule['surf'] in self.skin.names else False
        if 'where' in rule:
            m &= np.asarray(rule['where'](self.P, self.N), bool)
        if 'texels' in rule:
            Y, X = np.mgrid[0:self.h, 0:self.w]
            m &= np.asarray(rule['texels'](X, Y), bool)
        if 'rect' in rule:
            x0, y0, x1, y1 = rule['rect']
            r = np.zeros_like(m)
            r[y0:y1, x0:x1] = True
            m &= r
        return m

# ---------------------------------------------------------------------------------------------
# Sources


def find_src(directory, base):
    for ext in ('.png', '.jpg'):
        p = os.path.join(directory, base + ext)
        if os.path.exists(p):
            return p
    return None


def read_rgba(path):
    img = Image.open(path)
    img.load()
    has_alpha = img.mode in ('RGBA', 'LA', 'PA') or 'transparency' in img.info
    a = np.asarray(img.convert('RGBA')).astype(np.float32) / 255
    return a[..., :3].copy(), (a[..., 3].copy() if has_alpha else None)


def read_slopes(path, shape):
    """The clean relief as slopes (d height / d column, d height / d row), or none."""
    h, w = shape
    if not path:
        return np.zeros(shape, np.float32), np.zeros(shape, np.float32)
    n = np.asarray(Image.open(path).convert('RGB').resize((w, h), Image.BILINEAR)).astype(np.float32) / 255 * 2 - 1
    nz = np.maximum(n[..., 2], 0.05)
    return -n[..., 0] / nz, -n[..., 1] / nz


def class_path(aircraft, skin):
    return os.path.join(src_dir(aircraft), skin + '_class.png')


def palette():
    pal = [0, 0, 0]
    for i in range(1, 256):
        pal += list(CLASSES[NAMES[i]]['colour']) if i in NAMES else [0, 0, 0]
    return pal


def write_classes(path, cls):
    img = Image.fromarray(cls.astype(np.uint8), 'P')
    img.putpalette(palette())
    img.save(path, optimize=True)


def read_classes(path):
    img = Image.open(path)
    if img.mode != 'P':
        fail('%s is not an indexed image' % path)
    return np.asarray(img).astype(np.int16)

# ---------------------------------------------------------------------------------------------
# Recipes


def surfaces_recipe(aircraft):
    path = os.path.join(HERE, 'surfaces', aircraft + '.py')
    return S.load_recipe(path) if os.path.exists(path) else None


def liveries_recipe(aircraft):
    path = os.path.join(HERE, 'liveries', aircraft + '.py')
    return S.load_recipe(path) if os.path.exists(path) else None


def skin_material(spec, skin):
    return spec.get('material', skin)


def geometry(recipe, skin, w, h):
    spec = recipe.SKINS[skin]
    return Geometry(recipe.AIRCRAFT, surfaces_recipe(recipe.AIRCRAFT) if spec.get('surfaces', True) else None,
                    skin, skin_material(spec, skin), w, h, spec.get('max_uv_span'))


def classify(recipe, skin, rgb, geo):
    """Each texel's class from the skin's rules: the first names the default, each after it takes the
    texels its tests pass, over what the rules before it gave."""
    rules = recipe.SKINS[skin]['classes']
    cls = np.zeros(rgb.shape[:2], np.int16)
    for i, rule in enumerate(rules):
        name, tests = (rule, {}) if isinstance(rule, str) else rule
        if name not in CLASSES:
            fail('%s: no class %s' % (skin, name))
        if i == 0:
            cls[:] = CLASSES[name]['index']
            continue
        cls[geo.texels(tests, rgb)] = CLASSES[name]['index']
    if not recipe.SKINS[skin].get('positional', True):
        # a palette's or a tiling texture's every texel may be sampled: its faces' UVs point into
        # its swatches, or repeat across it
        return cls
    # the unused texels keep the class of the nearest used one, which mipmaps blend them with
    _, (iy, ix) = ndimage.distance_transform_edt(~geo.used, return_indices=True)
    cls = cls[iy, ix]
    cls[~geo.used & (ndimage.distance_transform_edt(~geo.used) > 8)] = 0
    return cls


def preview(rgb, cls, path):
    """The skin beside its classes, and their legend."""
    h, w = cls.shape
    pal = np.array(palette(), np.uint8).reshape(-1, 3)
    b = pal[cls].astype(np.float32) / 255
    a = rgb * np.where(cls[..., None] > 0, 1.0, 0.35)
    side = 1024
    pa = Image.fromarray((np.clip(a, 0, 1) * 255).astype(np.uint8)).resize((side, side * h // w), Image.LANCZOS)
    pb = Image.fromarray((b * 255).astype(np.uint8)).resize((side, side * h // w), Image.NEAREST)
    present = [NAMES[i] for i in sorted(set(np.unique(cls)) - {0})]
    sheet = Image.new('RGB', (2 * side + 16, pa.height + 24 * len(present) + 16), (24, 24, 24))
    sheet.paste(pa, (0, 0))
    sheet.paste(pb, (side + 16, 0))
    d = ImageDraw.Draw(sheet)
    y = pa.height + 8
    for n in present:
        d.rectangle((12, y + 3, 30, y + 19), fill=tuple(CLASSES[n]['colour']))
        d.text((40, y + 4), '%s: %s (%.1f%%)' % (n, CLASSES[n]['about'], 100 * (cls == CLASSES[n]['index']).mean()),
               fill=(230, 230, 230))
        y += 24
    sheet.save(path, quality=90)


def cmd_classes(recipe, out):
    sd = src_dir(recipe.AIRCRAFT)
    for skin in recipe.SKINS:
        path = find_src(sd, skin)
        if not path:
            fail('no clean skin %s in %s' % (skin, sd))
        rgb, _ = read_rgba(path)
        h, w = rgb.shape[:2]
        geo = geometry(recipe, skin, w, h)
        cls = classify(recipe, skin, rgb, geo)
        write_classes(class_path(recipe.AIRCRAFT, skin), cls)
        print('%s: %s' % (skin, ', '.join('%s %.1f%%' % (NAMES[i], 100 * (cls == i).mean())
                                           for i in sorted(set(np.unique(cls)) - {0}))))
        if out:
            os.makedirs(out, exist_ok=True)
            preview(rgb, cls, os.path.join(out, skin + '_classes.jpg'))

# ---------------------------------------------------------------------------------------------
# Layers


class Layers:
    """What lies over a skin's texels, the same for every livery: each a float field over the
    texture, 0 where nothing lies."""


def noise(ctx, cell, name, octaves=4, stretch=None):
    """Unit-spread noise with features `cell` metres across: by place on a positional skin (and
    stretched along x, fore and aft, by `stretch`), else in the texture at the skin's scale (and
    stretched along the recipe's `streak` axis)."""
    seed = seed_of(ctx.aircraft, ctx.skin, name)
    if ctx.positional:
        p = ctx.geo.pos.reshape(-1, 3)
        p = np.stack([p[:, 0], p[:, 1], np.abs(p[:, 2])], 1) if ctx.mirror else p
        out = fbm3(p, cell, octaves, seed, (stretch or 1.0, 1.0, 1.0))
        return out.reshape(ctx.shape)
    sigma = max(cell / ctx.geo.median_mpp / 2.5, 0.6)
    out = np.zeros(ctx.shape, np.float32)
    amp = 1.0
    st = (ctx.streak, stretch) if stretch and ctx.streak else None
    for o in range(octaves):
        if sigma / 2 ** o < 0.5:
            break
        out += amp * field2(ctx.shape, sigma / 2 ** o, seed + o, st)
        amp *= 0.5
    return out / max(float(out.std()), 1e-9)


def edge_distance(ctx):
    """Metres from each texel to the edge of its UV island: on a positional skin, mostly the edge
    of a panel, wing or strut."""
    d = ndimage.distance_transform_edt(ctx.geo.used)
    return d * ctx.geo.mpp


def crevices(rgb, used):
    """Where the paint draws a groove, a seam or a rivet line: darker than about it, 0 to 1."""
    lum = luminance(rgb)
    soft = S.masked_blur(lum, used, 6)
    c = np.clip((soft - lum) / np.maximum(soft, 0.05) * 3.0, 0, 1)
    return ndimage.gaussian_filter(c, 1.5)


def region_field(ctx, key, default):
    """A skin's value of a layer (`oil`, `grime`, `up`), over its texels: the skin's own, or a
    `regions` rectangle's, for a palette whose swatches differ (a cowl's black, a side's olive)."""
    f = np.full(ctx.shape, ctx.spec.get(key, default), np.float32)
    for reg in ctx.spec.get('regions', []):
        if key in reg:
            x0, y0, x1, y1 = reg['rect']
            f[y0:y1, x0:x1] = reg[key]
    return f


def make_layers(ctx, rgb):
    """Every layer of one skin, from its clean paint and its places."""
    r = ctx.recipe
    geo = ctx.geo
    # what is placed by position falls only where a texel is one place: a recipe's `regions` under placed 0.5 are
    # parts of a skin that lie over one another, as a triplane's undersides. Their height, which jumps from one
    # to another in wedges, is held level, so that the blotches and grime sampled by place run unbroken.
    placed = region_field(ctx, 'placed', 1.0)
    shared = placed < 0.5
    if shared.any():
        geo.pos[shared, 1] = np.median(geo.pos[shared, 1])
    # where they lie wholly over one another, placed=0, their chord and span jump too, and showed as broken shapes
    # in the grime: each texel there is sampled where it lies in the picture, chord along u and span along v, clear
    # of the features that are placed. (A copy: the liveries paint by the true places.)
    over = placed <= 0.0
    if over.any():
        geo.pos = geo.pos.copy()
        rows, cols = np.nonzero(over)
        size = np.median(geo.mpp[over])
        geo.pos[over, 0] = 100.0 + cols * size
        geo.pos[over, 2] = rows * size
    P, N = geo.pos, geo.nrm
    x, y, z = P[..., 0], P[..., 1], P[..., 2]
    L = Layers()
    wear_amount = getattr(r, 'WEAR', 1.0) * ctx.spec.get('wear', 1.0)
    grime_amount = getattr(r, 'GRIME', 1.0) * region_field(ctx, 'grime', 1.0)

    # Grime: blotches, fine dirt and streaks running aft, gathered in crevices and on lower surfaces.
    blot = noise(ctx, 0.35, 'grime', 4)
    fine = noise(ctx, 0.05, 'grime-fine', 3)
    g = 0.55 * smoothstep(-0.6, 1.4, 0.65 * blot + 0.35 * fine)
    if ctx.positional or ctx.streak:
        streak = noise(ctx, 0.03, 'grime-streak', 3, stretch=12.0)
        g += 0.4 * smoothstep(0.0, 1.8, streak)
    if ctx.positional:
        g += 0.6 * smoothstep(0.1, -0.8, N[..., 1])            # facing down
    g += 0.9 * crevices(rgb, geo.used)
    if ctx.spec.get('gradient'):
        k, lo, hi = ctx.spec['gradient']                       # (axis, texel at clean, texel at dirtiest)
        Y, X = np.mgrid[0:ctx.shape[0], 0:ctx.shape[1]]
        g += 0.45 * smoothstep(lo, hi, (Y if k == 'v' else X).astype(np.float32))
    L.grime = np.clip(g * grime_amount, 0, 1).astype(np.float32)

    # Shade: each panel's dope or paint a little lighter or darker than the next.
    L.shade = noise(ctx, 0.5, 'shade', 2)

    # Fade: dope bleached and chalky on upper surfaces, unevenly.
    if ctx.positional:
        up = smoothstep(0.2, 0.9, N[..., 1])
    else:
        up = region_field(ctx, 'up', 0.5)
    L.fade = np.clip(up * (0.55 + 0.45 * smoothstep(-1.2, 1.2, noise(ctx, 0.8, 'fade', 3))), 0, 1) * getattr(r, 'FADE', 1.0)

    # Wear: chips and worn paint, at edges, leading edges, about the cockpit and on walkways.
    chip_noise = noise(ctx, 0.012, 'chips', 3) * 0.7 + noise(ctx, 0.05, 'chips-broad', 2) * 0.5
    bias = np.full(ctx.shape, -2.25, np.float32)
    abrade = np.zeros(ctx.shape, np.float32)                   # where hands, boots and air wear it
    if ctx.positional:
        e = edge_distance(ctx)
        bias += 1.15 * np.exp(-e / 0.015)
        lead = smoothstep(0.25, 0.85, N[..., 0]) * np.exp(-e / 0.05)          # leading edges
        bias += 0.6 * lead
        abrade += 0.8 * lead
        for c in getattr(r, 'COCKPITS', []):
            d = np.linalg.norm(P - np.asarray(c['at'], np.float32), axis=-1)
            near = np.exp(-(d / c.get('radius', 0.7)) ** 2)
            bias += 1.2 * near
            abrade += 0.9 * near
        for wk in getattr(r, 'WALKWAYS', []):
            lo, hi = np.asarray(wk[0], np.float32), np.asarray(wk[1], np.float32)
            q = np.stack([x, y, np.abs(z)], -1)
            inside = np.all((q >= lo) & (q <= hi), axis=-1) & (N[..., 1] > 0.5)
            walk = ndimage.gaussian_filter(inside.astype(np.float32), 4)
            bias += 1.2 * walk
            abrade += 1.0 * walk
    else:
        # a palette's swatch is many places at once, its edges none: chips few and scattered
        bias -= 0.1
        abrade += 0.15
    L.wear = smoothstep(0.0, 0.3, chip_noise + bias + (wear_amount - 1.0)) * (wear_amount > 0)
    L.wear = L.wear.astype(np.float32)
    # worn: the broad abrasion about chips and where hands and boots go, which dulls and lightens
    # without baring
    L.worn = np.clip(smoothstep(-0.8, 0.6, chip_noise * 0.5 + bias + 0.6) * 0.5 +
                     abrade * smoothstep(-1.0, 1.0, noise(ctx, 0.08, 'abrade', 3)), 0, 1) * min(wear_amount, 1.5)

    # Mud: spatter thrown up by the wheels, on the surfaces behind and above them that face down.
    L.mud = np.zeros(ctx.shape, np.float32)
    if ctx.positional:
        for wh in getattr(r, 'WHEELS', []):
            c = np.asarray(wh['at'], np.float32)
            q = np.stack([x, y, np.abs(z)], -1)
            c = np.array([c[0], c[1], abs(c[2])], np.float32)
            d = np.linalg.norm((q - c) * np.array([0.7, 1.0, 1.0], np.float32), axis=-1)
            reach = wh.get('reach', 1.3)
            facing = 0.35 + 0.65 * smoothstep(0.4, -0.6, N[..., 1])
            near = np.exp(-(d / reach) ** 2) * facing * (x < c[0] + 0.3)
            dots = smoothstep(1.0, 2.4, noise(ctx, 0.005, 'mud-dots', 2))
            splash = smoothstep(0.4, 1.8, noise(ctx, 0.025, 'mud-splash', 3, stretch=3.0))
            L.mud = np.maximum(L.mud, near * (0.8 * dots + 0.5 * splash) * wh.get('amount', 1.0))
    L.mud = np.clip(L.mud, 0, 1)

    # Patches: doped linen repairs, a few, each a rectangle of the texture freshly doped.
    L.patch = np.zeros(ctx.shape, np.float32)
    L.patch_tone = np.zeros(ctx.shape, np.float32)
    L.patch_edge = np.zeros(ctx.shape, np.float32)
    count = int(ctx.spec.get('patches', getattr(r, 'PATCHES', 0) if ctx.positional else 0))
    linen = (ctx.cls == CLASSES['linen']['index']) & geo.used
    if count and linen.any():
        rng = np.random.default_rng(seed_of(ctx.aircraft, ctx.skin, 'patches'))
        ys, xs = np.nonzero(ndimage.binary_erosion(linen, iterations=24))
        for i in range(count):
            if not len(ys):
                break
            j = rng.integers(len(ys))
            cy, cx = ys[j], xs[j]
            m = float(geo.mpp[cy, cx])
            hw = int(rng.uniform(0.04, 0.11) / m)
            hh = int(rng.uniform(0.03, 0.09) / m)
            y0, y1, x0, x1 = max(cy - hh, 0), min(cy + hh, ctx.shape[0]), max(cx - hw, 0), min(cx + hw, ctx.shape[1])
            box = np.zeros(ctx.shape, bool)
            box[y0:y1, x0:x1] = True
            box &= linen
            L.patch[box] = 1.0
            L.patch_tone[box] = rng.uniform(-1, 1)
            ring = box & ~ndimage.binary_erosion(box, iterations=max(1, int(0.004 / m)))
            L.patch_edge[ring] = 1.0
        L.patch = ndimage.gaussian_filter(L.patch, 0.7)
        L.patch_edge = ndimage.gaussian_filter(L.patch_edge, 0.6)

    # Scratches: fine lines, the more about the cockpit.
    sc = scratches(ctx.shape, ctx.spec.get('scratches', 1.0) * getattr(r, 'SCRATCHES', 1.0) *
                   ctx.shape[0] * ctx.shape[1] / 2048.0 / 2048.0 * 2500,
                   seed_of(ctx.aircraft, ctx.skin, 'scratches'),
                   length=(0.01 / geo.median_mpp, 0.08 / geo.median_mpp))
    if ctx.positional:
        near = np.zeros(ctx.shape, np.float32)
        for c in getattr(r, 'COCKPITS', []):
            d = np.linalg.norm(P - np.asarray(c['at'], np.float32), axis=-1)
            near = np.maximum(near, np.exp(-(d / (c.get('radius', 0.7) * 1.6)) ** 2))
        sc = sc * (0.3 + 1.2 * near)
    L.scratch = np.clip(sc, 0, 1)

    # Oil: castor oil thrown aft from a rotary, and oil weeping about any engine.
    oil = np.zeros(ctx.shape, np.float32)
    wet = np.zeros(ctx.shape, np.float32)
    engines = getattr(r, 'ENGINES', None) or ([r.ENGINE] if getattr(r, 'ENGINE', None) else [])
    for eng in (engines if ctx.positional else []):
        hub = np.asarray(eng['hub'], np.float32)
        aft = -float(eng.get('aft', -1.0))                     # +1: the slipstream runs toward -x
        d = (hub[0] - x) * aft                                 # metres aft of the engine
        r_ax = np.hypot(y - hub[1], z - hub[2])                # metres from the propeller's axis
        reach = eng.get('reach', 3.0)
        behind = smoothstep(-0.15, 0.25, d) * np.exp(-np.maximum(d, 0) / reach)
        within = smoothstep(eng.get('radius', 1.2) * 1.3, eng.get('radius', 1.2) * 0.5, r_ax)
        if eng.get('rotary'):
            spray = smoothstep(0.6, 2.2, noise(ctx, 0.008, 'oil-spray', 2)) * 0.8
            streak = smoothstep(-0.2, 1.6, noise(ctx, 0.05, 'oil-streak', 3, stretch=9.0))
            lower = 0.6 + 0.6 * smoothstep(0.3, -0.6, N[..., 1])
            amt = behind * within * lower * (0.55 * spray + 0.75 * streak + 0.15)
            oil += amt * eng.get('oil', 1.0)
            wet += behind * within * streak * 0.6
        # weeping about the engine itself
        near = np.exp(-np.maximum(np.abs(d) - 0.1, 0) / 0.35) * smoothstep(eng.get('radius', 1.2), 0.2, r_ax)
        weep = smoothstep(-0.4, 1.4, noise(ctx, 0.04, 'oil-weep', 3, stretch=4.0))
        oil += near * weep * 0.6 * eng.get('weep', 1.0)
        wet += near * weep * 0.5 * eng.get('weep', 1.0)
    k = region_field(ctx, 'oil', 0.0)
    if k.any():
        # a palette's or an engine's own texture: oil laid in the texture, along its streak axis
        streak = smoothstep(-0.1, 1.8, noise(ctx, 0.05, 'oil-streak', 3, stretch=7.0 if ctx.streak else None))
        spray = smoothstep(0.8, 2.4, noise(ctx, 0.008, 'oil-spray', 2))
        oil += k * (0.6 * streak + 0.5 * spray + 0.25 * crevices(rgb, geo.used))
        wet += k * streak * 0.6
    L.oil = np.clip(oil, 0, 1)
    L.wet = np.clip(wet, 0, 1)

    # Soot: exhaust staining, streaking aft of each exhaust.
    soot = np.zeros(ctx.shape, np.float32)
    if ctx.positional:
        for ex in getattr(r, 'EXHAUSTS', []):
            e = np.asarray(ex['at'], np.float32)
            zz = np.abs(z) if ex.get('mirror', True) else z
            ez = abs(e[2]) if ex.get('mirror', True) else e[2]
            d = e[0] - x                                       # metres aft of the outlet
            length = ex.get('length', 1.5)
            spread = ex.get('spread', 0.05) + ex.get('widen', 0.08) * np.maximum(d, 0)
            cy = e[1] - ex.get('drop', 0.05) * np.maximum(d, 0)
            lat = np.hypot(y - cy, (zz - ez) * ex.get('side', 0.4))
            s = smoothstep(-0.05, 0.08, d) * np.exp(-np.maximum(d, 0) / length) * np.exp(-(lat / spread) ** 2)
            streak = 0.55 + 0.6 * smoothstep(-1.0, 1.5, noise(ctx, 0.03, 'soot-streak', 3, stretch=10.0))
            facing = smoothstep(-0.3, 0.3, N[..., 2] * np.sign(z + 1e-6)) if ex.get('mirror', True) else 1.0
            soot += s * streak * ex.get('amount', 1.0) * (0.4 + 0.6 * facing)
    L.soot = np.clip(soot, 0, 1)

    # Heat: an exhaust pipe's temper toward its port.
    L.heat = np.zeros(ctx.shape, np.float32)
    if ctx.positional:
        for port in getattr(r, 'PORTS', []):
            pp = np.asarray(port['at'], np.float32)
            q = np.stack([x, y, np.abs(z)], -1) if port.get('mirror', True) else P
            pp = np.array([pp[0], pp[1], abs(pp[2])], np.float32) if port.get('mirror', True) else pp
            d = np.linalg.norm(q - pp, axis=-1)
            L.heat = np.maximum(L.heat, np.exp(-d / port.get('reach', 0.35)))
    L.heat *= 0.8 + 0.2 * noise(ctx, 0.03, 'heat', 2)

    # Pitting and its relief: on metal, dents of a few tenths of a millimetre.
    per = max(geo.median_mpp, 1e-4)
    pit_r = (float(np.clip(0.00035 / per, 0.55, 1.5)), float(np.clip(0.0011 / per, 0.9, 2.5)))
    dens = 0.006 * min(1.0, (0.0007 / per) ** 2) + 0.0015
    pits = impulses(ctx.shape, dens, seed_of(ctx.aircraft, ctx.skin, 'pits'), pit_r)
    patchy = smoothstep(-0.6, 1.2, noise(ctx, 0.04, 'pit-patches', 3))
    L.pits = pits * (0.35 + 0.65 * patchy)
    L.rust = smoothstep(0.9, 2.2, noise(ctx, 0.015, 'rust', 3)) * (0.4 + L.grime)
    for name in ('oil', 'wet', 'soot', 'mud'):
        setattr(L, name, getattr(L, name) * placed)
    return L

# ---------------------------------------------------------------------------------------------
# Composition


def mix(a, b, t):
    """a to b by t: colours (..., 3) or a colour (3,) by a field of t over the texture."""
    a, b, t = np.asarray(a, np.float32), np.asarray(b, np.float32), np.asarray(t, np.float32)
    if t.ndim >= 2 and (a.shape[-1:] == (3,) or b.shape[-1:] == (3,)) and t.shape[-1:] != (3,):
        t = t[..., None]
    return a + (b - a) * t


def detail_relief(lum, sigma=2.0):
    """A texture's own fine relief: its luminance less a blur of itself."""
    return lum - ndimage.gaussian_filter(lum, sigma, mode='wrap')


def compose(ctx, rgb, L, cls):
    """The albedo, specular color and gloss (as a Blinn exponent) of one livery's paint."""
    def k(name):
        return (cls == CLASSES[name]['index']).astype(np.float32)

    def tint(c):
        return np.asarray(c, np.float32)

    out = rgb.copy()
    lum = luminance(rgb)
    spec = np.zeros(rgb.shape, np.float32)
    gloss = np.ones(ctx.shape, np.float32)
    for name, c in CLASSES.items():
        m = cls == c['index']
        if m.any():
            spec[m] = np.asarray(c['spec'], np.float32)
            gloss[m] = c['gloss']
    linen, wood, paint, lac = k('linen'), k('wood'), k('paint'), k('lacquer')
    lea, rub, alu, br = k('leather'), k('rubber'), k('aluminium'), k('brass')
    metal = k('steel') + k('blued') + alu + br + k('exhaust') + k('iron')
    painted = linen + wood + paint
    rel = lum / np.maximum(ndimage.gaussian_filter(lum, 4), 0.02)       # the paint's own light and dark

    # Shade: panels doped or painted a little unevenly.
    out = out * (1 + 0.05 * ctx.recipe_value('SHADE', 1.0) * L.shade * painted)[..., None]

    # Blued and blackened steel: charcoal, its own detail kept, bright steel where the paint draws a
    # highlight (a crest, a rim) and where it is worn.
    blued = k('blued')
    if blued.any():
        charcoal = tint(ctx.recipe_value('BLUED', (0.085, 0.09, 0.1))) * np.clip(rel, 0.4, 1.8)[..., None] ** 1.3
        out = mix(out, charcoal, blued * ctx.spec.get('blacken', 1.0))
        soft = ndimage.gaussian_filter(rel, 1.0)
        crest = smoothstep(1.2, 1.6, soft)
        edge = np.clip(crest * 0.8 + L.wear * 0.4 + L.worn * 0.25, 0, 1) * blued
        bright = tint((0.36, 0.37, 0.40)) * (0.8 + 0.4 * np.clip(rel, 0.5, 1.5))[..., None]
        out = mix(out, bright, edge * 0.75)
        spec = mix(spec, tint((am.STEEL,) * 3), edge)
        gloss = mix(gloss, GLOSS_WORN, edge)

    # Steel and iron: rust spots, bright where worn.
    st = k('steel') + k('iron')
    if st.any():
        out = mix(out, out * tint((0.62, 0.42, 0.28)), L.rust * 0.6 * st)
        spec = mix(spec, spec * 0.4, L.rust * 0.6 * st)
        gloss = mix(gloss, 25.0, L.rust * st)
        out = mix(out, np.clip(out * 1.3 + 0.05, 0, 1), L.worn * 0.5 * st)
        gloss = mix(gloss, GLOSS_WORN * 0.8, L.worn * 0.6 * st)

    # Exhaust: temper colors near the port, rust and soot aft.
    ex = k('exhaust')
    if ex.any():
        h = L.heat
        temper = mix(tint((0.40, 0.31, 0.20)), tint((0.30, 0.20, 0.28)), smoothstep(0.55, 0.75, h))
        temper = mix(temper, tint((0.20, 0.24, 0.36)), smoothstep(0.75, 0.95, h))
        rust = tint((0.23, 0.16, 0.12)) * (0.8 + 0.4 * np.clip(rel, 0.5, 1.5))[..., None]
        base = mix(rust, temper, smoothstep(0.3, 0.65, h))
        out = mix(out, base, ex * 0.9)
        spec = mix(spec, tint((am.STEEL,) * 3), ex * smoothstep(0.15, 0.6, h))
        gloss = mix(gloss, 150.0, ex * smoothstep(0.25, 0.8, h))

    # Brass: tarnish in the dirt.
    out = mix(out, out * tint((0.55, 0.5, 0.35)), L.grime * 0.6 * br)

    # Wear: what lies under each finish.
    w = L.wear
    out = mix(out, tint(ctx.recipe_value('UNDER_PAINT', (0.5, 0.5, 0.52))) *
              (0.85 + 0.3 * L.scratch)[..., None], w * paint)
    spec = mix(spec, tint((am.STEEL,) * 3), w * paint)
    gloss = mix(gloss, 150.0, w * paint)
    raw = tint((0.50, 0.36, 0.21)) * (0.75 + 0.5 * np.clip(rel, 0.5, 1.5))[..., None]
    out = mix(out, raw, w * wood * 0.9)
    # paint and dope rubbed thin: lighter, chalkier, toward the undercoat
    thin = mix(out, (luminance(out) * 1.15 + 0.06)[..., None].repeat(3, -1), 0.6)
    out = mix(out, thin, L.worn * (paint + wood + 0.7 * linen) * 0.55)
    gloss = mix(gloss, 8.0, L.worn * linen * 0.7)
    out = mix(out, np.clip(out * 1.2 + 0.03, 0, 1), np.clip(w * 0.6 + L.scratch * 0.5, 0, 1) * lac)
    gloss = mix(gloss, 35.0, np.clip(w * 0.8 + L.scratch * 0.7, 0, 1) * lac)
    spec = mix(spec, spec * 0.45, np.clip(w * 0.8 + L.scratch * 0.5, 0, 1) * lac)
    out = mix(out, np.clip(out * 1.35 + 0.03, 0, 1), L.worn * 0.5 * lea)
    gloss = mix(gloss, 70.0, L.worn * 0.6 * lea)
    out = mix(out, np.clip(out * 1.15 + 0.05, 0, 1), L.scratch * 0.8 * alu)
    gloss = mix(gloss, 30.0, L.scratch * 0.4 * alu)

    # Repairs: patches of linen doped afresh, a shade off the rest, their pinked edges darker.
    if L.patch.any():
        tone = 1 + 0.09 * L.patch_tone
        out = mix(out, np.clip(out * tone[..., None], 0, 1), L.patch * linen)
        out = mix(out, out * 0.72, L.patch_edge * linen * 0.8)
        gloss = mix(gloss, 22.0, L.patch * linen)

    # Fade: the dope bleached and chalky where the sun reaches it.
    fd = L.fade * (linen + 0.6 * wood + 0.6 * paint) * ctx.recipe_value('FADE_AMOUNT', 0.4)
    chalk = mix(out, (luminance(out) * 1.12 + 0.05)[..., None].repeat(3, -1), 0.55)
    out = mix(out, chalk, fd)

    # Grime: dirt, browner and darker, dulling everything but rubber, which it greys.
    gr = L.grime * ctx.recipe_value('DIRT', 0.6)
    dirt = out * tint((0.58, 0.52, 0.43))
    out = mix(out, dirt, gr * (1 - rub))
    out = mix(out, tint((0.27, 0.26, 0.24)), gr * rub * 0.8)
    # metal keeps more of its shine under dirt than paint and dope do
    dull = 1 - 0.45 * metal
    spec = spec * (1 - 0.5 * gr * (1 - rub) * dull)[..., None]
    gloss = gloss * (1 - 0.6 * gr * dull)

    # Mud: brown spatter, matt.
    mud = L.mud * (1 - metal * 0.3)
    out = mix(out, tint((0.30, 0.24, 0.16)) * (0.85 + 0.3 * L.shade[..., None] * 0.5), mud * 0.85)
    spec = spec * (1 - 0.7 * mud)[..., None]
    gloss = mix(gloss, 6.0, mud)

    # Pitting on metal: dark pits, dull.
    pit = -L.pits * (k('steel') + k('blued') + k('exhaust') + 0.35 * k('iron') + 0.5 * alu + 0.5 * br)
    out = out * (1 - 0.35 * pit)[..., None]
    gloss = mix(gloss, 25.0, pit * 0.8)

    # Scratches on paint and linen: lighter hairlines.
    sc = L.scratch * (painted + lea) * 0.5
    out = mix(out, np.clip(out * 1.3 + 0.05, 0, 1), sc)

    # Castor oil: amber-brown and dark, glossy where wet.
    oil = np.clip(L.oil * ctx.recipe_value('OIL', 1.0), 0, 1)
    out = out * mix(np.ones_like(out), tint((0.50, 0.38, 0.20)), oil * 0.85)
    out = mix(out, out * 0.55, np.clip(oil - 0.45, 0, 1) * 1.2)
    # a film of it, and the dust it holds, browns even black paint; an engine's iron is soaked in it
    out = mix(out, tint((0.17, 0.12, 0.06)), oil * 0.3)
    out = mix(out, tint((0.12, 0.085, 0.045)), oil * 0.55 * k('iron'))
    wet = np.clip(L.wet * oil * 1.8, 0, 1)
    spec = mix(spec, tint((0.36, 0.31, 0.22)), wet)
    gloss = mix(gloss, GLOSS_OIL, wet)

    # Soot: grey-black streaks, dull.
    so = L.soot
    out = mix(out, tint((0.045, 0.042, 0.04)), so * 0.88)
    spec = spec * (1 - 0.7 * so)[..., None]
    gloss = mix(gloss, 10.0, so)

    return np.clip(out, 0, 1), np.clip(spec, 0, 1), np.clip(gloss, 1.0, 1e4)


def relief(ctx, rgb, L, cls):
    """The detail's slopes, over the clean relief."""
    def k(name):
        return (cls == CLASSES[name]['index']).astype(np.float32)
    lum = luminance(rgb)
    sx = np.zeros(ctx.shape, np.float32)
    sy = np.zeros(ctx.shape, np.float32)
    metal = k('steel') + k('blued') + k('aluminium') + k('brass') + k('exhaust') + k('iron')
    # pits: dents, their depth in texels' slope
    gx, gy = am.grad(L.pits)
    sx += gx * 0.9 * metal
    sy += gy * 0.9 * metal
    # wood: its own grain, from its albedo
    wood = k('wood') + k('lacquer')
    g = detail_relief(lum, 1.5)
    gx, gy = am.grad(g)
    s = ctx.spec.get('grain', 2.5)
    sx += gx * s * (k('wood') + 0.6 * k('lacquer'))
    sy += gy * s * (k('wood') + 0.6 * k('lacquer'))
    # paint chipped: the paint's edge stands a little proud of what it bares
    chip = ndimage.gaussian_filter(L.wear, 0.7, mode='wrap')
    gx, gy = am.grad(-chip)
    p = k('paint') + k('wood')
    sx += gx * 0.35 * p
    sy += gy * 0.35 * p
    # a repair's patch stands a little proud, its pinked edge most
    if L.patch.any():
        gx, gy = am.grad(ndimage.gaussian_filter(L.patch, 1.0) * 0.6 + L.patch_edge * 0.3)
        sx += gx * 0.5 * k('linen')
        sy += gy * 0.5 * k('linen')
    # mud: crusted spatter
    gx, gy = am.grad(L.mud)
    sx += gx * 0.4
    sy += gy * 0.4
    # scratches: fine grooves
    gx, gy = am.grad(-L.scratch)
    sx += gx * 0.25
    sy += gy * 0.25
    # rubber: a faint pebble of the moulding and the dust on it
    rub = k('rubber')
    if rub.any():
        pb = noise(ctx, 0.003, 'pebble', 2)
        gx, gy = am.grad(pb)
        sx += gx * 0.05 * rub
        sy += gy * 0.05 * rub
    # rust: a little raised and rough on steel
    gx, gy = am.grad(L.rust)
    sx += gx * 0.3 * (k('steel') + k('iron'))
    sy += gy * 0.3 * (k('steel') + k('iron'))
    # an engine's or a gun's own machining, from its albedo
    m = k('iron') + k('blued')
    g = detail_relief(lum, 1.2)
    gx, gy = am.grad(g)
    sx += gx * ctx.spec.get('machining', 1.5) * m
    sy += gy * ctx.spec.get('machining', 1.5) * m
    return sx, sy


class Context:
    def __init__(self, recipe, skin, shape, geo):
        self.recipe, self.skin, self.shape, self.geo = recipe, skin, shape, geo
        self.aircraft = recipe.AIRCRAFT
        self.spec = recipe.SKINS[skin]
        self.positional = self.spec.get('positional', True)
        self.mirror = self.spec.get('mirror', True)
        self.streak = self.spec.get('streak')

    def recipe_value(self, name, default):
        return self.spec.get(name.lower(), getattr(self.recipe, name, default))

# ---------------------------------------------------------------------------------------------
# Writing


def pad(a, used, reach=8):
    if a.ndim == 3:
        return np.stack([S.pad(a[..., c], used, reach) for c in range(a.shape[2])], -1)
    return S.pad(a, used, reach)


def write_albedo(rgb, alpha, path_base, png=False):
    """The albedo in its clean skin's format: a PNG (with its alpha, where it has one) for a PNG,
    such as a palette's flat colours, which a JPEG's chroma would smear, else a JPEG."""
    img = np.round(np.clip(rgb, 0, 1) * 255).astype(np.uint8)
    if alpha is not None or png:
        if alpha is not None:
            a = np.round(np.clip(alpha, 0, 1) * 255).astype(np.uint8)
            Image.fromarray(np.dstack([img, a]), 'RGBA').save(path_base + '.png', optimize=True)
        else:
            Image.fromarray(img, 'RGB').save(path_base + '.png', optimize=True)
        if os.path.exists(path_base + '.jpg'):
            os.remove(path_base + '.jpg')
        return path_base + '.png'
    am.save_jpeg(Image.fromarray(img, 'RGB'), path_base + '.jpg')
    return path_base + '.jpg'


def write_normal(sx, sy, path):
    n = am.encode(sx, sy) * NORMAL_MARGIN
    out = np.clip(np.round((n * 0.5 + 0.5) * 255), 0, 255).astype(np.uint8)
    am.save_jpeg(Image.fromarray(out, 'RGB'), path)


def write_spec(spec, alpha, path):
    """The specular map: rgb its color, alpha its gloss, in steps of 2/255 that compress better
    than the noise of a finer step would show."""
    # in 16 bits: at 1 the step rounds to 128, whose double a byte wraps to 0, a hole in the brightest shine
    rgb = np.round(np.clip(spec, 0, 1) * 127.5).astype(np.uint16) * 2
    a = np.round(np.clip(alpha, 0, 1) * 127.5).astype(np.uint16) * 2
    rgb = np.where(rgb >= 254, 255, rgb).astype(np.uint8)
    a = np.where(a >= 254, 255, a).astype(np.uint8)
    Image.fromarray(np.dstack([rgb, a]), 'RGBA').save(path, optimize=True)
    jpg = os.path.splitext(path)[0] + '.jpg'
    if os.path.exists(jpg):
        os.remove(jpg)


def specularity_for(gloss, used):
    """The material's specularity: the root that reaches the skin's sharpest exponent, in quarters."""
    top = float(np.percentile(gloss[used], 99.9)) if used.any() else 16.0
    s = np.ceil((top ** 0.25 - 1) * 4) / 4
    return float(np.clip(s, 1.0, SPECULARITY_MAX))


def gloss_alpha(gloss, specularity):
    return np.clip((np.power(gloss, 0.25) - 1) / specularity, 0, 1)


def write_mat(directory, aircraft, name, skin, has_normal, specularity, base_mat=None, spec_name=None,
              diffuse=None):
    """A material's maps and shine: the default's own .mat, or a livery's, made from the default's.
    `diffuse` names a diffuse map of another name: the livery the default wears (DEFAULT_LIVERY)."""
    path = os.path.join(directory, name + '.mat')
    src = os.path.join(directory, (base_mat or name) + '.mat')
    text = open(src).read()
    blocks = list(am.BLOCK.finditer(text))
    if len(blocks) != 1:
        fail('%s has %d blocks' % (src, len(blocks)))
    body = blocks[0].group(1)
    body = am.set_key(body, 'diffusemap', 'aircraft/%s/%s' % (aircraft, diffuse or name))
    if has_normal:
        body = am.set_key(body, 'normalmap', 'aircraft/%s/%s_norm' % (aircraft, skin))
        vals = am.block_values(body)
        if float(vals.get('roughness', '0')) == 0:
            body = am.set_key(body, 'roughness', '1')
    body = am.set_key(body, 'specularmap', 'aircraft/%s/%s_spec' % (aircraft, spec_name or name))
    body = am.set_key(body, 'specularity', am.fmt(specularity))
    out = text[:blocks[0].start(1)] + body + text[blocks[0].end(1):] if base_mat is None else '{' + body + '}\n'
    if not os.path.exists(path) or open(path).read() != out:
        with open(path, 'w') as f:
            f.write(out)


def livery_skins(aircraft, skin):
    """[(livery, steps)] of every livery that repaints `skin`, the liveries recipe, and the steps that
    paint the default from the clean skin (its DEFAULT, as aclivery.py paints it), or none."""
    lr = liveries_recipe(aircraft)
    if not lr:
        return [], None, None
    default = getattr(lr, 'DEFAULT', None) or {}
    return [(name, skins[skin]) for name, skins in lr.LIVERIES.items() if skin in skins], lr, default.get(skin)


def write_also(directory, aircraft, material, spec, liveries):
    """The materials that the recipe's `also` names, which wear the skin under another name for faces that take a
    finish of their own: each a copy of the skin's material, and of its liveries', with its own values. The values
    of its `finish`, as tuned by eye, stand over what was computed for the skin's own material."""
    finishes = dict(spec.get('also', {}))
    if spec.get('finish'):
        finishes[material] = spec['finish']
    for other, finish in finishes.items():
        for livery in [None] + list(liveries):
            suffix = '-%s' % livery if livery else ''
            text = open(os.path.join(directory, material + suffix + '.mat')).read()
            block = am.BLOCK.search(text)
            body = block.group(1)
            for key, value in finish.items():
                body = am.set_key(body, key, am.fmt(value))
            with open(os.path.join(directory, other + suffix + '.mat'), 'w') as f:
                f.write(text[:block.start(1)] + body + text[block.end(1):])


def update_tints(directory, aircraft, skin, material, specularity, others=()):
    """The materials that share the skin's maps, as a tinted copy does (brushed_alloy_ccb24c takes
    brushed_alloy's), or wear the skin itself under another name (the D.IV's propeller wears its
    engine's): their shine is the skin's specular map's, so its specularity."""
    import glob
    spec_key = 'aircraft/%s/%s_spec' % (aircraft, skin)
    for path in sorted(glob.glob(os.path.join(directory, '*.mat'))):
        text = open(path).read()
        blocks = list(am.BLOCK.finditer(text))
        if len(blocks) != 1:
            continue
        body = blocks[0].group(1)
        vals = am.block_values(body)
        base = os.path.basename(vals.get('diffusemap', ''))
        name = os.path.basename(path)[:-len('.mat')]
        if any(name == m or name.startswith(m + '-') for m in (material,) + tuple(others)):
            continue
        if vals.get('specularmap') != spec_key and not (base == skin and 'specularmap' not in vals):
            continue
            body = am.set_key(body, 'specularity', am.fmt(specularity))
        out = text[:blocks[0].start(1)] + body + text[blocks[0].end(1):]
        if out != text:
            with open(path, 'w') as f:
                f.write(out)


def build_skin(recipe, skin, record):
    aircraft = recipe.AIRCRAFT
    sd, td = src_dir(aircraft), target_dir(aircraft)
    spec = recipe.SKINS[skin]
    path = find_src(sd, skin)
    if not path:
        fail('no clean skin %s in %s' % (skin, sd))
    rgb, alpha = read_rgba(path)
    h, w = rgb.shape[:2]
    cls_path = class_path(aircraft, skin)
    if not os.path.exists(cls_path):
        fail('no class mask %s: run `acdetail.py classes` first' % cls_path)
    cls = read_classes(cls_path)
    if cls.shape != (h, w):
        fail('%s is not %dx%d' % (cls_path, w, h))
    geo = geometry(recipe, skin, w, h)
    used = cls > 0
    ctx = Context(recipe, skin, (h, w), geo)
    ctx.cls = cls
    lives, lr, default_steps = livery_skins(aircraft, skin)
    # what of the clean skin is a marking and not the airframe (its recipe's UNDER), painted out before it is
    # weathered, so that no livery shows its ghost
    under = (getattr(lr, 'UNDER', None) or {}).get(skin)
    painter = None
    if lives or default_steps or under:
        import aclivery
        painter = aclivery.Painter.__new__(aclivery.Painter)
        painter.w, painter.h, painter.skin = w, h, geo.skin
        painter.P, painter.N, painter.used = geo.P, geo.N, geo.used
    L = make_layers(ctx, painter.apply(rgb, under) if under else rgb)
    if spec.get('plain'):
        # its faces sample a point each (a wire's): one shine, no detail
        for k, v in vars(L).items():
            setattr(L, k, np.zeros_like(v))

    # The relief, every livery's.
    norm_src = os.path.join(sd, skin + '_norm.jpg')
    bx, by = read_slopes(norm_src if os.path.exists(norm_src) else None, (h, w))
    dx, dy = relief(ctx, rgb, L, cls)
    k = spec.get('relief', 1.0)
    fade = ndimage.gaussian_filter(ndimage.binary_erosion(used, iterations=1).astype(np.float32), 0.8)
    sx, sy = pad((bx + dx * k * fade) * used, used), pad((by + dy * k * fade) * used, used)
    if spec.get('plain'):
        sx, sy = bx, by
    has_normal = bool(np.abs(sx).max() > 1e-4 or np.abs(sy).max() > 1e-4 or os.path.exists(norm_src))
    if has_normal:
        write_normal(sx, sy, os.path.join(td, skin + '_norm.jpg'))

    material = skin_material(spec, skin)
    worn = getattr(lr, 'DEFAULT_LIVERY', None)
    entries = [(None, rgb)]
    if lives or default_steps:
        if default_steps:
            # the default, painted from the clean skin as aclivery.py paints it (the D.VII's)
            entries = [(None, painter.apply(rgb, default_steps))]
        for livery, steps in lives:
            entries.append((livery, painter.apply(rgb, steps)))

    outs = []
    for livery, paint in entries:
        out, sp, gl = compose(ctx, paint, L, cls)
        # what no face samples, nor any mip of one, keeps its clean paint
        out = np.where(used[..., None], pad(out, used), paint)
        outs.append((livery, out, pad(sp, used), pad(gl, used)))
    specularity = max(specularity_for(gl, used) for _, _, _, gl in outs)
    rec = record[skin] = {}                # rebuilt whole, so a livery gone from the recipe leaves no record
    for livery, out, sp, gl in outs:
        name = skin if livery is None else '%s-%s' % (skin, livery)
        write_albedo(out, alpha, os.path.join(td, name), png=path.endswith('.png'))
        # a livery whose shine is the default's, as most are (the shine is the classes' and the
        # layers', not the paint's), takes the default's specular map rather than a copy of it
        same = livery is not None and np.array_equal(sp, outs[0][2]) and np.array_equal(gl, outs[0][3])
        spec_name = skin if same else name
        if same:
            for ext in ('.png', '.jpg'):
                stale = os.path.join(td, name + '_spec' + ext)
                if os.path.exists(stale):
                    os.remove(stale)
        else:
            write_spec(sp, gloss_alpha(gl, specularity), os.path.join(td, name + '_spec.png'))
        if livery is None:
            if not (worn and any(l == worn for l, _, _, _ in outs)):
                write_mat(td, aircraft, material, skin, has_normal, specularity)
        elif livery == worn:
            # the livery the default wears (DEFAULT_LIVERY, the Dr.I's): the default's material names
            # its maps, and it has no material or skin of its own
            write_mat(td, aircraft, material, skin, has_normal, specularity, spec_name=spec_name,
                      diffuse='%s-%s' % (material, livery))
            stale = os.path.join(td, '%s-%s.mat' % (material, livery))
            if os.path.exists(stale):
                os.remove(stale)
        else:
            write_mat(td, aircraft, '%s-%s' % (material, livery), skin, has_normal, specularity, base_mat=material,
                      spec_name=spec_name)
        rec[livery or 'default'] = dict(spec_mean=round(float(sp[used].mean()), 3),
                                        gloss_median=round(float(np.median(gl[used])), 1))
    update_tints(td, aircraft, skin, material, specularity, tuple(spec.get('also', {})))
    write_also(td, aircraft, material, spec, [livery for livery, _ in entries if livery and livery != worn])
    rec['specularity'] = specularity
    rec['classes'] = {NAMES[i]: round(float((cls == i).mean()), 4) for i in sorted(set(np.unique(cls)) - {0})}
    print('%s: %dx%d, %d liveries, specularity %g; %s' % (
        skin, w, h, len(entries) - 1, specularity,
        ', '.join('%s %.0f%%' % (n, 100 * v) for n, v in rec['classes'].items())))
    return [livery for livery, _ in entries if livery and livery != worn]


def write_skins(recipe, liveries):
    """Each livery's .skin: its materials in place of the default's."""
    lr = liveries_recipe(recipe.AIRCRAFT)
    td = target_dir(recipe.AIRCRAFT)
    for livery in sorted(liveries):
        lines = []
        for skin in lr.LIVERIES[livery]:
            if skin not in recipe.SKINS:
                fail('livery %s repaints %s, which the recipe has no classes for' % (livery, skin))
            m = skin_material(recipe.SKINS[skin], skin)
            for name in [m] + list(recipe.SKINS[skin].get('also', {})):
                lines.append('aircraft/%s/%s,aircraft/%s/%s-%s' % (recipe.AIRCRAFT, name, recipe.AIRCRAFT, name, livery))
        with open(os.path.join(td, livery + '.skin'), 'w') as f:
            f.write('# %s\n%s\n' % (lr.ABOUT[livery], '\n'.join(lines)))
    # the livery the default wears has no skin of its own: one it had before it was worn is stale
    worn = getattr(lr, 'DEFAULT_LIVERY', None)
    if worn and os.path.exists(os.path.join(td, worn + '.skin')):
        os.remove(os.path.join(td, worn + '.skin'))


def cmd_build(recipe, skins):
    path = os.path.join(target_dir(recipe.AIRCRAFT), SIDECAR)
    record = json.load(open(path)) if os.path.exists(path) else {}
    liveries = set()
    for skin in skins or list(recipe.SKINS):
        if skin not in recipe.SKINS:
            fail('no skin %s in the recipe' % skin)
        liveries |= set(build_skin(recipe, skin, record))
    if liveries:
        write_skins(recipe, liveries)
    with open(path, 'w') as f:
        json.dump({k: record[k] for k in recipe.SKINS if k in record}, f, indent=1, sort_keys=True)
        f.write('\n')


def main():
    ap = argparse.ArgumentParser(description=__doc__.split('\n')[0])
    sub = ap.add_subparsers(dest='cmd', required=True)
    p = sub.add_parser('classes', help='write each skin\'s class mask from the recipe, and previews')
    p.add_argument('recipe')
    p.add_argument('preview', nargs='?')
    p = sub.add_parser('build', help='write the albedo, normal and specular maps, materials and skins')
    p.add_argument('recipe')
    p.add_argument('skins', nargs='*')
    args = ap.parse_args()
    recipe = load_recipe(args.recipe)
    if args.cmd == 'classes':
        cmd_classes(recipe, args.preview)
    else:
        cmd_build(recipe, args.skins)


if __name__ == '__main__':
    main()
