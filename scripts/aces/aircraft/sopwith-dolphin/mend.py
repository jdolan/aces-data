#!/usr/bin/env python3
"""
Mends what mgg8's Sopwith Dolphin leaves open, in its part files as they stand (Jay, 29 December):

- the lower wings stop short of the fuselage, 4 cm at the spars and 15 cm at the leading edge, their roots' ends in
  the air: each root is carried in to the aircraft's middle, under the belly, which is deeper than the root all
  along its chord. The undercarriage's legs, which end in the air under the roots, are acmend.py's to carry in;
- the radiators' frames are thin rectangles that stand a centimetre off the fuselage, two centimetres outside the
  cores: each is walled in as a box, its face out to the frame and its sides down into the fuselage, in the
  frame's own paint;
- the fin's two slots at the rudder's horn, ahead of it and under it, are 35 mm wide: they are narrowed to SLOT.
  The horn turns about its post, level, so that it comes no nearer the fin than at rest.

    mend.py [DIRECTORY]

Run it after the conversion's steps and before acmend.py, with Python's -I; needs numpy. An OBJ mended once is
marked, and isn't mended again. OBJ axes: nose x, up y, left z.
"""
import os, sys
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, '..', '..'))
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..', '..', '..', 'tools', 'aircraftfu', 'convert'))
import acthin, acmend
from rewood import MODELS

NAME = 'sopwith-dolphin'
MARK = '# sopwith-dolphin/mend.py: mended'
ROOT = 0.385            # the lower wings' roots end here, either side of the middle
SLOT = 0.010            # the fin's slots at the rudder's horn are left this wide
INTO = 0.25             # the radiators' boxes' sides reach in to here, inside the fuselage's skin
PROUD = 0.001           # a box's face stands this proud of its frame's, and its sides this far outside it
LAP = 0.008             # and laps this far over the core, whose corners are round


def roots(mesh):
    """Carries the lower wings' roots in to the aircraft's middle: the points of the wings' skin at ROOT, in a wing's
    file (its skin's last row) or the airframe's (the rib that closes the root, which stays with the fuselage when
    a wing is torn off). Returns how many points moved."""
    skin = np.array([mesh.material(g).split('/')[-1] == 'wings' for g in range(len(mesh.groups))])[mesh.group]
    mine = np.zeros(len(mesh.v), bool)
    mine[mesh.f[skin][:, :, 0]] = True
    root = mine & (np.abs(np.abs(mesh.v[:, 2]) - ROOT) < 2e-4) & (mesh.v[:, 1] < 0.2)
    mesh.v[root, 2] = 0.0
    return int(root.sum())


def slots(mesh, horn):
    """Narrows the fin's slots at the rudder's horn, whose foremost and lowest reach are `horn` (x, y). The fin's
    trailing edge beside the horn goes aft, to SLOT ahead of it. Under the horn the fin's skin is the tail of its
    shoulder, long triangles that rise from the fin's thick body to the foot of that trailing edge, and into the
    horn there: every corner of the triangles that reach under the horn goes to SLOT below it, which leaves the
    fin a flat top there. Returns how many points moved."""
    v = mesh.v
    skin = np.array([mesh.material(g).split('/')[-1] == 'tail' for g in range(len(mesh.groups))])[mesh.group]
    P = v[mesh.f[:, :, 0]]
    thin = np.abs(v[:, 2]) < 0.03
    edge = thin & (v[:, 1] > horn[1] + 0.005) & (v[:, 0] < horn[0] + 0.10)
    aft = v[edge, 0].min()
    trailing = edge & (v[:, 0] <= aft + 0.005)
    under = skin & (np.abs(P[:, :, 2]).max(axis=1) < 0.03) & (P[:, :, 0].min(axis=1) < aft) \
        & (P[:, :, 1].min(axis=1) > horn[1] - 0.04) & (P[:, :, 1].max(axis=1) < horn[1] + 0.02)
    top = np.unique(mesh.f[under][:, :, 0])
    v[trailing, 0] += (horn[0] + SLOT) - aft
    v[top, 1] = horn[1] - SLOT
    return int(trailing.sum()) + len(np.setdiff1d(top, np.nonzero(trailing)[0]))


