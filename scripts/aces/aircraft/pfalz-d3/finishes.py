#!/usr/bin/env python3
"""
Gives the parts of the Pfalz D.III that are not fabric materials of their own, in the shipped OBJs: the engine's
castings, cylinders and pipes, the Spandaus, the struts, the wheels' tyres, the fittings and the cowling.

X-Plane's model names no parts, and its engine and guns are 458 and 128 small pieces on one sheet with the
fuselage's lozenge. A piece is a run of faces that share corners (the O/400's `components`); what it is made of is read
from its size and where it lies. Each takes a shared material (materials.py, woods.py) and is mapped across itself
at the scale of that material's picture.

    finishes.py

Run with Python's -I; needs numpy, scipy and Pillow. Run it again and nothing moves.
"""
import glob, importlib.util, os, sys
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
SCRIPTS = os.path.dirname(os.path.dirname(HERE))
sys.path[:0] = [SCRIPTS, os.path.join(SCRIPTS, 'surfaces')]


def borrowed(name, *path):
    """A script of another aircraft's, loaded by path, so that nothing of it is copied here."""
    spec = importlib.util.spec_from_file_location(name, os.path.join(SCRIPTS, 'aircraft', *path))
    module = importlib.util.module_from_spec(spec)
    sys.path.insert(0, os.path.join(SCRIPTS, 'aircraft', path[0]))
    spec.loader.exec_module(module)
    return module


o400 = borrowed('o400_finishes', 'handley-page-o400', 'finishes.py')
Obj = o400.Obj
FOLDER = os.path.normpath(os.path.join(SCRIPTS, '..', '..', 'target', 'aces', 'models', 'aircraft', 'pfalz-d3'))
M = 'aircraft/pfalz-d3/'
SKIN = M + 'pfalz'
PANEL = M + 'panel'

SPRUCE, STEEL, ENGINE, CASTING, GUNSTEEL, RUBBER, ALUMINIUM, ENAMEL, BRASS = (
    'aircraft/common/spruce', M + 'iron', M + 'jacket', 'aircraft/common/casting', 'aircraft/common/gunsteel',
    'aircraft/common/rubber', 'aircraft/common/aluminium', 'aircraft/common/enamel', 'aircraft/common/brass')
RADIATOR, COPPER = 'aircraft/common/radiator', 'aircraft/common/copper'
# the shared steel is a tinfoil glitter on a turnbuckle or a hinge: the aircraft's own iron, dull and dark, stands in for it
# the shared engine is rust and white flecks in the sun: a Mercedes' cylinders are blue-black jackets, its own 'jacket'
EXHAUST = M + 'exhaust'                             # pipes and manifold: burnt black steel, without the shared engine's rust
COWL = M + 'cowl'                                   # the nose's sheet: its own dull grey, not the shared bright aluminium
# the metres that one repeat of each picture covers (woods.py's TILE_CM, materials.py's FINISH)
o400.TILE.update({STEEL: (0.15, 0.15), ENGINE: (0.5, 0.5), CASTING: (0.25, 0.25), ENAMEL: (0.25, 0.25),
                  BRASS: (0.1, 0.1), ALUMINIUM: (1.0, 0.25), RADIATOR: (0.098, 0.097), COPPER: (0.15, 0.15), COWL: (1.0, 1.0), EXHAUST: (0.5, 0.5)})


