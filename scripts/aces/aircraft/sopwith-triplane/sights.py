#!/usr/bin/env python3
"""
Dresses the Sopwith Triplane's pilot's view as the Pup's and the Snipe's, in the shipped OBJ.

    sights.py

- a ring sight on the Vickers, level with the pilot's eye: the Camel's gun, which acborrow.py sets there, brings none
- the windscreen: its frame's top corners rounded, and its glass cut to them (acsights.py)

Run it after acborrow.py and before acocclusion.py: run again it changes nothing. Run with Python's -I; needs numpy.
"""
import os, sys
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(os.path.dirname(HERE)))
import acsights

PATH = os.path.join(HERE, '..', '..', '..', '..', 'target', 'aces', 'models', 'aircraft', 'sopwith-triplane',
                    'sopwith-triplane.obj')

RING = (2.106, 0.624, 0.0)                    # the ring sight's middle, at the height of the eye (model.cfg)
POST_FOOT = 0.546                             # just within the Vickers's jacket
JACKET = (1.81, 2.33)                         # the jacket's ends, whose faces the sight's go with
# the windscreen, one half: the feet and top corners of the frame's middle line, and of the glass
FRAME = ((1.2660, 0.4097, -0.1299), (1.3201, 0.5899, -0.1098))
GLASS = ((1.2660, 0.4098, -0.1300), (1.3178, 0.5822, -0.1100))
TUBE, CORNER = 0.0055, 0.040                  # the frame's radius, and its corners'


def old_ring(mesh):
    """The faces of the ring and its post: all that is of gun steel there, above the jacket."""
    out = []
    for face in mesh.faces:
        p = mesh.points(face)
        if (face[0] == 'gunsteel' and np.abs(p[:, 0] - RING[0]).max() < 0.012 and np.abs(p[:, 2]).max() < 0.058
                and p[:, 1].min() > POST_FOOT - 0.001):
            out.append(face)
    return out


def jacket(mesh):
    """The faces of the Vickers's jacket, the largest piece of gun steel on the centre line."""
    best = []
    for piece in mesh.pieces():
        p = np.concatenate([mesh.points(f) for f in piece])
        if (all(m == 'gunsteel' for m, _, _ in piece) and p[:, 0].min() > JACKET[0] and p[:, 0].max() < JACKET[1]
                and np.abs(p[:, 2]).max() < 0.07 and len(piece) > len(best)):
            best = piece
    if not best:
        raise SystemExit('no Vickers on the centre line: run acborrow.py first')
    return best


def old_frame(mesh):
    """The pieces of the windscreen's frame."""
    out = []
    for piece in mesh.pieces():
        p = np.concatenate([mesh.points(f) for f in piece])
        if (all(m == 'enamel' for m, _, _ in piece) and p[:, 0].min() > 1.24 and p[:, 0].max() < 1.34
                and p[:, 1].min() > 0.39 and p[:, 1].max() < 0.61 and np.abs(p[:, 2]).max() > 0.1):
            out += piece
    return out


def main():
    mesh = acsights.Mesh(PATH)
    glass = [f for f in mesh.faces if f[0] == 'glass']
    done = {'faces of ring sight': acsights.ring_sight(mesh, old_ring(mesh), RING, POST_FOOT, like=jacket(mesh)),
            'faces of windscreen frame': acsights.windscreen(mesh, old_frame(mesh), glass, FRAME, GLASS, TUBE, CORNER)}
    if not any(done.values()):
        print('the sights are in')
        return
    mesh.write()
    print(', '.join('%d %s' % (n, name) for name, n in done.items() if n))


if __name__ == '__main__':
    main()
