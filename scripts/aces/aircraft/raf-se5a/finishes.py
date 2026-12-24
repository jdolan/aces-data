#!/usr/bin/env python3
"""
Gives the parts of the S.E.5a that are not fabric materials of their own, in the shipped OBJs, so that their finishes
can be set apart: the radiator's shell and cowling, its shutters, the engine's valve covers, the exhaust pipes, the
woodwork and the metal fittings. Each wears the main skin and its liveries: acdetail.py writes their .mat files and
the liveries' .skin lines, from the detail recipe's `also`.

    finishes.py

Which part a face is of is read from the source model, by the texture coordinates of the face's corners. Run with
Python's -I; needs numpy, scipy and Pillow, and the sources (ACES_SOURCES). Run it again and nothing moves.
"""
import collections, glob, os, sys
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
SCRIPTS = os.path.dirname(os.path.dirname(HERE))
sys.path[:0] = [SCRIPTS, os.path.join(SCRIPTS, 'surfaces')]
import acsurfaces

FOLDER = os.path.join(SCRIPTS, '..', '..', 'target', 'aces', 'models', 'aircraft', 'raf-se5a')
SKIN = 'aircraft/raf-se5a/texture'
# each material's suffix, and the source parts that wear it
PARTS = {
    'cowl': ('capot', 'trous', 'bouchon', 'bol'),
    'radiator': ('air',),
    'engine': ('moteur',),
    'exhaust': ('echapes',),
    'wood': ('structure', 'helice'),
    'fittings': ('axes', 'cables', 'liaisonD', 'liaisonG', 'support', 'tourvitres'),
}
BAY = 1.75          # the fuselage forward of this, in metres, is the engine bay's metal panels


def parts_at():
    """The source's parts that have a corner at each texture coordinate, to a texel of 2048."""
    recipe = acsurfaces.load_recipe(os.path.join(SCRIPTS, 'surfaces', 'raf-se5a.py'))
    at = collections.defaultdict(set)
    for path, tris in acsurfaces.source_objects(recipe, 'texture.png').items():
        for tri in tris:
            for u, v in tri:
                at[texel(u, v)].add(path.split('/')[-1])
    return at


def texel(u, v):
    return int(round((u % 1) * 2048)), int(round((v % 1) * 2048))


def part_of(at, uv):
    """The one part that every corner of a face belongs to, or None."""
    found = []
    for u, v in uv:
        x, y = texel(u, v)
        here = at.get((x, y)) or at.get((x + 1, y)) or at.get((x - 1, y)) or at.get((x, y + 1)) or at.get((x, y - 1))
        found.append(here or set())
    both = set.intersection(*found) if found else set()
    return next(iter(both)) if len(both) == 1 else None


def main():
    at = parts_at()
    group = {part: name for name, parts in PARTS.items() for part in parts}
    total = collections.Counter()
    for path in sorted(glob.glob(os.path.join(FOLDER, '*.obj'))):
        lines = open(path).read().split('\n')
        v = [float(l.split()[1]) for l in lines if l.startswith('v ')]
        vt = [[float(a) for a in l.split()[1:3]] for l in lines if l.startswith('vt ')]
        kept, moved, material = [], collections.defaultdict(list), None
        for line in lines:
            if line.startswith('usemtl '):
                material = line.split()[1]
            if line.startswith('f ') and material == SKIN:
                corners = [c.split('/') for c in line.split()[1:]]
                part = part_of(at, [vt[int(c[1]) - 1] for c in corners])
                name = group.get(part)
                if part == 'fuselage' and np.mean([v[int(c[0]) - 1] for c in corners]) > BAY:
                    name = 'cowl'
                if name:
                    moved[name].append(line)
                    continue
            kept.append(line)
        if not moved:
            continue
        while kept and not kept[-1]:
            kept.pop()
        for name in PARTS:
            if moved[name]:
                kept += ['usemtl %s_%s' % (SKIN, name)] + moved[name]
                total[name] += len(moved[name])
        open(path, 'w').write('\n'.join(kept) + '\n')
    print(', '.join('%d faces to %s' % (n, name) for name, n in total.items()) or 'the parts have their materials')


if __name__ == '__main__':
    main()
