#!/usr/bin/env python3
"""
Gives the Sopwith Camel's Clerget a metal of its own, in the shipped OBJ. FlightGear draws the whole engine in
one flat light grey swatch of its palette, so that it has neither grain nor shine. Its faces move to the
material clerget, dark steel with the grain of the cast fittings and the castor oil that a rotary throws about
itself, mapped across them so that the grain shows.

    engine.py

Run with Python's -I; needs numpy, scipy and Pillow. Run it again and only the textures are written.
"""
import os
import numpy as np
from PIL import Image
from scipy import ndimage

FOLDER = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..', '..', '..', 'target', 'aces',
                      'models', 'aircraft', 'sopwith-camel')
PALETTE, ENGINE = 'aircraft/sopwith-camel/palette', 'aircraft/sopwith-camel/clerget'
SWATCH = (140, 140, 140)            # the palette's grey that the whole engine wears
TILE = 0.16                         # metres of the engine to one repeat of the grain
SIZE = 512
# burnt castor oil is a dark brown varnish: at (62, 44, 24) its patches read as rust in the sun
STEEL, OIL = np.array((58.0, 59.0, 61.0)), np.array((36.0, 30.0, 23.0))
SHINE = 92.0                        # the specular colour, which the material's hardness 2 doubles


def textures():
    rng = np.random.default_rng(1917)
    noise = lambda sigma: (lambda a: (a - a.mean()) / a.std())(
        ndimage.gaussian_filter(rng.random((SIZE, SIZE)), sigma, mode='wrap'))
    fine, broad = noise(2.5), noise(28)
    oil = np.clip((noise(20) + 0.3 * noise(8) - 0.6) * 0.6, 0, 1)[..., None]
    colour = STEEL[None, None] * (1 + 0.07 * fine + 0.09 * broad)[..., None]
    colour = colour * (1 - 0.35 * oil) + OIL[None, None] * 0.35 * oil      # a stain, not spots
    save = lambda a, name: Image.fromarray(np.clip(a, 0, 255).round().astype(np.uint8)).save(
        os.path.join(FOLDER, name), quality=92)
    save(colour, 'clerget.jpg')
    cast = Image.open(os.path.join(FOLDER, 'cast_norm.jpg')).convert('RGB').resize((SIZE, SIZE), Image.LANCZOS)
    save(np.array(cast, float), 'clerget_norm.jpg')
    shine = SHINE * (1 + 0.14 * fine + 0.12 * broad)
    gloss = 196 + 14 * broad + 50 * oil[..., 0]                    # oil is glossier than steel
    save(np.dstack((shine, shine, shine * 1.02, gloss)), 'clerget_spec.png')
    open(os.path.join(FOLDER, 'clerget.mat'), 'w').write(
        '{\n\tdiffusemap %s\n\troughness 1.49\n\thardness 2.43\n\tspecularity 2.75\n}\n' % ENGINE)


def main():
    textures()
    path = os.path.join(FOLDER, 'propeller-hub.obj')
    lines = open(path).read().split('\n')
    if 'usemtl ' + ENGINE in lines:
        print('the engine has its own metal')
        return
    swatches = np.array(Image.open(os.path.join(FOLDER, 'palette.jpg')).convert('RGB'), int)
    h, w = swatches.shape[:2]
    v = np.array([[float(a) for a in l.split()[1:4]] for l in lines if l.startswith('v ')])
    vt = [[float(a) for a in l.split()[1:3]] for l in lines if l.startswith('vt ')]
    kept, moved, mapped, material = [], [], [], None
    for line in lines:
        if line.startswith('usemtl '):
            material = line.split()[1]
        if line.startswith('f ') and material == PALETTE:
            corners = [c.split('/') for c in line.split()[1:]]
            u, t = np.mean([vt[int(c[1]) - 1] for c in corners], axis=0)
            texel = swatches[int((1 - t % 1) * h) % h, int((u % 1) * w) % w]
            if np.abs(texel - SWATCH).max() <= 8:
                p = v[[int(c[0]) - 1 for c in corners]]
                across = np.abs(np.cross(p[1] - p[0], p[2] - p[0]))
                a, b = [i for i in range(3) if i != int(np.argmax(across))]
                for c, q in zip(corners, p):
                    mapped.append('vt %.5f %.5f' % (q[a] / TILE, q[b] / TILE))
                    c[1] = str(len(vt) + len(mapped))
                moved.append('f ' + ' '.join('/'.join(c) for c in corners))
                continue
        kept.append(line)
    while kept and not kept[-1]:
        kept.pop()
    open(path, 'w').write('\n'.join(kept + mapped + ['usemtl ' + ENGINE] + moved) + '\n')
    print('%d faces of the engine to %s' % (len(moved), ENGINE))


if __name__ == '__main__':
    main()
