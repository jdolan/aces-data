#!/usr/bin/env python3
"""
Gives the parts of the SPAD S.XIII that are not fabric materials of their own, in the shipped OBJs: the Vickers guns,
the exhausts, the struts, the wires and their fittings, the radiator and its shutters, the tyres and the hub.

X-Plane's model names no parts. A piece is a run of faces that share corners (the O/400's `components`); what it is
made of is read from its size and where it lies, in the OBJ's axes: x toward the nose, y up, z toward the left wing.
Each takes a shared material (materials.py, woods.py), or the exhausts' own, and is mapped across itself at the scale
of that material's picture.

    finishes.py

Run it after acleather.py, whose block at each OBJ's end it leaves alone, and before acsurfaces.py. Run with Python's
-I; needs numpy, scipy and Pillow. Run it again and nothing moves.
"""
import glob, importlib.util, os, sys
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
SCRIPTS = os.path.dirname(os.path.dirname(HERE))
sys.path[:0] = [SCRIPTS, os.path.join(SCRIPTS, 'surfaces')]
import rewood
from acmaps import noise, write_material


def borrowed(name, *path):
    """A script of another aircraft's, loaded by path, so that nothing of it is copied here."""
    spec = importlib.util.spec_from_file_location(name, os.path.join(SCRIPTS, 'aircraft', *path))
    module = importlib.util.module_from_spec(spec)
    sys.path.insert(0, os.path.join(SCRIPTS, 'aircraft', path[0]))
    spec.loader.exec_module(module)
    return module


o400 = borrowed('o400_finishes', 'handley-page-o400', 'finishes.py')
FOLDER = os.path.normpath(os.path.join(SCRIPTS, '..', '..', 'target', 'aces', 'models', 'aircraft', 'spad-s13'))
M = 'aircraft/spad-s13/'
ALI, FUSO, STAB, DENTRO, PROPELLER = M + 'ali', M + 'fuso', M + 'stab', M + 'dentro', M + 'propeller'

SPRUCE, CASTING, GUNSTEEL, RUBBER, RADIATOR, BRASS = ('aircraft/common/spruce', 'aircraft/common/casting', 'aircraft/common/gunsteel',
                                                      'aircraft/common/rubber', 'aircraft/common/radiator', 'aircraft/common/brass')
EXHAUST = M + 'exhaust'             # the manifolds and pipes: burnt steel, dark and matt
STRUT = M + 'strut'                 # the struts: the shared spruce, bound with linen tape
BANDS, BAND = 0.32, 0.026           # a binding every so many metres along a strut, and its width
# the metres that one repeat of each picture covers (woods.py's TILE_CM, materials.py's FINISH)
o400.TILE.update({EXHAUST: (0.25, 0.25), BRASS: (0.1, 0.1), STRUT: (1.6, 1.6)})

WHEEL = (2.264, -1.043)             # the axle, along and up
TYRE = 0.235                        # a wheel's faces wholly outside this radius are its tyre


def kind(name, material, n, lo, hi, uv):
    """What a piece of a file is made of, or None if it stays what it is. `lo`, `hi`: its corners; `uv`: the size of
    the patch of its skin that it wears."""
    size, (x, y, z) = hi - lo, (lo + hi) / 2
    long = size.max()
    if name.startswith(('aileron', 'elevator', 'propeller.')):
        return None
    if name == 'propeller-hub.obj':
        return CASTING                                              # the boss, its plate and bolts
    if name.startswith('rudder'):
        return CASTING if n < 100 else None                         # the horns, and the cables to them
    if name == 'wheels.obj':
        return RUBBER if long < 0.2 else 'wheel'                    # the axle's bungee cord; a wheel, split below
    if material == ALI:
        if n > 1000 or (size[0] > 1.3 and size[2] > 0.4):
            return None                                             # the wings, their roots and the cutout's rim
        if size[1] > 0.3 and n >= 40 and uv[0] > 0.2:
            return STRUT                                            # the interplane and cabane struts
        if n == 240 and size[0] > 0.4:
            return STRUT                                            # the bar between a pair of struts
        if lo[1] > 0.99 and n in (248, 378):
            return BRASS                                            # the tanks' filler caps, on the upper wing
        return CASTING                                              # wires, turnbuckles, sockets, pipes and cranks
    if material == STAB:
        return None if n > 100 else CASTING                         # the tailplane's stays, wires and fittings
    if material == DENTRO:
        if lo[1] > 0.57 and lo[0] > 1.55 and abs(z) < 0.25:
            return GUNSTEEL                                         # the Vickers guns and the ring sight
        return None
    if material != FUSO:
        return None
    if name == 'tail.obj':
        return None
    if name.startswith('wing'):
        if 0.2 < y < 0.45:
            return EXHAUST
        return CASTING if n < 100 and n != 52 else None             # the axle's ends; the leg and its fairing's cap stay
    # spad-s13.obj
    if n > 5000:
        return None                                                 # the fuselage
    if 0.2 < y < 0.45 and abs(z) > 0.25 and x < 2.6 and size[2] < 0.3 and not (x > 2.1 and n == 451):
        return EXHAUST                                              # the pipes, their stubs and ends
    if n == 72 and size[0] < 0.01:
        return RADIATOR                                             # the core, behind the shutters
    if n == 451 or n == 156 or n == 38 or n == 16:
        return None                                                 # the cam covers' bulges, headrest, fin's foot, chutes
    if y < -0.1 and x > 1.4 and n > 50:
        return None if n < 600 else CASTING                         # the undercarriage's legs stay; the belly's drain
    return CASTING                                                  # the cowl's lining, shutters, windscreen frame, step, wires