def kind(name, material, faces, lo, hi):
    """What a piece of a file is made of, or None if it stays what it is. `lo`, `hi`: its corners."""
    size, middle = hi - lo, (lo + hi) / 2
    x, y, z = middle
    n = len(faces)
    long = size.max()
    rod = long >= 0.35 and np.sort(size)[1] <= long / 8
    if name.startswith('aileron'):
        return None
    if name.startswith('wing') and 0.4 < y < 0.8 and abs(z) < 0.8 and n > 400 and long > 0.4 and size[1] < 0.15:
        return EXHAUST                                              # the exhaust's horn, which the wing's file holds
    if n == 68 and y > 1.1 and 1.5 < x < 2.4 and 0.2 < abs(z) < 0.7:
        return EXHAUST                                              # the wing's radiator and its tank, in dark matt steel: louvres in grey sheet flash white
    if n == 26 and y > 1.1 and 1.5 < x < 2.4 and 0.2 < abs(z) < 0.7:
        return EXHAUST                                              # the radiator's slats: dark, and matt
    if name == 'wheels.obj':
        return RUBBER if n > 1000 else STEEL if n < 100 else None
    if name == 'propeller-hub.obj':
        return COWL
    if name in ('rudder-2.obj', 'elevator-2.obj', 'elevator-3.obj'):
        return SPRUCE                                                   # the sternpost and the elevators' frames, in wood
    if name.startswith(('elevator', 'rudder')):
        return STEEL if long < 0.12 else None
    if name == 'tail.obj':
        if material == PANEL:
            return STEEL if rod else None
        if size[0] > 0.8 and size[1] < 0.25 and abs(z) < 0.1:
            return SPRUCE if size[1] > 0.1 else RUBBER                  # the skid, and its bungee
        if size[0] > 0.5 and size[1] > 0.3 and size[2] < 0.1:
            return None                                                 # the fin's plate: skin, laid out by skin.py
        if n >= 200 and long < 0.2:
            return None                                                 # the cables' fairings: skin, painted the hull's grey
        return STEEL if long < 0.12 or n < 150 else None                # the horns, hinges and cables stay iron
    if name.startswith('wing'):
        if material == PANEL:
            return STEEL
        if n == 768 or (size[1] > 0.8 and n > 100) or (size[1] > 0.45 and n >= 200):
            return SPRUCE                                               # the interplane struts
        if size[1] > 0.1 and n < 700:
            return COWL                                                 # a filler's post, in dull sheet metal
        return STEEL if n < 700 else None
    # pfalz-d3.obj
    if material == PANEL:
        if x > 1.85 and y > 0.3:
            return EXHAUST                                              # the engine's pipes, which wore the cockpit's atlas
        return STEEL if rod else None
    if n >= 1200 and size[0] > 1.0:
        return None                                                     # the fuselage's skin, the centre section
    if 1.0 < x < 2.6 and lo[1] < 0.85 and hi[1] > 1.0 and size[1] > 0.35 and hi[2] - lo[2] < 1.0 and n < 1200:
        return SPRUCE                                                   # the centre-section struts
    if lo[1] > 0.95 and n > 100:
        return EXHAUST                                                  # the radiator's hoses
    if 0.45 < x < 2.2 and 0.45 < y < 0.9 and abs(z) < 0.3:
        return GUNSTEEL
    if abs(y) > 1.0 and size[2] > 1.2:
        return SPRUCE if size[0] > 0.3 else STEEL                       # the axle's fairing, its axle
    if x > 2.05 and y > 0.3:
        if abs(z) > 0.35 and y > 0.55:
            return EXHAUST                                              # the collector's joint: no rust, no glitter
        if long > 1.0:
            return COWL                                                 # the cowl's top
        if size[1] > 0.25 and size[0] < 0.2:
            return ENGINE                                               # a cylinder
        if long > 0.3 and not rod:
            return EXHAUST if lo[1] > 0.5 else CASTING                   # the exhaust is dark; the crankcase below it is cast
        return STEEL if long < 0.04 else EXHAUST if rod else ENGINE                        # pipes and jackets are black enamel
    if x > 3.3:
        return COWL
    return STEEL


BOXED = (ALUMINIUM, CASTING, RADIATOR, COPPER, COWL, EXHAUST)

# The cowling's rear edge: forward of this, the fuselage's shell is the engine's metal panels. Its sides' edge slants
# back at the bottom, as the source's black panels did.
COWL_X = 1.5
COWL_SLANT = (-0.1, -0.3, 1.15)                 # from this height, its edge runs back to the x at the second's


def cowling(obj, group):
    """The faces of the fuselage forward of the cowl's edge, and those behind it."""
    behind, ahead = [], []
    for face in group:
        x, y, _ = np.mean([obj.p[c[0] - 1] for c in face], axis=0)
        edge = np.interp(y, (COWL_SLANT[1], COWL_SLANT[0]), (COWL_SLANT[2], COWL_X))
        (ahead if x > edge else behind).append(face)
    return behind, ahead


def lay_boxed(obj, faces, material):
    """Maps faces across the two axes that face the most, at the scale of the material's picture, u toward the nose
    where it can be: a large part reads as one piece of sheet, and not as a mosaic of its faces."""
    tile = o400.TILE[material]
    out = obj.groups.setdefault(material, [])
    for face in faces:
        p = np.array([obj.p[c[0] - 1] for c in face])
        i, j = [k for k in range(3) if k != int(np.argmax(np.abs(obj.facing(face))))]
        out.append([(v, obj.texture((round(obj.p[v - 1][i] / tile[0], 5), round(obj.p[v - 1][j] / tile[1], 5))), n)
                    for v, _, n in face])


