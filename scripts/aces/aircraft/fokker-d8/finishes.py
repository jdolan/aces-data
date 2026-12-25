#!/usr/bin/env python3
"""
The Fokker D.VIII's parts that are not cloth, plywood or the cowl, off the `fuselage` skin: finishes.py

Its conversion packed each class of part into a band of rows of the `fuselage` atlas (src/aces/aircraft/
fokker-d8/atlas.json), so a face's part is read from the band its texture coordinates lie in:

    strut      the steel tube of the cabane and the undercarriage, to `tube`, an even coat of the olive paint
    tyre       to the shared rubber
    fittings   horns, steps, cables and turnbuckles, to the shared cast metal, which reads as grey steel

What is left on the skin is the cowl, the decking, the axle's wing, the wheel covers and the cockpit's lining.
Each moved face is mapped across itself at its tile's size, as materials.py --assign does. Run again it moves
nothing. Run with Python's -I; needs numpy, scipy and Pillow.
"""
import glob, json, os, sys
import numpy as np
from PIL import Image
from scipy import ndimage

HERE = os.path.dirname(os.path.abspath(__file__))
SCRIPTS = os.path.dirname(os.path.dirname(HERE))
sys.path.insert(0, SCRIPTS)
import materials, rewood

AIRCRAFT = 'fokker-d8'
ROOT = os.path.abspath(os.path.join(SCRIPTS, '..', '..'))
FOLDER = os.path.join(ROOT, 'target', 'aces', 'models', 'aircraft', AIRCRAFT)
ATLAS = json.load(open(os.path.join(ROOT, 'src', 'aces', 'aircraft', AIRCRAFT, 'atlas.json')))['fuselage']
SKIN = 'aircraft/%s/fuselage' % AIRCRAFT
SIZE = 2048

# band: the material its faces go to, and the metres one repeat of that material's picture covers
TUBE = 'aircraft/%s/tube' % AIRCRAFT
MOVES = {
    'strut': (TUBE, (0.25, 0.25)),
    'tyre': ('materials/rubber', materials.FINISH['rubber'][1]),
    'fittings': ('materials/casting', materials.FINISH['casting'][1]),
}
# The tubes' paint: the olive that the conversion gave them, the cowl's. A coat on steel tube, satin.
OLIVE = (74, 84, 52)
FINISH = dict(roughness=1, hardness=1.5, specularity=3)


def paint():
    """The tube's paint and its maps: an even coat, faintly clouded, no relief, a satin sheen. No grain: on a
    rod a texel's width of noise sparkles, and a streak reads as wood."""
    rng = np.random.default_rng(8)
    size = 256
    cloud = ndimage.gaussian_filter(rng.standard_normal((size, size)), 14, mode='wrap')
    cloud /= np.abs(cloud).max()
    rgb = np.clip(np.array(OLIVE)[None, None] * (1 + 0.06 * cloud[..., None]), 0, 255)
    base = os.path.join(FOLDER, 'tube')
    Image.fromarray(np.round(rgb).astype(np.uint8), 'RGB').save(base + '.jpg', quality=92)
    flat = np.zeros((size, size, 3), np.uint8)
    flat[:] = (128, 128, 255)
    Image.fromarray(flat, 'RGB').save(base + '_norm.jpg', quality=92)
    spec = np.zeros((size, size, 4), np.uint8)
    spec[..., :3] = np.round(92 + 10 * cloud)[..., None]
    spec[..., 3] = 150
    Image.fromarray(spec, 'RGBA').save(base + '_spec.png')
    with open(base + '.mat', 'w') as f:
        f.write('{\n\tdiffusemap %s\n\troughness %g\n\thardness %g\n\tspecularity %g\n\tnormalmap %s_norm\n'
                '\tspecularmap %s_spec\n}\n' % (TUBE, FINISH['roughness'], FINISH['hardness'],
                                                 FINISH['specularity'], TUBE, TUBE))


def band(uv):
    """The atlas's band that a face's texture coordinates lie in."""
    y = (1 - uv[:, 1].mean()) * SIZE
    for cls, (x0, y0, x1, y1) in ATLAS.items():
        if y0 <= y < y1:
            return cls
    return None


def move(path):
    body, rest = rewood.read_obj(path)
    v = np.array([[float(a) for a in s.split()[1:4]] for s in body + rest if s.startswith('v ')])
    vt = np.array([[float(a) for a in s.split()[1:3]] for s in body + rest if s.startswith('vt ')])
    vts = sum(s.startswith('vt ') for s in body)
    kept, fresh, new, material = [], [], {}, None
    for line in body:
        if line.startswith('usemtl '):
            material = line.split()[1]
        if line.startswith('f ') and material == SKIN:
            corners = [c.split('/') for c in line.split()[1:]]
            to = MOVES.get(band(vt[[int(c[1]) - 1 for c in corners]]))
            if to:
                p = v[[int(c[0]) - 1 for c in corners]]
                n = np.abs(np.cross(p[1] - p[0], p[2] - p[0]))
                i, j = [k for k in range(3) if k != int(np.argmax(n))]
                for c, q in zip(corners, p):
                    fresh.append('vt %.5f %.5f' % (q[i] / to[1][0], q[j] / to[1][1]))
                    c[1] = str(vts + len(fresh))
                new.setdefault(to[0], []).append('f ' + ' '.join('/'.join(c) for c in corners))
                continue
        kept.append(line)
    if not fresh:
        return 0
    kept = [s for i, s in enumerate(kept) if not (s.startswith('usemtl ') and materials.emptied(kept, i))]
    rewood.write_obj(path, kept, rest, vts, fresh, new)
    return sum(len(f) for f in new.values())


def main():
    paint()
    for path in sorted(glob.glob(os.path.join(FOLDER, '*.obj'))):
        n = move(path)
        if n:
            print('%s: %d faces off the skin' % (os.path.basename(path), n))


if __name__ == '__main__':
    main()
