#!/usr/bin/env python3
"""
The Fokker D.VIII's parts that are not cloth, plywood or the cowl, off the `fuselage` skin: finishes.py

Its conversion packed each class of part into a band of rows of the `fuselage` atlas (src/aces/aircraft/
fokker-d8/atlas.json), so a face's part is read from the band its texture coordinates lie in:

    strut      the steel tube of the cabane and the undercarriage, to `tube`, an even coat of the olive paint
    tyre       to the shared rubber
    fittings   horns, steps, cables and turnbuckles, to the shared cast metal, which reads as grey steel

The rotary engine and the propeller's boss plate wore `iron` and `alloy`, each one flat colour, the plate near
white: both go to the shared cast metal too, and their own files go.

The tail skid, flat orange on the shared spruce, takes ash of its own in the propeller's honey.

finishes.py --guns, run after acborrow.py has set the Spandaus, gives their bodies gun steel of this aircraft's own.

The cockpit's tube frame, sky blue in the borrowed Dr.I's cockpit, is painted the tubes' dark grey-green.

What is left on the skin is the cowl, the decking, the axle's wing, the wheel covers and the cockpit's lining.
Each moved face is mapped across itself at its tile's size, as materials.py --assign does. Run again it moves
nothing.

It also paints the propeller afresh, by each texel's place on the blade, with acpainters.py's painter: plies
through the blade's depth, dark walnut and ash, and a steel plate on the boss. The conversion's had its plies
across each of the many small charts the blades are cut into, which read as a zebra's stripes. Run with Python's -I; needs numpy, scipy and Pillow.
"""
import glob, importlib.util, json, os, sys
import numpy as np
from PIL import Image
from scipy import ndimage

HERE = os.path.dirname(os.path.abspath(__file__))
SCRIPTS = os.path.dirname(os.path.dirname(HERE))
sys.path.insert(0, SCRIPTS)
import acgunmetal, materials, rewood

AIRCRAFT = 'fokker-d8'
ROOT = os.path.abspath(os.path.join(SCRIPTS, '..', '..'))
FOLDER = os.path.join(ROOT, 'target', 'aces', 'models', 'aircraft', AIRCRAFT)
ATLAS = json.load(open(os.path.join(ROOT, 'src', 'aces', 'aircraft', AIRCRAFT, 'atlas.json')))['fuselage']
SKIN = 'aircraft/%s/fuselage' % AIRCRAFT
SIZE = 2048

# band: the material its faces go to, and the metres one repeat of that material's picture covers
TUBE = 'aircraft/%s/tube' % AIRCRAFT
MOVES = {
    'strut': (TUBE, (0.25, 0.25)),
    'tyre': ('materials/rubber', materials.FINISH['rubber'][1]),
    'fittings': ('materials/casting', materials.FINISH['casting'][1]),
}
# The tubes' paint: a dark grey-green coat on steel tube, satin, as the cabane and undercarriage of the fuselage
# at Trento are (photos/fokker-d8/trento-nose-propeller-undercarriage.jpg), not the cowl's olive, which the
# conversion gave them and which the sun turned yellow.
OLIVE = (56, 63, 54)
FINISH = dict(roughness=1, hardness=1.5, specularity=3)
# The propeller's roughness, and the hardness and specularity that Jay saved for it.
PROPELLER = (1.0, 1.0, 3.25)
# the conversion's materials of one colour, which the shared cast metal replaces
FLAT = ('iron', 'alloy')


PLIES = 0.07
WOODS = ((72.0, 39.0, 15.0), (78.0, 43.0, 17.0))    # the plies as first painted, before the honey below
SKID = ((17.0, 16.0, 15.0), (13.0, 13.0, 13.0))     # the tail skid's grain as first painted
HONEY = (122.0, 87.0, 48.0)             # the propeller's wood, its mean: Trento's and Old Rhinebeck's