def box(mesh, sign):
    """Walls in the radiator's frame on the side `sign` of the fuselage: a face from the frame in to the core,
    and four sides from the frame down into the fuselage. Returns how many triangles it adds."""
    P = mesh.v[mesh.points()]
    names = np.array([mesh.material(g).split('/')[-1] for g in mesh.group])
    lo, hi = P.min(axis=1), P.max(axis=1)
    here = (lo[:, 0] > 1.0) & (hi[:, 0] < 1.36) & (lo[:, 1] > -0.42) & (hi[:, 1] < 0.40) \
        & (lo[:, 2] * sign > 0.34) & (hi[:, 2] * sign > 0.34) & (np.abs(P[:, :, 2]).max(axis=1) < 0.40)
    frame, core = here & (names == 'tubes'), here & (names == 'radiator')
    if not frame.any() or not core.any():
        sys.exit('no radiator frame and core on the side %+d' % sign)
    f, c = P[frame].reshape(-1, 3), P[core].reshape(-1, 3)
    x0, x1, y0, y1 = f[:, 0].min() - PROUD, f[:, 0].max() + PROUD, f[:, 1].min() - PROUD, f[:, 1].max() + PROUD
    cx0, cx1, cy0, cy1 = c[:, 0].min() + LAP, c[:, 0].max() - LAP, c[:, 1].min() + LAP, c[:, 1].max() - LAP
    face = sign * (np.abs(f[:, 2]).max() + PROUD)
    inner = sign * INTO
    # the corners: the frame's at the face (0-3) and inside the fuselage (4-7), and the core's at the face (8-11)
    points = np.array([(x0, y0, face), (x1, y0, face), (x1, y1, face), (x0, y1, face),
                       (x0, y0, inner), (x1, y0, inner), (x1, y1, inner), (x0, y1, inner),
                       (cx0, cy0, face), (cx1, cy0, face), (cx1, cy1, face), (cx0, cy1, face)])
    # each quad as corners that go round counter-clockwise seen from where its normal points, for sign = +1
    quads = [((0, 1, 9, 8), (0, 0, 1)), ((1, 2, 10, 9), (0, 0, 1)), ((2, 3, 11, 10), (0, 0, 1)), ((3, 0, 8, 11), (0, 0, 1)),
             ((1, 0, 4, 5), (0, -1, 0)), ((2, 1, 5, 6), (1, 0, 0)), ((3, 2, 6, 7), (0, 1, 0)), ((0, 3, 7, 4), (-1, 0, 0))]
    # which way round this file's triangles go: by its own, against their normals
    own = np.cross(P[:, 1] - P[:, 0], P[:, 2] - P[:, 0])
    sense = np.sign((own * mesh.vn[mesh.f[:, :, 2]].mean(axis=1)).sum())
    one = np.nonzero(frame)[0][0]
    vt, group = mesh.f[one, 0, 1], mesh.group[one]
    grey = float(mesh.grey[mesh.f[frame][:, :, 3]].mean())
    base_v, base_n, base_g = len(mesh.v), len(mesh.vn), len(mesh.grey)
    mesh.v = np.concatenate([mesh.v, points])
    mesh.grey = np.concatenate([mesh.grey, np.full(len(points), grey)])
    normals, rows = [], []
    for corners, normal in quads:
        normal = np.array(normal, float) * (1, 1, sign)
        a, b, c2, d = (points[i] for i in corners)
        round_ = np.sign(np.cross(b - a, c2 - a) @ normal)
        order = corners if round_ * sense > 0 else corners[::-1]
        n = base_n + len(normals)
        normals.append(normal)
        for tri in ((order[0], order[1], order[2]), (order[0], order[2], order[3])):
            rows.append([[base_v + i, vt, n, base_g + i] for i in tri])
    mesh.vn = np.concatenate([mesh.vn, np.array(normals)])
    mesh.f = np.concatenate([mesh.f, np.array(rows, np.int64)])
    mesh.group = np.concatenate([mesh.group, np.full(len(rows), group, np.int64)])
    return len(rows)


def main():
    directory = sys.argv[1] if len(sys.argv) > 1 else os.path.join(MODELS, 'aircraft', NAME)
    meshes = {name: acthin.Mesh(os.path.join(directory, name))
              for name in (NAME + '.obj', 'wing-left.obj', 'wing-right.obj', 'tail.obj', 'rudder.obj')}
    for name, mesh in meshes.items():
        if acmend.marked(mesh, MARK):
            sys.exit('%s is mended already' % name)
        if acthin.thinned(mesh.path):
            sys.exit('%s is thinned: bring back the OBJs from before the thinning, mend them, and thin again' % name)
    said = []
    for name in ('wing-left.obj', 'wing-right.obj', NAME + '.obj'):
        said.append("%s: %d points of the lower wings' roots carried in" % (name, roots(meshes[name])))
    rudder = meshes['rudder.obj'].v
    horn = rudder[(rudder[:, 1] > 0.75)]
    ahead = horn[:, 0].max()
    under = rudder[rudder[:, 0] > ahead - 0.25][:, 1]
    reach = (ahead, under[under > 0.70].min())
    said.append('tail.obj: %d points of the fin moved, to leave %.0f mm about the horn at (%.3f, %.3f)' % (
        slots(meshes['tail.obj'], reach), SLOT * 1000, *reach))
    said.append('%s: %d triangles in the radiators\' boxes' % (NAME + '.obj', sum(box(meshes[NAME + '.obj'], s) for s in (1, -1))))
    for name, mesh in meshes.items():
        if name != 'rudder.obj':
            acmend.write(mesh, MARK)
    print('\n'.join(said))


if __name__ == '__main__':
    main()
