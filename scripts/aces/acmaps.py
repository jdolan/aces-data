#!/usr/bin/env python3
"""
Gives every material that an aircraft or the pilot draws a normal and a specular map, where it has none. Without a
specular map the engine takes the diffuse's own grey as the specular colour at its sharpest, which flares on pale
surfaces; without a normal map a surface has no grain.

    acmaps.py           write what is missing
    acmaps.py --list    say what is missing

Each map is written beside the material as <material>_norm.jpg or <material>_spec.png, at its diffuse's size, where
the engine finds it by name, so no .mat changes. What a material is made of is told from its name. Run with Python's
-I; needs numpy, scipy and Pillow. A map already there is left alone, but for one of the wrong size.
"""
import glob, os, re, sys
import numpy as np
from PIL import Image
from scipy import ndimage

ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..', 'target', 'aces')
MODELS = os.path.join(ROOT, 'models')
EXTENSIONS = ('.png', '.jpg', '.tga')

# the material's name, without a tint's hex suffix: its kind, the first that matches, else paint
KINDS = (
    ('glass', r'glass'),
    ('dirt', r'^(dirtmap|dr1trans)'),
    ('instrument', r'^(asi|alt|tach|rpm|turn|compass|instruments?|pump|fuel|oil|dials|gauges|ias|ai|controleur|selector|'
                   r'mag|man|bank|vsi|dash|panel|clock|temp|press|water|incl|vario|avici|markvaaltimeter|mkv_face|'
                   r'camel-psi|camel-tacho|fuelselector|oilpress|mag-switch|divers|earlyblimp|aviatic)'),
    ('metal', r'(metal|gunbarrel|gun_jacket|alumin|brass|spring|sight|radiator|wires|yoke|quadrant|comp_|arame|pillar|'
              r'propeller|ammochute|palette|colorsint|albd2)'),
    ('fabric', r'^(hull|fins|cars|thread)'),
    ('wood', r'wood'),
    ('leather', r'(leather|cockpit|interior|seat|helmet|goggles)'),
    ('skin', r'^face'),
    ('cloth', r'^(jacket|legs|shirt)'),
)

# each kind: the specular colour as a share of the diffuse's grey and a floor, the gloss in the specular's alpha,
# the relief that the diffuse's detail raises, and the grain of its own
FINISH = {
    'glass':      dict(share=0.0,  floor=60, gloss=255, relief=0.0, grain=0.0),
    'dirt':       dict(share=0.15, floor=4,  gloss=90,  relief=0.6, grain=0.0),
    'instrument': dict(share=0.2,  floor=50, gloss=220, relief=0.5, grain=0.0),
    'metal':      dict(share=0.7,  floor=30, gloss=200, relief=1.5, grain=0.5),
    'fabric':     dict(share=0.3,  floor=10, gloss=110, relief=2.0, grain=0.3),
    'wood':       dict(share=0.4,  floor=25, gloss=190, relief=1.5, grain=0.2),
    'leather':    dict(share=0.35, floor=12, gloss=150, relief=2.0, grain=0.4),
    'skin':       dict(share=0.2,  floor=14, gloss=130, relief=1.0, grain=0.2),
    'cloth':      dict(share=0.2,  floor=8,  gloss=100, relief=1.5, grain=0.4),
    'paint':      dict(share=0.35, floor=20, gloss=170, relief=1.5, grain=0.2),
}


def materials():
    """Every material that an aircraft's OBJ or the pilot draws."""
    names = set()
    for path in glob.glob(os.path.join(MODELS, 'aircraft', '*', '*.obj')):
        material = None
        with open(path) as f:
            for line in f:
                if line.startswith('usemtl '):
                    material = line.split()[1]
                elif line.startswith('f ') and material:
                    names.add(material)
    found = [(MODELS, n) for n in sorted(names)]
    for path in sorted(glob.glob(os.path.join(ROOT, 'players', 'pilot', '*.mat'))):
        found.append((ROOT, 'players/pilot/' + os.path.basename(path)[:-4]))
    return found


def image(base, name):
    for e in EXTENSIONS:
        if os.path.exists(os.path.join(base, name + e)):
            return os.path.join(base, name + e)
    return None


def block(base, name):
    try:
        with open(os.path.join(base, name + '.mat')) as f:
            return dict(re.findall(r'^[ \t]*(\w+)[ \t]+(\S+)', f.read(), re.M))
    except FileNotFoundError:
        return {}


def kind(name, keys):
    stem = re.sub(r'_[0-9a-f]{6}(?=_|$)', '', name.split('/')[-1])
    if keys.get('surface', '').strip('"') == 'blend_100':
        return 'glass'
    for k, pattern in KINDS:
        if re.search(pattern, stem):
            return k
    return 'paint'


