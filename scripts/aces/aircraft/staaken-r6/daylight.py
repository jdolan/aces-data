#!/usr/bin/env python3
"""
Gives the Zeppelin-Staaken R.VI's cabin the light of a room glazed all round.

acocclusion.py bakes the cabin as the closed box that it is: every vertex in it gets the least light there is. The
game keeps its ambient light from a vertex by that, and all of the cabin is in the sun's shadow, so the pilots sat
in the dark: the panel, the floor and the frames were all but black (the Orchestrator's frames of 28 December). A
cabin with nine windows is not dark: the light that comes in is thrown about it.

Here the room's vertexes, which are those that cabin.py wrote after its mark, as far as the mark of the next script
to build (stations.py), are baked again with only what stands in the room casting on them: the seats, the window
frames and their tubes, the controls and the instruments. The
room's own shell (its walls, roof, floor and bulkheads, with the sill and the pedestal, which are of the bulkhead's
panel) and the hull about it cast nothing, so that each vertex has the light of the open, less what the things
beside it keep from it.

    daylight.py [airframe.obj]

acocclusion.py runs it after it bakes the aircraft, so that a bake does not leave the cabin dark again. Needs numpy,
and quetoo's aofu.py, as acocclusion.py does.
"""
import os, sys
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
DATA = os.path.normpath(os.path.join(HERE, '..', '..', '..', '..'))
QUETOO = os.environ.get('QUETOO') or os.path.join(os.path.dirname(DATA), 'quetoo')
sys.path[:0] = [os.path.join(QUETOO, 'src', 'tools')]
import aofu  # noqa: E402

AIRCRAFT = 'staaken-r6'
M = 'aircraft/%s/' % AIRCRAFT
MARK = '# staaken-r6/cabin.py: the cabin, built as a room within the hull'
NEXT = '# staaken-r6/'          # how the mark of each of the aircraft's scripts begins
# the room's shell, which casts nothing: the walls and the rear bulkhead, the roof, the floor and the door, the front
# bulkhead with the sill and the pedestal, and the panes
SHELL = (M + 'cabin', M + 'cloth', M + 'boards', M + 'panel', M + 'glass')


class Standing:
    """What stands in the room and casts, as aofu.occlusion() takes a model: its corners, and points over it."""

    def __init__(self, triangles):
        self.triangles = triangles                  # (n, 3, 3)
        self.vertexes = triangles.reshape(-1, 3)

    def points(self, spacing):
        return aofu.surface_points(self.triangles, spacing).astype(np.float32)


def main():
    path = sys.argv[1] if len(sys.argv) > 1 else os.path.join(DATA, 'target', 'aces', 'models', 'aircraft', AIRCRAFT,
                                                              AIRCRAFT + '.obj')
    lines = open(path).read().split('\n')
    if MARK not in lines:
        sys.exit('daylight.py: %s has no cabin: run cabin.py first' % path)
    mark = lines.index(MARK)
    end = next((k for k in range(mark + 1, len(lines)) if lines[k].startswith(NEXT)), len(lines))
    before = [sum(l.startswith(kind) for l in lines[:mark]) for kind in ('v ', 'vn ')]
    rows = [k for k in range(mark, end) if lines[k].startswith('v ')]
    v = np.array([[float(a) for a in lines[k].split()[1:4]] for k in rows])
    vn = np.array([[float(a) for a in l.split()[1:4]] for l in lines[mark:end] if l.startswith('vn ')])
    normals, standing, material = np.zeros_like(v), [], None
    for line in lines[mark:end]:
        if line.startswith('usemtl '):
            material = line.split()[1]
        elif line.startswith('f '):
            corners = [[int(i) for i in c.split('/')] for c in line.split()[1:]]
            at = [c[0] - 1 - before[0] for c in corners]
            if min(at) < 0:
                sys.exit('daylight.py: a face of the cabin has a corner from before its mark')
            for i, c in zip(at, corners):
                normals[i] += vn[c[2] - 1 - before[1]]
            if material not in SHELL:
                standing.append(v[at])
    normals /= np.maximum(np.linalg.norm(normals, axis=1, keepdims=True), 1e-9)
    light = 1 - aofu.occlusion(v, normals, [Standing(np.array(standing))]) * (1 - aofu.BOUNCED)
    for k, grey in zip(rows, light):
        lines[k] = ' '.join(lines[k].split()[:4] + ['%.2f' % grey] * 3)
    open(path, 'w').write('\n'.join(lines))
    print('%s: the cabin\'s %d vertexes, %.0f%% lit' % (os.path.relpath(path, DATA), len(light), 100 * light.mean()))


if __name__ == '__main__':
    main()
