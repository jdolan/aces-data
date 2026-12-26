#!/usr/bin/env python3
"""
Gives the sheet metal of an aircraft that mgg8.py converted a material of its own, `nose`, in its shipped OBJs, so
that its finish can be set apart from the canvas's, as the Camel's camel_nose is. It wears the fuselage's skin and
liveries: acdetail.py writes its .mat and theirs, and the liveries' .skin lines, from the detail recipe's `also`.

    acnose.py AIRCRAFT

The metal is every face of the fuselage's skin that lies in the atlas's band of sheet metal, and every face that joins
on to those and is painted the metal's grey, or is a dark slot among them. Run it after the finishes and before acocclusion.py:
run again it moves nothing. Run with Python's -I; needs numpy and Pillow.
"""
import glob, json, os, sys
import numpy as np
from PIL import Image

ROOT = os.path.normpath(os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..'))


def read(path):
    """A file's lines, and each fuselage face's line, corners' places and texture coordinates."""
    lines = open(path).read().split('\n')
    v = np.array([[float(a) for a in l.split()[1:4]] for l in lines if l.startswith('v ')])
    vt = np.array([[float(a) for a in l.split()[1:3]] for l in lines if l.startswith('vt ')])
    faces, material = [], None
    for k, line in enumerate(lines):
        if line.startswith('usemtl '):
            material = line.split()[1]
        elif line.startswith('f ') and material and material.endswith('/fuselage'):
            corners = [c.split('/') for c in line.split()[1:]]
            faces.append((k, v[[int(c[0]) - 1 for c in corners]], vt[[int(c[1]) - 1 for c in corners]]))
    return lines, faces


def main(aircraft):
    folder = os.path.join(ROOT, 'target', 'aces', 'models', 'aircraft', aircraft)
    clean = os.path.join(ROOT, 'src', 'aces', 'aircraft', aircraft)
    nose = 'aircraft/%s/nose' % aircraft
    band = json.load(open(os.path.join(clean, 'atlas.json')))['fuselage']['metal']
    skin = np.array(Image.open(os.path.join(clean, 'fuselage.jpg')).convert('RGB')).astype(float)
    h, w = skin.shape[:2]
    files = {path: read(path) for path in sorted(glob.glob(os.path.join(folder, '*.obj')))}
    if any('usemtl ' + nose in lines for lines, _ in files.values()):
        print('the nose has its own material')
        return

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

    total = 0
    for path, (lines, faces) in files.items():
        moved = {k for k, _, _ in faces if (path, k) in metal}
        if not moved:
            continue
        kept = [l for k, l in enumerate(lines) if k not in moved]
        kept = [l for i, l in enumerate(kept)                        # no group is left empty
                if not l.startswith('usemtl ') or (i + 1 < len(kept) and kept[i + 1].startswith('f '))]
        while kept and not kept[-1]:
            kept.pop()
        kept += ['usemtl ' + nose] + [lines[k] for k in sorted(moved)]
        open(path, 'w').write('\n'.join(kept) + '\n')
        x = np.array([p[:, 0].mean() for k, p, _ in faces if k in moved])
        print('%s: %d faces of %d to %s, x %.2f to %.2f' % (os.path.basename(path), len(moved), len(faces), nose,
                                                            x.min(), x.max()))
        total += len(moved)
    print('%d faces of metal' % total)


if __name__ == '__main__':
    main(sys.argv[1])