class Body:
    """An OBJ's lines before acleather.py's mark: its corners, and its faces by material."""

    def __init__(self, path):
        self.path = path
        self.body, self.rest = rewood.read_obj(path)
        self.p = [np.array([float(a) for a in s.split()[1:4]]) for s in self.body if s.startswith('v ')]
        self.t = [np.array([float(a) for a in s.split()[1:3]]) for s in self.body if s.startswith('vt ')]
        self.count, self.fresh, self.found = len(self.t), [], {}
        self.faces, self.groups, material = {}, {}, None            # faces: material -> [(line, corners)]
        for i, s in enumerate(self.body):
            if s.startswith('usemtl '):
                material = s.split()[1]
                if material == M + 'nose':                           # acnose.py's split of the fuselage: one with it
                    material = FUSO
            elif s.startswith('f '):
                self.faces.setdefault(material, []).append(
                    (i, [tuple(int(a) for a in c.split('/')) for c in s.split()[1:]]))

    def texture(self, t):
        key = tuple(np.round(t, 6))
        if key not in self.found:
            self.fresh.append('vt %.6f %.6f' % tuple(t))
            self.t.append(np.array(t, float))
            self.found[key] = self.count + len(self.fresh)
        return self.found[key]

    def facing(self, face):
        p = [self.p[c[0] - 1] for c in face]
        n = np.cross(p[1] - p[0], p[2] - p[0])
        return n / (np.linalg.norm(n) + 1e-12)

    def write(self, gone):
        """Writes it without the lines `gone`, and with the faces laid in `groups`."""
        kept = [s for i, s in enumerate(self.body) if i not in gone]
        kept = [s for i, s in enumerate(kept) if not (s.startswith('usemtl ') and (
            i + 1 == len(kept) or kept[i + 1].startswith('usemtl ')))]
        new = {to: ['f ' + ' '.join('%d/%d/%d' % c for c in face) for face in faces]
               for to, faces in sorted(self.groups.items()) if faces}
        rewood.write_obj(self.path, kept, self.rest, self.count, self.fresh, new)


def lay_flat(obj, faces, material, tile):
    """Maps faces flat across the model, at the scale of the material's picture: the radiator's core, from ahead."""
    out = obj.groups.setdefault(material, [])
    for face in faces:
        out.append([(v, obj.texture((round(obj.p[v - 1][2] / tile[0], 5), round(obj.p[v - 1][1] / tile[1], 5))), n)
                    for v, _, n in face])


def lay_tyre(obj, faces):
    """A wheel's faces wholly outside its rim, in rubber, round the wheel and across it. Returns those that are left:
    the cover and the hub."""
    tile = o400.TILE[RUBBER]
    out, kept = obj.groups.setdefault(RUBBER, []), []
    centre = np.array(WHEEL)
    for line, face in faces:
        p = np.array([obj.p[c[0] - 1] for c in face])
        r = np.hypot(*(p[:, :2] - centre).T)
        if r.min() < TYRE:
            kept.append((line, face))
            continue
        angle = np.arctan2(p[:, 1] - centre[1], p[:, 0] - centre[0])
        angle = angle[0] + (angle - angle[0] + np.pi) % (2 * np.pi) - np.pi
        uv = np.stack((angle * 0.3 / tile[0], (p[:, 2] + (r - 0.3)) / tile[1]), axis=1)
        uv -= np.floor(uv.min(0))
        out.append([(v, obj.texture(np.round(t, 5)), n) for (v, _, n), t in zip(face, uv)])
    return kept


def exhaust():
    """The exhausts' own picture: steel that has burnt dark, brown where it rusts, plain, so that a tile's repeat
    along a thin pipe shows no rings (the O/400's lesson)."""
    shape = (256, 256)
    broad, fine = noise(shape, 40, 1913), noise(shape, 1.5, 1914)
    tone = 1 + 0.04 * broad + 0.012 * fine
    colour = np.array((50.0, 42.0, 36.0))[None, None] * tone[..., None]
    shine = 46 * (1 + 0.06 * broad)
    # the shine is a reflectance
    write_material(FOLDER, M, 'exhaust', colour, 0.03 * fine, (np.dstack((shine, shine * 0.97, shine * 0.94))) * 0.721,
                   110 + 6 * broad, (1.0, 2.2))