def centre_hub():
    """The propeller's hub is 3 mm off the axis that it turns about: move it onto it, by the middle of the biggest circle
    that it is round in."""
    sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..'))
    import acaxes
    path = os.path.join(FOLDER, 'propeller-hub.obj')
    verts, faces = acaxes.read_obj(path)
    rounds = [r for r in (acaxes.round_mesh(m[:, 1:3]) for m in acaxes.meshes(verts, faces)) if r]
    if not rounds:
        return
    c = max(rounds, key=lambda r: r[1])[0]
    if np.linalg.norm(c) < 0.0002:
        return
    out = []
    for line in open(path).read().split('\n'):
        t = line.split()
        if t and t[0] == 'v':
            t[2], t[3] = '%.5f' % (float(t[2]) - c[1]), '%.5f' % (float(t[3]) - c[0])
            line = ' '.join(t)
        out.append(line)
    open(path, 'w').write('\n'.join(out))


def lift_rods():
    """The elevator's rods run along the floor a centimetre above the belly, whose flat faces cut through them: an end
    showed under the fuselage. Lift the four lengths 3 cm, once: the rods are 12 mm wide, on the centre line."""
    path = os.path.join(FOLDER, 'pfalz-d3.obj')
    lines = open(path).read().split('\n')
    rod = lambda t: (t and t[0] == 'v' and 0.004 < abs(float(t[3])) < 0.008 and -0.40 < float(t[2]) < -0.09
                     and -1.54 < float(t[1]) < 1.35)
    found = [line.split() for line in lines if rod(line.split())]
    if not any(abs(float(t[1]) - 0.498) < 0.002 and float(t[2]) < -0.345 for t in found):
        return                                                      # lifted already
    for i, line in enumerate(lines):
        t = line.split()
        if rod(t):
            t[2] = '%.5f' % (float(t[2]) + 0.03)
            lines[i] = ' '.join(t)
    open(path, 'w').write('\n'.join(lines))


def shrink_lining():
    """The fuselage has a lining, a shell of the cockpit's atlas just inside the skin, and a bulkhead behind the seat
    as wide as the skin's widest: where the skin's flat faces cut a corner, they came through under the belly as a
    black and white chip. Draw the lining in by a fortieth and the bulkhead by a twelfth, about the fuselage's middle,
    once: parts already narrower (0.44 m and 0.33 m a side) are left alone."""
    path = os.path.join(FOLDER, 'pfalz-d3.obj')
    obj = Obj(path)
    scale = {}
    for group in o400.components(obj, obj.groups.get(PANEL, [])):
        p = np.array([obj.p[c[0] - 1] for face in group for c in face])
        wide = np.abs(p[:, 2]).max()
        by = (0.975 if len(group) > 1000 and np.ptp(p[:, 0]) > 5.0 and wide >= 0.44 else
              0.92 if np.ptp(p[:, 0]) < 0.03 and abs(p[:, 0].mean() + 0.017) < 0.02 and wide >= 0.33 else None)
        if by:
            scale.update({c[0]: by for face in group for c in face})
    if not scale:
        return
    n = 0
    lines = open(path).read().split('\n')
    for i, line in enumerate(lines):
        t = line.split()
        if t and t[0] == 'v':
            n += 1
            if n in scale:
                t[2], t[3] = '%.5f' % (0.2 + (float(t[2]) - 0.2) * scale[n]), '%.5f' % (float(t[3]) * scale[n])
                lines[i] = ' '.join(t)
    open(path, 'w').write('\n'.join(lines))


def main():
    totals = {}
    centre_hub()
    lift_rods()
    shrink_lining()
    for path in sorted(glob.glob(os.path.join(FOLDER, '*.obj'))):
        obj = Obj(path)
        name = os.path.basename(path)
        moved = {}
        for material in (SKIN, PANEL):
            faces = obj.groups.get(material)
            if not faces:
                continue
            kept = []
            for group in o400.components(obj, faces):
                p = np.array([obj.p[c[0] - 1] for face in group for c in face])
                if name == 'pfalz-d3.obj' and material == SKIN and len(group) > 1200 and np.ptp(p[:, 1]) > 1.0:
                    group, cowl = cowling(obj, group)           # the fuselage's, which the cowl is part of
                    moved.setdefault(COWL, []).extend(cowl)
                    kept.extend(group)
                    continue
                target = kind(name, material, group, p.min(0), p.max(0))
                if target:
                    moved.setdefault(target, []).extend(group)
                else:
                    kept.extend(group)
            if name != 'propeller.obj':
                obj.groups[material] = kept
        for target, faces in moved.items():
            (lay_boxed if target in BOXED else o400.lay_rods)(obj, faces, target)
            totals[target] = totals.get(target, 0) + len(faces)
        obj.groups = {k: v for k, v in obj.groups.items() if v}
        obj.write()
    print(', '.join('%d faces to %s' % (n, m) for m, n in sorted(totals.items())) or 'the parts have their materials')


if __name__ == '__main__':
    main()
