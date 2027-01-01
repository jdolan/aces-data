#!/usr/bin/env python3
"""
Gives the Albatros D.Va's interplane and centre-section struts, its wheel covers and its tyres materials of their own,
in the shipped OBJs. The struts and the covers take the grey-green paint of the nose and the undercarriage, which this
script also makes (greygreen.mat and its maps): both surviving machines wear it there, in the photographs "Albatross
DVa at the Australian War Memorial July 2015.jpg" and "Albatros D.Va (10437095424).jpg" (the Smithsonian's) on
Wikimedia Commons. The tyres take the shared rubber; the guns, the engine and its water pipe leave the parts skin
(see PIECES). They wore the wings' and the wheels' skins, the struts black and
flat, the covers black with pale blotches. The exhaust manifold takes the shared casting (see SWATCHES).

    finishes.py

Which faces are a strut's, a cover's or a tyre's is the surfaces recipe's own split of each skin by place (its
`parts`): a face is found again in the OBJs by its texture coordinates. Run with Python's -I; needs numpy, scipy and
Pillow. Run it again and nothing moves, and the maps are written the same.
"""
import collections, glob, os, subprocess, sys
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
SCRIPTS = os.path.dirname(os.path.dirname(HERE))
sys.path[:0] = [SCRIPTS, os.path.join(SCRIPTS, 'surfaces')]
import acsurfaces

FOLDER = os.path.abspath(os.path.join(SCRIPTS, '..', '..', 'target', 'aces', 'models', 'aircraft', 'albatros-d5'))
# skin, the part of it in the surfaces recipe, the material its faces take here, and the shared one after, if any
MOVES = [('wings_left', 'struts', 'greygreen', None), ('wings_right', 'struts', 'greygreen', None),
         ('wings_right', 'radiator', 'radiator', 'radiator'),
         ('wheels', 'covers', 'greygreen', None), ('wheels', 'tyres', 'tyres', 'rubber')]
# faces that sample one swatch of a skin: the skin's material, the swatch in the source's 1024 texels, where on the
# model, the material here and the shared one after. The exhaust manifold wore two brown swatches of the parts skin,
# which the sun turned salmon: the photographs show dark, burnt steel ("Albatros D.Va replica 'ZK-TGY'
# (20640168676).jpg", "Nose of the Albatross DVa at the Australian War Memorial July 2015.jpg").
SWATCHES = [('aircraft/albatros-d5/parts', (322, 604, 420, 660), lambda p: p[:, 0].min() > 1.9, 'exhaust', 'casting')]


def guns(recipe, P, N, Q, dark):
    return recipe.guns(P, N, Q)


def engine(recipe, P, N, Q, dark):
    """The Mercedes: its cylinders, its valve gear and what stands on them, about the centre line."""
    lo, hi = Q['lo'], Q['hi']
    return (lo[:, 0] > 2.1) & (lo[:, 1] > 0.3) & (np.maximum(abs(lo[:, 2]), abs(hi[:, 2])) < 0.2)


def pipe(recipe, P, N, Q, dark):
    """The water pipe from the engine up to the wing's radiator."""
    lo, hi = Q['lo'], Q['hi']
    up = (lo[:, 0] > 2.1) & (lo[:, 1] > 0.6) & (hi[:, 1] > 1.1) & (lo[:, 2] > -0.31) & (hi[:, 2] < 0.05)
    # and the filler that stands on the radiator, above the wing
    filler = (lo[:, 0] > 2.1) & (hi[:, 0] < 2.3) & (lo[:, 1] > 1.2) & (hi[:, 1] < 1.45) & (abs(lo[:, 2]) < 0.6)
    return up | filler


def louvres(recipe, P, N, Q, dark):
    """The vents and the round covers on the nose's flanks, which the parts skin drew flat black."""
    lo, hi = Q['lo'], Q['hi']
    return dark & (lo[:, 0] > 2.25) & (hi[:, 0] < 2.9) & (lo[:, 1] > -0.2) & (hi[:, 1] < 0.6) & \
        (np.minimum(abs(lo[:, 2]), abs(hi[:, 2])) > 0.3)


