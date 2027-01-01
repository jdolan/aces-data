#!/usr/bin/env python3
"""A 90 cm searchlight of the war, on its turntable and four-wheeled trailer, for aces'
models/mapobjects/searchlight/, with its textures.

    searchlight_model.py [--out DIR]

Built here from nothing, after no one drawing. Units are metres, in the game's axes: x forward, out of the
lens, y left, z up. All three parts have one origin, the lamp, 2 m above the ground, where the game's
func_searchlight entity is and its beam starts:

  base.obj   the trailer, its wheels, jacks, drawbar and the pedestal. It stands still.
  yoke.obj   the turntable and the two arms that carry the drum, which turn about the vertical through the
             origin with the light's yaw.
  drum.obj   the drum, its lens, cowl, sight and trunnions, which turns with the yaw and the pitch, about
             the origin. Its lens is at x = 0.44 and is 0.96 m across.

The OBJs are written v X Z Y, as the engine reads them, each face counterclockwise in the file's own axes.
Needs numpy and Pillow.
"""
import argparse, math, os
import numpy as np
from PIL import Image

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(HERE, '..', '..', 'target', 'aces', 'models', 'mapobjects', 'searchlight')
MATERIAL = 'mapobjects/searchlight'
RNG = np.random.default_rng(90)
GROUND = -2.0
X, Y, Z = np.eye(3)


def unit(v):
    return v / np.maximum(np.linalg.norm(v, axis=-1, keepdims=True), 1e-12)


class Mesh:
    def __init__(self):
        self.tris = []

    def tri(self, material, corners):
        """corners: three of (position, uv, normal), turned so that the face fronts the way its normals point."""
        p = np.array([c[0] for c in corners], float)
        face = np.cross(p[1] - p[0], p[2] - p[0])
        if np.linalg.norm(face) < 1e-9:
            return
        if np.dot(face, sum(np.asarray(c[2], float) for c in corners)) < 0:
            corners = [corners[0], corners[2], corners[1]]
        self.tris.append((material, corners))

    def quad(self, material, a, b, c, d):
        self.tri(material, [a, b, c])
        self.tri(material, [a, c, d])

    def write(self, path, comment, prefix=MATERIAL):
        v, vt, vn, faces = {}, {}, {}, []
        by_material = {}
        for material, corners in self.tris:
            by_material.setdefault(material, []).append(corners)
        for material in sorted(by_material):
            faces.append('usemtl %s/%s' % (prefix, material))
            for corners in by_material[material]:
                corner = []
                for p, uv, n in (corners[0], corners[2], corners[1]):   # turned back in the mirrored axes
                    n = unit(np.asarray(n, float))
                    a = v.setdefault('%.4f %.4f %.4f' % (p[0], p[2], p[1]), len(v) + 1)
                    b = vt.setdefault('%.5f %.5f' % tuple(uv), len(vt) + 1)
                    d = vn.setdefault('%.4f %.4f %.4f' % (n[0], n[2], n[1]), len(vn) + 1)
                    corner.append('%d/%d/%d' % (a, b, d))
                faces.append('f ' + ' '.join(corner))
        text = ['# ' + comment] + ['v ' + k for k in v] + ['vt ' + k for k in vt] + ['vn ' + k for k in vn] + faces
        with open(path, 'w') as f:
            f.write('\n'.join(t.replace('-0.0000 ', '0.0000 ') for t in text) + '\n')
        print('%s: %d triangles' % (os.path.basename(path), len(self.tris)))


def basis(axis):
    axis = unit(np.asarray(axis, float))
    u = unit(np.cross(axis, Z if abs(axis[2]) < 0.9 else X))
    return axis, u, np.cross(axis, u)


