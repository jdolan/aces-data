#!/usr/bin/env python3
"""
Dresses the Sopwith Pup's pilot's view as the Snipe's, in the shipped OBJ (Jay, 25 December).

    sights.py

- the bare sight post on the Vickers, which floated clear of the jacket: a ring sight, on a post that stands on it,
  its bead where the old post's tip was
- the windscreen: its frame's top corners rounded, and its glass cut to them (acsights.py)

Run it after acborrow.py, which raises the old post onto its gun, and before acocclusion.py: run again it changes
nothing. Run with Python's -I; needs numpy.
"""
import os, sys
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(os.path.dirname(HERE)))
import acsights

PATH = os.path.join(HERE, '..', '..', '..', '..', 'target', 'aces', 'models', 'aircraft', 'sopwith-pup',
                    'sopwith-pup.obj')

RING = (2.1298, 0.834, 0.0)                   # the ring sight's middle
POST_FOOT = 0.674                             # just within the Vickers's jacket
# the windscreen, one half: the feet and top corners of the frame's middle line, and of the glass
FRAME = ((1.2700, 0.6337, -0.1401), (1.3300, 0.8237, -0.1201))
GLASS = ((1.2699, 0.6338, -0.1400), (1.3245, 0.8157, -0.1200))
TUBE, CORNER = 0.006, 0.040                   # the frame's radius, and its corners'


def old_ring(mesh):
    """The faces of the post, or of the ring and post that took its place: all that is of gun steel there."""
    out = []
    for face in mesh.faces:
        p = mesh.points(face)
        if (face[0] == 'gunsteel' and np.abs(p[:, 0] - RING[0]).max() < 0.012 and np.abs(p[:, 2]).max() < 0.058
                and p[:, 1].min() > POST_FOOT - 0.001):
            out.append(face)
    return out


def old_frame(mesh):
    """The pieces of the windscreen's frame."""
    out = []
    for piece in mesh.pieces():
        p = np.concatenate([mesh.points(f) for f in piece])
        if (all(m == 'gunsteel' for m, _, _ in piece) and p[:, 0].min() > 1.25 and p[:, 0].max() < 1.35
                and p[:, 1].min() > 0.62 and p[:, 1].max() < 0.84 and np.abs(p[:, 2]).max() > 0.1):
            out += piece
    return out


def main():
    mesh = acsights.Mesh(PATH)
    glass = [f for f in mesh.faces if f[0] == 'glass']
    done = {'faces of ring sight': acsights.ring_sight(mesh, old_ring(mesh), RING, POST_FOOT),
            'faces of windscreen frame': acsights.windscreen(mesh, old_frame(mesh), glass, FRAME, GLASS, TUBE, CORNER)}
    if not any(done.values()):
        print('the sights are in')
        return
    mesh.write()
    print(', '.join('%d %s' % (n, name) for name, n in done.items() if n))


if __name__ == '__main__':
    main()
