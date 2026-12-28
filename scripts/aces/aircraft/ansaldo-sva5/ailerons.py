"""Gives each of the SVA's ailerons the skin that the model left in its wing.

FlightGear's model has a few triangles of each aileron's skin in the wing's object: a strip of the underside 46 cm
long just behind the hinge, and on the right aileron three of the top's by the tip. acparts.py lifts an aileron out
by its object, so they stayed in wing-left.obj and wing-right.obj, where they stand still while the aileron turns,
and the aileron has a hole where each belongs.

This moves them: the faces of each wing that lie wholly behind its aileron's hinge, between the aileron's ends, and
look up or down, as a skin does and a rib does not. They go into the aileron's OBJ, with the faces of their material,
their vertexes at its end, and out of the wing's. Run again, it finds none and changes nothing. achinge.py comes after
it, which rounds the aileron's leading edge, and reads these as the skin that they are.

Run from scripts/aces: python3 -I -B aircraft/ansaldo-sva5/ailerons.py
"""
import os
import sys

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.normpath(os.path.join(HERE, '..', '..')))

import achinge  # noqa: E402
import acjson  # noqa: E402

MODEL = os.path.join(acjson.AIRCRAFT, 'ansaldo-sva5')
BEHIND = 0.001      # a face behind the hinge has no corner farther before it than this, in metres
WITHIN = 0.01       # and none nearer an end of the aileron than this
SKIN = 0.7          # and looks this much up or down
REACH = 0.15        # and lies no farther above or below the hinge than this


def move(side):
    parts = {p['name']: p for p in acjson.read_flat(os.path.join(MODEL, 'aircraft.json'))}
    part = parts['aileron-' + side]
    wing_path, aileron_path = os.path.join(MODEL, 'wing-%s.obj' % side), os.path.join(MODEL, part['model'])
    lines, points, colours, coords, normals, faces = achinge.read(wing_path)
    mine = achinge.read(aileron_path)

    # The hinge's frame, as aircraft.json has it: along it, from the aileron forward to it, and up.
    pivot, axis = achinge.obj(part['pivot']), achinge.unit(achinge.obj(part['axis']))
    used = sorted({c[0] for f in mine[5] for c in f.corners})
    toward = pivot - mine[1][used].mean(0)
    ahead = achinge.unit(toward - (toward @ axis) * axis)
    up = np.cross(ahead, axis)
    span = (mine[1][used] - pivot) @ axis

    found = []
    for face in faces:
        p = points[[c[0] for c in face.corners]] - pivot
        n = np.cross(p[1] - p[0], p[2] - p[0])
        if np.linalg.norm(n) < 1e-10:
            continue
        if ((p @ ahead).max() < BEHIND and (p @ axis).min() > span.min() + WITHIN
                and (p @ axis).max() < span.max() - WITHIN and np.abs(p @ up).max() < REACH
                and abs(achinge.unit(n) @ up) > SKIN):
            found.append(face)
    if not found:
        print('wing-%s.obj: no skin of the aileron\'s in it' % side)
        return

    # To the aileron: each corner's vertex, coordinate and normal anew, and the faces under their material.
    counts = [len(mine[1]), len(mine[3]), len(mine[4])]
    out = {'v': [], 'vt': [], 'vn': []}
    took = [{}, {}, {}]

    def index(kind, which, i, text):
        if i not in took[which]:
            out[kind].append(text)
            took[which][i] = counts[which] + len(took[which])
        return took[which][i] + 1

    moved = []
    for face in found:
        corners = []
        for v, t, n in face.corners:
            corners.append('%d/%d/%d' % (
                index('v', 0, v, ('v %.5f %.5f %.5f %s' % (*points[v], colours[v])).rstrip()),
                index('vt', 1, t, 'vt %.5f %.5f' % tuple(coords[t])),
                index('vn', 2, n, 'vn %.5f %.5f %.5f' % tuple(normals[n]))))
        moved.append((face.material, 'f ' + ' '.join(corners)))
    # the faces after the last of their material's, so that they are drawn with them; the vertexes at the end
    last = {face.material: face.line for face in mine[5]}
    kept = []
    for n, line in enumerate(mine[0]):
        kept.append(line)
        kept += [f for m, f in moved if last.get(m) == n]
    for material in sorted({m for m, _ in moved if m not in last}):
        kept += ['usemtl ' + material] + [f for m, f in moved if m == material]
    with open(aileron_path, 'w') as f:
        f.write('\n'.join(kept + out['v'] + out['vt'] + out['vn']) + '\n')
    gone = {face.line for face in found}
    with open(wing_path, 'w') as f:
        f.write('\n'.join(line for n, line in enumerate(lines) if n not in gone) + '\n')
    print('wing-%s.obj: %d faces of the aileron\'s skin moved to %s' % (side, len(found), part['model']))


if __name__ == '__main__':
    for side in ('left', 'right'):
        move(side)