def turned(mesh, material, centre, axis, profile, sides=32):
    """A surface of revolution about the axis through centre, from a profile of (along, radius); a crease
    stays where the profile repeats a point."""
    centre = np.asarray(centre, float)
    d, u, w = basis(axis)
    a = np.linspace(0, 2 * math.pi, sides + 1)
    ring = [math.cos(t) * u + math.sin(t) * w for t in a]
    run = 0.0
    for (s0, r0), (s1, r1) in zip(profile, profile[1:]):
        length = math.hypot(s1 - s0, r1 - r0)
        if length < 1e-6:
            continue
        ns, nr = -(r1 - r0) / length, (s1 - s0) / length
        for i in range(sides):
            def corner(k, s, r, along):
                return (centre + s * d + r * ring[k], (k / sides * 2.0, along / 1.2), ns * d + nr * ring[k])
            mesh.quad(material, corner(i, s0, r0, run), corner(i + 1, s0, r0, run),
                      corner(i + 1, s1, r1, run + length), corner(i, s1, r1, run + length))
        run += length


def cylinder(mesh, material, a, b, r, sides=12):
    a, b = np.asarray(a, float), np.asarray(b, float)
    length = float(np.linalg.norm(b - a))
    turned(mesh, material, a, b - a, [(0, 0), (0, r), (0, r), (length, r), (length, r), (length, 0)], sides)


def ring(mesh, material, centre, axis, outer, inner, thick, sides=32):
    """A flat ring of rectangular section."""
    h = thick / 2
    turned(mesh, material, centre, axis, [(-h, inner), (-h, outer), (-h, outer), (h, outer), (h, outer), (h, inner),
                                          (h, inner), (-h, inner)], sides)


def prism(mesh, material, a, b, wa, wb, side):
    """A square-sectioned bar from a to b, wa wide at a and wb at b, one pair of its faces across `side`."""
    a, b = np.asarray(a, float), np.asarray(b, float)
    d = unit(b - a)
    u = unit(np.asarray(side, float) - d * np.dot(side, d))
    w = np.cross(d, u)
    length = float(np.linalg.norm(b - a))
    corners = ((1, 1), (-1, 1), (-1, -1), (1, -1))
    for i in range(4):
        (p, q), (r, s) = corners[i], corners[(i + 1) % 4]
        n = unit((p + r) * u + (q + s) * w)
        e = [a + wa / 2 * (p * u + q * w), a + wa / 2 * (r * u + s * w), b + wb / 2 * (r * u + s * w),
             b + wb / 2 * (p * u + q * w)]
        uv = [(0, 0), (wa / 1.2, 0), (wb / 1.2, length / 1.2), (0, length / 1.2)]
        mesh.quad(material, *[(e[k], uv[k], n) for k in range(4)])
    for end, wide, n in ((a, wa, -d), (b, wb, d)):
        e = [end + wide / 2 * (p * u + q * w) for p, q in corners]
        mesh.quad(material, *[(e[k], ((k in (1, 2)) * wide / 1.2, (k > 1) * wide / 1.2), n) for k in range(4)])


def box(mesh, material, lo, hi):
    lo, hi = np.asarray(lo, float), np.asarray(hi, float)
    for axis in range(3):
        u, v = [k for k in range(3) if k != axis]
        for side, sign in ((lo, -1.0), (hi, 1.0)):
            n = np.zeros(3)
            n[axis] = sign
            pts = []
            for du, dv in ((0, 0), (1, 0), (1, 1), (0, 1)):
                p = np.zeros(3)
                p[axis] = side[axis]
                p[u] = (lo, hi)[du][u]
                p[v] = (lo, hi)[dv][v]
                pts.append((p, (du * (hi[u] - lo[u]) / 1.2, dv * (hi[v] - lo[v]) / 1.2), n))
            mesh.quad(material, *pts)


