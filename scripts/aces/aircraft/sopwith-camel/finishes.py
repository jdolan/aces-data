#!/usr/bin/env python3
"""
The Sopwith Camel's wood, wheels and airscrew, in the shipped OBJs.

FlightGear stretches one tile of an orange wood over each strut, whatever its length, paints the airscrew
in the same tile tinted red, and draws the wheel covers from a second, salmon copy of the fuselage's sheet.
Here the interplane, cabane and undercarriage struts and the tail skid move to the shared spruce
(woods.py), wrapped at its scale with the grain along each; the airscrew to a material of its own,
`propeller`, laminated mahogany drawn on the blades as they are carved; the wheel covers to `disc`, doped
fabric in the fuselage's green; the tyres to the shared rubber; and the two Vickers, which wore one black texel,
to the shared blued steel.

    finishes.py

Run with Python's -I; needs numpy, scipy and Pillow. The laying and the airscrew's painting are the AEG
G.IV's (aircraft/aeg-g4/metals.py), imported and not copied. Run it again and no face moves: those it moved
are no longer of the materials it reads; only the textures are written again, the same.
"""
import glob, importlib.util, os, zlib
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
FOLDER = os.path.normpath(os.path.join(HERE, '..', '..', '..', '..', 'target', 'aces', 'models', 'aircraft',
                                       'sopwith-camel'))
M = 'aircraft/sopwith-camel/'

spec = importlib.util.spec_from_file_location('aeg_metals', os.path.join(HERE, '..', 'aeg-g4', 'metals.py'))
G = importlib.util.module_from_spec(spec)
spec.loader.exec_module(G)
G.FOLDER, G.M = FOLDER, M
G.PLY = 0.027                           # eight laminations through a boss of 20 cm
G.FINISH = dict(G.FINISH, disc=(1.0, 1.0, 1.25))
X, UP, ACROSS = G.X, G.UP, G.ACROSS

SPRUCE, WOOD_TILE = 'woods/spruce', 1.6     # woods.py's tile, in metres
PC10 = (71.0, 84.0, 77.0)                   # the fuselage's green, from the clean sheet


def wrap(some):
    """A strut's faces wrapped about its length on the wood at its true scale: u along it, v about it."""
    points = np.concatenate(some)
    middle = points.mean(0)
    c = points - middle
    axes = np.linalg.svd(c, full_matrices=False)[2]
    round_ = np.hypot(c @ axes[1], c @ axes[2]).mean()
    seed = zlib.crc32(np.round(middle, 2).tobytes())            # each strut of another stretch of the wood
    offset = np.array((seed % 97 / 97.0, seed % 89 / 89.0))
    out = []
    for p in some:
        q = p - middle
        phi = np.arctan2(q @ axes[2], q @ axes[1])
        if np.ptp(phi) > np.pi:
            phi[phi < 0] += 2 * np.pi
        out.append(np.stack([q @ axes[0], phi * round_], -1) / WOOD_TILE + offset)
    return out


def struts(chosen):
    """A layer that wraps the parts that `chosen` takes, given a part's corners, onto the spruce."""
    def lay(places):
        out = [None] * len(places)
        for part in G.pieces(places):
            some = [places[i] for i in part]
            if chosen(np.concatenate(some)):
                for i, uv in zip(part, wrap(some)):
                    out[i] = (SPRUCE, uv)
        return out
    return lay


def undercarriage(p):
    """The undercarriage's legs, among the fuselage's wood: what is below the lower wing."""
    return p[:, UP].mean() < -0.5


def spar(p):
    """The centre section's spar across its cutout, among the fuselage's frame: what stands above the cabane."""
    return p[:, UP].mean() > 1.0


def airscrew(places):
    """The airscrew's faces on a sheet of their own: its front on the left half and its back on the right, each as
    seen along the shaft; the boss's rim between them."""
    out = []
    for p in places:
        n = G.facing(p)
        if abs(n[X]) < 0.35 and np.abs(p[:, (UP, ACROSS)]).max() < 0.16:
            s = ACROSS if abs(n[UP]) > abs(n[ACROSS]) else UP
            out.append(('propeller', [(0.5 + q[X] / 3.0, 0.5 + q[s] / 2.8) for q in p]))
        else:
            out.append(('propeller', [((0.25 if n[X] >= 0 else 0.75) + q[ACROSS] / 1.0, 0.5 + q[UP] / 2.8)
                                      for q in p]))
    return out


def covers(places):
    """The wheels' covers, flat across each."""
    return [('disc', [(q[X] / 0.5, q[UP] / 0.5) for q in p]) for p in places]


def tyres(places):
    """The tyres, among the wheels' flat colours: rings over 60 cm across."""
    out = [None] * len(places)
    for part in G.pieces(places):
        size = np.ptp(np.concatenate([places[i] for i in part]), axis=0)
        if min(size[X], size[UP]) > 0.6:
            for i, laid in zip(part, G.lay_tile([places[i] for i in part], G.RUBBER)):
                out[i] = laid
    return out


def guns(places):
    """The two Vickers, among the fuselage's flat colours: what lies above the decking, either side of the centre
    line. They wore one black texel of the palette, so that neither jacket nor breech showed its shape; the shared
    blued steel takes the light."""
    out = [None] * len(places)
    for part in G.pieces(places):
        middle = np.concatenate([places[i] for i in part]).mean(0)
        if middle[UP] > 0.58 and 0.05 < abs(middle[ACROSS]) < 0.25:
            for i, laid in zip(part, G.lay_tile([places[i] for i in part], G.BLUED)):
                out[i] = laid
    return out


def disc():
    """A wheel cover's doped fabric, a tile: the fuselage's green, clouded, a soft weave, hardly a shine."""
    w = h = 256
    broad, soft = G.noise((h, w), 30, 1917), G.noise((h, w), 2.5, 1918)
    colour = np.array(PC10) * (1 + 0.05 * broad + 0.02 * soft)[..., None]
    G.write_material(FOLDER, M, 'disc', colour, 0.12 * soft, np.dstack((34 * (1 + 0.08 * broad),) * 3),
                     110 + 6 * broad, G.FINISH['disc'])


def main():
    paths = sorted(glob.glob(os.path.join(FOLDER, '*.obj')))
    total = dict.fromkeys(('struts', 'airscrew', 'covers', 'tyres', 'guns'), 0)
    for path in paths:
        name = os.path.basename(path)
        if name.startswith('wing-'):
            total['struts'] += G.move(path, 'wood1_a97617', struts(lambda p: True))
        if name == 'sopwith-camel.obj':
            total['struts'] += G.move(path, 'wood1', struts(undercarriage))
            total['struts'] += G.move(path, 'wood1_a97617', struts(spar))
            total['guns'] += G.move(path, 'palette', guns)
        if name.startswith('rudder'):
            total['struts'] += G.move(path, 'wood1_521515', struts(lambda p: True))
        if name.startswith('propeller'):
            total['airscrew'] += G.move(path, 'wood1_a04040', airscrew)
        if name == 'wheels.obj':
            total['covers'] += G.move(path, 'camel_side_brown', covers)
            total['tyres'] += G.move(path, 'palette', tyres)
    disc()
    G.propeller([p for p in paths if os.path.basename(p).startswith('propeller')])
    print(', '.join('%d faces of the %s' % (n, k) for k, n in total.items()))


if __name__ == '__main__':
    main()
