#!/usr/bin/env python3
"""
The metals and other surfaces that the aircraft share: target/aces/models/aircraft/common/<name>.jpg, its normal and
specular maps and its .mat, each a tile. An aircraft uses one as it uses a wood (woods.py), by name, so that a finish
changed here or saved from the viewer reaches every aircraft that wears it.

    materials.py                                    writes them all
    materials.py --assign AIRCRAFT FROM NAME        moves every face of the aircraft's material FROM to NAME,
                                                    mapped across each face at the tile's size, u toward the nose

FROM is a material's name, as `aircraft/<aircraft>/gun`. Run it last in an aircraft's scripts; run again it moves
nothing. Run with Python's -I; needs numpy, scipy and Pillow.

The aluminium, steel, engine metal and copper are the Sopwith Camel's, as Jay approved them: their pictures were
copied from it, once. The rest are computed here, as is every picture the Camel's are made of: no other work is in them.
A finish Jay saves from the viewer into one of these .mat files must be put in FINISH below.
"""
import glob, os, shutil, sys
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from acmaps import noise, write_material
import acsaved

MODELS = os.path.join(HERE, '..', '..', 'target', 'aces', 'models')
OUT = os.path.join(MODELS, 'aircraft', 'common')

# each material: its roughness and specularity, and the metres that one repeat of its picture covers
FINISH = {
    'aluminium':  ((0.54, 2.75), (1.0, 0.25)),    # brushed
    'steel':      ((0.38, 2.07), (0.15, 0.15)),   # bare steel fittings, bright
    'engine':     ((1.49, 2.75), (0.5, 0.5)),     # dark cast and turned metal
    'casting':    ((1.0, 2.0), (0.25, 0.25)),      # cast aluminium, the AEG's: pipes and fittings
    'copper':     ((1.25, 2.0), (0.15, 0.15)),
    'gunsteel':   ((0.7, 2.0), (0.25, 0.25)),      # blued steel, the guns'
    'enamel':     ((1.0, 2.0), (0.25, 0.25)),      # black, on engine castings
    'brass':      ((1.0, 2.0), (0.1, 0.1)),
    'rubber':     ((1.25, 1.0), (0.2, 0.2)),       # tyres
    'radiator':   ((1.25, 2.0), (0.098, 0.097)),   # a honeycomb core, 7 mm cells
}
# each written material's shine, as painted below, is scaled by this, and by the exponent that its gloss gives, into its
# specularmap's reflectance
GAIN = {'gunsteel': 1.5, 'casting': 1.5, 'enamel': 1.5, 'brass': 1.5, 'rubber': 1.0, 'radiator': 1.5}
CAMEL = {'aluminium': 'aluminium', 'steel': 'steelwork', 'engine': 'clerget', 'copper': 'copper'}


def copied(name, source):
    folder = os.path.join(MODELS, 'aircraft', 'sopwith-camel')
    for suffix in ('', '_norm', '_spec'):
        path = next(os.path.join(folder, source + suffix + e) for e in ('.jpg', '.png')
                    if os.path.exists(os.path.join(folder, source + suffix + e)))
        to = os.path.join(OUT, name + suffix + os.path.splitext(path)[1])
        if not os.path.exists(to):              # the Camel has changed since: the shared picture is the one kept
            shutil.copyfile(path, to)
    r, s = FINISH[name][0]
    with open(os.path.join(OUT, name + '.mat'), 'w') as f:
        f.write('{\n\tdiffusemap aircraft/common/%s\n\troughness %g\n\tspecularity %g\n}\n' % (name, r, s))


def computed(name, colour, height, shine, gloss):
    shine = np.dstack((shine,) * 3) if shine.ndim == 2 else shine
    gloss = np.broadcast_to(gloss, shine.shape[:2]).astype(np.float64)
    exponent = (1 + FINISH[name][0][1] * gloss / 255) ** 4
    shine = shine * (GAIN[name] * (8 / (exponent + 2)) ** (1 / 2.2))[..., None]     # the reflectance, as the engine reads it
    write_material(OUT, 'aircraft/common/', name, colour, height, shine, gloss, FINISH[name][0])


def flat(rgb, tone):
    return np.array(rgb)[None, None] * tone[..., None]