def wheel(mesh, centre, radius, sign):
    """A spoked wheel in an iron tyre, its axle across the trailer."""
    centre = np.asarray(centre, float)
    ring(mesh, 'iron', centre, Y, radius, radius - 0.045, 0.11, 28)
    ring(mesh, 'wood', centre, Y, radius - 0.045, radius - 0.11, 0.08, 28)
    cylinder(mesh, 'iron', centre - 0.09 * Y, centre + 0.09 * Y, 0.085)
    cylinder(mesh, 'iron', centre + sign * 0.09 * Y, centre + sign * 0.15 * Y, 0.045, 8)
    for i in range(10):
        t = 2 * math.pi * (i + 0.5) / 10
        d = np.array((math.cos(t), 0.0, math.sin(t)))
        prism(mesh, 'wood', centre + 0.06 * d, centre + (radius - 0.09) * d, 0.055, 0.04, Y)


def base(mesh):
    deck = -1.34
    box(mesh, 'wood', (-1.30, -0.72, deck - 0.02), (1.30, 0.72, deck + 0.05))
    for y in (-0.66, 0.66):
        box(mesh, 'iron', (-1.36, y - 0.05, deck - 0.14), (1.36, y + 0.05, deck - 0.02))
    for x in (-1.30, -0.45, 0.45, 1.30):
        box(mesh, 'iron', (x - 0.04, -0.66, deck - 0.12), (x + 0.04, 0.66, deck - 0.02))
    axle = GROUND + 0.44
    for x in (-0.82, 0.82):
        cylinder(mesh, 'iron', (x, -0.92, axle), (x, 0.92, axle), 0.04, 8)
        for sign in (-1, 1):
            wheel(mesh, (x, sign * 0.87, axle), 0.44, sign)
            prism(mesh, 'iron', (x, sign * 0.62, axle), (x, sign * 0.62, deck - 0.1), 0.08, 0.08, Y)
    # the pedestal, and the race on which the turntable runs
    turned(mesh, 'paint', (0, 0, 0), Z, [(deck + 0.05, 0.46), (-1.22, 0.46), (-1.22, 0.46), (-1.10, 0.36),
                                         (-1.10, 0.36), (-1.06, 0.36)])
    ring(mesh, 'iron', (0, 0, -1.045), Z, 0.62, 0.34, 0.05)
    # the drawbar, and its eye
    for y in (-0.45, 0.45):
        cylinder(mesh, 'iron', (1.32, y, deck - 0.08), (2.12, 0.0, -1.66), 0.035, 8)
    cylinder(mesh, 'iron', (2.10, 0.0, -1.66), (2.30, 0.0, -1.68), 0.04, 8)
    ring(mesh, 'iron', (2.37, 0.0, -1.69), Z, 0.085, 0.05, 0.035, 14)
    # a screw jack at each corner, let down to the ground
    for x in (-1.24, 1.24):
        for y in (-0.66, 0.66):
            cylinder(mesh, 'iron', (x, y, GROUND + 0.03), (x, y, deck - 0.02), 0.03, 8)
            cylinder(mesh, 'paint', (x, y, deck - 0.34), (x, y, deck - 0.1), 0.055, 8)
            cylinder(mesh, 'iron', (x, y, GROUND), (x, y, GROUND + 0.05), 0.12, 10)
    # the switch box and the reel of its cable, astern
    box(mesh, 'paint', (-1.22, -0.58, deck + 0.05), (-0.90, -0.14, deck + 0.42))
    for y in (0.14, 0.56):
        ring(mesh, 'wood', (-1.04, y, deck + 0.27), Y, 0.21, 0.05, 0.035, 18)
    cylinder(mesh, 'iron', (-1.04, 0.16, deck + 0.27), (-1.04, 0.54, deck + 0.27), 0.12, 12)
    cylinder(mesh, 'iron', (-0.90, -0.36, deck + 0.14), (-0.52, -0.2, deck + 0.14), 0.025, 6)


