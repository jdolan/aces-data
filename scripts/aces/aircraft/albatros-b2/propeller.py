"""
Gives the Albatros B.II a laminated wooden propeller and a plain round hub, in the shipped OBJs.

Its blades wore a few stretched texels of the skin's plank picture, and its boss was a dark steel block whose fairing
stuck out above and below as two spikes. Here the blades are laid again, each side of each blade its own strip of a
texture of the propeller's own, and that texture is painted from where each texel is on the airscrew (as
acpainters.py's `propeller()` and `raster()` do): plies of two woods, 2 cm each, stacked along the shaft and cut
through by the blade's shape, their growth rings and fibres along the blade, under a satin varnish. The hub is made
anew about the axis: a round wooden boss that the blades run into, wearing the same wood, and on it in the shared
blued steel (aircraft/common/gunsteel) a round plate with eight nuts, the shaft's collar, and a plate behind.

A second run changes no byte: the blades' strips come from their corners and normals, not from the texture
coordinates that this script wrote, and the hub is written from nothing.

Usage: python3 -I -B scripts/aces/aircraft/albatros-b2/propeller.py
Needs numpy, scipy and Pillow.
"""
import os, sys
import numpy as np
from scipy import ndimage

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(os.path.dirname(HERE)))
from acmaps import noise, write_material

FOLDER = os.path.normpath(os.path.join(HERE, '..', '..', '..', '..', 'target', 'aces', 'models', 'aircraft', 'albatros-b2'))
M = 'aircraft/albatros-b2/'
WOOD, STEEL = M + 'propeller', 'aircraft/common/gunsteel'
X, UP, ACROSS = 0, 1, 2         # an OBJ's axes: toward the nose, up, toward a wing
W, H = 2048, 1024               # the texture
PLY, RING = 0.02, 0.0035        # a ply and a growth ring in it, in metres along the shaft
FINISH = (0.75, 2.5)      # roughness and specularity: a satin varnish
STEEL_TILE = 0.25               # metres to a repeat of the shared steel (materials.py)
SHADE = 0.95                    # the hub's vertex colour

# the texture's layout, in texels: four strips for the blades' sides, then the boss's two faces and its wall
ROOT, ALONG, CHORD = 0.06, 1560.0, 950.0
STRIP = 200
FACE, FACES, WALL = 1000.0, ((112, 920), (336, 920)), ((460, 2020), (835, 1005))
# the boss: its radius, its edges' rounding, and its fore and aft faces, in metres
BOSS, ROUND, FORE, AFT = 0.095, 0.012, 0.062, -0.014
PLATE, NUTS, CIRCLE = 0.058, 8, 0.043


def uv(px, py):
    return (px / W, 1 - py / H)


# ---- the blades: each side of each blade a strip, by its corners

def blades(path):
    """Lays the blades' faces again and names their material; returns each face's corners and texture coordinates."""
    v, lines, found, vts, index = [], [], [], [], {}
    for line in open(path):
        if line.startswith('v '):
            v.append([float(a) for a in line.split()[1:4]])
    v = np.array(v)
    for line in open(path):
        if line.startswith('vt '):
            continue
        if line.startswith('usemtl '):
            line = 'usemtl %s\n' % WOOD
        elif line.startswith('f '):
            corners = [c.split('/') for c in line.split()[1:]]
            p = v[[int(c[0]) - 1 for c in corners]]
            n = np.cross(p[1] - p[0], p[2] - p[0])
            strip = (0 if p[:, UP].mean() > 0 else 2) + (0 if n[X] > 0 else 1)
            t = [uv(34 + (abs(q[UP]) - ROOT) * ALONG, strip * STRIP + 108 + q[ACROSS] * CHORD) for q in p]
            for c, one in zip(corners, t):
                key = '%.5f %.5f' % one
                c[1] = str(index.setdefault(key, len(index) + 1))
            vts = list(index)
            found.append((p, np.array(t)))
            line = 'f %s\n' % ' '.join('/'.join(c) for c in corners)
        lines.append(line)
    first = next(i for i, line in enumerate(lines) if line.startswith(('vn ', 'usemtl ', 'f ')))
    lines[first:first] = ['vt %s\n' % t for t in vts]
    open(path, 'w').write(''.join(lines))
    return found


# ---- the hub: turned about the shaft

class Mesh:
    def __init__(self):
        self.v, self.vt, self.vn, self.f = [], [], [], {WOOD: [], STEEL: []}

    def add(self, material, corners):
        """A face from corners of (place, texture coordinate, normal)."""
        face = []
        for p, t, n in corners:
            self.v.append(p), self.vt.append(t), self.vn.append(n)
            face.append(len(self.v))
        self.f[material].append(face)

    def write(self, path, header):
        out = [header]
        out += ['v %.5f %.5f %.5f %g %g %g\n' % (tuple(p) + (SHADE,) * 3) for p in self.v]
        out += ['vt %.5f %.5f\n' % tuple(t) for t in self.vt]
        out += ['vn %.4f %.4f %.4f\n' % tuple(n) for n in self.vn]
        for material in (WOOD, STEEL):
            out.append('usemtl %s\n' % material)
            out += ['f %s\n' % ' '.join('%d/%d/%d' % (i, i, i) for i in face) for face in self.f[material]]
        open(path, 'w').write(''.join(out))


