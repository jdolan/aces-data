#!/usr/bin/env python3
"""
Closes the seams along the two top corners of the Halberstadt D.III's fuselage, where its flank and its deck are sheets
whose edges don't share their corners. From behind the cockpit to the nose they stood 0.1 to 3 mm apart, a hairline of
sky from most ways; and from x 0.2 to 1.7 m the deck ends 6 mm below the flank's edge, which showed the sky from low
astern. acthin.py's zip parts each edge where a corner of the other lies and makes the two corners one, so that nothing
is left between them. Corners move by no more than they stood apart.

    seam.py [HALBERSTADT.obj]

Before acocclusion.py. A second run finds nothing to close. Python's -I; needs numpy and scipy.
"""
import os, sys
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, '..', '..'))
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..', '..', '..', 'tools', 'aircraftfu', 'convert'))
import acthin
from acthin import Mesh, open_edges, zip_edges

SKIN = ('fuselage', 'cowl', 'cowl-under')
HAIR = 0.003                       # how far apart the hairlines' edges stand at most, in metres
STEP, FROM, TO = 0.0085, 0.15, 1.75     # the step's, and where it runs along the nose's axis
ABOVE = 0.49                       # the top corners are above this


def main():
    path = sys.argv[1] if len(sys.argv) > 1 else os.path.join(HERE, '../../../../target/aces/models/aircraft/halberstadt-d3/halberstadt-d3.obj')
    acthin.MODELS = os.path.abspath(os.path.join(os.path.dirname(path), '..', '..'))
    mesh = Mesh(path)
    if acthin.THINNED in mesh.head:
        sys.exit('seam.py: %s is thinned: bring back the models before that' % path)
    was = len(mesh.f)
    parted, joined = zip_edges(mesh, HAIR, SKIN)
    leave = ~((mesh.v[:, 0] > FROM) & (mesh.v[:, 0] < TO) & (mesh.v[:, 1] > ABOVE))
    more = zip_edges(mesh, STEP, ('fuselage',), leave=leave)
    if parted + joined + sum(more):
        mesh.write(path)
        lines = open(path).read().split('\n')          # write() marks what it writes as thinned, and this isn't yet
        lines.remove(acthin.THINNED)
        with open(path, 'w') as file:
            file.write('\n'.join(lines))
    print('seam.py: %d edges parted and %d corners joined; along the step %d and %d; %d triangles, %d before' % (
        parted, joined, *more, len(mesh.f), was))


if __name__ == '__main__':
    main()
