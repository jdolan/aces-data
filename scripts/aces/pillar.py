#!/usr/bin/env python3
"""A gunner's pillar mounting, after the fixed pillars that carried a flexible gun in the war's two-seaters and
bombers: a bolted foot with gussets, a column with a collar that sets its height and locks with a lever, and a
swivelling fork that the gun lies in, on its pin.

    pillar.py              writes the pillar of each gunner who stands on one, and its paint

Built from nothing, in the gunner's own axes (x forward, y left, z up), as acweapon.py's guns are: in metres
about his grip, written at UNITS to the metre. The pin is at PIVOT, which a mount's "pivot" in aircraft.json
names, and the foot stands FOOT below the grip, 5 cm above the gunner's seat. acweapon.py stands a gun on it
whose mount is 'pillar'. Run acocclusion.py on the aircraft after.

Needs numpy and Pillow.
"""
import math, os, sys
import numpy as np
from PIL import Image

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from searchlight_model import Mesh, turned, cylinder, prism, box, noise, save, normal_map, X, Y, Z

DATA = os.path.dirname(os.path.dirname(HERE))
MODELS = os.path.join(DATA, 'target', 'aces', 'models')
MATERIAL = 'aircraft/common'
UNITS = 64
PIVOT = (0.179, -0.001, 0.076)
FOOT = -0.53
STANDS_ON_IT = ('aeg-g4/nose-post', 'aeg-g4/rear-post', 'rumpler-c4/observer-post', 'sopwith-strutter/observer-post',
                'staaken-r6/nose-post', 'staaken-r6/rear-post', 'zeppelin-l30/post')


def build(foot):
    mesh = Mesh()
    x, y, pin = PIVOT
    at = np.array((x, y, 0.0))

    def up(z):
        return at + z * Z

    # the foot, bolted to the floor, and its three gussets
    turned(mesh, 'pillar', at, Z, [(foot, 0), (foot, 0.046), (foot, 0.046), (foot + 0.009, 0.046),
                                   (foot + 0.009, 0.046), (foot + 0.012, 0.040), (foot + 0.012, 0.040),
                                   (foot + 0.012, 0)], 24)
    for k in range(4):
        t = math.pi / 4 + math.pi / 2 * k
        p = at + 0.034 * np.array((math.cos(t), math.sin(t), 0))
        cylinder(mesh, 'pillar', p + (foot + 0.009) * Z, p + (foot + 0.019) * Z, 0.0058, 6)
    for k in range(3):
        t = math.pi + 2 * math.pi / 3 * k
        d = np.array((math.cos(t), math.sin(t), 0))
        prism(mesh, 'pillar', at + 0.040 * d + (foot + 0.014) * Z, at + 0.019 * d + (foot + 0.105) * Z, 0.011, 0.007,
              np.cross(d, Z))
    turned(mesh, 'pillar', at, Z, [(foot + 0.012, 0.024), (foot + 0.085, 0.022), (foot + 0.085, 0.022),
                                   (foot + 0.10, 0.0168)], 16)
    # the column, the collar that sets its height, and the lever that locks it
    cylinder(mesh, 'pillar', up(foot + 0.09), up(-0.155), 0.0165, 16)
    turned(mesh, 'pillar', at, Z, [(-0.170, 0.0168), (-0.166, 0.025), (-0.166, 0.025), (-0.136, 0.025),
                                   (-0.136, 0.025), (-0.132, 0.0168)], 18)
    lever = up(-0.151) - 0.022 * Y
    knob = up(-0.140) - 0.072 * Y - 0.012 * X
    cylinder(mesh, 'pillar', lever, knob, 0.0042, 8)
    turned(mesh, 'pillar', knob, knob - lever, [(-0.004, 0), (-0.002, 0.008), (-0.002, 0.008), (0.009, 0.0085),
                                                (0.009, 0.0085), (0.012, 0)], 10)
    cylinder(mesh, 'pillar', up(-0.14), up(0.022), 0.0118, 12)
    # the swivel, and the fork on it
    turned(mesh, 'pillar', at, Z, [(0.018, 0.0118), (0.022, 0.021), (0.022, 0.021), (0.040, 0.021), (0.040, 0.021),
                                   (0.047, 0.013), (0.047, 0.013), (0.047, 0)], 18)
    box(mesh, 'pillar', (x - 0.012, y - 0.031, 0.045), (x + 0.012, y + 0.031, 0.055))
    for side in (-1, 1):
        cheek = at + side * 0.028 * Y
        prism(mesh, 'pillar', cheek + 0.054 * Z, cheek + pin * Z, 0.022, 0.018, X)
        cylinder(mesh, 'pillar', cheek - 0.0028 * Y + pin * Z, cheek + 0.0028 * Y + pin * Z, 0.0095, 14)
        end = at + side * 0.033 * Y + pin * Z
        cylinder(mesh, 'pillar', end, end + side * 0.009 * Y, 0.0092, 10)
    cylinder(mesh, 'pillar', at - 0.036 * Y + pin * Z, at + 0.036 * Y + pin * Z, 0.0046, 8)
    return mesh


