#!/usr/bin/env python3
"""
Gives the SPAD VII's engine panels a picture of their own, in the shipped OBJs: cowl, painted sheet with its seams
and rivets. finishes.py left them on the skin's picture (texture_cowl), where a rivet is under two texels, the top of
the nose wore the sheet's empty background, and the fabric's weathering lay over the metal.

- the panels are unrolled about the engine's axis, 800 texels to the metre, and what faces ahead or aft is laid flat;
- the picture is drawn from where each texel is on the model, so a seam or a row of rivets runs on unbroken from panel
  to panel: seams at the panels' stations along the nose and along the upper and lower longerons, a row of rivets
  each side of every seam, one camouflage brown over all, as the source paints its nose;
- the louvres' and the exhaust ports' openings (the source's `trous`, a dark grey swatch) go to a dark corner of it;
- the nose's open front, a flat disc of that grey, takes the shared radiator core, as the Le Bourget machine shows it.

The photographs that it goes by are named in surfaces/spad-s7.py. Nothing is drawn from one.

    cowl.py

Run with Python's -I, after finishes.py; needs numpy, scipy and Pillow. Run it again and only the textures are
written, the same.
"""
import glob, importlib.util, os, sys
import numpy as np
from PIL import Image

HERE = os.path.dirname(os.path.abspath(__file__))
SCRIPTS = os.path.dirname(os.path.dirname(HERE))
sys.path[:0] = [SCRIPTS]
import rewood
from acmaps import noise, write_material

spec = importlib.util.spec_from_file_location('acpainters', os.path.join(SCRIPTS, 'acpainters.py'))
painters = importlib.util.module_from_spec(spec)
spec.loader.exec_module(painters)

ROOT = os.path.normpath(os.path.join(SCRIPTS, '..', '..'))
FOLDER = os.path.join(ROOT, 'target', 'aces', 'models', 'aircraft', 'spad-s7')
M = 'aircraft/spad-s7/'
painters.FOLDER, painters.M = FOLDER, M
PLAIN = os.path.join(ROOT, 'build', 'aircraft', 'spad-s7', 'texture_plain.png')     # plain.py's
X, UP, ACROSS = 0, 1, 2
SIZE = 2048
AFT, LENGTH = 1.60, 1.30            # the panels' aft end and the length that half the sheet's width holds
AXIS = 0.11                         # the nose's middle, above the OBJ's origin
REACH = 0.60                        # what faces ahead or aft is laid flat within this of the axis
HOLE = (0.988, 0.988)               # the openings' place in the sheet, in a dark corner
CORE = (0.098, 0.097)               # metres to one repeat of the shared radiator core (materials.py)
FRONT = 2.6                         # an opening that faces ahead, forward of this, is the radiator's face
BROWN = (61.0, 51.0, 37.0)          # the source's nose, its camouflage's brown
FINISH = (1.0, 2.25)           # painted sheet: roughness and specularity
STATIONS = (1.745, 2.07, 2.42, 2.74)    # seams across the nose, metres along it
LONGERONS = (0.47, -0.17)           # seams along it, at these heights on the sides
PITCH, EDGE, RIVET, SEAM = 0.035, 0.012, 0.0035, 0.0012     # rivets: apart, from the seam, radius; a seam's half-width


def lay(p):
    """A face's place in the sheet: unrolled about the axis in its left half, or flat, seen from ahead in the lower
    right quarter and from astern in the upper right."""
    n = painters.facing(p)
    if abs(n[X]) > 0.7:
        u = 0.5 + (p[:, ACROSS] + REACH) / (2 * REACH) * 0.5
        v = (p[:, UP] - AXIS + REACH) / (2 * REACH) * 0.5 + (0.5 if n[X] > 0 else 0.0)
        return list(zip(u, v))
    turn = np.arctan2(p[:, ACROSS], -(p[:, UP] - AXIS)) / (2 * np.pi)      # 0 underneath, where the sheet's seam is
    if np.ptp(turn) > 0.5:
        turn[turn < 0] += 1
    return list(zip((p[:, X] - AFT) / LENGTH * 0.5, turn + 0.5))


def move(path, plain):
    """Moves a file's faces of texture_cowl to cowl, laid out afresh: the openings, which the plain skin paints a
    neutral dark grey, to the dark corner."""
    body, rest = rewood.read_obj(path)
    v = np.array([[float(a) for a in l.split()[1:4]] for l in body if l.startswith('v ')])
    vt = np.array([[float(a) for a in l.split()[1:3]] for l in body if l.startswith('vt ')])
    size = plain.shape[0]
    fresh, laid, core, gone, material = [], [], [], set(), None
    for k, line in enumerate(body):
        if line.startswith('usemtl '):
            material = line.split()[1]
        elif line.startswith('f ') and material == M + 'texture_cowl':
            corners = [c.split('/') for c in line.split()[1:]]
            p = v[[int(c[0]) - 1 for c in corners]]
            at = vt[[int(c[1]) - 1 for c in corners]].mean(0) % 1
            colour = plain[int((1 - at[1]) * size) % size, int(at[0] * size) % size]
            hole = colour.max() < 45 and np.ptp(colour) < 6
            face = hole and abs(painters.facing(p)[X]) > 0.7 and p[:, X].min() > FRONT
            new = [(q[ACROSS] / CORE[0], q[UP] / CORE[1]) for q in p] if face else [HOLE] * len(p) if hole else lay(p)
            for c, one in zip(corners, new):
                fresh.append('vt %.5f %.5f' % tuple(one))
                c[1] = str(len(vt) + len(fresh))
            (core if face else laid).append('f ' + ' '.join('/'.join(c) for c in corners))
            gone.add(k)
    if not laid and not core:
        return 0
    kept = [l for k, l in enumerate(body) if k not in gone]
    kept = [l for i, l in enumerate(kept)
            if not l.startswith('usemtl ') or next((x for x in kept[i + 1:] if x[:2] == 'f ' or x[:7] == 'usemtl '), '')[:2] == 'f ']
    while kept and not kept[-1]:
        kept.pop()
    new = {M + 'cowl': laid}
    if core:
        new['aircraft/common/radiator'] = core
    rewood.write_obj(path, kept, rest, len(vt), fresh, new)
    return len(laid) + len(core)