def noise(shape, sigma, seed):
    a = ndimage.gaussian_filter(np.random.default_rng(seed).random(shape), sigma, mode='wrap')
    return (a - a.mean()) / max(a.std(), 1e-9)


def write_material(folder, prefix, name, colour, height, shine, gloss, finish):
    """Writes a material of its own into a folder: its colour, the normal map of its relief in texels, its specular
    colour and gloss, and the .mat, whose textures are named `prefix` and `name`. `finish` is its roughness, hardness
    and specularity."""
    save = lambda a, file: Image.fromarray(np.clip(a, 0, 255).round().astype(np.uint8)).save(
        os.path.join(folder, file), quality=92)
    slope = lambda axis: (np.roll(height, -1, axis) - np.roll(height, 1, axis)) * 0.5
    n = np.dstack((-slope(1), slope(0), np.ones(height.shape)))
    save(colour, name + '.jpg')
    save((n / np.linalg.norm(n, axis=2)[..., None] * 0.5 + 0.5) * 255, name + '_norm.jpg')
    save(np.dstack((shine, np.broadcast_to(gloss, height.shape))), name + '_spec.png')
    open(os.path.join(folder, name + '.mat'), 'w').write(
        '{\n\tdiffusemap %s%s\n\troughness %g\n\thardness %g\n\tspecularity %g\n}\n' % ((prefix, name) + finish))


def normal_map(grey, finish):
    """The relief that the diffuse's fine detail and the finish's grain raise: none where the diffuse is one flat
    colour, whose faces mostly sit on a single texel of it."""
    height = np.zeros(grey.shape)
    if min(grey.shape) >= 16 and grey.std() > 2:
        detail = grey / 255.0 - ndimage.gaussian_filter(grey / 255.0, 3, mode='wrap')
        height = finish['relief'] * detail * 3
        if max(grey.shape) < 1024:      # a large texture has its own grain, and noise does not compress
            height += finish['grain'] * 0.12 * noise(grey.shape, 0.8, 1917)
    dx = ndimage.sobel(height, axis=1, mode='wrap') / 8
    dy = ndimage.sobel(height, axis=0, mode='wrap') / 8
    n = np.dstack((-dx, dy, np.ones(grey.shape)))
    n /= np.linalg.norm(n, axis=2)[..., None]
    return Image.fromarray(np.clip((n * 0.5 + 0.5) * 255, 0, 255).round().astype(np.uint8))


def specular_map(grey, finish):
    """A grey specular colour that follows the diffuse, and the finish's gloss."""
    soft = ndimage.gaussian_filter(grey, 1, mode='wrap') if min(grey.shape) >= 16 else grey
    colour = np.clip(soft * finish['share'] + finish['floor'], 0, 255)
    colour = (np.round(colour / 2) * 2).astype(np.uint8)         # which compresses the better
    gloss = np.full(grey.shape, finish['gloss'], np.uint8)
    return Image.fromarray(np.dstack((colour, colour, colour, gloss)))


def main():
    listing = '--list' in sys.argv[1:]
    written = {}
    for base, name in materials():
        keys = block(base, name)
        diffuse = image(base, keys.get('diffusemap', name)) or image(base, keys.get('diffusemap', name) + '_d')
        if not diffuse:
            print('no diffuse: %s' % name)
            continue
        what = kind(name, keys)
        for key, suffix, make in (('normalmap', '_norm', normal_map), ('specularmap', '_spec', specular_map)):
            named = keys.get(key)
            there = (image(base, named + suffix) or image(base, named)) if named else image(base, name + suffix)
            with Image.open(diffuse) as d:
                size = d.size
                if there:
                    with Image.open(there) as m:
                        if m.size != size and named in (None, name, name + suffix):
                            print('resized: %s%s %s to %s' % (name, suffix, m.size, size))
                            if not listing:
                                m.convert('RGBA' if m.mode == 'RGBA' else 'RGB').resize(size, Image.LANCZOS).save(there)
                    continue
                written.setdefault(what, []).append(name + suffix)
                if listing:
                    continue
                grey = np.array(d.convert('RGB'), float).mean(axis=2)
            target = os.path.join(base, (named or name + suffix))
            out = make(grey, FINISH[what])
            if suffix == '_norm':
                out.save(target + '.jpg', quality=85, optimize=True)
            else:
                out.save(target + '.png', optimize=True)
    for what, names in sorted(written.items()):
        print('%-10s %3d maps %s' % (what, len(names), 'missing' if listing else 'written'))
    if listing:
        print('\n'.join('  ' + n for names in written.values() for n in sorted(names)))


if __name__ == '__main__':
    main()
