#!/usr/bin/env python3
"""
Gives the Sopwith Camel's small metal parts metals of their own, in the shipped OBJs. FlightGear draws them in two
near-white swatches of its palette, and the control surfaces' horns in a black one: the bracing wires and struts' fittings, the hub's plates, the pitot tube, the
axle and the tail skid's shoe, and the Clerget's induction pipes. They move to the material steelwork, and the
induction pipes to copper.

    metals.py

Run with Python's -I; needs numpy, scipy and Pillow. Run it again and only the textures are written.
"""
import glob, os
import numpy as np
from PIL import Image
from scipy import ndimage

FOLDER = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..', '..', '..', 'target', 'aces',
                      'models', 'aircraft', 'sopwith-camel')
PALETTE = 'aircraft/sopwith-camel/palette'
SWATCHES = ((245, 243, 244), (212, 211, 209))       # the palette's near-whites
HORNS = (12, 14, 13)                                # and the black of the control surfaces' horns
TILE = 0.12                                         # metres to one repeat of the grain
# each metal: its colour, its specular colour, its gloss, and its material's values
METALS = {
    'steelwork': dict(colour=(66, 68, 72), shine=120, gloss=200, roughness=0.38, hardness=4.37, specularity=2.07),
    'copper': dict(colour=(112, 62, 40), shine=(170, 110, 80), gloss=200, roughness=1.25, hardness=1.5,
                   specularity=2.0),
}


def textures():
    rng = np.random.default_rng(1917)
    noise = lambda sigma: (lambda a: (a - a.mean()) / a.std())(
        ndimage.gaussian_filter(rng.random((128, 128)), sigma, mode='wrap'))
    # No grain a texel or two across, in colour, shine or relief: on a horn or a hub plate in the sun it sparkles
    # as white noise. A soft streak a few millimetres wide, and broad clouding.
    fine, broad = noise((2.5, 12)), noise(9)
    height = 0.12 * fine + 0.05 * noise(4)
    slope = lambda axis: (np.roll(height, -1, axis) - np.roll(height, 1, axis)) * 0.5
    n = np.dstack((-slope(1), slope(0), np.ones(height.shape)))
    n = (n / np.linalg.norm(n, axis=2)[..., None] * 0.5 + 0.5) * 255
    save = lambda a, name: Image.fromarray(np.clip(a, 0, 255).round().astype(np.uint8)).save(
        os.path.join(FOLDER, name), quality=92)
    for name, m in METALS.items():
        mottle = 1 + 0.06 * fine + 0.08 * broad
        save(np.array(m['colour'], float)[None, None] * mottle[..., None], name + '.jpg')
        save(n, name + '_norm.jpg')
        shine = np.broadcast_to(np.array(m['shine'], float), (3,))[None, None] * (1 + 0.1 * fine)[..., None]
        save(np.dstack((shine, m['gloss'] + 12 * broad)), name + '_spec.png')
        open(os.path.join(FOLDER, name + '.mat'), 'w').write(
            '{\n\tdiffusemap aircraft/sopwith-camel/%s\n\troughness %g\n\thardness %g\n\tspecularity %g\n}\n'
            % (name, m['roughness'], m['hardness'], m['specularity']))


def induction(part, p):
    """Whether a face is of one of the induction pipes, which stand about the engine behind the propeller."""
    mid = p.mean(0)
    return part == 'propeller-hub.obj' and mid[0] < -0.2 and np.hypot(mid[1], mid[2]) > 0.12


def main():
    textures()
    swatches = np.array(Image.open(os.path.join(FOLDER, 'palette.jpg')).convert('RGB'), int)
    h, w = swatches.shape[:2]
    for path in sorted(glob.glob(os.path.join(FOLDER, '*.obj'))):
        lines = open(path).read().split('\n')
        control = os.path.basename(path).startswith(('aileron', 'elevator', 'rudder'))
        v = np.array([[float(a) for a in l.split()[1:4]] for l in lines if l.startswith('v ')])
        vt = [[float(a) for a in l.split()[1:3]] for l in lines if l.startswith('vt ')]
        kept, mapped, moved, material = [], [], {name: [] for name in METALS}, None
        for line in lines:
            if line.startswith('usemtl '):
                material = line.split()[1]
            if line.startswith('f ') and material == PALETTE:
                corners = [c.split('/') for c in line.split()[1:]]
                u, t = np.mean([vt[int(c[1]) - 1] for c in corners], axis=0)
                texel = swatches[int((1 - t % 1) * h) % h, int((u % 1) * w) % w]
                if any(np.abs(texel - s).max() <= 6 for s in SWATCHES + ((HORNS,) if control else ())):
                    p = v[[int(c[0]) - 1 for c in corners]]
                    across = np.abs(np.cross(p[1] - p[0], p[2] - p[0]))
                    a, b = [i for i in range(3) if i != int(np.argmax(across))]
                    for c, q in zip(corners, p):
                        mapped.append('vt %.5f %.5f' % (q[a] / TILE, q[b] / TILE))
                        c[1] = str(len(vt) + len(mapped))
                    name = 'copper' if induction(os.path.basename(path), p) else 'steelwork'
                    moved[name].append('f ' + ' '.join('/'.join(c) for c in corners))
                    continue
            kept.append(line)
        if not mapped:
            continue
        while kept and not kept[-1]:
            kept.pop()
        kept += mapped
        for name, faces in moved.items():
            if faces:
                kept += ['usemtl aircraft/sopwith-camel/' + name] + faces
        open(path, 'w').write('\n'.join(kept) + '\n')
        print('%s: %s' % (os.path.basename(path), ', '.join('%d faces to %s' % (len(f), n) for n, f in moved.items() if f)))


if __name__ == '__main__':
    main()
