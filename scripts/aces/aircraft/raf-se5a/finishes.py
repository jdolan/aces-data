#!/usr/bin/env python3
"""
Gives the parts of the S.E.5a that are not fabric materials of their own, in the shipped OBJs, so that their finishes
can be set apart: the radiator's shell and cowling, its shutters, the engine's valve covers, the exhaust pipes, the
woodwork and the metal fittings. Each wears the main skin and its liveries: acdetail.py writes their .mat files and
the liveries' .skin lines, from the detail recipe's `also`. And lays the edge of the upper wing's cut-out flat on the
sheet (edges()).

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
import rewood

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
DENSITY = 162 / 2048    # how much of the sheet a metre of the airframe covers
EDGE_ROW = 0.404        # a clean line of the underside's chart, between its spars, as v
EDGE_BAY = 0.319        # and the middle of a bay between its ribs, as u, wider than any face of the edge
CUTOUT = 0.49           # metres either side of the centre that the cut-out reaches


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


def edges(path):
    """The upper wing's edge about the cut-out over the cockpit was mapped along a single line of the sheet: the
    linen's weave, stretched over the edge's whole depth, showed the pilot upright stripes. Each such face now lies
    flat on a clean part of the underside, at the sheet's own scale. Returns how many moved: run again, none."""
    body, rest = rewood.read_obj(path)
    v = np.array([[float(a) for a in l.split()[1:4]] for l in body if l.startswith('v ')])
    vt = np.array([[float(a) for a in l.split()[1:3]] for l in body if l.startswith('vt ')])
    fresh, material, moved = [], None, 0
    for k, line in enumerate(body):
        if line.startswith('usemtl '):
            material = line.split()[1]
        elif line.startswith('f ') and material == SKIN:
            corners = [c.split('/') for c in line.split()[1:]]
            p = v[[int(c[0]) - 1 for c in corners]]                    # x forward, y up, z left
            uv = vt[[int(c[1]) - 1 for c in corners]]
            normal = sum(np.cross(a - p[0], b - p[0]) for a, b in zip(p[1:], p[2:]))
            area = np.linalg.norm(normal) / 2
            # upright, on the upper wing's edge about the cut-out, and with next to no area on the sheet for its size
            flat = abs(np.dot(uv[:, 0], np.roll(uv[:, 1], 1)) - np.dot(uv[:, 1], np.roll(uv[:, 0], 1))) / 2
            if (area < 1e-7 or abs(normal[1]) > 1.4 * area or p[:, 1].mean() < 0.9 or p[:, 0].min() < 0.4
                    or p[:, 0].max() > 1.2 or np.abs(p[:, 2]).max() > CUTOUT or flat > 0.2 * area * DENSITY ** 2):
                continue
            along = np.cross((0.0, 1.0, 0.0), normal)
            along = p @ (along / np.linalg.norm(along))
            for c, a, up in zip(corners, along - along.mean(), p[:, 1] - p[:, 1].mean()):
                fresh.append('vt %.5f %.5f' % (EDGE_BAY + a * DENSITY, EDGE_ROW + up * DENSITY))
                c[1] = str(len(vt) + len(fresh))
            body[k] = 'f ' + ' '.join('/'.join(c) for c in corners)
            moved += 1
    if moved:
        rewood.write_obj(path, body, rest, len(vt), fresh, {})
    return moved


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
    laid = sum(edges(path) for path in sorted(glob.glob(os.path.join(FOLDER, '*.obj'))))
    if laid:
        print('%d faces of the cut-out\'s edge laid flat' % laid)
    print(', '.join('%d faces to %s' % (n, name) for name, n in total.items()) or 'the parts have their materials')


if __name__ == '__main__':
    main()