# whole pieces of a skin, by their bounds: the skin, the test, the material here and the shared one after, if any.
# The engine and the guns wore the parts skin, a 1024-texel sheet of small swatches, which drew the valve boxes
# and the water pipe near white. The guns take the shared gunsteel, the engine the shared black enamel (its cylinders are black:
# "Nose of the Albatross DVa at the Australian War Memorial July 2015.jpg"), the pipe the nose's grey-green.
# The vents on the nose's flanks take the grey-green too: black on neither survivor.
def skid(recipe, P, N, Q, dark):
    """The tail skid's shoe and its band, which the parts skin drew flat black: steel."""
    lo, hi = Q['lo'], Q['hi']
    return dark & (hi[:, 0] < -2.4) & (hi[:, 1] < 0.35)


PIECES = [('parts', guns, 'guns', 'gunsteel'), ('parts', skid, 'guns', 'gunsteel'), ('parts', engine, 'engine', 'enamel'),
          ('parts', pipe, 'greygreen', None), ('parts', louvres, 'greygreen', None)]
PARTS_SHEET = '~/Coding/aces-sources/albatros-d5a/x/Albatros_DVa/objects/Parts.png'      # for what it draws black
GREYGREEN = (78, 88, 74)        # the nose's and the undercarriage's paint, as the fuselage skin has it


def paint():
    """The grey-green paint's material and its maps: an even coat, faintly mottled, with a satin sheen."""
    import numpy as np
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
    open(base + '.mat', 'w').write('{\n\tdiffusemap aircraft/albatros-d5/greygreen\n\troughness 1\n'
                                   '\tspecularity 3\n\tnormalmap aircraft/albatros-d5/greygreen_norm\n'
                                   '\tspecularmap aircraft/albatros-d5/greygreen_spec\n}\n')


def rim():
    """The tyre's inner ring of faces, whole: some twenty of them, whose centres lie a hair inside the cover's rim,
    went to the cover's paint with it, and drew its edge against the tyre as a saw."""
    path = os.path.join(FOLDER, 'wheels.obj')
    lines = open(path).read().split('\n')
    v = np.array([[float(a) for a in l.split()[1:4]] for l in lines if l.startswith('v ')])
    r = np.hypot(v[:, 0] - 2.19993, v[:, 1] + 1.13727)
    kept, moved, material = [], [], None
    for line in lines:
        if line.startswith('usemtl '):
            material = line.split()[1]
        if line.startswith('f ') and material == 'aircraft/albatros-d5/greygreen' and \
                r[[int(c.split('/')[0]) - 1 for c in line.split()[1:]]].min() > 0.28:
            moved.append(line)
            continue
        kept.append(line)
    if moved:
        while kept and not kept[-1]:
            kept.pop()
        open(path, 'w').write('\n'.join(kept + ['usemtl aircraft/common/rubber'] + moved) + '\n')
        print('%d faces of the tyres\' inner ring to aircraft/common/rubber' % len(moved))


def key(uvs):
    return tuple(sorted((round(float(u), 5), round(float(v), 5)) for u, v in uvs))


def swatch(material, line, v, vt):
    """The material that a face takes for the swatch it samples, if any."""
    import numpy as np
    for skin, (x0, y0, x1, y1), where, name, _ in SWATCHES:
        if material != skin:
            continue
        corners = [c.split('/') for c in line.split()[1:]]
        uv = np.array([[float(a) for a in vt[int(c[1]) - 1]] for c in corners])
        x, y = uv[:, 0] * 1024, (1 - uv[:, 1]) * 1024
        if x.min() >= x0 and x.max() <= x1 and y.min() >= y0 and y.max() <= y1 and \
                where(np.array([[float(a) for a in v[int(c[0]) - 1]] for c in corners])):
            return 'aircraft/albatros-d5/' + name
    return None


