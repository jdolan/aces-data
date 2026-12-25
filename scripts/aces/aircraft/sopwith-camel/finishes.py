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
from PIL import Image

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
PC10 = (79.5, 80.0, 64.5)                   # the fuselage's drab olive, as pc10.py paints it
MAHOGANY = (62.8, 33.1, 17.8)               # the airscrew's wood, whatever tone the AEG's walnut is drawn in
PLIES = 0.55                                # how much of the plies' contrast is kept: at full they stood as stripes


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


def frame(places):
    """What is left of the fuselage's frame and the cockpit's woodwork, each piece on the spruce at its scale: a
    long piece wrapped, any other laid flat by each face with the grain along the piece's longest axis. The source
    stretched one tile over each, a longeron of two metres as over a block of five centimetres."""
    out = [None] * len(places)
    for part in G.pieces(places):
        some = [places[i] for i in part]
        if G.long(some):
            uvs = wrap(some)
        else:
            c = np.concatenate(some)
            along = int(np.argmax(np.ptp(c, axis=0)))
            seed = zlib.crc32(np.round(c.mean(0), 2).tobytes())
            offset = np.array((seed % 97 / 97.0, seed % 89 / 89.0))
            uvs = []
            for p in some:
                flat = [a for a in (X, UP, ACROSS) if a != int(np.argmax(np.abs(G.facing(p))))]
                a = along if along in flat else flat[0]
                b = flat[0] if flat[1] == a else flat[1]
                uvs.append(p[:, (a, b)] / WOOD_TILE + offset)
        for i, uv in zip(part, uvs):
            out[i] = (SPRUCE, uv)
    return out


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


def edges(path):
    """An aileron's edge faces, which stand upright along its hinge and at its ends, sampled the upper centre
    section's texels, far from the aileron; the weathering shaded those texels as the hinge's gap, and the centre
    section wore the hard-edged shapes of an aileron's edges. Each corner of an edge face takes the UV that the
    aileron's own skin has at that corner. Returns the number of faces changed."""
    lines = open(path).read().split('\n')
    v = np.array([[float(x) for x in l.split()[1:4]] for l in lines if l.startswith('v ')])
    skin, material, at = [], None, {}
    for n, l in enumerate(lines):
        if l.startswith('usemtl '):
            material = l.split()[1]
        elif l.startswith('f ') and material and material.endswith('/camel_plan'):
            corners = [c.split('/') for c in l.split()[1:]]
            p = v[[int(c[0]) - 1 for c in corners]]
            normal = np.cross(p[1] - p[0], p[2] - p[0])
            flat = abs(normal[UP]) > 0.5 * np.linalg.norm(normal)
            skin.append((n, corners, flat))
            if flat:
                for c in corners:
                    at.setdefault(tuple(np.round(v[int(c[0]) - 1], 4)), c[1])
    changed = 0
    for n, corners, flat in skin:
        if not flat:
            new = [[c[0], at.get(tuple(np.round(v[int(c[0]) - 1], 4)), c[1])] + c[2:] for c in corners]
            if new != corners:
                lines[n] = 'f ' + ' '.join('/'.join(c) for c in new)
                changed += 1
    if changed:
        open(path, 'w').write('\n'.join(lines))
    return changed


def mahogany():
    """Lifts the airscrew's wood from the AEG's near-black walnut, drawn for a stronger sun, to varnished mahogany: a
    red brown, its plies still close in tone. The boss's steel plates, which are grey, stay as they are."""
    path = os.path.join(FOLDER, 'propeller.jpg')
    a = np.asarray(Image.open(path).convert('RGB')).astype(float)
    wood = a[..., 0] > 1.4 * a[..., 2]
    mean = a[wood].mean(0)
    a[wood] = np.array(MAHOGANY) * (1 + PLIES * (a[wood] - mean) / mean)
    Image.fromarray(np.clip(a, 0, 255).round().astype(np.uint8)).save(path, quality=92)


def main():
    paths = sorted(glob.glob(os.path.join(FOLDER, '*.obj')))
    total = dict.fromkeys(('struts', 'airscrew', 'covers', 'tyres', 'guns', 'frame', 'edges'), 0)
    for path in paths:
        name = os.path.basename(path)
        if name.startswith('wing-'):
            total['struts'] += G.move(path, 'wood1_a97617', struts(lambda p: True))
        if name == 'sopwith-camel.obj':
            total['struts'] += G.move(path, 'wood1', struts(undercarriage))
            total['struts'] += G.move(path, 'wood1_a97617', struts(spar))
            total['guns'] += G.move(path, 'palette', guns)
            for wood in ('wood1', 'wood1_a97617'):
                total['frame'] += G.move(path, wood, frame)
        if name.startswith('rudder'):
            total['struts'] += G.move(path, 'wood1_521515', struts(lambda p: True))
        if name.startswith('propeller'):
            total['airscrew'] += G.move(path, 'wood1_a04040', airscrew)
        if name.startswith('aileron-'):     # the ailerons alone: with the wings' walls moved too, acsurfaces finds
            total['edges'] += edges(path)   # the OBJ's UVs no longer the source's, and stops
        if name == 'wheels.obj':
            total['covers'] += G.move(path, 'camel_side_brown', covers)
            total['tyres'] += G.move(path, 'palette', tyres)
    disc()
    G.propeller([p for p in paths if os.path.basename(p).startswith('propeller')])
    mahogany()
    print(', '.join('%d faces of the %s' % (n, k) for k, n in total.items()))


if __name__ == '__main__':
    main()
