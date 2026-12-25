#!/usr/bin/env python3
"""
The Breguet 14's gun ring: the observer's Lewis stood on the Albatros C.III's ring, a pale, faceted strip that hung
in his cockpit. Here, as on the Handley Page O/400 (aircraft/handley-page-o400/fittings.py, whose functions these
are):

- the ring is the airframe's: round, of blacked steel, level over the observer's cockpit at the height of the deck
  ahead of it and behind, on short stanchions where the cockpit's sides dip below it;
- observer-post.obj, which the game turns about his seat, is only the bow of tube from the ring to the gun's pivot,
  with its quadrant. His seat in aircraft.json is at the ring's middle, so that the bow's feet stay on the ring.

    fittings.py

Run it after parts.py, and acocclusion.py after it. Run with Python's -I; needs numpy, scipy and Pillow. Run it again
and nothing moves.
"""
import importlib.util, os, sys
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
SCRIPTS = os.path.dirname(os.path.dirname(HERE))
O400 = os.path.join(SCRIPTS, 'aircraft', 'handley-page-o400')
sys.path[:0] = [SCRIPTS, os.path.join(SCRIPTS, 'surfaces'), O400]
from wartime import Obj

spec = importlib.util.spec_from_file_location('o400_fittings', os.path.join(O400, 'fittings.py'))
fit = importlib.util.module_from_spec(spec)
spec.loader.exec_module(fit)

FOLDER = os.path.normpath(os.path.join(SCRIPTS, '..', '..', 'target', 'aces', 'models', 'aircraft', 'breguet-14'))
M = 'aircraft/breguet-14/'
# The ring: its middle along the fuselage, its top, and its radii. The observer's seat (along, up), as aircraft.json
# has it.
RING = (0.15, 0.775, 0.355, 0.41)
SEAT = (0.15, 0.14731)
STANCHIONS = (50, 90, 130, 230, 270, 310)       # where the ring stands on the cockpit's sides, in degrees from ahead
STOOD = '# fittings.py: the ring\'s stanchions'

fit.FOLDER, fit.M, fit.RINGS = FOLDER, M, (RING,)


def stanchions(obj):
    """A short tube from the ring down to the cockpit's rim, wherever the rim lies below it."""
    if STOOD in obj.head:
        return 0
    rim = np.array([obj.p[c[0] - 1] for face in obj.groups.get(M + 'coaming', []) for c in face])
    out = obj.groups.setdefault(M + 'ring', [])
    centre, top, inner, outer = RING
    radius = (inner + outer) / 2

    def quad(points, normal, grey):
        normal = np.array(normal, float)
        pts = points if np.cross(points[1] - points[0], points[2] - points[0]) @ normal > 0 else points[::-1]
        c = [obj.corner(q, (0.5 + q[1], 0.5 + q[0] + q[2]), normal) for q in pts]
        out.extend([[c[0], c[1], c[2]], [c[0], c[2], c[3]]])

    count = 0
    for degrees in STANCHIONS:
        a = np.radians(degrees)
        head = np.array((centre + radius * np.cos(a), top - fit.THICK, radius * np.sin(a)))
        near = rim[np.hypot(rim[:, 0] - head[0], rim[:, 2] - head[2]) < 0.07]
        if not len(near) or head[1] - near[:, 1].max() < 0.03:
            continue
        foot = np.array((head[0], near[:, 1].max() - 0.015, head[2]))
        fit.tube(quad, [head, foot], 0.011)
        count += 1
    obj.head.append(STOOD)
    return count


def main():
    said = []
    centre, top, inner, outer = RING
    foot = (centre - SEAT[0] - fit.GRIP[0], top - SEAT[1] - fit.GRIP[1])
    path, text = os.path.join(FOLDER, 'observer-post.obj'), fit.post(foot, (inner + outer) / 2)
    plain = lambda t: [' '.join(l.split()[:4]) if l.startswith('v ') else l for l in t.split('\n')]
    if plain(open(path).read()) != plain(text):
        open(path, 'w').write(text)
        said.append('observer-post.obj')
    obj = Obj(os.path.join(FOLDER, 'breguet-14.obj'))
    did = fit.rings(obj) + stanchions(obj)
    if obj.write() and did:
        said.append('breguet-14.obj')
    fit.paint_ring()
    print(('fitted: ' + ', '.join(said)) if said else 'every fitting is in its place')


if __name__ == '__main__':
    main()
