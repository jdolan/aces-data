#!/usr/bin/env python3
"""
Gives the parts of the Albatros D.I that are neither plywood nor linen materials of their own, in the shipped OBJs.
They all wore the two skins: the exhaust manifold a strip of wood grain, the interplane struts a flat black, the tyres
a mottled green, the engine's rocker boxes near white.

    finishes.py

    the exhaust manifold                      a dark rust brown of its own (exhaust.mat), matt and plain: the shared
                                              casting's mottle read as concrete on its square pipes
    the bracing and undercarriage wires       the shared gunsteel
    the tyres                                 the shared rubber
    the engine: its pale rocker boxes         the shared casting; the rest, the shared black enamel
    interplane, centre-section and            a grey-green paint of its own (greygreen.mat and its maps, made here),
    undercarriage struts, and the axle        the colour that the skin paints the cowl and the undercarriage

Which part a face is of is read from the source model, by the texture coordinates of the face's corners, as the
S.E.5a's finishes.py does. A wheel's tyre is what lies outside its cover on the sheet. Run with Python's -I; needs
numpy, scipy and Pillow, and the sources (ACES_SOURCES). Run it before acsurfaces.py; run it again and nothing moves,
and the maps are written the same.
"""
import collections, glob, os, sys
import numpy as np
from PIL import Image

HERE = os.path.dirname(os.path.abspath(__file__))
SCRIPTS = os.path.dirname(os.path.dirname(HERE))
sys.path[:0] = [SCRIPTS, os.path.join(SCRIPTS, 'surfaces')]
import acsurfaces, materials
from acmaps import noise, write_material

AIRCRAFT = 'albatros-d1'
PREFIX = 'aircraft/%s/' % AIRCRAFT
FOLDER = os.path.abspath(os.path.join(SCRIPTS, '..', '..', 'target', 'aces', 'models', 'aircraft', AIRCRAFT))
SRC = os.path.abspath(os.path.join(SCRIPTS, '..', '..', 'src', 'aces', 'aircraft', AIRCRAFT))
# each skin's sheet, and its source parts' materials here; a name in SHARED goes on to the shared material
SHEETS = {
    'albd2_f': ('albd2_F.png', {
        'Pipe': 'exhaust', 'wingcables': 'wires', 'LG-rigging': 'wires', 'engineVis': 'engine',
        'cabanes': 'greygreen', 'WheelStruts': 'greygreen', 'axle': 'greygreen', 'wheelaxle': 'greygreen',
        'leftwheel': 'tyres', 'rightwheel': 'tyres'}),
    'albd2_w': ('albd2_W.png', {'ULSpar': 'greygreen', 'URSpar': 'greygreen'}),
}
SHARED = {'wires': 'gunsteel', 'tyres': 'rubber', 'boxes': 'casting', 'engine': 'enamel'}
# the wheels' covers on the sheet, in texels of 2048 from its top left: a tyre's face reaches outside one
COVERS, COVER = ((136, 371), (398, 371)), 100
PALE = 120          # an engine part whose picture is paler than this is a rocker box, bare cast aluminium
# the skin's own paint on the cowl and the undercarriage, darkened: in the game's sun a mid grey reads white
GREYGREEN = (84, 92, 76)
# the exhaust: steel tube scorched dark, blue-grey with a little brown scale, matt, as the flying D.II's manifold is
# (photos/albatros-d1, tval-d2-zk-jnb-cavit-51008317136.jpg). A rust brown read as a block of wood beside the plywood.
RUST = (34, 30, 29)


def paint(name, rgb, shine, gloss, finish):
    """A painted material of the aircraft's own and its maps: an even coat, faintly clouded, with no relief."""
    shape = (256, 256)
    broad, fine = noise(shape, 14, 1916), noise(shape, 2.5, 1917)
    tone = 1 + 0.05 * broad + 0.015 * fine
    write_material(FOLDER, PREFIX, name, np.array(rgb, float)[None, None] * tone[..., None],
                   np.zeros(shape), np.dstack((shine * (1 + 0.08 * broad),) * 3), gloss + 6 * broad, finish)
    with open(os.path.join(FOLDER, name + '.mat'), 'w') as f:
        f.write('{\n\tdiffusemap %s%s\n\troughness %g\n\thardness %g\n\tspecularity %g\n'
                '\tnormalmap %s%s_norm\n\tspecularmap %s%s_spec\n}\n' % ((PREFIX, name) + finish + (PREFIX, name) * 2))


def texel(u, v):
    return int(round((u % 1) * 2048)), int(round((v % 1) * 2048))


def parts_at(recipe, sheet):
    """The source's parts that have a corner at each texture coordinate, to a texel of 2048."""
    at = collections.defaultdict(set)
    for path, tris in acsurfaces.source_objects(recipe, sheet).items():
        for tri in tris:
            for u, v in tri:
                at[texel(u, v)].add(path.split('/')[-1])
    return at


def part_of(at, uv, wanted):
    """The one wanted part that every corner of a face belongs to, or None."""
    found = []
    for u, v in uv:
        x, y = texel(u, v)
        here = set()
        for dx, dy in ((0, 0), (1, 0), (-1, 0), (0, 1), (0, -1)):
            here |= at.get((x + dx, y + dy), set())
        found.append(here)
    both = (set.intersection(*found) if found else set()) & wanted
    if both == {'leftwheel', 'rightwheel'}:
        return 'leftwheel'
    return next(iter(both)) if len(both) == 1 else None


