#!/usr/bin/env python3
"""
Gives the Caudrons' metal cowls a material of their own, `aircraft/<name>/cowl`, in the shipped OBJs: the G.3's
engine cowl and the G.4's two engine nacelles, which wore a few texels of the airframe's skin, stretched over
their tops. They go onto the shared aluminium (materials.py), mapped across each face at its tile's size, u
toward the nose, as `materials.py --assign` maps a whole material:

    finishes.py [caudron-g3 | caudron-g4]

Which part a face is of is read from the source model, by the texture coordinates of the face's corners, as the
S.E.5a's finishes.py reads them. Run with Python's -I; needs numpy, scipy and Pillow, and the sources
(ACES_SOURCES). Run it again and nothing moves.
"""
import collections, glob, os, sys
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
SCRIPTS = os.path.dirname(os.path.dirname(HERE))
sys.path[:0] = [SCRIPTS, os.path.join(SCRIPTS, 'surfaces')]
import acsurfaces, materials
from acleather import MARK

# the source parts that are the cowls
PARTS = {'caudron-g3': ('capot', 'trous', 'bol'), 'caudron-g4': ('caches', 'caches2', 'trous', 'bolD', 'bolG')}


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


def main():
    name = sys.argv[1] if len(sys.argv) > 1 else 'caudron-g3'
    folder = os.path.join(SCRIPTS, '..', '..', 'target', 'aces', 'models', 'aircraft', name)
    skin, metal = 'aircraft/%s/texture' % name, 'materials/aluminium'
    tile = materials.FINISH['aluminium'][1]
    at = parts_at(name)
    total = 0
    for path in sorted(glob.glob(os.path.join(folder, '*.obj'))):
        lines = open(path).read().split('\n')
        v = np.array([[float(a) for a in l.split()[1:4]] for l in lines if l.startswith('v ')])
        vt = [[float(a) for a in l.split()[1:3]] for l in lines if l.startswith('vt ')]
        kept, mapped, moved, material = [], [], [], None
        for line in lines:
            if line.startswith('usemtl '):
                material = line.split()[1]
            if line.startswith('f ') and material == skin:
                corners = [c.split('/') for c in line.split()[1:]]
                if part_of(at, [vt[int(c[1]) - 1] for c in corners]) in PARTS[name]:
                    p = v[[int(c[0]) - 1 for c in corners]]
                    n = np.abs(np.cross(p[1] - p[0], p[2] - p[0]))
                    i, j = [k for k in range(3) if k != int(np.argmax(n))]      # x, the nose's way, comes first
                    for c, q in zip(corners, p):
                        mapped.append('vt %.5f %.5f' % (q[i] / tile[0], q[j] / tile[1]))
                        c[1] = str(len(vt) + len(mapped))
                    moved.append('f ' + ' '.join('/'.join(c) for c in corners))
                    continue
            kept.append(line)
        if not moved:
            continue
        # no group of the skin's is left empty; the new faces go before acleather.py's mark, which ends the model
        kept = [l for i, l in enumerate(kept)
                if l != 'usemtl ' + skin or (i + 1 < len(kept) and kept[i + 1].startswith('f '))]
        end = next((i for i, l in enumerate(kept) if l.startswith(MARK)), len(kept))
        while end and not kept[end - 1]:
            end -= 1
        kept[end:end] = mapped + ['usemtl ' + metal] + moved
        open(path, 'w').write('\n'.join(kept).rstrip('\n') + '\n')
        total += len(moved)
    print('%s: %d faces to %s' % (name, total, metal))


if __name__ == '__main__':
    main()
