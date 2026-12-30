#!/usr/bin/env python3
"""
Puts the wooden boss of each of the Caudrons' propellers between its hub's two steel plates:

    boss.py [caudron-g3 | caudron-g4]

finishes.py drops the wood of the source's eye-shaped block about the hub, which the propellers of C1720 do not have,
and keeps the faces that the block's picture paints as the plates. That leaves each plate a sheet seen from outside
alone, the blades ending in open shanks a hand's breadth from the shaft, and nothing between them: the sky showed
through the hub (Jay, 27 December). The boss is a closed drum about the shaft. Each of its ends lies a millimetre
inside a plate's plane, so that no face of it lies in a plate's; and it is as wide as takes the shanks' open ends
whole, so that it stands some 5 mm proud of the plates' rims, as a propeller's boss does of its hub's plates.

It wears the blades' laminate by the blades' rule, by where it is (finishes.py's BLADE), so that the plies run
around its rim; and the plates' occlusion, where the hub is baked. It goes into the hub, which is drawn when the
blades are not.

Run with Python's -I, after the bake and before acthin.py: it is rebuild.sh's to run. A hub that has its boss is left
alone, so run it again and nothing moves.
"""
import os, sys
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
SCRIPTS = os.path.dirname(os.path.dirname(HERE))
sys.path[:0] = [SCRIPTS, HERE]
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..', '..', '..', 'tools', 'aircraftfu', 'convert'))
import acthin
from finishes import BLADE, STEEL

# each hub, and the blades that it turns
HUBS = {'caudron-g3': (('propeller-hub.obj', 'propeller.obj'),),
        'caudron-g4': (('propeller-left-hub.obj', 'propeller-left.obj'), ('propeller-right-hub.obj', 'propeller-right.obj'))}
SIDES = 32      # of the drum
INSIDE = 0.001  # metres that each end of the drum lies inside its plate's plane
PROUD = 0.001   # metres that the drum's rim stands outside the shanks' ends


def drum(rear, front, radius):
    """The boss's corners and triangles: [corner, (point, normal)] and [triangle, corner], the triangles wound to
    face outward as the plates' are."""
    turn = np.arange(SIDES) * 2 * np.pi / SIDES
    out = np.stack([np.zeros(SIDES), np.cos(turn), np.sin(turn)], axis=1)
    corners, triangles = [], []
    for x, along in ((rear, -1.0), (front, 1.0)):
        ring = out * radius + (x, 0, 0)
        # the rim's corners at this end, then the end's own: its middle and its edge
        corners += [(p, n) for p, n in zip(ring, out)] + [((x, 0, 0), (along, 0, 0))] + [(p, (along, 0, 0)) for p in ring]
    end = 2 * SIDES + 1                                    # corners to an end of the drum
    for k in range(SIDES):
        j = (k + 1) % SIDES
        triangles += [(k, end + k, end + j), (k, end + j, j)]                           # the rim
        triangles += [(SIDES, SIDES + 1 + k, SIDES + 1 + j), (end + SIDES, end + SIDES + 1 + k, end + SIDES + 1 + j)]
    points, normals = (np.array([c[k] for c in corners], float) for k in (0, 1))
    triangles = np.array(triangles)
    # a triangle faces the way that its corners turn: turn about each one that faces against its corners' normals
    p = points[triangles]
    against = (np.cross(p[:, 1] - p[:, 0], p[:, 2] - p[:, 0]) * normals[triangles].sum(axis=1)).sum(axis=1) < 0
    triangles[against] = triangles[against][:, ::-1]
    return points, normals, triangles


def boss(folder, name, hub, blades):
    """Adds the boss to a hub's OBJ, between its plates and about its blades' shanks. Returns its triangles."""
    path, wood = os.path.join(folder, hub), 'usemtl aircraft/%s/propeller' % name
    lines = open(path).read().rstrip('\n').split('\n')
    if wood in lines:
        return 0
    mesh, airscrew = acthin.Mesh(path), acthin.Mesh(os.path.join(folder, blades))
    # the plates: of the steel that faces along the shaft, the widest sheet each way
    steel = np.isin(mesh.group, [g for g in range(len(mesh.groups)) if mesh.material(g) == STEEL])
    corners = mesh.v[mesh.f[steel][:, :, 0]]
    across = np.cross(corners[:, 1] - corners[:, 0], corners[:, 2] - corners[:, 0])
    size = np.linalg.norm(across, axis=1)
    plates = []
    for along in (-1, 1):
        flat = across[:, 0] * along > 0.99 * size
        at, which = np.unique(np.round(corners[flat][:, :, 0].mean(axis=1), 3), return_inverse=True)
        plates.append(at[np.argmax(np.bincount(which, weights=size[flat]))])
    rear, front = plates[0] + INSIDE, plates[1] - INSIDE
    # the shanks' ends: the blades' points nearest the shaft, along the blades
    reach = np.abs(airscrew.v[:, 1])
    shanks = airscrew.v[reach < reach.min() + 0.002]
    radius = np.hypot(shanks[:, 1], shanks[:, 2]).max() + PROUD
    if not rear < shanks[:, 0].min() < shanks[:, 0].max() < front:
        sys.exit('%s: the shanks of %s do not lie between its plates' % (hub, blades))
    points, normals, triangles = drum(rear, front, radius)
    first = {kind: sum(1 for l in lines if l.startswith(kind + ' ')) for kind in ('v', 'vt', 'vn')}
    grey = ' %.2f %.2f %.2f' % ((mesh.grey[np.unique(mesh.f[steel][:, :, 3])].mean(),) * 3) if mesh.baked else ''
    lines += ['v %.5f %.5f %.5f' % tuple(p) + grey for p in points]
    lines += ['vt %.6f %.6f' % (p[1] / BLADE[0], p[0] / BLADE[1]) for p in points]
    lines += ['vn %.4f %.4f %.4f' % tuple(n) for n in normals]
    lines += [wood] + ['f ' + ' '.join('%d/%d/%d' % tuple(first[kind] + c + 1 for kind in ('v', 'vt', 'vn')) for c in t)
                       for t in triangles]
    open(path, 'w').write('\n'.join(lines) + '\n')
    print('%s: a boss of %d triangles, %.0f mm across and %.0f mm through' % (hub, len(triangles), 2000 * radius,
                                                                          1000 * (front - rear)))
    return len(triangles)


if __name__ == '__main__':
    aircraft = sys.argv[1] if len(sys.argv) > 1 else 'caudron-g3'
    for pair in HUBS[aircraft]:
        boss(os.path.join(SCRIPTS, '..', '..', 'target', 'aces', 'models', 'aircraft', aircraft), aircraft, *pair)
