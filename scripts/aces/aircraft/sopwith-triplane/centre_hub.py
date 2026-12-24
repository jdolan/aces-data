#!/usr/bin/env python3
"""
Centres the Sopwith Triplane's propeller and rotary on one axis, in the shipped OBJs and aircraft.json.
The source spins them about a point 27 mm under the middle of its cowl and engine, and draws the boss and
the blades each about its own, so that all of it wobbles. The hub is raised to the engine's middle, and
the engine, the boss and the blades are each moved to centre on it.

    centre_hub.py

Run with Python's -I; needs numpy and scipy. Run it again and nothing moves.
"""
import os, re, sys
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
SCRIPTS = os.path.dirname(os.path.dirname(HERE))
DATA = os.path.join(SCRIPTS, '..', '..', 'target', 'aces', 'models', 'aircraft', 'sopwith-triplane')
sys.path.insert(0, SCRIPTS)
import acaxes

BLADES = (0.006, 0.008)     # the blades' centre of point symmetry, left and up of the axis
FRONT = 0.0                 # a mesh of the hub that reaches ahead of this is the boss; behind it, the engine


def shift(path, moves):
    """Moves the OBJ's vertices by moves, an array of (left, up) a vertex, keeping what else their lines say."""
    lines = open(path).read().split('\n')
    at = [i for i, l in enumerate(lines) if l.startswith('v ')]
    for i, (left, up) in zip(at, moves):
        part = lines[i].split()                             # v x up left [r g b]
        part[2], part[3] = '%.6f' % (float(part[2]) - up), '%.6f' % (float(part[3]) - left)
        lines[i] = ' '.join(part)
    open(path, 'w').write('\n'.join(lines))


def middle(verts, faces, chosen):
    """The centre of the largest round mesh of those chosen, across the axis."""
    best = None
    for m in acaxes.meshes(verts, [faces[k] for k in chosen]):
        q = np.unique(np.round(m[:, 1:], 5), axis=0)
        if len(q) > 8:
            c, r = acaxes.enclosing(q)
            if best is None or r > best[1]:
                best = c, r
    return np.array(best[0])


def main():
    hub_path = os.path.join(DATA, 'propeller-hub.obj')
    verts, faces = acaxes.read_obj(hub_path)

    # each face's mesh, by the positions that they share: boss or engine
    ids = {}
    parent = list(range(len(verts)))

    def find(i):
        while parent[i] != i:
            parent[i] = parent[parent[i]]
            i = parent[i]
        return i

    for i, v in enumerate(verts):
        j = ids.setdefault(tuple(np.round(v, 5)), i)
        parent[find(i)] = find(j)
    for f in faces:
        for i in f[1:]:
            parent[find(i)] = find(f[0])
    root = np.array([find(i) for i in range(len(verts))])
    front = {r for r in np.unique(root) if verts[root == r][:, 0].max() > FRONT}
    boss = np.array([r in front for r in root])
    engine_faces = [k for k, f in enumerate(faces) if not boss[f[0]]]
    boss_faces = [k for k, f in enumerate(faces) if boss[f[0]]]

    engine, hub = middle(verts, faces, engine_faces), middle(verts, faces, boss_faces)
    if np.hypot(*engine) < 0.005:
        print('the hub is centred')
        return

    shift(hub_path, np.where(boss[:, None], hub, engine))
    blades = np.array(BLADES)
    shift(os.path.join(DATA, 'propeller.obj'), np.tile(blades, (len(acaxes.read_obj(os.path.join(DATA, 'propeller.obj'))[0]), 1)))

    # the axis itself goes up to the engine's middle
    path = os.path.join(DATA, 'aircraft.json')
    text = open(path).read()
    found = re.search(r'("model": "propeller", "hub": \[)([^\]]+)\]', text)
    x, y, z = (float(a) for a in found.group(2).split(','))
    y, z = round(y + float(engine[0]), 3), round(z + float(engine[1]), 3)
    open(path, 'w').write(text[:found.start()] + '%s%g, %g, %g]' % (found.group(1), x, y, z) + text[found.end():])
    print('engine %.1f %.1f mm and boss %.1f %.1f mm off (left, up); hub now [%g, %g, %g]' % (*(engine * 1000), *(hub * 1000), x, y, z))


if __name__ == '__main__':
    main()
