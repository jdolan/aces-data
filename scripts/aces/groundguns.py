#!/usr/bin/env python3
"""The anti-aircraft gun and the machine gun nest, for aces' models/mapobjects/artillery/, with their
textures and baked occlusion.

    groundguns.py [--out DIR]

Built here from nothing, after no one drawing:

  aa-gun/       a 13-pounder of 9 cwt on its high-angle mounting, on a platform of crossed girders.
  machine-gun/  a Vickers on an anti-aircraft post, in a pit of sandbags.

Units are metres, in the game's axes: x forward, y left, z up. Each is three models, so that the game can
train and elevate it:

  base.obj    what stands still, its origin the piece's, on the ground.
  mount.obj   what turns about the vertical with the piece's yaw, its origin the piece's.
  gun.obj     what turns with its yaw and elevates, its origin its trunnion, on the yaw axis, which stands
              over the piece's origin at TRUNNION below. The muzzle is at MUZZLE from the trunnion, along x.

              TRUNNION   MUZZLE
  aa-gun      1.55 m     1.75 m
  machine-gun 1.75 m     0.76 m

Needs numpy and Pillow, and quetoo beside this checkout for the occlusion, as acocclusion.py has it.
"""
import argparse, math, os, sys
import numpy as np
from PIL import Image

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from searchlight_model import Mesh, turned, cylinder, ring, prism, box, noise, save, normal_map, unit, X, Y, Z
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..', 'tools', 'aircraftfu', 'convert'))
import acocclusion

OUT = os.path.join(HERE, '..', '..', 'target', 'aces', 'models', 'mapobjects', 'artillery')
RNG = np.random.default_rng(13)


def rounded(mesh, material, centre, axes, half, power=0.5, lumps=0.0, cuts=(6, 3, 3)):
    """A box with rounded corners and edges, a sandbag, of half sizes along its axes: the box's faces, cut as
    `cuts`, wrapped onto a superellipsoid, and lumped."""
    basis_ = np.array([np.asarray(v, float) for v in axes])
    half = np.asarray(half, float)
    n = 2.0 / power
    phase = RNG.random((3, 3)) * 2 * math.pi
    shift = RNG.random(2)

    def point(d):
        unit_ = d * np.sum(np.abs(d) ** n) ** (-1.0 / n)         # on the superellipsoid of unit half sizes
        normal = unit(np.sign(unit_) * np.abs(unit_) ** (n - 1) / half)
        local = unit_ * half
        local = local * (1 + lumps * np.sin(3.1 * unit_[[1, 2, 0]] + phase[0]) * np.sin(2.3 * unit_[[2, 0, 1]] + phase[1]))
        return np.asarray(centre, float) + local @ basis_, normal @ basis_

    for axis in range(3):
        i, j = [k for k in range(3) if k != axis]
        for sign in (-1.0, 1.0):
            # spaced closer toward the edges, where it turns
            us = np.sin(np.linspace(-math.pi / 2, math.pi / 2, cuts[i] + 1))
            vs = np.sin(np.linspace(-math.pi / 2, math.pi / 2, cuts[j] + 1))
            grid_ = []
            for u in us:
                row = []
                for v in vs:
                    d = np.zeros(3)
                    d[axis], d[i], d[j] = sign, u, v
                    pos, normal = point(d)
                    uv = (shift[0] + u * half[i] / 0.6, shift[1] + v * half[j] / 0.6)
                    row.append((pos, uv, normal))
                grid_.append(row)
            for a in range(cuts[i]):
                for b in range(cuts[j]):
                    mesh.quad(material, grid_[a][b], grid_[a + 1][b], grid_[a + 1][b + 1], grid_[a][b + 1])