def paint():
    """The tube's paint and its maps: an even coat, faintly clouded, no relief, a satin sheen. No grain: on a
    rod a texel's width of noise sparkles, and a streak reads as wood."""
    rng = np.random.default_rng(8)
    size = 256
    cloud = ndimage.gaussian_filter(rng.standard_normal((size, size)), 14, mode='wrap')
    cloud /= np.abs(cloud).max()
    rgb = np.clip(np.array(OLIVE)[None, None] * (1 + 0.06 * cloud[..., None]), 0, 255)
    base = os.path.join(FOLDER, 'tube')
    Image.fromarray(np.round(rgb).astype(np.uint8), 'RGB').save(base + '.jpg', quality=92)
    flat = np.zeros((size, size, 3), np.uint8)
    flat[:] = (128, 128, 255)
    Image.fromarray(flat, 'RGB').save(base + '_norm.jpg', quality=92)
    spec = np.zeros((size, size, 4), np.uint8)
    spec[..., :3] = np.round(92 + 10 * cloud)[..., None]
    spec[..., 3] = 150
    Image.fromarray(spec, 'RGBA').save(base + '_spec.png')
    with open(base + '.mat', 'w') as f:
        f.write('{\n\tdiffusemap %s\n\troughness %g\n\thardness %g\n\tspecularity %g\n\tnormalmap %s_norm\n'
                '\tspecularmap %s_spec\n}\n' % (TUBE, FINISH['roughness'], FINISH['hardness'],
                                                 FINISH['specularity'], TUBE, TUBE))


def propeller():
    """The propeller's picture and maps, by the shared painter, on this aircraft's own files."""
    painters = shared_painters()
    painters.PLY = 0.017                             # finer plies: at 0.03 seven broad stripes read as a zebra's
    painters.FINISH = dict(painters.FINISH, propeller=PROPELLER)
    painters.propeller([os.path.join(FOLDER, 'propeller.obj'), os.path.join(FOLDER, 'propeller-hub.obj')], WOODS)
    # The wood lighter and more golden than walnut: the propeller at Trento and Old Rhinebeck's are
    # honey-coloured, varnished (photos/fokker-d8/trento-nose-propeller-undercarriage.jpg). The steel plates keep
    # their colour: they are the texels that are grey.
    file = os.path.join(FOLDER, 'propeller.jpg')
    rgb = np.asarray(Image.open(file).convert('RGB')).astype(np.float32)
    wood = (rgb[..., 0] > rgb[..., 2] * 1.35)[..., None]
    # and its plies nearer one another in tone, half their contrast: seven stripes of walnut and ash read as a zebra's
    light = rgb.sum(-1, keepdims=True)
    # To a set colour and a set contrast between its plies, whatever WOODS give: honey-brown, the
    # plies 7% apart. Lightened by a factor it came out bright orange, as plastic; evened by a power, without plies.
    lum = light[..., 0]
    z = np.clip((lum - lum[wood[..., 0]].mean()) / max(lum[wood[..., 0]].std(), 1e-3), -2, 2)
    tone = np.array(HONEY, np.float32) * (1 + PLIES * z)[..., None]
    # The shared painter draws a steel boss plate on the wood, by place. This propeller has its plate, modelled, and
    # the painted one showed round it as a ragged black edge: all of the picture is wood, and shines as wood.
    rgb = np.where(wood, tone, np.array(HONEY, np.float32))
    shine = os.path.join(FOLDER, 'propeller_spec.png')
    gloss = np.asarray(Image.open(shine)).copy()
    gloss[~wood[..., 0]] = np.median(gloss[wood[..., 0]], 0).astype(gloss.dtype)
    Image.fromarray(gloss).save(shine)
    Image.fromarray(np.clip(rgb, 0, 255).round().astype(np.uint8), 'RGB').save(file, quality=92)
    # No relief: the blades' charts are slivers, across which the grain's slopes broke the varnish's highlight
    # into pale flecks along each blade.
    flat = np.zeros((16, 16, 3), np.uint8)
    flat[:] = (128, 128, 255)
    size = Image.open(os.path.join(FOLDER, 'propeller.jpg')).size
    Image.fromarray(flat, 'RGB').resize(size).save(os.path.join(FOLDER, 'propeller_norm.jpg'), quality=92)


def shared_painters():
    """acpainters.py, a copy of its own, set to write this aircraft's files."""
    spec = importlib.util.spec_from_file_location('acpainters', os.path.join(HERE, '..', '..', 'acpainters.py'))
    painters = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(painters)
    painters.FOLDER, painters.M = FOLDER, 'aircraft/%s/' % AIRCRAFT
    return painters