def pieces(faces):
    """Faces, each a tuple of vertex indices, as parts: those that share corners."""
    parent = {}

    def find(a):
        while parent.setdefault(a, a) != a:
            parent[a] = parent[parent[a]]
            a = parent[a]
        return a
    for f in faces:
        for a in f[1:]:
            parent[find(a)] = find(f[0])
    return [find(f[0]) for f in faces]


def scorch(name, rgb, shine, gloss, finish):
    """The exhaust's own material: steel tube burnt rust brown, mottled with scale and darker soot, and pitted, where
    paint() gave an even coat that read as a painted block."""
    shape = (512, 512)
    broad, scale, fine = noise(shape, 30, 1916), noise(shape, 7, 1917), noise(shape, 1.6, 1918)
    soot = np.clip(noise(shape, 18, 1919), 0.3, None) - 0.3
    tone = 1 + 0.05 * broad + 0.03 * scale + 0.02 * fine - 0.12 * soot
    # the scale a little browner: at (0.22, 0.06, -0.08) a round pipe read as cork bark
    tint = 1 + np.clip(scale, 0, None)[..., None] * np.array((0.07, 0.02, -0.03))
    write_material(FOLDER, PREFIX, name, np.array(rgb, float)[None, None] * tone[..., None] * tint,
                   0.12 * fine + 0.1 * scale, np.dstack((shine * (1 + 0.08 * scale - 0.15 * soot),) * 3),
                   gloss + 10 * scale, finish)
    with open(os.path.join(FOLDER, name + '.mat'), 'w') as f:
        f.write('{\n\tdiffusemap %s%s\n\troughness %g\n\thardness %g\n\tspecularity %g\n'
                '\tnormalmap %s%s_norm\n\tspecularmap %s%s_spec\n}\n' % ((PREFIX, name) + finish + (PREFIX, name) * 2))


def main():
    recipe = acsurfaces.load_recipe(os.path.join(SCRIPTS, 'surfaces', AIRCRAFT + '.py'))
    recipe.DROPS = []           # the recipe drops the very parts that are looked for here
    at = {PREFIX + skin: (parts_at(recipe, sheet), names) for skin, (sheet, names) in SHEETS.items()}
    grey = np.asarray(Image.open(os.path.join(SRC, 'albd2_f.jpg')).convert('L').resize((2048, 2048)), float)
    total = collections.Counter()
    for path in sorted(glob.glob(os.path.join(FOLDER, '*.obj'))):
        lines = open(path).read().split('\n')
        vt = [[float(a) for a in l.split()[1:3]] for l in lines if l.startswith('vt ')]
        kept, moved, engine, material = [], collections.defaultdict(list), [], None
        for line in lines:
            if line.startswith('usemtl '):
                material = line.split()[1]
            if line.startswith('f ') and material in at:
                parts, names = at[material]
                corners = [c.split('/') for c in line.split()[1:]]
                uv = np.array([vt[int(c[1]) - 1] for c in corners])
                name = names.get(part_of(parts, uv, set(names)))
                if name == 'tyres':
                    x, y = (uv[:, 0] % 1) * 2048, (1 - uv[:, 1] % 1) * 2048
                    r = np.min([np.hypot(x - cx, y - cy) for cx, cy in COVERS], axis=0)
                    name = 'tyres' if r.max() > COVER else None
                if name == 'engine' and os.path.basename(path) != AIRCRAFT + '.obj':
                    name = None     # the engine's picture repeats across the sheet, onto the fin's texels: the
                                    # engine itself is all in the airframe's file
                if name == 'engine':
                    x, y = (uv.mean(0)[0] % 1) * 2048, (1 - uv.mean(0)[1] % 1) * 2048
                    engine.append((line, tuple(int(c[0]) for c in corners), grey[int(y) % 2048, int(x) % 2048]))
                    continue
                if name:
                    moved[name].append(line)
                    continue
            kept.append(line)
        if engine:
            piece = pieces([f for _, f, _ in engine])
            tone = collections.defaultdict(list)
            for (_, _, g), p in zip(engine, piece):
                tone[p].append(g)
            for (line, _, _), p in zip(engine, piece):
                moved['boxes' if np.mean(tone[p]) > PALE else 'engine'].append(line)
        if not moved:
            continue
        kept = [l for i, l in enumerate(kept) if not (l.startswith('usemtl ') and materials.emptied(kept, i))]
        while kept and not kept[-1]:
            kept.pop()
        for name in sorted(moved):
            kept += ['usemtl %s%s' % (PREFIX, name)] + moved[name]
            total[name] += len(moved[name])
        open(path, 'w').write('\n'.join(kept) + '\n')
    print(', '.join('%d faces to %s' % (n, name) for name, n in sorted(total.items())) or 'the parts have their materials')
    paint('greygreen', GREYGREEN, 80, 150, (1, 1.5, 3))       # a satin sheen
    scorch('exhaust', RUST, 30, 80, (1, 1, 1.5))            # matt, pitted, a dull steel's sheen
    for name, shared in sorted(SHARED.items()):
        materials.assign(AIRCRAFT, PREFIX + name, shared)


if __name__ == '__main__':
    main()