def yoke(mesh):
    turned(mesh, 'paint', (0, 0, 0), Z, [(-1.02, 0.0), (-1.02, 0.64), (-1.02, 0.64), (-0.92, 0.64), (-0.92, 0.64),
                                         (-0.90, 0.58), (-0.90, 0.58), (-0.90, 0.0)])
    ring(mesh, 'iron', (0, 0, -1.0), Z, 0.67, 0.63, 0.035)
    for sign in (-1, 1):
        prism(mesh, 'paint', (0, sign * 0.56, -0.91), (0, sign * 0.70, -0.55), 0.17, 0.13, X)
        prism(mesh, 'paint', (0, sign * 0.70, -0.57), (0, sign * 0.70, 0.02), 0.13, 0.09, X)
        cylinder(mesh, 'iron', (0, sign * 0.645, 0), (0, sign * 0.765, 0), 0.11, 16)
        for x in (-0.22, 0.22):
            cylinder(mesh, 'iron', (x, sign * 0.52, -0.91), (0, sign * 0.69, -0.45), 0.022, 6)
    # the handwheel that lays it, on the left arm
    hub = np.array((0.0, 0.88, -0.42))
    cylinder(mesh, 'iron', (0.0, 0.70, -0.42), hub, 0.028, 8)
    ring(mesh, 'iron', hub, Y, 0.19, 0.16, 0.03, 20)
    for i in range(3):
        t = 2 * math.pi * i / 3 + 0.5
        cylinder(mesh, 'iron', hub, hub + 0.17 * np.array((math.cos(t), 0.0, math.sin(t))), 0.012, 6)
    cylinder(mesh, 'wood', hub + (0.17, 0.0, 0.0), hub + (0.17, 0.11, 0.0), 0.022, 8)


def drum(mesh):
    # the barrel and the domed back of the mirror
    turned(mesh, 'paint', (0, 0, 0), X, [(-0.71, 0.0), (-0.71, 0.14), (-0.69, 0.20), (-0.63, 0.34), (-0.54, 0.45),
                                         (-0.44, 0.52), (-0.38, 0.54), (-0.38, 0.54), (0.38, 0.54)])
    # the bands about it, and the lens's bezel
    for x, wide in ((-0.37, 0.06), (-0.03, 0.04), (0.33, 0.04)):
        ring(mesh, 'paint', (x, 0, 0), X, 0.565, 0.53, wide)
    turned(mesh, 'iron', (0, 0, 0), X, [(0.37, 0.54), (0.37, 0.575), (0.37, 0.575), (0.46, 0.575), (0.46, 0.575),
                                        (0.46, 0.48), (0.46, 0.48), (0.43, 0.48)])
    # the lens, of strips of glass
    a = np.linspace(0, 2 * math.pi, 33)
    for i in range(32):
        rim = [np.array((0.44, 0.48 * math.cos(t), 0.48 * math.sin(t))) for t in (a[i], a[i + 1])]
        corners = [(np.array((0.44, 0.0, 0.0)), (0.5, 0.5), X)]
        corners += [(p, (0.5 - p[1] / 0.96, 0.5 + p[2] / 0.96), X) for p in rim]
        mesh.tri('glass', corners)
    for i in range(12):
        t = 2 * math.pi * i / 12
        d = np.array((0.0, math.cos(t), math.sin(t)))
        cylinder(mesh, 'iron', 0.455 * X + 0.53 * d, 0.485 * X + 0.53 * d, 0.018, 6)
    # the cowl that lets the arc's heat out, under its rain cap
    cylinder(mesh, 'paint', (-0.14, 0, 0.50), (-0.14, 0, 0.72), 0.15, 16)
    for t in (0.4, 2.5, 4.6):
        p = np.array((-0.14 + 0.13 * math.cos(t), 0.13 * math.sin(t), 0.70))
        cylinder(mesh, 'iron', p, p + 0.08 * Z, 0.012, 5)
    turned(mesh, 'paint', (-0.14, 0, 0), Z, [(0.775, 0.0), (0.775, 0.22), (0.775, 0.22), (0.80, 0.22), (0.80, 0.22),
                                             (0.86, 0.0)], 18)
    box(mesh, 'paint', (-0.30, -0.14, -0.63), (0.06, 0.14, -0.50))
    # the trunnions
    for sign in (-1, 1):
        ring(mesh, 'iron', (0, sign * 0.545, 0), Y, 0.15, 0.0, 0.05, 18)
        cylinder(mesh, 'iron', (0, sign * 0.54, 0), (0, sign * 0.66, 0), 0.07, 12)
    # the smoked glass through which its crew watch the arc, and the sight
    ring(mesh, 'iron', (-0.24, -0.545, 0.10), Y, 0.09, 0.06, 0.04, 16)
    cylinder(mesh, 'glass', (-0.24, -0.53, 0.10), (-0.24, -0.555, 0.10), 0.062, 16)
    for x in (-0.20, 0.22):
        cylinder(mesh, 'iron', (x, -0.40, 0.37), (x, -0.46, 0.43), 0.018, 6)
    cylinder(mesh, 'iron', (-0.30, -0.47, 0.44), (0.34, -0.47, 0.44), 0.038, 10)
    # the feed of the carbons, astern, and the grips that train it
    for y, z in ((-0.13, -0.10), (0.13, -0.10)):
        cylinder(mesh, 'iron', (-0.66, y, z), (-0.80, y, z), 0.022, 8)
        ring(mesh, 'iron', (-0.80, y, z), X, 0.065, 0.03, 0.025, 14)
    for sign in (-1, 1):
        cylinder(mesh, 'iron', (-0.56, sign * 0.36, 0.18), (-0.76, sign * 0.42, 0.18), 0.018, 6)
        cylinder(mesh, 'wood', (-0.76, sign * 0.42, 0.08), (-0.76, sign * 0.42, 0.28), 0.028, 8)