def strut():
    """The struts' own picture: the shared spruce, with a binding of doped linen tape every 32 cm along the grain, as
    the Smithsonian's "Smith IV" and every surviving SPAD has them (photos/spad-s13/sources.md). It is the spruce's
    own picture at half its size, so the wood between the bindings is the fleet's."""
    from PIL import Image
    woods = os.path.join(FOLDER, '..', 'common')
    size = 1024
    u = (np.arange(size) + 0.5) / size * 1.6                    # metres along the grain, which runs along u
    d = np.abs((u + BANDS / 2) % BANDS - BANDS / 2)             # to the nearest binding's middle
    band = np.clip((BAND / 2 - d) / 0.003 + 0.5, 0, 1)[None, :]
    edge = np.exp(-((d - BAND / 2) / 0.004) ** 2)[None, :]      # the tape's edges, where it stands off the wood
    weave = noise((size, size), 0.7, 1917)
    load = lambda name: np.asarray(Image.open(os.path.join(woods, name)).resize((size, size), Image.LANCZOS), float)
    # warmed and lightened to the orange amber of the varnished struts of the Memorial Flight's S3836 and Dayton's
    # machine (photos/spad-s13/sources.md)
    colour = load('spruce.jpg')[..., :3] * np.array((1.25, 1.22, 1.08))
    tape = np.array((112.0, 104.0, 84.0))[None, None] * (1 + 0.03 * weave)[..., None]
    colour = colour * (1 - band[..., None]) + tape * band[..., None]
    colour *= (1 - 0.18 * edge * (1 - band))[..., None]         # a thin shadow beside each binding
    spec = load('spruce_spec.png')
    shine = spec[..., :3] * (1 - band[..., None]) + 40.0 * band[..., None]
    gloss = spec[..., 3] * (1 - band) + 90.0 * band
    normal = load('spruce_norm.jpg')
    flat = np.array((127.5, 127.5, 255.0))[None, None]
    slope = np.gradient(band[0] * 1.2)                          # the tape's rise, in texels of height
    step = np.dstack((127.5 - 127.5 * np.clip(slope, -1, 1)[None, :].repeat(size, 0), np.full((size, size), 127.5),
                      np.full((size, size), 255.0)))
    normal = normal * (1 - band[..., None]) + flat * band[..., None] + (step - flat)
    save = lambda a, name: Image.fromarray(np.clip(a, 0, 255).round().astype(np.uint8)).save(
        os.path.join(FOLDER, name), quality=92)
    save(colour, 'strut.jpg')
    save(normal, 'strut_norm.jpg')
    save(np.dstack((shine, gloss)), 'strut_spec.png')
    open(os.path.join(FOLDER, 'strut.mat'), 'w').write(
        '{\n\tdiffusemap %sstrut\n\troughness 1.25\n\tspecularity 3.25\n}\n' % M)


def main():
    totals = {}
    for path in sorted(glob.glob(os.path.join(FOLDER, '*.obj'))):
        obj, name = Body(path), os.path.basename(path)
        gone, moved = set(), {}
        for material in (ALI, FUSO, STAB, DENTRO, PROPELLER):
            faces = obj.faces.get(material)
            if not faces:
                continue
            line_of = {id(face): line for line, face in faces}
            for group in o400.components(obj, [face for _, face in faces]):
                p = np.array([obj.p[c[0] - 1] for face in group for c in face])
                t = np.array([obj.t[c[1] - 1] for face in group for c in face])
                target = kind(name, material, len(group), p.min(0), p.max(0), np.ptp(t, axis=0))
                if target == 'wheel':
                    lines = [(line_of[id(face)], face) for face in group]
                    left = {line for line, _ in lay_tyre(obj, lines)}
                    took = {line for line, _ in lines} - left
                    gone |= took
                    totals[RUBBER] = totals.get(RUBBER, 0) + len(took)
                elif target:
                    moved.setdefault(target, []).extend(group)
                    gone |= {line_of[id(face)] for face in group}
        for target, faces in moved.items():
            if target == RADIATOR:
                lay_flat(obj, faces, target, o400.TILE[target])
            else:
                o400.lay_rods(obj, faces, target)
            totals[target] = totals.get(target, 0) + len(faces)
        if gone:
            obj.write(gone)
    exhaust()
    strut()
    print(', '.join('%d faces to %s' % (n, m) for m, n in sorted(totals.items()) if n) or 'the parts have their materials')


if __name__ == '__main__':
    main()