def wood_uv(p, n, a):
    """A place on the boss in the propeller's texture: its fore face, its aft face, or round its wall by the angle."""
    if abs(n[X]) > 0.9:
        cx, cy = FACES[0 if n[X] > 0 else 1]
        return uv(cx + p[ACROSS] * FACE, cy - p[UP] * FACE)
    (u0, u1), (v0, v1) = WALL
    return uv(u0 + a / (2 * np.pi) * (u1 - u0), v0 + (p[X] - AFT) / (FORE - AFT) * (v1 - v0))


def steel_uv(p, n, a, r):
    if abs(n[X]) > 0.9:
        return (p[UP] / STEEL_TILE, p[ACROSS] / STEEL_TILE)
    return (a * r / STEEL_TILE, p[X] / STEEL_TILE)


def turn(mesh, material, profile, sides, centre=(0.0, 0.0), flat=False):
    """Turns a profile of (x, radius), front to back, about the shaft or a line beside it: each stretch of the
    profile a band with an edge either side of it, smooth round the axis unless `flat`."""
    for (x0, r0), (x1, r1) in zip(profile, profile[1:]):
        d = np.array((x1 - x0, r1 - r0))
        nx, nr = np.array((d[1], -d[0])) / np.linalg.norm(d)
        for i in range(sides):
            a0, a1 = 2 * np.pi * i / sides, 2 * np.pi * (i + 1) / sides
            corners = []
            for x, r, a in ((x0, r0, a0), (x1, r1, a0), (x1, r1, a1), (x0, r0, a1)):
                if r == 0 and a == a1:
                    continue                                     # a fan's point, once
                p = (x, centre[0] + r * np.cos(a), centre[1] + r * np.sin(a))
                m = (a0 + a1) / 2 if flat else a
                n = (nx, nr * np.cos(m), nr * np.sin(m))
                t = wood_uv(p, n, a) if material == WOOD else steel_uv(p, n, a, max(r0, r1))
                corners.append((p, t, n))
            mesh.add(material, corners)


def hub(path):
    """Writes the hub; returns its wooden faces' corners and texture coordinates."""
    header = next(line for line in open(path) if line.startswith('#'))
    mesh = Mesh()
    # the boss, its edges rounded in three steps
    arc = [(ROUND * (1 - np.cos(a)), ROUND * (1 - np.sin(a))) for a in np.radians((0, 30, 60, 90))]
    turn(mesh, WOOD, [(FORE, 0)] + [(FORE - x, BOSS - r) for x, r in arc]
         + [(AFT + x, BOSS - r) for x, r in arc[::-1]] + [(AFT, 0)], 48)
    # the plate on the boss's face, its nuts and studs, the shaft's collar and its end
    turn(mesh, STEEL, [(FORE + 0.005, 0), (FORE + 0.005, PLATE - 0.0015), (FORE + 0.0035, PLATE), (FORE, PLATE)], 48)
    for i in range(NUTS):
        a = 2 * np.pi * (i + 0.5) / NUTS
        at = (CIRCLE * np.cos(a), CIRCLE * np.sin(a))
        turn(mesh, STEEL, [(FORE + 0.012, 0), (FORE + 0.012, 0.0075), (FORE + 0.005, 0.0085)], 6, at, flat=True)
        turn(mesh, STEEL, [(FORE + 0.016, 0), (FORE + 0.016, 0.004), (FORE + 0.012, 0.004)], 12, at)
    turn(mesh, STEEL, [(FORE + 0.019, 0), (FORE + 0.019, 0.022), (FORE + 0.017, 0.024), (FORE + 0.005, 0.024)], 32)
    turn(mesh, STEEL, [(FORE + 0.03, 0), (FORE + 0.03, 0.011), (FORE + 0.028, 0.012), (FORE + 0.019, 0.012)], 24)
    # the plate behind, and the shaft into the engine
    turn(mesh, STEEL, [(AFT, PLATE), (AFT - 0.004, PLATE), (AFT - 0.004, 0)], 48)
    turn(mesh, STEEL, [(AFT - 0.004, 0.014), (AFT - 0.044, 0.014), (AFT - 0.044, 0)], 24)
    mesh.write(path, header)
    place = lambda face: np.array([mesh.v[i - 1] for i in face])
    coords = lambda face: np.array([mesh.vt[i - 1] for i in face])
    return [(place(face), coords(face)) for face in mesh.f[WOOD]]


