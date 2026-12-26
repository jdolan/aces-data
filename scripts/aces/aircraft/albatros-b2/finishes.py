#!/usr/bin/env python3
"""
Gives the parts of the Albatros B.II that are not wing fabric materials of their own, in the shipped OBJs, so that
each can be given its own finish and its own picture: the fuselage's plywood, the tail's fabric, the cowl and tank,
the Mercedes engine, the radiators, the woodwork (struts and skid), the propeller, the metal fittings, the wires and the wheels. What
stays on `texture` is the wings' fabric.

    finishes.py

Which part a face is of is read from the source model, by the texture coordinates of the face's corners (as the
S.E.5a's finishes.py does). Run with Python's -I; needs numpy, scipy and Pillow, and the sources (ACES_SOURCES).
Run it again and nothing moves.
"""
import collections, glob, os, sys

HERE = os.path.dirname(os.path.abspath(__file__))
SCRIPTS = os.path.dirname(os.path.dirname(HERE))
sys.path[:0] = [SCRIPTS, os.path.join(SCRIPTS, 'surfaces')]
import acsurfaces, rewood

FOLDER = os.path.join(SCRIPTS, '..', '..', 'target', 'aces', 'models', 'aircraft', 'albatros-b2')
SKIN = 'aircraft/albatros-b2/texture'
# each material's suffix, and the source parts that wear it
PARTS = {
    'fuselage': ('fuselage',),
    'tail': ('ailes2', 'profondeur', 'direction'),
    'cowl': ('capot', 'trous', 'tourvitres', 'events', 'reservoir'),
    'engine': ('moteur',),
    'radiator': ('radiateurs',),
    'wood': ('structure', 'bequille'),
    'prop': ('helice',),
    'fittings': ('axes', 'bol'),
    'wires': ('cables', 'cableaileronD', 'cableaileronG', 'cabledirD', 'cabledirG', 'cableprofDB', 'cableprofDH',
              'cableprofGB', 'cableprofGH'),
    'wheel': ('roueD', 'roueG'),
}
# faces whose corners are on no source part: the elevator's and rudder's, whose texture coordinates were moved
BY_FILE = {'elevator.obj': 'tail', 'rudder.obj': 'tail'}


def texel(u, v):
    return int(round((u % 1) * 2048)), int(round((v % 1) * 2048))


def parts_at():
    recipe = acsurfaces.load_recipe(os.path.join(SCRIPTS, 'surfaces', 'albatros-b2.py'))
    at = collections.defaultdict(set)
    for path, tris in acsurfaces.source_objects(recipe, 'texture.png').items():
        for tri in tris:
            for u, v in tri:
                at[texel(u, v)].add(path.split('/')[-1])
    return at


def groups_of(at, uv):
    """The groups that every corner of a face may belong to."""
    group = {part: name for name, parts in PARTS.items() for part in parts}
    found = []
    for u, v in uv:
        x, y = texel(u, v)
        here = at.get((x, y)) or at.get((x + 1, y)) or at.get((x - 1, y)) or at.get((x, y + 1)) or at.get((x, y - 1))
        found.append(here or set())
    both = set.intersection(*found) if found else set()
    return {group.get(p, 'wings') for p in both}


def main():
    at = parts_at()
    total = collections.Counter()
    for path in sorted(glob.glob(os.path.join(FOLDER, '*.obj'))):
        body, rest = rewood.read_obj(path)       # what follows acleather.py's mark is acleather.py's: ours goes before
        vt = [[float(a) for a in l.split()[1:3]] for l in body if l.startswith('vt ')]
        kept, moved, material = [], collections.defaultdict(list), None
        for line in body:
            if line.startswith('usemtl '):
                material = line.split()[1]
            if line.startswith('f ') and material == SKIN:
                corners = [c.split('/') for c in line.split()[1:]]
                found = groups_of(at, [vt[int(c[1]) - 1] for c in corners])
                name = next(iter(found)) if len(found) == 1 else None
                if not found:
                    name = BY_FILE.get(os.path.basename(path))
                if name in PARTS:
                    moved[name].append(line)
                    continue
            kept.append(line)
        if not moved:
            continue
        kept = [l for i, l in enumerate(kept)                        # no group is left empty
                if not l.startswith('usemtl ') or next((x for x in kept[i + 1:] if x[:2] == 'f ' or x[:7] == 'usemtl '), '')[:2] == 'f ']
        new = {'%s_%s' % (SKIN, name): moved[name] for name in PARTS if moved[name]}
        for name in PARTS:
            total[name] += len(moved[name])
        rewood.write_obj(path, kept, rest, len(vt), [], new)
    print(', '.join('%d faces to %s' % (n, name) for name, n in total.items() if n) or 'the parts have their materials')


if __name__ == '__main__':
    main()