def shell(mesh, at, axis, round_=True):
    """A 3-inch round, or its spent case."""
    at, axis = np.asarray(at, float), unit(np.asarray(axis, float))
    turned(mesh, 'brass', at, axis, [(0, 0), (0, 0.047), (0, 0.047), (0.02, 0.047), (0.02, 0.042), (0.38, 0.040)], 10)
    if round_:
        turned(mesh, 'steel', at, axis, [(0.38, 0.040), (0.50, 0.040), (0.56, 0.028), (0.60, 0.006), (0.60, 0)], 10)


def aa_base(mesh):
    # the girders, crossed, with a screw jack and its pad at each end
    for k in range(4):
        t = math.radians(45 + 90 * k)
        d, side = np.array((math.cos(t), math.sin(t), 0.0)), np.array((-math.sin(t), math.cos(t), 0.0))
        prism(mesh, 'paint', 0.1 * d + 0.13 * Z, 1.62 * d + 0.11 * Z, 0.16, 0.11, side)
        foot = 1.58 * d
        cylinder(mesh, 'steel', foot + 0.02 * Z, foot + 0.26 * Z, 0.028, 8)
        cylinder(mesh, 'steel', foot, foot + 0.045 * Z, 0.17, 14)
        for off in (-0.09, 0.09):
            cylinder(mesh, 'steel', foot + 0.22 * Z + off * side, foot + 0.22 * Z - off * side, 0.014, 5)
    # the deck the gunners stand on
    turned(mesh, 'wood', (0, 0, 0), Z, [(0.17, 0.0), (0.17, 0.90), (0.17, 0.90), (0.22, 0.90), (0.22, 0.90),
                                         (0.22, 0.0)], 8)
    ring(mesh, 'steel', (0, 0, 0.205), Z, 0.93, 0.88, 0.05, 8)
    # the pedestal
    turned(mesh, 'paint', (0, 0, 0), Z, [(0.22, 0.44), (0.27, 0.44), (0.27, 0.44), (0.30, 0.34), (0.80, 0.24),
                                         (0.80, 0.24), (0.83, 0.37), (0.83, 0.37), (0.88, 0.37), (0.88, 0.37),
                                         (0.88, 0.0)], 24)
    for k in range(8):
        t = 2 * math.pi * k / 8 + 0.2
        p = 0.39 * np.array((math.cos(t), math.sin(t), 0.0))
        cylinder(mesh, 'steel', p + 0.26 * Z, p + 0.31 * Z, 0.022, 6)
    # the ammunition, in its open boxes, and the spent cases about the deck
    for sign in (-1, 1):
        cx, cy = -1.18, sign * 0.42
        for lo, hi in (((-0.34, -0.2, 0.0), (0.34, 0.2, 0.03)), ((-0.34, -0.2, 0.03), (0.34, -0.17, 0.19)),
                       ((-0.34, 0.17, 0.03), (0.34, 0.2, 0.19)), ((-0.34, -0.17, 0.03), (-0.31, 0.17, 0.19)),
                       ((0.31, -0.17, 0.03), (0.34, 0.17, 0.19))):
            box(mesh, 'wood', np.array(lo) + (cx, cy, 0), np.array(hi) + (cx, cy, 0))
        for i in range(3):
            shell(mesh, (cx - 0.3, cy - 0.1 + 0.1 * i, 0.08), (1, 0, 0))
    for _ in range(7):
        t, r = RNG.random() * 2 * math.pi, 0.55 + 0.3 * RNG.random()
        a = RNG.random() * 2 * math.pi
        shell(mesh, (r * math.cos(t), r * math.sin(t), 0.262), (math.cos(a), math.sin(a), 0), False)