# ---- the wood: a picture from where each texel is

def raster(uvs, places):
    """Each texel's place on the model, from faces' texture coordinates and corners; texels that no face covers take
    their nearest's (acpainters.py's raster, for a texture that is not square)."""
    pos, got = np.zeros((H, W, 3)), np.zeros((H, W), bool)
    for t3, p in zip(uvs, places):
        for k in range(1, len(p) - 1):
            t = np.array([t3[0], t3[k], t3[k + 1]])
            q = np.array([p[0], p[k], p[k + 1]])
            x, y = t[:, 0] * W - 0.5, (1 - t[:, 1]) * H - 0.5
            gx, gy = np.meshgrid(np.arange(max(int(np.floor(x.min())), 0), min(int(np.ceil(x.max())), W - 1) + 1),
                                 np.arange(max(int(np.floor(y.min())), 0), min(int(np.ceil(y.max())), H - 1) + 1))
            det = (y[1] - y[2]) * (x[0] - x[2]) + (x[2] - x[1]) * (y[0] - y[2])
            if abs(det) < 1e-9 or not gx.size:
                continue
            a = ((y[1] - y[2]) * (gx - x[2]) + (x[2] - x[1]) * (gy - y[2])) / det
            b = ((y[2] - y[0]) * (gx - x[2]) + (x[0] - x[2]) * (gy - y[2])) / det
            c = 1 - a - b
            inside = (a >= -0.01) & (b >= -0.01) & (c >= -0.01)
            pos[gy[inside], gx[inside]] = (a[inside][:, None] * q[0] + b[inside][:, None] * q[1]
                                           + c[inside][:, None] * q[2])
            got[gy[inside], gx[inside]] = True
    near = ndimage.distance_transform_edt(~got, return_distances=False, return_indices=True)
    return pos[near[0], near[1]]


def wood(faces):
    """Paints the propeller's texture: the blades lie along the up axis, the plies are stacked along the shaft."""
    pos = raster([t for _, t in faces], [p for p, _ in faces])
    along, chord = pos[..., UP], pos[..., ACROSS]
    # the wood's figure along the blade, from tiles that repeat: 2 mm a texel along, 0.6 mm across
    tile = 1024
    fibres, cloud = noise((tile, tile), (2.0, 40), 1914), noise((tile, tile), (25, 90), 1915)
    wave = noise((tile, tile), (12, 60), 1916)
    at = (np.round(chord / 0.0006).astype(int) % tile, np.round(along / 0.002).astype(int) % tile)
    fibres, cloud, wave = fibres[at], cloud[at], wave[at]
    # the plies, through the blade: two woods a shade apart, a faint glue line between
    t = (pos[..., X] + 0.007) / PLY + 0.05 * cloud
    k, f = np.floor(t), t - np.floor(t)
    dark, light = np.array((72.0, 43.0, 20.0)), np.array((98.0, 61.0, 28.0))     # walnut and ash, browner than the struts' spruce is orange
    colour = np.where((k % 2 == 0)[..., None], dark, light) * (1 + 0.05 * cloud + 0.03 * fibres)[..., None]
    colour *= (1 - 0.12 * np.clip(1 - np.minimum(f, 1 - f) / 0.05, 0, 1))[..., None]
    # each ply's growth rings, which the blade's shape cuts as it cuts the plies: fine dark lines, long along the blade
    r = pos[..., X] / RING + 1.3 * wave + 0.7 * k
    line = np.clip(1 - np.abs(r - np.floor(r) - 0.5) / 0.22, 0, 1)
    colour *= (1 - 0.13 * line * (0.75 + 0.25 * np.clip(cloud, -1, 1)))[..., None]
    shine = 60 * (1 + 0.04 * cloud)
    gloss = 205 + 5 * cloud
    height = 0.03 * fibres - 0.04 * line
    # the shine is a reflectance (carries the finish's old gain of 1.25)
    write_material(FOLDER, M, 'propeller', colour, height, (np.dstack((shine,) * 3)) *
                       np.expand_dims(1.25 * (8 / ((1 + 2.5 * gloss / 255) ** 4 + 2)) ** (1 / 2.2), -1),
                   gloss, FINISH)
    open(os.path.join(FOLDER, 'propeller.mat'), 'w').write(
        '{\n\tdiffusemap %spropeller\n\tnormalmap %spropeller_norm\n\tspecularmap %spropeller_spec\n'
        '\troughness %g\n\tspecularity %g\n}\n' % ((M,) * 3 + FINISH))


def main():
    faces = blades(os.path.join(FOLDER, 'propeller.obj'))
    faces += hub(os.path.join(FOLDER, 'propeller-hub.obj'))
    wood(faces)


if __name__ == '__main__':
    main()
