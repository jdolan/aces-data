#!/usr/bin/env python3
"""
Moves the Albatros B.II's metal and wooden parts, which finishes.py gave materials of their own, onto the shared
materials (materials.py, woods.py): the engine's castings, the radiators' honeycomb, the steel fittings, the wires
in blued steel, the cowl and tank in aluminium wrapped about the nose's axis, and the struts and skid in varnished
spruce, wrapped along their length.

    shared.py

Run it after finishes.py, with Python's -I; needs numpy and Pillow. Run again it moves nothing. What it writes goes
before acleather.py's mark, as that script takes back what follows it.
"""
import glob, os, sys

HERE = os.path.dirname(os.path.abspath(__file__))
SCRIPTS = os.path.dirname(os.path.dirname(HERE))
sys.path.insert(0, SCRIPTS)
import materials, rewood

np = rewood.np
AIRCRAFT = 'albatros-b2'
SKIN = 'aircraft/albatros-b2/texture'
FOLDER = os.path.join(materials.MODELS, 'aircraft', AIRCRAFT)


def planar(name):
    """Each face laid flat on the axis it most faces, u toward the nose, at the tile's size."""
    tile = materials.FINISH[name][1]

    def uvs(q, centre):
        n = np.abs(np.cross(q[1] - q[0], q[2] - q[0]))
        i, j = [k for k in range(3) if k != int(np.argmax(n))]
        return [(a[i] / tile[0], a[j] / tile[1]) for a in q]
    return uvs


def wrapped(name):
    """Each face about the sheet's x axis: u along it, v around it, at the tile's size."""
    tile = materials.FINISH[name][1]

    def uvs(q, centre):
        phi = np.arctan2(q[:, 2] - centre[2], q[:, 1] - centre[1])
        if np.ptp(phi) > np.pi:
            phi[phi < 0] += 2 * np.pi
        radius = np.hypot(q[:, 2] - centre[2], q[:, 1] - centre[1]).mean()
        return [(x / tile[0], a * radius / tile[1]) for x, a in zip(q[:, 0], phi)]
    return uvs


def reassign(suffix, name, mapper, skip=(), only=None, pick=None):
    """The faces of the skin's alias `suffix` (or of the material whose name is `suffix`) in every OBJ onto aircraft/common/`name`."""
    source, total = ('%s_%s' % (SKIN, suffix) if '/' not in suffix else suffix), 0
    for path in sorted(glob.glob(os.path.join(FOLDER, '*.obj'))):
        if os.path.basename(path) in skip or (only and os.path.basename(path) not in only):
            continue
        body, rest = rewood.read_obj(path)
        v = np.array([[float(a) for a in l.split()[1:4]] for l in body if l.startswith('v ')])
        vts = sum(l.startswith('vt ') for l in body)
        mine, material = [], None
        for line in body:
            if line.startswith('usemtl '):
                material = line.split()[1]
            if line.startswith('f ') and material == source:
                corners = [c.split('/') for c in line.split()[1:]]
                if pick is None or pick(v[[int(c[0]) - 1 for c in corners]]):
                    mine.append(corners)
        if not mine:
            continue
        everything = np.array([v[int(c[0]) - 1] for f in mine for c in f])
        centre = (everything.min(0) + everything.max(0)) / 2
        kept, fresh, moved, material = [], [], [], None
        for line in body:
            if line.startswith('usemtl '):
                material = line.split()[1]
            if line.startswith('f ') and material == source and (pick is None or pick(v[[int(c.split('/')[0]) - 1 for c in line.split()[1:]]])):
                corners = [c.split('/') for c in line.split()[1:]]
                q = v[[int(c[0]) - 1 for c in corners]]
                for c, (u, w) in zip(corners, mapper(q, centre)):
                    fresh.append('vt %.5f %.5f' % (u, w))
                    while len(c) < 2:
                        c.append('')
                    c[1] = str(vts + len(fresh))
                moved.append('f ' + ' '.join('/'.join(c) for c in corners))
                continue
            kept.append(line)
        kept = [l for i, l in enumerate(kept)
                if not l.startswith('usemtl ') or next((x for x in kept[i + 1:] if x[:2] == 'f ' or x[:7] == 'usemtl '), '')[:2] == 'f ']
        rewood.write_obj(path, kept, rest, vts, fresh, {name if '/' in name else 'aircraft/common/' + name: moved})
        total += len(moved)
    print('%d faces to aircraft/common/%s' % (total, name))


WHEEL = (2.3687, -1.1919)      # a wheel's middle (x, up), both alike; the axle is across (z)