def cheek(mesh, y, thick):
    """A side plate of the mounting, up to the trunnion."""
    outline = [(-0.36, 0.98), (0.32, 0.98), (0.20, 1.34), (0.11, 1.62), (-0.10, 1.62), (-0.22, 1.30)]
    for side, n in ((thick / 2, Y), (-thick / 2, -Y)):
        pts = [(np.array((x, y + side, z)), (x / 1.2, z / 1.2), n) for x, z in outline]
        for i in range(1, len(pts) - 1):
            mesh.tri('paint', [pts[0], pts[i], pts[i + 1]])
    for (x0, z0), (x1, z1) in zip(outline, outline[1:] + outline[:1]):
        n = unit(np.array((z1 - z0, 0.0, x0 - x1)))
        mesh.quad('paint', *[(np.array((x, y + s, z)), (u, v), n) for x, z, s, u, v in
                             ((x0, z0, -thick / 2, 0, 0), (x1, z1, -thick / 2, 0.4, 0),
                              (x1, z1, thick / 2, 0.4, 0.05), (x0, z0, thick / 2, 0, 0.05))])


def handwheel(mesh, hub, axis, radius, to):
    hub = np.asarray(hub, float)
    a = unit(np.asarray(axis, float))
    u = unit(np.cross(a, Z if abs(a[2]) < 0.9 else X))
    w = np.cross(a, u)
    cylinder(mesh, 'steel', to, hub, 0.022, 8)
    ring(mesh, 'steel', hub, a, radius, radius - 0.025, 0.025, 18)
    for i in range(3):
        t = 2 * math.pi * i / 3 + 0.3
        cylinder(mesh, 'steel', hub, hub + (radius - 0.02) * (math.cos(t) * u + math.sin(t) * w), 0.01, 5)
    grip = hub + (radius - 0.015) * u
    cylinder(mesh, 'wood', grip, grip + 0.09 * a, 0.018, 8)


def aa_mount(mesh):
    turned(mesh, 'paint', (0, 0, 0), Z, [(0.885, 0.0), (0.885, 0.42), (0.885, 0.42), (0.98, 0.42), (0.98, 0.42),
                                         (0.985, 0.0)], 24)
    ring(mesh, 'steel', (0, 0, 0.905), Z, 0.45, 0.41, 0.03)
    for sign in (-1, 1):
        cheek(mesh, sign * 0.21, 0.05)
        cylinder(mesh, 'steel', (0, sign * 0.185, 1.55), (0, sign * 0.265, 1.55), 0.085, 16)
        # the springs that balance the barrel's weight
        cylinder(mesh, 'paint', (0.24, sign * 0.21, 1.02), (0.15, sign * 0.21, 1.34), 0.055, 10)
        cylinder(mesh, 'steel', (0.15, sign * 0.21, 1.34), (0.10, sign * 0.21, 1.51), 0.025, 8)
        # the layers' seats
        post = np.array((-0.58, sign * 0.50, 0.92))
        cylinder(mesh, 'steel', (-0.22, sign * 0.30, 0.94), post, 0.03, 8)
        rounded(mesh, 'wood', post + 0.05 * Z, (X, Y, Z), (0.13, 0.13, 0.035), 0.7, cuts=(4, 4, 2))
    handwheel(mesh, (-0.14, 0.46, 1.22), Y, 0.14, (-0.14, 0.23, 1.22))
    handwheel(mesh, (-0.18, -0.46, 1.16), -Y, 0.14, (-0.18, -0.23, 1.16))
    # the sight, on the left
    cylinder(mesh, 'steel', (0.02, 0.23, 1.50), (0.02, 0.34, 1.70), 0.015, 6)
    cylinder(mesh, 'brass', (-0.12, 0.34, 1.72), (0.18, 0.34, 1.72), 0.035, 12)
    ring(mesh, 'steel', (0.28, 0.34, 1.77), X, 0.075, 0.062, 0.012, 16)
    cylinder(mesh, 'steel', (0.18, 0.34, 1.72), (0.28, 0.34, 1.70), 0.008, 5)