def write():
    os.makedirs(OUT, exist_ok=True)
    for name, source in CAMEL.items():
        copied(name, source)
    shape = (256, 256)
    broad, streak = noise(shape, 14, 1915), noise(shape, (1.5, 12), 1916)
    # the metals in shade take the blue of the sky: their own colour is near neutral, or they read navy
    computed('gunsteel', flat((41.0, 40.0, 42.0), 1 + 0.035 * broad + 0.02 * streak), 0.04 * streak,
             flat((68.0, 68.0, 70.0), 1 + 0.05 * broad + 0.04 * streak), 188 + 3 * broad)
    # a sand casting's skin, far darker than it looks in the sun: clouded, a soft mottle, a faint streak along u
    wide = (512, 512)
    broad, mottle, streak = noise(wide, 30, 1925), noise(wide, 4.0, 1926), noise(wide, (3, 30), 1927)
    computed('casting', flat((54.0, 53.0, 52.0), 1 + 0.05 * broad + 0.012 * mottle + 0.03 * streak), 0.2 * mottle,
             66 * (1 + 0.08 * broad + 0.03 * mottle), 168 + 8 * broad)
    fine, broad = noise(shape, 1.0, 1919), noise(shape, 30, 1920)
    computed('enamel', flat((27.0, 26.0, 24.0), 1 + 0.03 * fine + 0.1 * broad), 0.05 * fine,
             52 * (1 + 0.1 * broad), 205)
    # a fine polish, with no relief and only a faint cloud: any more reads as beaten, lumpy metal close up
    cloud, broad = noise(shape, 30, 1928), noise(shape, 8, 1926)           # broad: the tyres', below
    computed('brass', flat((96.0, 77.0, 46.0), 1 + 0.025 * cloud), np.zeros(shape),
             flat((102.0, 88.0, 58.0), 1 + 0.025 * cloud), 200)
    # black, a little clouded, with no relief: any relief read as lumps in the sun, and a warm black as brown
    computed('rubber', flat((27.0, 27.0, 28.0), 1 + 0.03 * broad), np.zeros(shape), 16 + 0 * broad, 60)
    # the radiator's core: a whole number of cells each way, so that it repeats without a seam
    w, h = shape[1], shape[0]
    across, up = FINISH['radiator'][1]
    a, u = np.meshgrid((np.arange(w) + 0.5) / w * across, (np.arange(h) + 0.5) / h * up)
    cell, rows = across / 14, 16
    row = np.round(u / (up / rows))
    col = np.round(a / cell - (row % 2) * 0.5)
    r = np.hypot(a - (col + (row % 2) * 0.5) * cell, u - row * up / rows) / (cell * 0.5)
    wall = np.clip((r - 0.55) / 0.35, 0, 1)
    computed('radiator', np.array((7.0, 6.0, 5.0)) + wall[..., None] * np.array((50.0, 36.0, 22.0)), 1.2 * wall,
             8 + 30 * wall, 200)
    acsaved.keep('common')       # the finishes Jay saved


def emptied(lines, i):
    """Whether the group that the usemtl at `i` opens has no face left. Comments may stand between it and its
    faces, as acleather.py's do."""
    for line in lines[i + 1:]:
        if line.startswith(('f ', 'usemtl ')):
            return line.startswith('usemtl ')
    return True


def assign(aircraft, source, name):
    tile = FINISH[name][1]
    total = 0
    for path in sorted(glob.glob(os.path.join(MODELS, 'aircraft', aircraft, '*.obj'))):
        unit = 64 if path.endswith(('-gun.obj', '-post.obj')) else 1        # a gunner's gun is at 64 to the metre
        lines = open(path).read().split('\n')
        v = np.array([[float(a) for a in l.split()[1:4]] for l in lines if l.startswith('v ')]) / unit
        vts = sum(l.startswith('vt ') for l in lines)
        kept, mapped, moved, material = [], [], [], None
        for line in lines:
            if line.startswith('usemtl '):
                material = line.split()[1]
            if line.startswith('f ') and material == source:
                corners = [c.split('/') for c in line.split()[1:]]
                p = v[[int(c[0]) - 1 for c in corners]]
                n = np.abs(np.cross(p[1] - p[0], p[2] - p[0]))
                i, j = [k for k in range(3) if k != int(np.argmax(n))]      # x, the nose's way, comes first
                for c, q in zip(corners, p):
                    mapped.append('vt %.5f %.5f' % (q[i] / tile[0], q[j] / tile[1]))
                    while len(c) < 2:
                        c.append('')
                    c[1] = str(vts + len(mapped))
                moved.append('f ' + ' '.join('/'.join(c) for c in corners))
                continue
            kept.append(line)
        if not moved:
            continue
        kept = [l for i, l in enumerate(kept) if not (l.startswith('usemtl ') and emptied(kept, i))]
        while kept and not kept[-1]:
            kept.pop()
        open(path, 'w').write('\n'.join(kept + mapped + ['usemtl aircraft/common/' + name] + moved) + '\n')
        total += len(moved)
    print('%d faces to aircraft/common/%s' % (total, name))


def main():
    if sys.argv[1:2] == ['--assign'] and len(sys.argv) == 5:
        assign(*sys.argv[2:])
    elif len(sys.argv) == 1:
        write()
    else:
        sys.exit(__doc__.strip())


if __name__ == '__main__':
    main()
