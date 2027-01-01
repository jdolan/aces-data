#!/usr/bin/env python3
"""
Moves the Gotha G.V's steel parts and its gravity tank off its skin, onto the materials that the aircraft share
(materials.py): the undercarriage's legs, the bomb racks, the tail's braces and the control rods, which the
source model paints from one mottled grey swatch of its skin, to the dark steel (gunsteel); and the tank on the
upper wing, from a swatch of scratched metal a few texels to the hand, to the cast metal's dull grey (the
aluminium, which it took first, was white noise over so broad and flat a panel).

    metals.py

Run with Python's -I; needs numpy. A face is chosen by its texture coordinates, all of them in the swatch,
whatever is painted there, but for what is in a nacelle. It is given a material of its own for a moment, and materials.py's assign() lays the
shared one across it. Run it again and nothing moves: the faces it moved are no longer the skin's. The wires
(a black swatch) and the wheels stay on the skin.
"""
import glob, os, sys
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, '..', '..'))
import materials

AIRCRAFT = 'gotha-g5'
SKIN = 'aircraft/gotha-g5/texture'
MODEL = os.path.join(materials.MODELS, 'aircraft', AIRCRAFT)
# each swatch in texture coordinates (u0, v0, u1, v1), and the shared material its faces take
SWATCHES = [((0.5, 0.0, 0.625, 0.125), 'gunsteel')]
# The tank's faces left their swatch for the aluminium in an earlier run (edges.py has since laid the wings'
# leading edges where that swatch was): they are known by that material, which nothing else of the Gotha wears.
TANK = ('aircraft/common/aluminium', 'casting')
# The gunners' pillars are another aircraft's, and wore a few cream texels of its skin: a flat slab. Steel tube.
POSTS = ('aircraft/albatros-c3/albatros_ciii_f', 'gunsteel')

# The engines stay as they are: no face in a nacelle moves, its radiator's shutters among them. Forward of this x,
# above this y and between these distances from the centre line, in metres.
ENGINES = (0.8, -0.7, 1.3, 3.1)


# Each radiator, in a nacelle: its block's faces sample this part of the grey swatch, and the shutters and
# their frame before it the rest. Each with the shared material it takes.
CORE = [((0.5, 0.0, 0.5625, 0.125), 'radiator'), ((0.5625, 0.0, 0.75, 0.125), 'gunsteel')]


def radiators():
    """The radiators' cores onto the shared honeycomb core, and the shutters before them onto the dark steel:
    both wore a mottled grey that turned to dust in the light."""
    for swatch, name in CORE:
        radiator_part(swatch, name)


def radiator_part(swatch, name):
    own = 'aircraft/%s/to-%s' % (AIRCRAFT, name)
    u0, v0, u1, v1 = swatch
    for path in sorted(glob.glob(os.path.join(MODEL, 'wing-*.obj'))):
        lines = open(path).read().split('\n')
        vt = np.array([[float(a) for a in l.split()[1:3]] for l in lines if l.startswith('vt ')])
        v = np.array([[float(a) for a in l.split()[1:4]] for l in lines if l.startswith('v ')])
        kept, moved, material = [], [], None
        for line in lines:
            if line.startswith('usemtl '):
                material = line.split()[1]
            if line.startswith('f ') and material == SKIN:
                t = vt[[int(c.split('/')[1]) - 1 for c in line.split()[1:]]]
                x, y, z = v[[int(c.split('/')[0]) - 1 for c in line.split()[1:]]].mean(0)
                if ((t[:, 0] >= u0).all() and (t[:, 0] <= u1).all() and (t[:, 1] >= v0).all() and (t[:, 1] <= v1).all()
                        and x > ENGINES[0] and y > ENGINES[1] and ENGINES[2] < abs(z) < ENGINES[3]):
                    moved.append(line)
                    continue
            kept.append(line)
        if moved:
            while kept and not kept[-1]:
                kept.pop()
            open(path, 'w').write('\n'.join(kept + ['usemtl ' + own] + moved) + '\n')
    materials.assign(AIRCRAFT, own, name)


def main():
    for (u0, v0, u1, v1), name in SWATCHES:
        own = 'aircraft/%s/to-%s' % (AIRCRAFT, name)
        for path in sorted(glob.glob(os.path.join(MODEL, '*.obj'))):
            lines = open(path).read().split('\n')
            vt = np.array([[float(a) for a in l.split()[1:3]] for l in lines if l.startswith('vt ')])
            v = np.array([[float(a) for a in l.split()[1:4]] for l in lines if l.startswith('v ')])
            kept, moved, material = [], [], None
            for line in lines:
                if line.startswith('usemtl '):
                    material = line.split()[1]
                if line.startswith('f ') and material == SKIN:
                    t = vt[[int(c.split('/')[1]) - 1 for c in line.split()[1:]]]
                    if (t[:, 0] >= u0).all() and (t[:, 0] <= u1).all() and (t[:, 1] >= v0).all() and (t[:, 1] <= v1).all():
                        x, y, z = v[[int(c.split('/')[0]) - 1 for c in line.split()[1:]]].mean(0)
                        if not (x > ENGINES[0] and y > ENGINES[1] and ENGINES[2] < abs(z) < ENGINES[3]):
                            moved.append(line)
                            continue
                kept.append(line)
            if moved:
                while kept and not kept[-1]:
                    kept.pop()
                open(path, 'w').write('\n'.join(kept + ['usemtl ' + own] + moved) + '\n')
        materials.assign(AIRCRAFT, own, name)
    materials.assign(AIRCRAFT, *TANK)
    materials.assign(AIRCRAFT, *POSTS)
    radiators()


if __name__ == '__main__':
    main()
