#!/usr/bin/env python3
"""
The Sopwith Camel's wood, wheels and airscrew, in the shipped OBJs.

FlightGear stretches one tile of an orange wood over each strut, whatever its length, paints the airscrew
in the same tile tinted red, and draws the wheel covers from a second, salmon copy of the fuselage's sheet.
Here the interplane, cabane and undercarriage struts and the tail skid move to the shared spruce
(woods.py), wrapped at its scale with the grain along each; the airscrew to a material of its own,
`propeller`, laminated mahogany drawn on the blades as they are carved; the wheel covers to `disc`, doped
fabric in the fuselage's green; the tyres to the shared rubber; the two Vickers, which wore one black texel,
to the shared blued steel; and the wings' and tailplane's undersides, which wore their tops' texels, to a cream
sheet of their own, `underside`, their edges to the covers' linen.

    finishes.py

Run with Python's -I; needs numpy, scipy and Pillow. The laying and the airscrew's painting are
acpainters.py's, imported and not copied. Run it again and no face moves: those it moved
are no longer of the materials it reads; only the textures are written again, the same.
"""
import glob, importlib.util, os, zlib
import numpy as np
from PIL import Image

HERE = os.path.dirname(os.path.abspath(__file__))
FOLDER = os.path.normpath(os.path.join(HERE, '..', '..', '..', '..', 'target', 'aces', 'models', 'aircraft',
                                       'sopwith-camel'))
M = 'aircraft/sopwith-camel/'

spec = importlib.util.spec_from_file_location('acpainters', os.path.join(HERE, '..', '..', 'acpainters.py'))
painters = importlib.util.module_from_spec(spec)
spec.loader.exec_module(painters)
painters.FOLDER, painters.M = FOLDER, M
painters.PLY = 0.027                           # eight laminations through a boss of 20 cm
painters.FINISH = dict(painters.FINISH, disc=(1.0, 1.0, 1.25), propeller=(0.75, 1.25, 3.0))
X, UP, ACROSS = painters.X, painters.UP, painters.ACROSS

SPRUCE, WOOD_TILE = 'woods/spruce', 1.6     # woods.py's tile, in metres
PC10 = (79.5, 80.0, 64.5)                   # the linen's drab olive, as pc10.py paints it
MAHOGANY = (62.8, 33.1, 17.8)               # the airscrew's wood, whatever tone WOODS are
WOODS = ((27.0, 17.0, 11.0), (36.0, 24.0, 14.0))     # its plies as they are first painted, before mahogany()
PLIES = 0.55                                # how much of the plies' contrast is kept: at full they stood as stripes

# The undersides, clear-doped linen with rib tapes and, under the lower wing alone, the roundels (photographs: Hendon's
# F6314 from below, NASM's B6291). The source drew them from the tops' texels, so that they wore the tops' olive and
# its roundels. Here they have a sheet of their own, laid out by place: each band is one wing or the tailplane, its
# two halves on the same texels about the centre line; u runs out along the span, down the sheet runs aft.
CREAM = (212.0, 202.0, 178.0)               # clear-doped linen: at the B.E.12's (190, 177, 145) it read khaki in the
                                            # wing's shade beside the clear-doped belly; the viewer's warm light keeps
                                            # less of blue (0.47) than of red and green (0.56), so the cream is paler
UNDER, SCALE, MARGIN = 1024, 235.0, 6.0     # the sheet's texels, texels a metre (the tops' are about 240), first column
BANDS = dict(upper=(8, 2.40, 0.95, 4.3),    # first row, foremost and aftmost x, half span: metres
             lower=(365, 1.95, 0.50, 4.3),
             tail=(722, -1.66, -2.78, 1.3))