def near(d, width):
    """1 on a line, falling to 0 at `width` from it."""
    return np.clip(1 - np.abs(d) / width, 0, 1)


def paint(paths):
    """The cowl's picture, from where each texel is on the model."""
    faces = [f for path in paths for f in painters.faces_of(path, 'cowl')]
    faces = [(p, uv) for p, uv in faces if not np.allclose(uv, HOLE, atol=1e-3)]
    uvs, places = [], []
    for p, uv in faces:
        uvs.append(uv)
        places.append(p)
        if uv[:, 0].max() < 0.5 and uv[:, 1].max() > 1:         # across the sheet's seam: at its foot too
            uvs.append(uv - (0, 1))
            places.append(p)
    pos, nrm = painters.raster(SIZE, uvs, places)
    x, y, z = pos[..., X], pos[..., UP], pos[..., ACROSS]
    side = np.abs(nrm[..., ACROSS]) > np.abs(nrm[..., UP])     # a texel of the nose's sides, not its top or belly
    flat = np.abs(nrm[..., X]) > 0.7
    along = np.where(side, y, z)                                # the way a seam across the nose runs, there
    line = np.zeros((SIZE, SIZE))
    rivet = np.zeros((SIZE, SIZE))

    def dots(off, run):
        """Rivets PITCH apart along `run`, on the line where `off` is 0."""
        return np.clip(1.4 - np.hypot(off, (run + PITCH / 2) % PITCH - PITCH / 2) / RIVET, 0, 1)

    for s in STATIONS:
        line = np.maximum(line, near(x - s, SEAM) * ~flat)
        for edge in (-EDGE, EDGE):
            rivet = np.maximum(rivet, dots(x - s - edge, along) * ~flat)
    for h in LONGERONS:
        on = side & ~flat
        line = np.maximum(line, near(y - h, SEAM) * on)
        for edge in (-EDGE, EDGE):
            rivet = np.maximum(rivet, dots(y - h - edge, x) * on)
    rivet = np.clip(rivet, 0, 1)
    broad, fine = noise((SIZE, SIZE), 90, 1917), noise((SIZE, SIZE), 1.0, 1918)
    streak = noise((SIZE, SIZE), (60, 3), 1919)                 # a little dirt drawn down the sides
    tone = 1 + 0.035 * broad + 0.008 * fine + 0.008 * streak
    colour = np.array(BROWN) * (tone * (1 - 0.45 * line) * (1 - 0.12 * rivet))[..., None]
    # a rivet's head catches the light: its top a shade lighter
    colour += 10 * np.clip(rivet - 0.6, 0, 1)[..., None]
    height = 1.6 * np.clip(rivet, 0, 1) ** 0.7 - 1.2 * line
    shine = 42 * (1 + 0.05 * broad) * (1 - 0.4 * line)
    gloss = 150 + 6 * broad
    u, w = np.meshgrid((np.arange(SIZE) + 0.5) / SIZE, 1 - (np.arange(SIZE) + 0.5) / SIZE)
    dark = (u > 0.975) & (w > 0.975)                            # the openings: the engine bay's dark
    colour[dark] = (17.0, 16.0, 15.0)
    height[dark] = 0
    shine[dark] = 10
    # the shine is a reflectance (carries the finish's old gain of 1.5)
    write_material(FOLDER, M, 'cowl', colour, height, (np.dstack((shine,) * 3)) *
                       np.expand_dims(1.5 * (8 / ((1 + 2.25 * np.where(dark, 60, gloss) / 255) ** 4 + 2)) ** (1 / 2.2), -1),
                   np.where(dark, 60, gloss), FINISH)


def main():
    paths = sorted(glob.glob(os.path.join(FOLDER, '*.obj')))
    plain = np.asarray(Image.open(PLAIN).convert('RGB')).astype(float)
    moved = sum(move(path, plain) for path in paths)
    paint(paths)
    for file in glob.glob(os.path.join(FOLDER, 'texture_cowl*.mat')):       # the skin's alias, which nothing wears now
        os.remove(file)
    print('%d cowl faces' % moved if moved else 'the cowl has its material')


if __name__ == '__main__':
    main()
