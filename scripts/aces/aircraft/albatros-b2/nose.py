#!/usr/bin/env python3
"""
Gives the Albatros B.II's nose a picture of its own, in the shipped OBJ: painted sheet with its joints, rivets and
hatches. shared.py left it on a plain grey (cowl), on which it read as one bare lump. After the SPAD VII's cowl.py.

- the nose's panels (the cowl's faces about the engine and the cockpits' deck) go to the material `nose`, unrolled about
  the engine's axis; what faces ahead or aft is laid flat. The other parts on `cowl` (the tank and pipes on the upper
  wing, the small covers aft) stay on its plain grey;
- its louvres are the model's own: two scoops each side, 24 cm tall and a centimetre or two proud. They are whole and
  two-sided (their only open edges are a rounding crack, a tenth of a millimetre wide); their mouths, the small faces
  that look aft, are painted the engine bay's dark;
- the picture is drawn from where each texel is on the model, so a joint or a row of rivets runs on unbroken: joints
  across the nose at the panels' stations and along it where the top sheet meets the sides, a row of rivets each side
  of every joint, and an oval hatch on each side, as Malmen's Sk 1 and Vienna's B.II have (photos/albatros-b2).

Nothing is drawn from a photograph.

    nose.py

Run with Python's -I, after shared.py and smooth.py; needs numpy, scipy and Pillow. Run it again and only the textures
are written, the same.
"""
import collections, importlib.util, os, sys
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
SCRIPTS = os.path.dirname(os.path.dirname(HERE))
sys.path[:0] = [SCRIPTS]
import rewood
from acmaps import noise, write_material

spec = importlib.util.spec_from_file_location('acpainters', os.path.join(SCRIPTS, 'acpainters.py'))
painters = importlib.util.module_from_spec(spec)
spec.loader.exec_module(painters)

ROOT = os.path.normpath(os.path.join(SCRIPTS, '..', '..'))
FOLDER = os.path.join(ROOT, 'target', 'aces', 'models', 'aircraft', 'albatros-b2')
PATH = os.path.join(FOLDER, 'albatros-b2.obj')
M = 'aircraft/albatros-b2/'
painters.FOLDER, painters.M = FOLDER, M
X, UP, ACROSS = 0, 1, 2
SIZE = 2048
AFT, LENGTH = 1.15, 2.65            # the panels' aft end and the length that half the sheet's width holds
AXIS = 0.17                         # the nose's middle, above the OBJ's origin
REACH = 0.60                        # what faces ahead or aft is laid flat within this of the axis
GREY = (88.0, 87.0, 83.0)           # the cowl's plain grey (shared.py cowl()): the Sk 1's pale nose
FINISH = (1.0, 2.0)            # painted sheet: roughness and specularity
STATIONS = (2.42, 2.95, 3.38)       # joints across the nose, metres along it
LONGERONS = (0.34,)                 # the joint along it, where the top sheet meets the sides
HATCH = (3.16, 0.02, 0.13, 0.085)   # an oval hatch on each side: its middle along and up, its half-length and half-height
LOUVRES = (2.70, 2.88, 0.42)        # the scoops' mouths: faces that look aft, from..to along the nose, this far out
PITCH, EDGE, RIVET, SEAM = 0.04, 0.013, 0.004, 0.0015       # rivets: apart, from the joint, radius; a joint's half-width


def panel(p):
    """Whether a face of the cowl's material is the nose's: about the engine or the cockpits' deck."""
    return p[:, X].min() > 1.2 and p[:, UP].max() < 0.72 and np.abs(p[:, ACROSS]).max() < 0.5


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


def move():
    """Moves the nose's faces from cowl to nose, laid out afresh."""
    body, rest = rewood.read_obj(PATH)
    v = np.array([[float(a) for a in l.split()[1:4]] for l in body if l.startswith('v ')])
    vts = sum(l.startswith('vt ') for l in body)
    fresh, laid, kept, material = [], [], [], None

    def place(p):
        out = []
        for one in lay(p):
            fresh.append('vt %.5f %.5f' % tuple(one))
            out.append(str(vts + len(fresh)))
        return out

    for line in body:
        if line.startswith('usemtl '):
            material = line.split()[1]
        elif line.startswith('f ') and material == M + 'cowl':
            corners = [c.split('/') for c in line.split()[1:]]
            p = v[[int(c[0]) - 1 for c in corners]]
            if panel(p):
                for c, t in zip(corners, place(p)):
                    c[1] = t
                laid.append('f ' + ' '.join('/'.join(c) for c in corners))
                continue
        kept.append(line)
    if not laid:
        return 0
    kept = [l for i, l in enumerate(kept)
            if not l.startswith('usemtl ') or next((x for x in kept[i + 1:] if x[:2] == 'f ' or x[:7] == 'usemtl '), '')[:2] == 'f ']
    while kept and not kept[-1]:
        kept.pop()
    rewood.write_obj(PATH, kept, rest, vts, fresh, {M + 'nose': laid})
    return len(laid)