RIBS = dict(upper=0.26, lower=0.26, tail=0.24)          # metres between rib tapes, the surfaces recipe's combs
TAPE_WIDTH = 0.035
ROUNDEL = (1.225, 3.3, 1.10)                # under the lower wing: its middle's x and distance out, its width
RINGS = [(1.0, (92.0, 103.0, 136.0)), (0.68, (236.0, 234.0, 226.0)), (0.28, (205.0, 60.0, 46.0))]  # the tops' own
LINEN = (1.0, 1.0, 1.5)                     # roughness, hardness, specularity: the fleet's linen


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
        for part in painters.pieces(places):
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
    for part in painters.pieces(places):
        some = [places[i] for i in part]
        if painters.long(some):
            uvs = wrap(some)
        else:
            c = np.concatenate(some)
            along = int(np.argmax(np.ptp(c, axis=0)))
            seed = zlib.crc32(np.round(c.mean(0), 2).tobytes())
            offset = np.array((seed % 97 / 97.0, seed % 89 / 89.0))
            uvs = []
            for p in some:
                flat = [a for a in (X, UP, ACROSS) if a != int(np.argmax(np.abs(painters.facing(p))))]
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
        n = painters.facing(p)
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
    for part in painters.pieces(places):
        size = np.ptp(np.concatenate([places[i] for i in part]), axis=0)
        if min(size[X], size[UP]) > 0.6:
            for i, laid in zip(part, painters.lay_tile([places[i] for i in part], painters.RUBBER)):
                out[i] = laid
    return out


def guns(places):
    """The two Vickers, among the fuselage's flat colours: what lies above the decking, either side of the centre
    line. They wore one black texel of the palette, so that neither jacket nor breech showed its shape; the shared
    blued steel takes the light."""
    out = [None] * len(places)
    for part in painters.pieces(places):
        middle = np.concatenate([places[i] for i in part]).mean(0)
        if middle[UP] > 0.58 and 0.05 < abs(middle[ACROSS]) < 0.25:
            for i, laid in zip(part, painters.lay_tile([places[i] for i in part], painters.BLUED)):
                out[i] = laid
    return out


def disc():
    """A wheel cover's doped fabric, a tile: the fuselage's green, clouded, a soft weave, hardly a shine."""
    w = h = 256
    broad, soft = painters.noise((h, w), 30, 1917), painters.noise((h, w), 2.5, 1918)
    colour = np.array(PC10) * (1 + 0.05 * broad + 0.02 * soft)[..., None]
    painters.write_material(FOLDER, M, 'disc', colour, 0.12 * soft, np.dstack((34 * (1 + 0.08 * broad),) * 3),
                     110 + 6 * broad, painters.FINISH['disc'])


def band(m):
    """The undersides' band that a face lies in, by its middle."""
    return 'tail' if m[X] < -1.5 else 'upper' if m[UP] > 0.5 else 'lower'


def under_uv(q, name):
    """A corner's texture coordinates on the undersides' sheet."""
    top, front, back, half = BANDS[name]
    column = MARGIN + min(abs(q[ACROSS]), half) * SCALE
    row = top + (front - np.clip(q[X], back, front)) * SCALE
    return column / UNDER, 1 - row / UNDER


def surfaces(places):
    """The wings' and tailplane's faces of the plan sheet that are not their tops. Those that face down go to the
    undersides' sheet. Those that stand upright, the edges, the tips and the walls at the hinges, go to the wheel
    covers' olive linen: they sampled the upper centre section's texels, which the weathering then shaded as a gap,
    and the centre section wore a thin dark cross of their shapes. The axle's faces, which the surfaces recipe
    splits, stay."""
    out, edges = [None] * len(places), []
    for i, p in enumerate(places):
        m = p.mean(0)
        if m[UP] < -0.9:
            continue
        n = painters.facing(p)
        if n[UP] < -0.5:
            out[i] = ('underside', [under_uv(q, band(m)) for q in p])
        elif n[UP] <= 0.5:
            edges.append(i)
    for i, laid in zip(edges, painters.lay_tile([places[i] for i in edges], 'disc')):
        out[i] = laid
    return out