def write(path, foot=FOOT):
    """Writes the pillar, its foot `foot` below the grip, to path; returns its faces and its pin's place."""
    mesh = build(foot)
    # in the gunner's units, and its paint tiled every 15 cm
    mesh.tris = [(m, [(np.asarray(p) * UNITS, (uv[0] * 8, uv[1] * 8), n) for p, uv, n in corners])
                 for m, corners in mesh.tris]
    mesh.write(path, 'A gunner\'s pillar, the gunner\'s axes at %d to the metre, from his grip, by scripts/aces/pillar.py'
               % UNITS, MATERIAL)
    return len(mesh.tris), PIVOT


def paint():
    """Black stove-enamelled steel, rubbed bright where hands and the gun wear it."""
    out = os.path.join(MODELS, MATERIAL)
    os.makedirs(out, exist_ok=True)
    size = 256
    enamel = np.broadcast_to(np.array((34, 35, 34), np.float32), (size, size, 3)).copy()
    enamel *= (1 + 0.14 * noise(size, 48) + 0.07 * noise(size, 8) + 0.04 * noise(size, 3))[..., None]
    worn = np.clip((noise(size, 24) * 0.7 + noise(size, 6) * 0.3 - 0.62) * 3, 0, 1)
    enamel += (np.array((96, 92, 86), np.float32) - enamel) * worn[..., None]
    rust = np.clip((noise(size, 32) - 0.55) * 2.5, 0, 1)
    enamel += (np.array((92, 58, 38), np.float32) - enamel) * (0.7 * rust)[..., None]
    save(enamel, os.path.join(out, 'pillar.jpg'))
    normal_map((-0.0004 * worn + 0.00025 * noise(size, 4) + 0.0001 * noise(size, 2)).astype(np.float32),
               0.15 / size, os.path.join(out, 'pillar_norm.jpg'))
    # no specularmap of its own: the enamel's grey, as its reflectance, times 2 * (8 / (p + 2)) ** (1 / 2.2), p = (1 + 1.2) ** 4
    grey = np.clip(enamel.mean(axis=2) * 1.1824 + 0.5, 0, 255).astype(np.uint8)
    Image.fromarray(grey, 'L').save(os.path.join(out, 'pillar_spec.jpg'), quality=95, subsampling=0)
    with open(os.path.join(out, 'pillar.mat'), 'w') as f:
        f.write('{\n\tdiffusemap %s/pillar\n\tnormalmap %s/pillar_norm\n\troughness 1\n'
                '\tspecularity 1.2\n}\n' % (MATERIAL, MATERIAL))


def main():
    paint()
    for name in STANDS_ON_IT:
        write(os.path.join(MODELS, 'aircraft', name + '.obj'))


if __name__ == '__main__':
    main()