def noise(size, cell):
    small = max(2, size // cell)
    a = (RNG.random((small, small)) * 255).astype(np.uint8)
    a = np.pad(a, 2, mode='wrap')
    big = np.asarray(Image.fromarray(a).resize(((small + 4) * size // small,) * 2, Image.BICUBIC), np.float32)
    at = 2 * size // small
    return big[at:at + size, at:at + size] / 127.5 - 1


def save(rgb, path):
    Image.fromarray(np.clip(rgb, 0, 255).astype(np.uint8)).save(path, quality=92, subsampling=0)


def normal_map(height, mpp, path):
    gx = (np.roll(height, -1, 1) - np.roll(height, 1, 1)) * 0.5 / mpp
    gy = (np.roll(height, -1, 0) - np.roll(height, 1, 0)) * 0.5 / mpp
    n = unit(np.stack([-gx, -gy, np.ones_like(gx)], -1))
    save((n * 0.5 + 0.5) * 255 + 0.5, path)


def skins(out):
    size = 512
    col, row = np.meshgrid(np.arange(size) / size, np.arange(size) / size)

    def base_colour(rgb):
        return np.broadcast_to(np.array(rgb, np.float32), (size, size, 3)).copy()

    # grey-green paint over iron: mottled, rusting where it is chipped
    paint = base_colour((86, 90, 76))
    paint *= (1 + 0.14 * noise(size, 96) + 0.07 * noise(size, 24) + 0.05 * noise(size, 4))[..., None]
    rust = np.clip((noise(size, 40) * 0.7 + noise(size, 8) * 0.5 - 0.55) * 3, 0, 1)
    paint += (np.array((96, 60, 38), np.float32) - paint) * rust[..., None]
    rows = np.abs((row * 6 + 0.5) % 1 - 0.5) * size / 6
    dots = np.abs((col * 24 + 0.5) % 1 - 0.5) * size / 24
    rivet = np.exp(-((rows - 9) / 2.2) ** 2 - (dots / 2.2) ** 2)
    paint *= (1 + 0.35 * rivet - 0.3 * np.exp(-(rows / 1.2) ** 2))[..., None]
    save(paint, os.path.join(out, 'paint.jpg'))
    normal_map((0.004 * rivet - 0.002 * np.exp(-(rows / 2) ** 2) - 0.0008 * rust
                + 0.0004 * noise(size, 3)).astype(np.float32), 1.2 / size, os.path.join(out, 'paint_norm.jpg'))

    iron = base_colour((46, 46, 48)) * (1 + 0.2 * noise(size, 32) + 0.1 * noise(size, 4))[..., None]
    rust = np.clip((noise(size, 56) * 0.8 + noise(size, 8) * 0.4 - 0.35) * 2, 0, 1)
    iron += (np.array((86, 52, 34), np.float32) - iron) * rust[..., None]
    save(iron, os.path.join(out, 'iron.jpg'))

    plank = (row * 8).astype(int)
    wood = base_colour((112, 90, 62)) * (0.8 + 0.3 * RNG.random(8))[plank][..., None]
    grain = np.sin((row * 8 % 1) * 18 + 3 * noise(size, 128) + noise(size, 16))
    wood *= (1 + 0.08 * grain + 0.12 * noise(size, 6))[..., None]
    wood *= (1 - 0.45 * np.exp(-(np.abs((row * 8 + 0.5) % 1 - 0.5) * size / 8 / 1.5) ** 2))[..., None]
    save(wood, os.path.join(out, 'wood.jpg'))

    # the front glass, strips side by side in the lens's frame, smeared with soot
    glass = base_colour((128, 144, 156)) * (1 + 0.1 * noise(size, 128) + 0.04 * noise(size, 12))[..., None]
    strips = np.abs((col * 9 + 0.5) % 1 - 0.5) * size / 9
    glass *= (1 - 0.55 * np.exp(-(strips / 1.8) ** 2) + 0.2 * np.exp(-((strips - 5) / 2) ** 2))[..., None]
    save(glass, os.path.join(out, 'glass.jpg'))


def material(out, name, normal=False, roughness=1.0, specularity=0.5, reflectance=None):
    """A .mat; given a reflectance, a specularmap of the diffuse's grey times it, as its reflectance."""
    lines = ['diffusemap %s/%s' % (MATERIAL, name)]
    if normal:
        lines.append('normalmap %s/%s_norm' % (MATERIAL, name))
    lines += ['roughness %g' % roughness, 'specularity %g' % specularity]
    with open(os.path.join(out, name + '.mat'), 'w') as f:
        f.write('{\n' + ''.join('\t%s\n' % l for l in lines) + '}\n')
    if reflectance is not None:
        grey = np.asarray(Image.open(os.path.join(out, name + '.jpg')).convert('RGB')).astype(np.uint16).sum(axis=2) // 3
        Image.fromarray(np.clip(grey * reflectance + 0.5, 0, 255).astype(np.uint8), 'L').save(
            os.path.join(out, name + '_spec.jpg'), quality=95, subsampling=0)


def main():
    ap = argparse.ArgumentParser(description=__doc__.split('\n\n')[0])
    ap.add_argument('--out', default=OUT)
    out = os.path.normpath(ap.parse_args().out)
    os.makedirs(out, exist_ok=True)
    for name, build in (('base', base), ('yoke', yoke), ('drum', drum)):
        mesh = Mesh()
        build(mesh)
        mesh.write(os.path.join(out, name + '.obj'), 'a 90 cm searchlight\'s %s, the lamp at the origin, by '
                                                     'scripts/aces/searchlight_model.py' % name)
    skins(out)
    material(out, 'paint', normal=True, specularity=0.6)
    material(out, 'iron', specularity=1.0)
    material(out, 'wood', specularity=0.2)
    material(out, 'glass', specularity=3.0, reflectance=0.8248)    # 4 * (8 / (p + 2)) ** (1 / 2.2), p = (1 + 3) ** 4


if __name__ == '__main__':
    main()
