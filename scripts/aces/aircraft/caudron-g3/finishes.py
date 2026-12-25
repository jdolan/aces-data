#!/usr/bin/env python3
"""
Gives the Caudrons' metal cowls a material of their own, `aircraft/<name>/cowl`, in the shipped OBJs: the G.3's
engine cowl and the G.4's two engine nacelles, which wore a few texels of the airframe's skin, stretched over
their tops.

    finishes.py [caudron-g3 | caudron-g4]

Which part a face is of is read from the source model, by the texture coordinates of the face's corners, as the
S.E.5a's finishes.py reads them. Each face is then mapped flat, across the way it looks, at the tile's size, as
`materials.py --assign` maps one, so that nothing is stretched.

The material is a sheet of aluminium drawn here, with the finish of the shared aluminium (materials.py), which
is the Camel's as Jay approved it: its colour, shine and .mat values are that one's. Its relief is not: the
shared tile's brushing is two texels wide and steep, and over a part as large as the G.4's nacelles it reads as
hatching from every distance. This one has broad clouding, a faint streak in its colour alone, and no fine grain.

The bracing wires go onto the shared blued steel (materials.py's gunsteel): they wore the skin's swatch of
orange wood, as the struts did, and glinted brown along their length. A wire is a piece of the skin whose
faces are all under 8 mm across.

Run with Python's -I; needs numpy, scipy and Pillow, and the sources (ACES_SOURCES). Run it again and nothing moves.
"""
import collections, glob, os, sys
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
SCRIPTS = os.path.dirname(os.path.dirname(HERE))
sys.path[:0] = [SCRIPTS, os.path.join(SCRIPTS, 'surfaces')]
import acsurfaces, materials, rewood
from acmaps import noise, write_material
from acleather import MARK

# the source parts that are the cowls. The propellers' bosses (bol) are metal by the recipe's rules, but are
# painted as laminated wood under a steel plate, and keep the skin.
PARTS = {'caudron-g3': ('capot', 'trous'), 'caudron-g4': ('caches', 'caches2', 'trous')}


def texel(u, v):
    return int(round((u % 1) * 2048)), int(round((v % 1) * 2048))


def parts_at(name):
    """The source's parts that have a corner at each texture coordinate, to a texel of 2048."""
    recipe = acsurfaces.load_recipe(os.path.join(SCRIPTS, 'surfaces', name + '.py'))
    at = collections.defaultdict(set)
    for path, tris in acsurfaces.source_objects(recipe, 'texture.png').items():
        for tri in tris:
            for u, v in tri:
                at[texel(u, v)].add(path.split('/')[-1])
    return at


def part_of(at, uv):
    """The one part that every corner of a face belongs to, or None."""
    found = []
    for u, v in uv:
        x, y = texel(u, v)
        here = at.get((x, y)) or at.get((x + 1, y)) or at.get((x - 1, y)) or at.get((x, y + 1)) or at.get((x, y - 1))
        found.append(here or set())
    both = set.intersection(*found) if found else set()
    return next(iter(both)) if len(both) == 1 else None


TILE = 0.5          # metres that the cowl's picture covers, each way


def sheet(folder, name):
    """The cowl's material: aluminium sheet, at the shared aluminium's colour, shine and finish. It has no relief:
    each face is mapped across the way it looks, so any slope turns from face to face and flecks the highlight."""
    shape = (256, 256)
    broad, cloud, streak = noise(shape, 24, 1915), noise(shape, 9, 1916), noise(shape, (3, 40), 1917)
    tone = 1 + 0.03 * broad + 0.015 * cloud + 0.012 * streak
    colour = np.array((91.0, 95.0, 98.0))[None, None] * tone[..., None]
    shine = np.dstack((140 * (1 + 0.04 * broad + 0.02 * streak),) * 3)
    write_material(folder, 'aircraft/%s/' % name, 'cowl', colour, 0.0 * cloud, shine,
                   206 + 4 * broad, materials.FINISH['aluminium'][0])


WIRE = 0.008        # metres: a wire's faces are narrower than this
STEEL = 'materials/gunsteel'