def near(d, width):
    """1 on a line, falling to 0 at `width` from it."""
    return np.clip(1 - np.abs(d) / width, 0, 1)


def paint():
    """The nose's picture, from where each texel is on the model."""
    uvs, places = [], []
    # the inner faces first (the engine's bed, under the sheet, unrolls onto the same texels), so that the outer win
    faces = sorted(painters.faces_of(PATH, 'nose'), key=lambda f: np.hypot(f[0][:, UP] - AXIS, f[0][:, ACROSS]).mean())
    for p, uv in faces:
        uvs.append(uv)
        places.append(p)
        if uv[:, 0].max() < 0.5 and uv[:, 1].max() > 1:         # across the sheet's seam: at its foot too
            uvs.append(uv - (0, 1))
            places.append(p)
    pos, nrm = painters.raster(SIZE, uvs, places)
    x, y, z = pos[..., X], pos[..., UP], pos[..., ACROSS]
    side = np.abs(z) > 0.2                                      # a texel of the nose's sides: by place, the nose is round
    flat = np.abs(nrm[..., X]) > 0.7
    girth = np.arctan2(z, y - AXIS) * 0.45                      # the way a joint across the nose runs: metres round it
    line = np.zeros((SIZE, SIZE))
    rivet = np.zeros((SIZE, SIZE))

    def dots(off, run):
        """Rivets PITCH apart along `run`, on the line where `off` is 0."""
        return np.clip(1.4 - np.hypot(off, (run + PITCH / 2) % PITCH - PITCH / 2) / RIVET, 0, 1)

    for s in STATIONS:
        line = np.maximum(line, near(x - s, SEAM) * ~flat)
        for edge in (-EDGE, EDGE):
            rivet = np.maximum(rivet, dots(x - s - edge, girth) * ~flat)
    for h in LONGERONS:
        on = side & ~flat & (x > STATIONS[0])
        line = np.maximum(line, near(y - h, SEAM) * on)
        for edge in (-EDGE, EDGE):
            rivet = np.maximum(rivet, dots(y - h - edge, x) * on)
    # the hatch: an oval's outline on each side, a fastener at each end
    hx, hy, a, b = HATCH
    r = np.hypot((x - hx) / a, (y - hy) / b)
    on = side & ~flat & (np.abs(y - hy) < 2 * b)
    line = np.maximum(line, near((r - 1) * b, SEAM) * on)
    for end in (-1, 1):
        rivet = np.maximum(rivet, np.clip(1.4 - np.hypot(x - hx - end * (a - 0.02), y - hy) / (1.5 * RIVET), 0, 1) * on)
    rivet = np.clip(rivet, 0, 1)
    x0, x1, out = LOUVRES
    u = np.broadcast_to((np.arange(SIZE) + 0.5) / SIZE, (SIZE, SIZE))
    there = (u > 0.5) & (np.abs((u - 0.75) * 4 * REACH - z) < 0.004)     # a texel that a flat face covers, not a filled one
    slot = (there & flat & (x > x0) & (x < x1) & (np.abs(z) > out)).astype(float)
    broad, fine = noise((SIZE, SIZE), 90, 1915), noise((SIZE, SIZE), 1.0, 1916)
    streak = noise((SIZE, SIZE), (60, 3), 1917)                 # a little dirt drawn down the sides
    tone = 1 + 0.03 * broad + 0.008 * fine + 0.008 * streak
    colour = np.array(GREY) * (tone * (1 - 0.45 * line) * (1 - 0.12 * rivet))[..., None]
    colour += 10 * np.clip(rivet - 0.6, 0, 1)[..., None]       # a rivet's head catches the light
    colour = colour * (1 - slot[..., None]) + np.array((17.0, 16.0, 15.0)) * slot[..., None]
    height = (1.6 * np.clip(rivet, 0, 1) ** 0.7 - 1.2 * line) * (1 - slot)
    shine = 42 * (1 + 0.05 * broad) * (1 - 0.4 * line) * (1 - 0.75 * slot)
    gloss = 150 + 6 * broad - 90 * slot
    # the shine is a reflectance (carries the finish's old gain of 1.5)
    write_material(FOLDER, M, 'nose', colour, height, (np.dstack((shine,) * 3)) *
                       np.expand_dims(1.5 * (8 / ((1 + 2 * gloss / 255) ** 4 + 2)) ** (1 / 2.2), -1),
                   gloss, FINISH)


def main():
    moved = move()
    paint()
    print('%d faces of the nose' % moved if moved else 'the nose has its material')


if __name__ == '__main__':
    main()
