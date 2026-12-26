#!/usr/bin/env python3
"""
Gives the sheet metal of an aircraft that mgg8.py converted a material of its own, `nose`, in its shipped OBJs, so
that its finish can be set apart from the canvas's, as the Camel's camel_nose is. It wears the fuselage's skin and
liveries: acdetail.py writes its .mat and theirs, and the liveries' .skin lines, from the detail recipe's `also`.

    acnose.py AIRCRAFT

For an aircraft in RULES, the metal is what its rule takes of its fuselage's skin. For the rest, mgg8's, the metal is every face of the fuselage's skin that lies in the atlas's band of sheet metal, and every face that joins
on to those and is painted the metal's grey, or is a dark slot among them. Run it after the finishes and before acocclusion.py:
run again it moves nothing. Run with Python's -I; needs numpy and Pillow.
"""
import glob, json, os, sys
import numpy as np
from PIL import Image

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from acleather import MARK

ROOT = os.path.normpath(os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..'))

# An aircraft whose metal is where the source paints it: its fuselage's skin, how far ahead of its middle the metal
# begins, and how low the fuselage goes. The metal is every face of that skin ahead of there, but the pieces that
# reach lower: the SPAD S.XIII's undercarriage legs and its wheels' covers, which are fabric.
RULES = {'spad-s13': ('fuso', 1.5, -0.45)}


def read(path, skin):
    """A file's lines, and each fuselage face's line, corners' places and texture coordinates."""
    lines = open(path).read().split('\n')
    v = np.array([[float(a) for a in l.split()[1:4]] for l in lines if l.startswith('v ')])
    vt = np.array([[float(a) for a in l.split()[1:3]] for l in lines if l.startswith('vt ')])
    faces, material = [], None
    for k, line in enumerate(lines):
        if line.startswith('usemtl '):
            material = line.split()[1]
        elif line.startswith('f ') and material and material.endswith('/' + skin):
            corners = [c.split('/') for c in line.split()[1:]]
            faces.append((k, v[[int(c[0]) - 1 for c in corners]], vt[[int(c[1]) - 1 for c in corners]]))
    return lines, faces


def ahead(files, start, low):
    """The faces ahead of `start`, by their file and line, but those of pieces that reach below `low`."""
    faces = [(path, k, places) for path, (_, its) in files.items() for k, places, _ in its if places[:, 0].mean() > start]
    corners = [[tuple(np.round(q, 4)) for q in places] for _, _, places in faces]
    parent = {}

    def find(a):
        while parent.setdefault(a, a) != a:
            parent[a] = parent[parent[a]]
            a = parent[a]
        return a

    for face in corners:
        for c in face[1:]:
            parent[find(c)] = find(face[0])
    bottom = {}
    for face, (_, _, places) in zip(corners, faces):
        piece = find(face[0])
        bottom[piece] = min(bottom.get(piece, np.inf), places[:, 1].min())
    return {(path, k) for face, (path, k, _) in zip(corners, faces) if bottom[find(face[0])] > low}


def split(aircraft, files):
    """The metal faces of an aircraft that mgg8.py converted, by their file and line."""
    clean = os.path.join(ROOT, 'src', 'aces', 'aircraft', aircraft)
    band = json.load(open(os.path.join(clean, 'atlas.json')))['fuselage']['metal']
    skin = np.array(Image.open(os.path.join(clean, 'fuselage.jpg')).convert('RGB')).astype(float)
    h, w = skin.shape[:2]
    def texel(uv):
        u, v = uv.mean(0) % 1.0
        return min(int((1 - v) * h), h - 1), min(int(u * w), w - 1)

    in_band = lambda uv: band[1] <= texel(uv)[0] < band[3]
    aft = np.percentile([p[:, 0].mean() for _, faces in files.values() for _, p, uv in faces if in_band(uv)], 1)

    def painted(places, uv):
        r, g, b = skin[texel(uv)]
        light = (r + g + b) / 3
        grey = 60 < light < 200 and b > r - 4 and abs(g - r) < 16     # the olive is redder, the linen redder still
        return grey or (light <= 60 and places[:, 0].mean() > aft)    # a slot in the nose

    # from the band's faces, on to whatever joins them and is painted so: a grey speck elsewhere joins nothing
    corners = lambda places: [tuple(np.round(q, 4)) for q in places]
    metal = {(path, k) for path, (_, faces) in files.items() for k, _, uv in faces if in_band(uv)}
    reached = {c for path, (_, faces) in files.items() for k, p, _ in faces if (path, k) in metal for c in corners(p)}
    others = [(path, k, corners(p)) for path, (_, faces) in files.items() for k, p, uv in faces
              if (path, k) not in metal and painted(p, uv)]
    while True:
        joined = [(path, k, cs) for path, k, cs in others if (path, k) not in metal and reached.intersection(cs)]
        if not joined:
            break
        for path, k, cs in joined:
            metal.add((path, k))
            reached.update(cs)
    return metal


def main(aircraft):
    folder = os.path.join(ROOT, 'target', 'aces', 'models', 'aircraft', aircraft)
    nose = 'aircraft/%s/nose' % aircraft
    name, *rule = RULES.get(aircraft, ('fuselage',))
    files = {path: read(path, name) for path in sorted(glob.glob(os.path.join(folder, '*.obj')))}
    if any('usemtl ' + nose in lines for lines, _ in files.values()):
        print('the nose has its own material')
        return
    metal = ahead(files, *rule) if rule else split(aircraft, files)

    total = 0
    for path, (lines, faces) in files.items():
        moved = {k for k, _, _ in faces if (path, k) in metal}
        if not moved:
            continue
        kept = [l for k, l in enumerate(lines) if k not in moved]
        # no group is left empty: one with a line between its name and its faces is not
        at = [i for i, l in enumerate(kept) if l.startswith('usemtl ')] + [len(kept)]
        empty = {i for i, after in zip(at, at[1:]) if not any(l.startswith('f ') for l in kept[i:after])}
        kept = [l for i, l in enumerate(kept) if i not in empty]
        while kept and not kept[-1]:
            kept.pop()
        end = kept.index(MARK) if MARK in kept else len(kept)    # what follows acleather.py's mark is its own
        kept[end:end] = ['usemtl ' + nose] + [lines[k] for k in sorted(moved)]
        open(path, 'w').write('\n'.join(kept) + '\n')
        x = np.array([p[:, 0].mean() for k, p, _ in faces if k in moved])
        print('%s: %d faces of %d to %s, x %.2f to %.2f' % (os.path.basename(path), len(moved), len(faces), nose,
                                                            x.min(), x.max()))
        total += len(moved)
    print('%d faces of metal' % total)


if __name__ == '__main__':
    main(sys.argv[1])