def aa_gun(mesh):
    """About the trunnion, level."""
    # the cradle, and the recoil cylinder above the barrel
    box(mesh, 'paint', (-0.34, -0.12, -0.17), (0.56, 0.12, -0.075))
    for y in (-0.105, 0.105):
        box(mesh, 'paint', (-0.30, y - 0.015, -0.09), (0.45, y + 0.015, 0.05))
    cylinder(mesh, 'paint', (-0.24, 0, 0.145), (0.72, 0, 0.145), 0.068, 16)
    cylinder(mesh, 'steel', (0.72, 0, 0.145), (0.80, 0, 0.145), 0.03, 10)
    box(mesh, 'paint', (0.62, -0.04, 0.05), (0.70, 0.04, 0.10))
    # the breech, and the barrel
    box(mesh, 'steel', (-0.55, -0.11, -0.11), (-0.31, 0.11, 0.12))
    turned(mesh, 'steel', (0, 0, 0), X, [(-0.31, 0.098), (-0.02, 0.098), (-0.02, 0.098), (0.0, 0.086), (0.52, 0.084),
                                         (0.52, 0.084), (0.54, 0.070), (0.54, 0.070), (1.66, 0.052),
                                         (1.66, 0.052), (1.68, 0.066), (1.68, 0.066), (1.75, 0.066), (1.75, 0.066),
                                         (1.75, 0.039), (1.75, 0.039), (1.60, 0.037), (1.60, 0.037), (1.60, 0)], 20)
    turned(mesh, 'steel', (0, 0, 0), X, [(-0.57, 0), (-0.57, 0.075), (-0.57, 0.075), (-0.55, 0.075)], 16)
    cylinder(mesh, 'brass', (-0.50, -0.11, 0.0), (-0.50, -0.17, 0.0), 0.02, 8)
    cylinder(mesh, 'brass', (-0.50, -0.165, 0.0), (-0.58, -0.165, -0.12), 0.016, 8)
    cylinder(mesh, 'steel', (0, -0.19, 0), (0, 0.19, 0), 0.05, 14)


def nest_base(mesh):
    # the sandbags, laid in courses about the pit, their joints broken, with a way in astern
    inner, width, height = 0.84, 0.31, 0.165
    middle = inner + width / 2
    gap = math.radians(44)
    for course in range(5):
        span = 2 * math.pi - gap - (0.09 if course % 2 else 0.0)
        count = 10
        for i in range(count):
            a = math.pi + gap / 2 + (0.045 if course % 2 else 0.0) + span * (i + 0.5) / count
            a += 0.02 * (RNG.random() - 0.5)
            out = np.array((math.cos(a), math.sin(a), 0.0))
            along = np.array((-math.sin(a), math.cos(a), 0.0))
            tilt = 0.10 * (RNG.random() - 0.5)
            along = unit(along + tilt * Z)
            up = unit(np.cross(out, along))
            r = middle + 0.035 * (RNG.random() - 0.5) - 0.012 * course
            half = (span * r / count / 2 * 1.06, width / 2 * (0.92 + 0.14 * RNG.random()), height / 2 * 1.12)
            rounded(mesh, 'sandbag', r * out + (height * (course + 0.5)) * Z, (along, out, up), half, 0.5,
                    lumps=0.05)
    # the post, on its three stays, and the duckboards
    cylinder(mesh, 'steel', (0, 0, 0), (0, 0, 1.33), 0.045, 12)
    ring(mesh, 'steel', (0, 0, 0.45), Z, 0.085, 0.04, 0.05, 14)
    for k in range(3):
        t = 2 * math.pi * k / 3 + math.pi / 3
        foot = np.array((0.55 * math.cos(t), 0.55 * math.sin(t), 0.03))
        cylinder(mesh, 'steel', foot, (0, 0, 0.45), 0.025, 8)
        cylinder(mesh, 'steel', foot - 0.03 * Z, foot + 0.01 * Z, 0.07, 10)
    for y in np.arange(-0.54, 0.55, 0.135):
        half = math.sqrt(max(0.0, 0.72 ** 2 - y * y))
        box(mesh, 'wood', (-half, y - 0.055, 0.0), (half, y + 0.055, 0.035))
    # the spare belts' boxes, and the can of water
    for p, turn in (((0.40, 0.48), 0.5), ((0.55, 0.28), 0.15)):
        c, s = math.cos(turn), math.sin(turn)
        rounded(mesh, 'wood', np.array((p[0], p[1], 0.125)), ((c, s, 0), (-s, c, 0), (0, 0, 1)), (0.17, 0.07, 0.09),
                0.18, cuts=(4, 3, 3))
    cylinder(mesh, 'paint', (0.45, -0.45, 0.035), (0.45, -0.45, 0.33), 0.11, 14)
    cylinder(mesh, 'steel', (0.45, -0.45, 0.33), (0.45, -0.45, 0.37), 0.035, 8)