def main():
    recipe = acsurfaces.load_recipe(os.path.join(SCRIPTS, 'surfaces', 'albatros-d5.py'))
    faces = acsurfaces.load_faces(FOLDER)
    wanted = {}                                     # a skin's material: {a face's texture coordinates: its new material}
    for skin, part, name, _ in MOVES:
        spec = recipe.SKINS[skin]
        if spec['material'] not in faces:
            continue
        tris = acsurfaces.model_parts(acsurfaces.skin_faces(faces, spec), spec['parts']).get(part, [])
        wanted.setdefault(spec['material'], {}).update({key(t): 'aircraft/albatros-d5/' + name for t in tris})
    for skin, test, name, _ in PIECES:
        spec = recipe.SKINS[skin]
        f = acsurfaces.skin_faces(faces, spec)
        P, N = acsurfaces.face_tests(f.P, f.N)
        from PIL import Image
        sheet = np.asarray(Image.open(os.path.expanduser(PARTS_SHEET)).convert('RGB')).astype(int)
        uv = f.T.mean(1)
        n = sheet.shape[0]
        dark = sheet[((1 - uv[:, 1]) * n).astype(int) % n, (uv[:, 0] * n).astype(int) % n].sum(1) < 60
        k = np.asarray(test(recipe, P, N, acsurfaces.pieces(f.P), dark), bool)
        for m in [spec['material']] + spec.get('aliases', []):
            for t in f.T[k]:
                wanted.setdefault(m, {}).setdefault(key(t), 'aircraft/albatros-d5/' + name)
    total = collections.Counter()
    for path in sorted(glob.glob(os.path.join(FOLDER, '*.obj'))):
        text = open(path).read()
        # a comment between a usemtl and its faces (acleather.py's '#was f') makes the group look empty, to this
        # script and to materials.py --assign, which would then drop its usemtl: the comments go first
        lines = [l for l in text.split('\n') if not l.startswith('#was ')]
        if len(lines) != text.count('\n') + 1:
            open(path, 'w').write('\n'.join(lines))
        vt = [l.split()[1:3] for l in lines if l.startswith('vt ')]
        v = [l.split()[1:4] for l in lines if l.startswith('v ')]
        kept, moved, material = [], collections.defaultdict(list), None
        for line in lines:
            if line.startswith('usemtl '):
                material = line.split()[1]
            if line.startswith('f ') and material in wanted:
                to = wanted[material].get(key(vt[int(c.split('/')[1]) - 1] for c in line.split()[1:]))
                if to:
                    moved[to].append(line)
                    continue
            if line.startswith('f '):
                to = swatch(material, line, v, vt)
                if to:
                    moved[to].append(line)
                    continue
            kept.append(line)
        if not moved:
            continue
        kept = [l for i, l in enumerate(kept)                        # no group is left empty
                if not l.startswith('usemtl ') or next((x for x in kept[i + 1:] if x[:2] == 'f ' or x[:7] == 'usemtl '), '')[:2] == 'f ']
        while kept and not kept[-1]:
            kept.pop()
        for to in sorted(moved):
            kept += ['usemtl ' + to] + moved[to]
            total[to] += len(moved[to])
        open(path, 'w').write('\n'.join(kept) + '\n')
    print(', '.join('%d faces to %s' % (n, to) for to, n in sorted(total.items())) or 'the parts have their materials')
    paint()
    rim()
    # a build that first gave the engine the shared `engine`, grey with rust, moves it on
    subprocess.check_call([sys.executable, '-I', '-B', os.path.join(SCRIPTS, 'materials.py'), '--assign',
                           'albatros-d5', 'aircraft/common/engine', 'enamel'])
    for name, shared in sorted({(m[2], m[3]) for m in MOVES + PIECES if m[3]} | {(m[3], m[4]) for m in SWATCHES}):
        subprocess.check_call([sys.executable, '-I', '-B', os.path.join(SCRIPTS, 'materials.py'), '--assign',
                               'albatros-d5', 'aircraft/albatros-d5/' + name, shared])


if __name__ == '__main__':
    main()