def skid():
    """The tail skid, which wore the shared spruce and read as flat orange: ash of its own, varnished, the
    propeller's honey, its grain along it. It is painted near black, for the grain, then coloured as wood."""
    painters = shared_painters()
    painters.FINISH = dict(painters.FINISH, skid=(1.0, 1.0, 2.5))
    painters.skid(SKID)
    file = os.path.join(FOLDER, 'skid.jpg')
    rgb = np.asarray(Image.open(file).convert('RGB')).astype(np.float32) * np.array((4.3, 3.2, 1.9), np.float32)
    Image.fromarray(np.clip(rgb, 0, 255).round().astype(np.uint8), 'RGB').save(file, quality=92)
    to = 'aircraft/%s/skid' % AIRCRAFT
    for path in sorted(glob.glob(os.path.join(FOLDER, '*.obj'))):
        body, rest = rewood.read_obj(path)
        v = np.array([[float(a) for a in s.split()[1:4]] for s in body + rest if s.startswith('v ')])
        vts = sum(s.startswith('vt ') for s in body)
        kept, fresh, new, material = [], [], [], None
        for line in body:
            if line.startswith('usemtl '):
                material = line.split()[1]
            if line.startswith('f ') and material == 'woods/spruce':
                corners = [c.split('/') for c in line.split()[1:]]
                for c, at in zip(corners, painters.box(v[[int(c[0]) - 1 for c in corners]], (0.4, 0.4))):
                    fresh.append('vt %.5f %.5f' % tuple(at))
                    c[1] = str(vts + len(fresh))
                new.append('f ' + ' '.join('/'.join(c) for c in corners))
                continue
            kept.append(line)
        if new:
            kept = [s for i, s in enumerate(kept) if not (s.startswith('usemtl ') and materials.emptied(kept, i))]
            rewood.write_obj(path, kept, rest, vts, fresh, {to: new})
            print('%s: %d faces of the skid' % (os.path.basename(path), len(new)))


def guns():
    """The Spandaus' bodies, which acborrow.py sets here wearing the Albatros D.III's flat picture of them, a
    black without shape: to gun steel of this aircraft's own, as acgunmetal.py draws it, mapped across each
    face, so that the breech takes the light. The steel is near neutral: blued steel drawn blue reads navy in
    shade. The jackets, with their holes, keep the D.III's material. finishes.py --guns, after acborrow.py."""
    acgunmetal.STEEL, acgunmetal.SHINE = (36.0, 38.0, 42.0), (74.0, 77.0, 83.0)
    to = 'aircraft/%s/gunsteel' % AIRCRAFT
    acgunmetal.textures(FOLDER, to)
    for path in sorted(glob.glob(os.path.join(FOLDER, '*.obj'))):
        body, rest = rewood.read_obj(path)
        v = np.array([[float(a) for a in s.split()[1:4]] for s in body + rest if s.startswith('v ')])
        vts = sum(s.startswith('vt ') for s in body)
        kept, fresh, new, material = [], [], [], None
        for line in body:
            if line.startswith('usemtl '):
                material = line.split()[1]
            if line.startswith('f ') and material == 'aircraft/albatros-d3/spandau':
                corners = [c.split('/') for c in line.split()[1:]]
                q = v[[int(c[0]) - 1 for c in corners]]
                across = np.abs(np.cross(q[1] - q[0], q[2] - q[0]))
                a, b = [i for i in range(3) if i != int(np.argmax(across))]
                for c, one in zip(corners, q):
                    fresh.append('vt %.5f %.5f' % (one[a] / acgunmetal.TILE, one[b] / acgunmetal.TILE))
                    c[1] = str(vts + len(fresh))
                new.append('f ' + ' '.join('/'.join(c) for c in corners))
                continue
            kept.append(line)
        if new:
            kept = [s for i, s in enumerate(kept) if not (s.startswith('usemtl ') and materials.emptied(kept, i))]
            rewood.write_obj(path, kept, rest, vts, fresh, {to: new})
            print('%s: %d faces of the guns' % (os.path.basename(path), len(new)))


def bulkhead():
    """The cockpit's forward wall and the sheet about the instruments, bare brushed alloy that read as white
    walls from the seat (jdolan/quetoo#1342): dulled to a grey-green paint, its brushing kept. To a set
    brightness, so that a second run leaves it."""
    file = os.path.join(FOLDER, 'brushed_alloy.jpg')
    rgb = np.asarray(Image.open(file).convert('RGB')).astype(np.float32)
    grey = rgb.mean(-1, keepdims=True)
    if abs(grey.mean() - 84) < 2:
        return
    rgb = grey / grey.mean() * np.array((82.0, 88.0, 80.0), np.float32)
    Image.fromarray(np.clip(rgb, 0, 255).round().astype(np.uint8), 'RGB').save(file, quality=92)