def on_cover(q):
    """Whether a face of the wheels is the cover's, which lies flat across the axle inside the tyre's bore."""
    n = np.cross(q[1] - q[0], q[2] - q[0])
    n = n / (np.linalg.norm(n) + 1e-12)
    c = q.mean(0)
    return abs(n[2]) > 0.8 and np.hypot(c[0] - WHEEL[0], c[1] - WHEEL[1]) < 0.245


def exhaust(q):
    """Whether a face of the engine is an exhaust stub's: the six pipes on the cylinders' right, at their heads."""
    return q[:, 2].max() < -0.055 and 0.6 < q[:, 1].min() and q[:, 1].max() < 0.72 and 2.5 < q[:, 0].min()


LEGS = 'aircraft/albatros-b2/legs'
ALLOY = 'aircraft/albatros-b2/alloy'


def crankcase(q):
    """Whether a face of the engine is its crankcase's (under the cylinders) or the camshaft housing's (over them)."""
    return q[:, 1].mean() < 0.395 or q[:, 1].mean() > 0.775


def manifold(q):
    """Whether a face of the engine is the inlet manifold's: the two pipes along the cylinders' left."""
    return q[:, 2].min() > 0.065 and 0.62 < q[:, 1].min() and q[:, 1].max() < 0.68


def carburettor(q):
    """Whether a face of the engine is a carburettor's, under the manifold."""
    return q[:, 2].min() > 0.075 and q[:, 1].max() < 0.66


def alloy():
    """The crankcase's and the radiator's own material: the shared casting's picture lighter (not so far that the camshaft's cover reads white), a dusty aluminium
    (Vienna's B.II: the side radiators' slats and tanks are pale metal), its maps the shared one's."""
    src = os.path.join(materials.MODELS, 'aircraft', 'common', 'casting.jpg')
    pale = np.clip(np.asarray(rewood.Image.open(src).convert('RGB')).astype(np.float32) * 1.6, 0, 255).astype(np.uint8)
    rewood.Image.fromarray(pale).save(os.path.join(FOLDER, 'alloy.jpg'), quality=95, subsampling=0)
    (r, sp), _ = materials.FINISH['casting']
    with open(os.path.join(FOLDER, 'alloy.mat'), 'w') as f:
        f.write('{\n\tdiffusemap %s\n\tnormalmap aircraft/common/casting_norm\n\tspecularmap aircraft/common/casting_spec\n'
                '\troughness %g\n\tspecularity %g\n}\n' % (ALLOY, r, sp))


def low(q):
    """Whether a face of the dull steel is the undercarriage's: its legs, axle and wheel covers, all under the fuselage."""
    return q[:, 1].max() < -0.15 and q[:, 0].min() > 1.5


def legs():
    """The undercarriage's own material: the shared dull steel's picture a step lighter (the Sk 1's legs and covers are
    a mid grey; the shared one is near black in the fuselage's shade), its maps the shared one's."""
    src = os.path.join(materials.MODELS, 'aircraft', 'common', 'gunsteel.jpg')
    grey = np.clip(np.asarray(rewood.Image.open(src).convert('RGB')).astype(np.float32) * 1.6, 0, 255).astype(np.uint8)
    rewood.Image.fromarray(grey).save(os.path.join(FOLDER, 'legs.jpg'), quality=95, subsampling=0)
    (r, sp), _ = materials.FINISH['gunsteel']
    with open(os.path.join(FOLDER, 'legs.mat'), 'w') as f:
        f.write('{\n\tdiffusemap %s\n\troughness %g\n\tspecularity %g\n'
                '\tnormalmap aircraft/common/gunsteel_norm\n\tspecularmap aircraft/common/gunsteel_spec\n}\n' % (LEGS, r, sp))


PIPES = 'aircraft/albatros-b2/exhaust'


def pipes():
    """The exhaust stubs' own material: the shared copper's picture gone dark and brown with heat, and plainer (Krakow's
    B.IIa has plain brown-rust pipes; the shared copper is a bright salmon, and speckled at this size), its maps the copper's."""
    src = os.path.join(materials.MODELS, 'aircraft', 'common', 'copper.jpg')
    rgb = np.asarray(rewood.Image.open(src).convert('RGB')).astype(np.float32)
    rgb = (0.3 * rgb + 0.7 * rgb.mean((0, 1))) * np.array((0.5, 0.42, 0.38), np.float32)
    rewood.Image.fromarray(np.clip(rgb, 0, 255).astype(np.uint8)).save(os.path.join(FOLDER, 'exhaust.jpg'), quality=95, subsampling=0)
    with open(os.path.join(FOLDER, 'exhaust.mat'), 'w') as f:
        f.write('{\n\tdiffusemap %s\n\troughness 0.5\n\tspecularity 1\n'
                '\tnormalmap aircraft/common/copper_norm\n\tspecularmap aircraft/common/copper_spec\n}\n' % PIPES)


