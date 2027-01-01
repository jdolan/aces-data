#!/usr/bin/env python3
"""
Gives the bare metal of a mixed material a material of its own, so that it can carry `surface "metal"` and mirror the
sky while the paint, the rubber and the wood beside it on the same sheet do not. Nothing of the model moves: a face
keeps its corners, its UVs and its normals, and only the `usemtl` that it stands under changes. The new material
names the old one's pictures, so no picture is stored twice; what the metal reflects is written into the shared
specularmap, in the texels that the metal's faces alone wear.

It is a library: an aircraft's own metal.py says which faces are metal and what each metal reflects.

    split(path, material, metal, pick)      the faces of an OBJ, sorted; run again, it writes the same file
    material(folder, name, metal)           the metal's .mat, from the old one's lines
    ENCODED, GLOSS                          what the bare metals reflect, and how sharply

Needs numpy. Run with Python's -I.
"""
import os
import numpy as np

# Reflectance at normal incidence, as a specularmap holds it (sRGB-encoded), and the gloss that is the map's alpha.
# They are the shared materials' own (common/aluminium, steel, copper, mercedes-crankcase), so that a split sheet's
# metal looks like the fleet's: a cast and weathered surface reflects far less than the clean metal does.
ENCODED = {
    'aluminium': (192, 192, 192),       # sheet and turned covers
    'cast aluminium': (150, 150, 150),  # a sand-cast crankcase, grey and matt
    'steel': (164, 164, 164),
    'copper': (231, 151, 110),
    'brass': (200, 170, 105),
}
GLOSS = {'aluminium': 190, 'cast aluminium': 160, 'steel': 185, 'copper': 185, 'brass': 185}


def split(path, material, metal, pick):
    """Sorts the faces of `path` that stand under `material` or `metal` (full names, as after usemtl): those that
    pick() calls metal go under `metal`, straight after the others, where `material` first stood. pick() takes each
    face's corners, as positions (n, 3, 3) and as UVs (n, 3, 2), and returns n booleans. Returns the faces' areas
    and the booleans. Every other line stays where it was."""
    with open(path) as f:
        lines = f.read().split('\n')
    v, vt, mine, rest, at, current = [], [], [], [], None, None
    for line in lines:
        head = line[:2]
        if head == 'v ':
            v.append([float(x) for x in line.split()[1:4]])
        elif head == 'vt':
            vt.append([float(x) for x in line.split()[1:3]])
        if line.startswith('usemtl '):
            current = line.split()[1]
            if current in (material, metal):
                if at is None:
                    at = len(rest)
                continue
        elif line.startswith('f ') and current in (material, metal):
            mine.append(line)
            continue
        elif line.startswith(('g ', 'o ', 's ')) and current in (material, metal):
            raise SystemExit('%s: a group inside %s, which sorting would cut' % (path, material))
        rest.append(line)
    if at is None:
        return np.zeros(0), np.zeros(0, bool)
    # whatever followed the first run of our faces must open with its own usemtl, or it would join ours
    tail = next((l for l in rest[at:] if l.startswith(('f ', 'usemtl '))), 'usemtl')
    assert tail.startswith('usemtl'), path
    corners = np.array([[[int(i) for i in c.split('/')[:2]] for c in l.split()[1:]] for l in mine]) - 1
    assert corners.shape[1:] == (3, 2), 'triangles with UVs'
    xyz, uv = np.array(v)[corners[..., 0]], np.array(vt)[corners[..., 1]]
    is_metal = np.asarray(pick(xyz, uv), bool)
    area = 0.5 * np.linalg.norm(np.cross(xyz[:, 1] - xyz[:, 0], xyz[:, 2] - xyz[:, 0]), axis=1)
    block = []
    for name, keep in ((material, ~is_metal), (metal, is_metal)):
        if keep.any():
            block += ['usemtl ' + name] + [l for l, k in zip(mine, keep) if k]
    with open(path, 'w') as f:
        f.write('\n'.join(rest[:at] + block + rest[at:]))
    return area, is_metal


def material(folder, name, metal, prefix):
    """Writes `metal`.mat beside `name`.mat: the same lines, so the same pictures and Jay's values, and the flag.
    A map that the old file leaves to be found by its name is named here, since the new name has none."""
    with open(os.path.join(folder, name + '.mat')) as f:
        lines = [l.strip() for l in f.read().split('\n') if l.strip() not in ('', '{', '}')]
    keys = {l.split()[0] for l in lines}
    for key, suffix in (('normalmap', '_norm'), ('specularmap', '_spec')):
        if key not in keys and any(os.path.exists(os.path.join(folder, name + suffix + e)) for e in ('.png', '.jpg')):
            lines.append('%s %s%s%s' % (key, prefix, name, suffix))
    lines = [l for l in lines if l != 'surface "metal"'] + ['surface "metal"']
    path = prefix + metal
    assert len('models/' + path + '_spec.png') < 63, path
    with open(os.path.join(folder, metal + '.mat'), 'w') as f:
        f.write('{\n' + ''.join('\t%s\n' % l for l in lines) + '}\n')


def shares(rows):
    """Prints, for each (label, areas, booleans), the share of the faces and of the area that went to the metal."""
    for label, area, is_metal in rows:
        if len(area):
            print('%s: %d of %d faces are metal (%.1f %%), %.2f of %.2f m2 (%.1f %%)' % (
                label, is_metal.sum(), len(area), 100 * is_metal.mean(), area[is_metal].sum(), area.sum(),
                100 * area[is_metal].sum() / area.sum()))