def nest_mount(mesh):
    cylinder(mesh, 'steel', (0, 0, 1.31), (0, 0, 1.41), 0.065, 14)
    box(mesh, 'steel', (-0.03, -0.105, 1.39), (0.03, 0.105, 1.425))
    for sign in (-1, 1):
        prism(mesh, 'steel', (0, sign * 0.09, 1.41), (0, sign * 0.075, 1.77), 0.045, 0.035, X)
        cylinder(mesh, 'steel', (0, sign * 0.05, 1.75), (0, sign * 0.10, 1.75), 0.028, 10)


def nest_gun(mesh):
    """About the trunnion, level."""
    box(mesh, 'steel', (-0.29, -0.042, -0.065), (0.12, 0.042, 0.065))
    box(mesh, 'steel', (-0.20, -0.047, 0.065), (0.06, 0.047, 0.082))
    # the water jacket, fluted, and the muzzle's booster
    profile = [(0.12, 0.048), (0.14, 0.058), (0.14, 0.058), (0.68, 0.055), (0.68, 0.055), (0.70, 0.030),
               (0.70, 0.030), (0.735, 0.030), (0.735, 0.038), (0.76, 0.038), (0.76, 0.038), (0.76, 0.012),
               (0.76, 0)]
    turned(mesh, 'steel', (0, 0, 0), X, profile, 16)
    for k in range(10):
        t = 2 * math.pi * k / 10
        d = np.array((0.0, math.cos(t), math.sin(t)))
        cylinder(mesh, 'steel', 0.17 * X + 0.056 * d, 0.63 * X + 0.054 * d, 0.007, 4)
    cylinder(mesh, 'brass', (0.18, 0, 0.055), (0.18, 0, 0.078), 0.014, 8)
    # the spade grips and the thumb piece
    for y in (-0.038, 0.038):
        cylinder(mesh, 'steel', (-0.29, y, 0.0), (-0.34, y, 0.0), 0.009, 6)
        cylinder(mesh, 'wood', (-0.355, y, -0.065), (-0.355, y, 0.045), 0.017, 10)
    cylinder(mesh, 'steel', (-0.34, -0.038, 0.0), (-0.34, 0.038, 0.0), 0.008, 6)
    cylinder(mesh, 'brass', (-0.345, -0.015, 0.0), (-0.345, 0.015, 0.0), 0.013, 8)
    # the ring sight, for leading an aircraft, and its peep
    cylinder(mesh, 'steel', (0.46, 0, 0.05), (0.46, 0, 0.11), 0.006, 5)
    ring(mesh, 'steel', (0.46, 0, 0.19), X, 0.085, 0.075, 0.008, 20)
    ring(mesh, 'steel', (0.46, 0, 0.19), X, 0.028, 0.022, 0.006, 10)
    for a in ((0, 1, 0), (0, 0, 1)):
        d = np.array(a, float)
        cylinder(mesh, 'steel', 0.46 * X + 0.19 * Z - 0.078 * d, 0.46 * X + 0.19 * Z - 0.025 * d, 0.003, 4)
        cylinder(mesh, 'steel', 0.46 * X + 0.19 * Z + 0.025 * d, 0.46 * X + 0.19 * Z + 0.078 * d, 0.003, 4)
    cylinder(mesh, 'steel', (-0.18, 0, 0.06), (-0.18, 0, 0.175), 0.005, 5)
    ring(mesh, 'steel', (-0.18, 0, 0.19), X, 0.016, 0.006, 0.006, 8)
    # the belt, from its box on the right to the feed
    box(mesh, 'wood', (-0.14, -0.215, -0.23), (0.06, -0.09, -0.07))
    box(mesh, 'steel', (-0.14, -0.092, -0.07), (0.06, -0.04, -0.055))
    belt = [np.array((-0.02, y, z)) for y, z in ((-0.15, -0.07), (-0.12, 0.0), (-0.085, 0.03), (-0.045, 0.035))]
    for p, q in zip(belt, belt[1:]):
        for x in np.arange(-0.035, 0.04, 0.035):
            cylinder(mesh, 'brass', p + (x, 0, 0), q + (x, 0, 0), 0.006, 5)
        cylinder(mesh, 'sandbag', (p + q) / 2 - 0.055 * X, (p + q) / 2 + 0.035 * X, 0.012, 4)