def bolts():
    """The boss plate's ten bolt heads, which wore the propeller's picture, steel by place in it: to the shared
    casting, as the plate they hold, now that all of that picture is wood."""
    path = os.path.join(FOLDER, 'propeller-hub.obj')
    body, rest = rewood.read_obj(path)
    v = np.array([[float(a) for a in s.split()[1:4]] for s in body + rest if s.startswith('v ')])
    vts = sum(s.startswith('vt ') for s in body)
    kept, fresh, new, material = [], [], [], None
    for line in body:
        if line.startswith('usemtl '):
            material = line.split()[1]
        if line.startswith('f ') and material == 'aircraft/%s/propeller' % AIRCRAFT:
            corners = [c.split('/') for c in line.split()[1:]]
            q = v[[int(c[0]) - 1 for c in corners]]
            across = np.abs(np.cross(q[1] - q[0], q[2] - q[0]))
            a, b = [i for i in range(3) if i != int(np.argmax(across))]
            for c, one in zip(corners, q):
                fresh.append('vt %.5f %.5f' % (one[a] / 0.25, one[b] / 0.25))
                c[1] = str(vts + len(fresh))
            new.append('f ' + ' '.join('/'.join(c) for c in corners))
            continue
        kept.append(line)
    if new:
        kept = [s for i, s in enumerate(kept) if not (s.startswith('usemtl ') and materials.emptied(kept, i))]
        rewood.write_obj(path, kept, rest, vts, fresh, {'materials/casting': new})
        print('propeller-hub.obj: %d faces of the bolts' % len(new))


def frame():
    """The cockpit's steel tube frame in the cabane's dark grey-green, as the fuselage at Trento has it
    (photos/fokker-d8/trento-cockpit-interior.jpg): the Dr.I's cockpit, which the conversion borrows, has it sky
    blue. The picture keeps its own light and dark."""
    file = os.path.join(FOLDER, 'dirtmap_99cce6.jpg')
    rgb = np.asarray(Image.open(os.path.join(FOLDER, 'dirtmap.jpg')).convert('RGB')).astype(np.float32)
    light = rgb.mean(-1, keepdims=True)
    rgb = np.array(OLIVE, np.float32) * (0.6 + 0.4 * light / max(float(light.mean()), 1.0))
    Image.fromarray(np.clip(rgb, 0, 255).round().astype(np.uint8), 'RGB').save(file, quality=92)


def band(uv):
    """The atlas's band that a face's texture coordinates lie in."""
    y = (1 - uv[:, 1].mean()) * SIZE
    for cls, (x0, y0, x1, y1) in ATLAS.items():
        if y0 <= y < y1:
            return cls
    return None


def move(path):
    body, rest = rewood.read_obj(path)
    v = np.array([[float(a) for a in s.split()[1:4]] for s in body + rest if s.startswith('v ')])
    vt = np.array([[float(a) for a in s.split()[1:3]] for s in body + rest if s.startswith('vt ')])
    vts = sum(s.startswith('vt ') for s in body)
    kept, fresh, new, material = [], [], {}, None
    for line in body:
        if line.startswith('usemtl '):
            material = line.split()[1]
        if line.startswith('f ') and material == SKIN:
            corners = [c.split('/') for c in line.split()[1:]]
            to = MOVES.get(band(vt[[int(c[1]) - 1 for c in corners]]))
            if to:
                p = v[[int(c[0]) - 1 for c in corners]]
                n = np.abs(np.cross(p[1] - p[0], p[2] - p[0]))
                i, j = [k for k in range(3) if k != int(np.argmax(n))]
                for c, q in zip(corners, p):
                    fresh.append('vt %.5f %.5f' % (q[i] / to[1][0], q[j] / to[1][1]))
                    c[1] = str(vts + len(fresh))
                new.setdefault(to[0], []).append('f ' + ' '.join('/'.join(c) for c in corners))
                continue
        kept.append(line)
    if not fresh:
        return 0
    kept = [s for i, s in enumerate(kept) if not (s.startswith('usemtl ') and materials.emptied(kept, i))]
    rewood.write_obj(path, kept, rest, vts, fresh, new)
    return sum(len(f) for f in new.values())


def main():
    if sys.argv[1:] == ['--guns']:
        return guns()
    paint()
    propeller()
    bolts()
    frame()
    bulkhead()
    skid()
    for path in sorted(glob.glob(os.path.join(FOLDER, '*.obj'))):
        n = move(path)
        if n:
            print('%s: %d faces off the skin' % (os.path.basename(path), n))
    for name in FLAT:
        materials.assign(AIRCRAFT, 'aircraft/%s/%s' % (AIRCRAFT, name), 'casting')
        for file in glob.glob(os.path.join(FOLDER, name + '.*')) + glob.glob(os.path.join(FOLDER, name + '_*')):
            os.remove(file)


if __name__ == '__main__':
    main()