def underside():
    """The undersides' sheet: the cream linen, faintly clouded; the rib tapes, a shade darker for their dope and
    standing a little; the castor oil that the rotary throws back under the lower wing's roots and the tailplane;
    and the lower wing's roundels, in the tops' own rings and colours."""
    rows, columns = np.mgrid[:UNDER, :UNDER] + 0.5
    broad, soft = painters.noise((UNDER, UNDER), 40, 1960), painters.noise((UNDER, UNDER), 1.5, 1961)
    colour = np.array(CREAM) * (1 + 0.025 * broad + 0.01 * soft)[..., None]
    height = np.zeros((UNDER, UNDER))
    shine = 36 * (1 + 0.04 * broad)
    z = (columns - MARGIN) / SCALE
    for name, (top, front, back, half) in BANDS.items():
        x = front - (rows - top) / SCALE
        here = (rows >= top - 4) & (rows < top + (front - back) * SCALE + 4)
        oil = {'upper': 0.04, 'lower': 0.12, 'tail': 0.08}[name] * np.exp(-(z / 0.8) ** 2) * (1 + 0.5 * broad)
        stained = colour * (1 - oil)[..., None] * np.array((1.0, 0.97, 0.9))
        colour[here] = stained[here]
        if name == 'lower':
            cx, cz, width = ROUNDEL
            rho = np.hypot(x - cx, z - cz) / (width / 2)
            edge = 1.2 / (SCALE * width / 2)
            for radius, paint in RINGS:
                a = np.clip((radius - rho) / edge + 0.5, 0, 1) * here
                colour = colour * (1 - a[..., None]) + np.array(paint) * a[..., None]
                shine = shine * (1 - a) + 44 * a
        d = np.abs((z / RIBS[name] - 0.5) % 1 - 0.5) * RIBS[name]
        tape = np.clip((TAPE_WIDTH / 2 - d) / 0.004 + 0.5, 0, 1) * here
        colour *= (1 - 0.05 * tape)[..., None]
        height += 0.35 * tape
    from scipy import ndimage
    height = ndimage.gaussian_filter(height, 1.5) + 0.02 * soft
    painters.write_material(FOLDER, M, 'underside', colour, height, np.dstack((np.round(shine / 2) * 2,) * 3), 100, LINEN)


def gather(path):
    """Each material's faces in one block of the file. Every move, here and in the other scripts, appends a block, and
    the engine takes each block for a mesh of its own and loads no model of over 64 (MAX_MESH_FACES): the fuselage's
    file had 64, with the shared spruce in four. Returns the blocks there were and are."""
    lines = open(path).read().split('\n')
    head, blocks, material, count = [], {}, None, 0
    for line in lines:
        if line.startswith('usemtl '):
            material = line.split()[1]
            count += 1
        elif line.startswith('f '):
            blocks.setdefault(material, []).append(line)
        elif line:
            head.append(line)
    if count == len(blocks):
        return count, count
    out = head[:]
    for material, faces in blocks.items():
        out += (['usemtl ' + material] if material else []) + faces
    open(path, 'w').write('\n'.join(out) + '\n')
    return count, len(blocks)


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
    total = dict.fromkeys(('struts', 'airscrew', 'covers', 'tyres', 'guns', 'frame', 'wings'), 0)
    for path in paths:
        name = os.path.basename(path)
        if name.startswith('wing-'):
            total['struts'] += painters.move(path, 'wood1_a97617', struts(lambda p: True))
        if name == 'sopwith-camel.obj':
            total['struts'] += painters.move(path, 'wood1', struts(undercarriage))
            total['struts'] += painters.move(path, 'wood1_a97617', struts(spar))
            total['guns'] += painters.move(path, 'palette', guns)
            for wood in ('wood1', 'wood1_a97617'):
                total['frame'] += painters.move(path, wood, frame)
        if name.startswith('rudder'):
            total['struts'] += painters.move(path, 'wood1_521515', struts(lambda p: True))
        if name.startswith('propeller'):
            total['airscrew'] += painters.move(path, 'wood1_a04040', airscrew)
        if name.startswith(('wing-', 'aileron-', 'elevator', 'tail')) or name == 'sopwith-camel.obj':
            total['wings'] += painters.move(path, 'camel_plan', surfaces)
        if name == 'wheels.obj':
            total['covers'] += painters.move(path, 'camel_side_brown', covers)
            total['tyres'] += painters.move(path, 'palette', tyres)
    disc()
    underside()
    painters.propeller([p for p in paths if os.path.basename(p).startswith('propeller')], WOODS, glue=0.2)
    mahogany()
    print(', '.join('%d faces of the %s' % (n, k) for k, n in total.items()))
    for path in paths:
        was, now = gather(path)
        if was != now:
            print('%s: %d blocks of faces, now %d' % (os.path.basename(path), was, now))


if __name__ == '__main__':
    main()