def skins(out, names):
    size = 512
    col, row = np.meshgrid(np.arange(size) / size, np.arange(size) / size)

    def flat(rgb):
        return np.broadcast_to(np.array(rgb, np.float32), (size, size, 3)).copy()

    def mix(rgb, colour, mask):
        return rgb + (np.array(colour, np.float32) - rgb) * mask[..., None]

    def mat(name, normal=False, specularity=0.5, diffuse=None, reflectance=None):
        """A .mat; given a reflectance, a specularmap of the diffuse's grey times it, as its reflectance."""
        lines = ['diffusemap %s/%s' % (prefix, name)]
        if normal:
            lines.append('normalmap %s/%s_norm' % (prefix, name))
        lines += ['roughness 1', 'specularity %g' % specularity]
        with open(os.path.join(out, name + '.mat'), 'w') as f:
            f.write('{\n' + ''.join('\t%s\n' % l for l in lines) + '}\n')
        if reflectance is not None:
            grey = np.clip(diffuse, 0, 255).astype(np.uint8).mean(axis=2) * reflectance
            Image.fromarray(np.clip(grey + 0.5, 0, 255).astype(np.uint8), 'L').save(
                os.path.join(out, name + '_spec.jpg'), quality=95, subsampling=0)

    prefix = 'mapobjects/artillery/' + os.path.basename(out)
    if 'paint' in names:                            # olive-grey service paint, chipped to rust, muddied
        paint = flat((88, 90, 66)) * (1 + 0.14 * noise(size, 96) + 0.07 * noise(size, 24) + 0.05 * noise(size, 4))[..., None]
        chips = np.clip((noise(size, 40) * 0.7 + noise(size, 8) * 0.5 - 0.55) * 3, 0, 1)
        paint = mix(paint, (92, 58, 38), chips)
        paint = mix(paint, (104, 88, 62), np.clip((noise(size, 128) - 0.15) * 0.9, 0, 0.6))
        save(paint, os.path.join(out, 'paint.jpg'))
        normal_map((-0.0008 * chips + 0.0005 * noise(size, 6) + 0.0002 * noise(size, 2)).astype(np.float32),
                   1.2 / size, os.path.join(out, 'paint_norm.jpg'))
        mat('paint', normal=True, specularity=0.6)
    if 'steel' in names:                            # oiled gunmetal, browned where it is handled
        steel = flat((50, 50, 54)) * (1 + 0.2 * noise(size, 48) + 0.08 * noise(size, 4))[..., None]
        steel = mix(steel, (88, 56, 36), np.clip((noise(size, 56) * 0.8 + noise(size, 8) * 0.4 - 0.45) * 2, 0, 1))
        steel = mix(steel, (110, 108, 104), np.clip((noise(size, 16) - 0.55) * 2.5, 0, 0.7))
        save(steel, os.path.join(out, 'steel.jpg'))
        mat('steel', specularity=1.4, diffuse=steel, reflectance=1.0202)    # 2 * (8 / (p + 2)) ** (1 / 2.2), p = (1 + 1.4) ** 4
    if 'brass' in names:
        brass = flat((168, 128, 58)) * (1 + 0.18 * noise(size, 48) + 0.08 * noise(size, 6))[..., None]
        brass = mix(brass, (80, 84, 58), np.clip((noise(size, 32) - 0.35) * 1.6, 0, 0.7))
        save(brass, os.path.join(out, 'brass.jpg'))
        mat('brass', specularity=2.0, diffuse=brass, reflectance=1.0359)    # 3 * (8 / (p + 2)) ** (1 / 2.2), p = (1 + 2) ** 4
    if 'wood' in names:
        plank = (row * 8).astype(int)
        wood = flat((112, 90, 62)) * (0.8 + 0.3 * RNG.random(8))[plank][..., None]
        grain = np.sin((row * 8 % 1) * 18 + 3 * noise(size, 128) + noise(size, 16))
        wood *= (1 + 0.08 * grain + 0.12 * noise(size, 6))[..., None]
        wood *= (1 - 0.45 * np.exp(-(np.abs((row * 8 + 0.5) % 1 - 0.5) * size / 8 / 1.5) ** 2))[..., None]
        save(wood, os.path.join(out, 'wood.jpg'))
        mat('wood', specularity=0.2)
    if 'sandbag' in names:                          # hessian, faded and dirty, its weave and folds
        weave = 0.5 * (np.sin(col * 2 * math.pi * 96 + 2 * noise(size, 32)) + np.sin(row * 2 * math.pi * 96 + 2 * noise(size, 32)))
        cloth = flat((138, 118, 84)) * (1 + 0.14 * noise(size, 128) + 0.1 * noise(size, 32) + 0.06 * noise(size, 3))[..., None]
        cloth *= (1 + 0.10 * weave)[..., None]
        cloth = mix(cloth, (86, 70, 48), np.clip((noise(size, 64) - 0.15) * 1.0, 0, 0.5))
        cloth = mix(cloth, (104, 100, 76), np.clip((noise(size, 96) - 0.3) * 1.3, 0, 0.6))
        save(cloth, os.path.join(out, 'sandbag.jpg'))
        normal_map((0.0016 * weave + 0.006 * noise(size, 64) + 0.0025 * noise(size, 16)).astype(np.float32),
                   0.6 / size, os.path.join(out, 'sandbag_norm.jpg'))
        mat('sandbag', normal=True, specularity=0.1)


def main():
    ap = argparse.ArgumentParser(description=__doc__.split('\n\n')[0])
    ap.add_argument('--out', default=OUT)
    top = os.path.normpath(ap.parse_args().out)
    for name, what, parts, textures in (
            ('aa-gun', 'a 13-pounder anti-aircraft gun', (aa_base, aa_mount, aa_gun),
             ('paint', 'steel', 'brass', 'wood')),
            ('machine-gun', 'a machine gun\'s nest', (nest_base, nest_mount, nest_gun),
             ('paint', 'steel', 'brass', 'wood', 'sandbag'))):
        out = os.path.join(top, name)
        os.makedirs(out, exist_ok=True)
        written = []
        for part, build in zip(('base', 'mount', 'gun'), parts):
            mesh = Mesh()
            build(mesh)
            path = os.path.join(out, part + '.obj')
            mesh.write(path, '%s\'s %s, by scripts/aces/groundguns.py' % (what, part), 'mapobjects/artillery/' + name)
            written.append(path)
        skins(out, textures)
        for path in written:
            acocclusion.one(path)


if __name__ == '__main__':
    main()