def cowl():
    """The cowl's own material: the shared cast aluminium's picture, lighter and plainer (the Sk 1's nose is one pale grey
    all round; the casting's own is dark for a part in shade) and with a gentler relief, its maps the casting's."""
    src = os.path.join(materials.MODELS, 'aircraft', 'common', 'casting.jpg')
    grey = np.asarray(rewood.Image.open(src).convert('RGB')).astype(np.float32) * 1.6
    grey = np.clip(0.25 * grey + 0.75 * grey.mean((0, 1)), 0, 255).astype(np.uint8)       # paint: a quarter of the casting's mottle
    rewood.Image.fromarray(grey).save(os.path.join(FOLDER, 'cowl.jpg'), quality=95, subsampling=0)
    with open(os.path.join(FOLDER, 'cowl.mat'), 'w') as f:
        f.write('{\n\tdiffusemap aircraft/albatros-b2/cowl\n\troughness 0.1\n\tspecularity 2\n'
                '\tnormalmap aircraft/common/casting_norm\n\tspecularmap aircraft/common/casting_spec\n}\n')


def short_thin(p, across=0.08):
    """rewood's test of a strut, but for a piece over 6 cm long that is twice as long as it is across."""
    extent = rewood.lengths(p)[2]
    return extent[0] > 0.06 and extent[1] < across and extent[0] > 2 * extent[1]


def reddish(skin, uv):
    """The struts' paint on the source's sheet is a red, not a wood's colour: all of it is the wood to replace."""
    return np.ones(len(uv), bool)


def main():
    if sys.argv[1:] == ['mat']:         # acsurfaces.py rewrites the .mat at roughness 0: put the cowl's back, last
        legs()
        pipes()
        alloy()
        return cowl()
    COWL = 'aircraft/albatros-b2/cowl'
    for part, name, mapper in [('engine', 'enamel', planar('enamel')), ('aircraft/common/engine', 'enamel', planar('enamel')),
                               ('radiator', ALLOY, planar('casting')), ('aircraft/common/radiator', ALLOY, planar('casting')),
                               ('fittings', 'gunsteel', planar('gunsteel')), ('wires', 'gunsteel', planar('gunsteel')),
                               ('cowl', COWL, wrapped('casting')), ('aircraft/common/aluminium', COWL, wrapped('casting')),
                               ('aircraft/common/casting', COWL, wrapped('casting'))]:       # the cowl, as it was once on these
        reassign(part, name, mapper)
    # the exhaust stubs in heated copper-brown, as Krakow's B.IIa has them, not the engine's black
    reassign('aircraft/common/enamel', PIPES, planar('copper'), only=('albatros-b2.obj',), pick=exhaust)
    reassign('aircraft/common/copper', PIPES, planar('copper'), only=('albatros-b2.obj',), pick=exhaust)     # as they were once
    # the engine by part: black enamel cylinders, a dusty aluminium crankcase and camshaft housing, a copper inlet
    # manifold, brass carburettors
    reassign('aircraft/common/enamel', ALLOY, planar('casting'), only=('albatros-b2.obj',), pick=crankcase)
    reassign('aircraft/common/enamel', 'copper', planar('copper'), only=('albatros-b2.obj',), pick=manifold)
    reassign('aircraft/common/enamel', 'brass', planar('brass'), only=('albatros-b2.obj',), pick=carburettor)
    alloy()
    pipes()
    cowl()
    # the wheels: the covers plain painted grey steel, the tyres black rubber (Malmen's Sk 1: dark grey covers, black tyres)
    reassign('wheel', 'gunsteel', planar('gunsteel'), only=('wheels.obj',), pick=on_cover)
    reassign('wheel', 'rubber', planar('rubber'), only=('wheels.obj',))
    # the legs, the axle fairing and the hub are dull steel, painted or blued, not polished: it glitters in the sun
    reassign('aircraft/common/steel', 'gunsteel', planar('gunsteel'))
    # the undercarriage a step lighter than the shared steel
    reassign('aircraft/common/gunsteel', LEGS, planar('gunsteel'), pick=low)
    legs()
    rewood.RECIPES[AIRCRAFT] = [dict(material=SKIN + '_wood', to='aircraft/common/spruce', wood='spruce', struts=True)]
    rewood.wood_at = reddish
    rewood.long_thin = short_thin        # the V struts' red feet and the small stays, which rewood's 25 cm leaves red
    opened = rewood.Image.open
    # the faces' material is an alias of the skin, which has no picture of its own: read the skin's
    rewood.Image.open = lambda path, *a: opened(path.replace('texture_wood', 'texture'), *a)
    sys.argv[1:] = [AIRCRAFT]
    rewood.main()


if __name__ == '__main__':
    main()