def flat(p, tile=(TILE, TILE)):
    """A face's texture coordinates, across the way it looks: x, the nose's way, comes first."""
    n = np.abs(np.cross(p[1] - p[0], p[2] - p[0]))
    i, j = [k for k in range(3) if k != int(np.argmax(n))]
    return [(q[i] / tile[0], q[j] / tile[1]) for q in p]


def wires(faces, v):
    """The faces, by index, of the pieces that are wires: every face of one is narrow."""
    def narrow(corners):
        p = v[[int(c[0]) - 1 for c in corners]]
        sides = [np.linalg.norm(p[k] - p[k - 1]) for k in range(len(p))]
        area = np.linalg.norm(np.cross(p[1] - p[0], p[2] - p[0]))
        return area / max(max(sides), 1e-9) < WIRE
    found = set()
    for piece in rewood.pieces([['/'.join(c) for c in f] for f in faces], v):
        if all(narrow(faces[i]) for i in piece):
            found.update(piece)
    return found


def main():
    name = sys.argv[1] if len(sys.argv) > 1 else 'caudron-g3'
    folder = os.path.join(SCRIPTS, '..', '..', 'target', 'aces', 'models', 'aircraft', name)
    skin, metal = 'aircraft/%s/texture' % name, 'aircraft/%s/cowl' % name
    sheet(folder, name)
    at = parts_at(name)
    total = wired = 0
    for path in sorted(glob.glob(os.path.join(folder, '*.obj'))):
        lines = open(path).read().split('\n')
        v = np.array([[float(a) for a in l.split()[1:4]] for l in lines if l.startswith('v ')])
        vt = [[float(a) for a in l.split()[1:3]] for l in lines if l.startswith('vt ')]
        kept, found, rest, material = [], [], [], None
        for line in lines:
            if line.startswith('usemtl '):
                material = line.split()[1]
            if line.startswith('f ') and material == skin:
                corners = [c.split('/') for c in line.split()[1:]]
                if part_of(at, [vt[int(c[1]) - 1] for c in corners]) in PARTS[name]:
                    found.append(corners)
                else:
                    rest.append((len(kept), corners))
                    kept.append(line)
                continue
            kept.append(line)
        wire = wires([corners for _, corners in rest], v) if rest else set()
        if not found and not wire:
            continue
        mapped, moved, steel = [], [], []
        for corners in found:
            for c, uv in zip(corners, flat(v[[int(c[0]) - 1 for c in corners]])):
                mapped.append('vt %.5f %.5f' % uv)
                c[1] = str(len(vt) + len(mapped))
            moved.append('f ' + ' '.join('/'.join(c) for c in corners))
        gone = set()
        for i in sorted(wire):
            at_line, corners = rest[i]
            for c, uv in zip(corners, flat(v[[int(c[0]) - 1 for c in corners]], materials.FINISH['gunsteel'][1])):
                mapped.append('vt %.5f %.5f' % uv)
                c[1] = str(len(vt) + len(mapped))
            steel.append('f ' + ' '.join('/'.join(c) for c in corners))
            gone.add(at_line)
        kept = [l for i, l in enumerate(kept) if i not in gone]
        # no group of the skin's is left empty; the new faces go before acleather.py's mark, which ends the model
        kept = [l for i, l in enumerate(kept)
                if l != 'usemtl ' + skin or (i + 1 < len(kept) and kept[i + 1].startswith('f '))]
        end = next((i for i, l in enumerate(kept) if l.startswith(MARK)), len(kept))
        while end and not kept[end - 1]:
            end -= 1
        kept[end:end] = (mapped + (['usemtl ' + metal] + moved if moved else [])
                         + (['usemtl ' + STEEL] + steel if steel else []))
        open(path, 'w').write('\n'.join(kept).rstrip('\n') + '\n')
        total += len(moved)
        wired += len(steel)
    print('%s: %d faces to %s, %d to %s' % (name, total, metal, wired, STEEL))


if __name__ == '__main__':
    main()
