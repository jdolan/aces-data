#!/usr/bin/env python3
"""
Clears the Sopwith Snipe's pilot's view, in the shipped OBJ.

    sights.py

- the Aldis sight goes: its tube, its two feet and its eyepiece's cup. It was solid, and stood across the
  windscreen
- the ring sight on the nose is made finer, with a tapered post and a bead, and the windscreen's top corners are
  rounded (acsights.py)

Run it after finishes.py and before acocclusion.py: run again it changes nothing. Run with Python's -I; needs
numpy.
"""
import os, sys
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(os.path.dirname(HERE)))
import acsights

PATH = os.path.join(HERE, '..', '..', '..', '..', 'target', 'aces', 'models', 'aircraft', 'sopwith-snipe',
                    'sopwith-snipe.obj')

RING = (2.4344, 0.8775, 0.0)                  # the ring sight's middle
POST_FOOT = 0.7535                            # where the post stands on the cowl
# the windscreen, one half: the feet and top corners of the frame's middle line, and of the glass
FRAME = ((1.6143, 0.7670, -0.130), (1.6594, 0.9173, -0.110))
GLASS = ((1.6143, 0.7674, -0.130), (1.6574, 0.9110, -0.110))
TUBE, CORNER = 0.0068, 0.034                  # the frame's radius, and its corners'
# a plain part of the fittings' picture, the frame's own dark wood
WOOD_U, WOOD_V = (0.13, 0.68), (0.6578, 0.6668)


def aldis(mesh):
    """The pieces of the Aldis sight, on the centre line between the windscreen and the ring sight."""
    out = []
    for piece in mesh.pieces():
        p = np.concatenate([mesh.points(f) for f in piece])
        if ({m for m, _, _ in piece} <= {'vickers', 'fittings'} and np.abs(p[:, 2]).max() < 0.04
                and p[:, 0].min() > 1.55 and p[:, 0].max() < 2.40 and p[:, 1].min() > 0.78):
            out += piece
    return out


def old_ring(mesh):
    """The faces of the ring and its post."""
    out = []
    for face in mesh.faces:
        p = mesh.points(face)
        if (face[0] == 'vickers' and p[:, 0].min() > 2.42 and p[:, 0].max() < 2.45 and p[:, 1].min() > 0.74
                and np.abs(p[:, 2]).max() < 0.058):
            out.append(face)
    return out


def windscreen(mesh):
    frame = []
    for piece in mesh.pieces():
        p = np.concatenate([mesh.points(f) for f in piece])
        if (all(m == 'fittings' for m, _, _ in piece) and p[:, 0].min() > 1.59 and p[:, 0].max() < 1.68
                and p[:, 1].max() < 0.94 and p[:, 1].min() > 0.75 and 0.12 < np.abs(p[:, 2]).max() < 0.14):
            frame += piece
    glass = [f for f in mesh.faces if f[0] == 'glass']
    wood = lambda along, about: (WOOD_U[0] + (WOOD_U[1] - WOOD_U[0]) * along,
                                 WOOD_V[0] + (WOOD_V[1] - WOOD_V[0]) * about)
    return acsights.windscreen(mesh, frame, glass, FRAME, GLASS, TUBE, CORNER, wood)


def main():
    done = {}
    mesh = acsights.Mesh(PATH)
    old = aldis(mesh)
    mesh.drop(old)
    done['Aldis faces gone'] = len(old)
    done['faces of ring sight'] = acsights.ring_sight(mesh, old_ring(mesh), RING, POST_FOOT)
    done['faces of windscreen frame'] = windscreen(mesh)
    if not any(done.values()):
        print('the pilot\'s view is clear')
        return
    mesh.write()
    print(', '.join('%d %s' % (n, name) for name, n in done.items() if n))


if __name__ == '__main__':
    main()
