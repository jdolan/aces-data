#!/usr/bin/env python3
"""
Straightens the edges of the Sopwith Pup's cowl, which ended in teeth.

finishes.py gives each face of the fuselage's skin to the cowl's aluminium or to the plywood decking, or leaves it the
canvas, whole and by its middle. Where a row of the model's faces straddles the place where one of them ends, a face is
in and the next is out: the ring of faces 22 mm wide at x = 1.50, between the decking and the panels ahead of it, was
orange and grey by turns, and the rows that the panels' paint ends across on the fuselage's sides kept slivers of the
source's pale paint in the aluminium. The first shows from the seat (the Orchestrator's frames of 29 December).

A face with the cowl's faces on two of its sides is a tooth (acteeth.py), if it is of the decking and lies in that
ring, or of the canvas and wears the source's grey paint, the metal's, over most of itself. It goes to the cowl, laid
on the aluminium as finishes.py lays it. A face of the canvas that is painted as canvas stays, whatever is beside it.

One such face is taken all the same, on each side: at the upper rear corner of the side panel, CORNER, one face of
the canvas stands 2 cm up into the aluminium, painted as canvas, a pale tooth in the grey panel (acteeth.py's survey
of 29 December found it). It goes to the cowl as well, under a mark of its own.

    mend.py [--report] [directory]

Run it after finishes.py and before acocclusion.py and acthin.py, with Python's -I; needs numpy, and what finishes.py
needs. A thinned OBJ is mended as well; an OBJ mended once is marked, and isn't mended again.
"""
import glob, importlib.util, os, sys
import numpy as np
from PIL import Image

HERE = os.path.dirname(os.path.abspath(__file__))
SCRIPTS = os.path.dirname(os.path.dirname(HERE))
sys.path.insert(0, SCRIPTS)
import acteeth

_spec = importlib.util.spec_from_file_location('pup_finishes', os.path.join(HERE, 'finishes.py'))
finishes = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(finishes)

MARK = '# sopwith-pup/mend.py: the cowl\'s edges straightened'
CORNERS = '# sopwith-pup/mend.py: the side panels\' corners straightened'
# The upper rear corner of the cowl's side panel, the same on both sides: its least and greatest x and y, and the
# least distance from the middle (OBJ axes: ahead, up, left).
CORNER = ((1.84, 1.90), (0.45, 0.51), 0.33)
RING = finishes.DECK[0][1] - 0.02   # the decking's faces ahead of this are the ring between it and the panels


def metal(mesh, clean):
    """Whether each face, in the fuselage's clean skin, is painted as the metal: a grey without colour at 12 or more
    of 16 places in it, light or dark. finishes.py asks for the pale grey at the face's middle, and so left the faces
    that a panel's shaded line runs through; the canvas is khaki, redder than it is blue by 35 or more."""
    uv = mesh.vt[mesh.f[:, :, 1]]
    weights = np.random.default_rng(1917).dirichlet((1, 1, 1), 16)
    at = np.einsum('kc,ncd->nkd', weights, uv)
    size = clean.shape[0]
    rgb = clean[np.clip(((1 - at[:, :, 1]) * size).astype(int), 0, size - 1),
                np.clip((at[:, :, 0] * size).astype(int), 0, size - 1)]
    return (uv[:, :, 1].mean(axis=1) < finishes.BAND) & ((np.ptp(rgb, axis=2) < 32).sum(axis=1) >= 12)


def main():
    arguments = [x for x in sys.argv[1:] if not x.startswith('--')]
    directory = arguments[0] if arguments else finishes.FOLDER
    clean = np.asarray(Image.open(os.path.join(finishes.CLEAN, 'fuselage.jpg')).convert('RGB')).astype(int)

    def may(mesh, material):
        ring = (mesh.v[mesh.points()][:, :, finishes.X] > RING).all(axis=1)
        return np.where(material == 'deck', ring, metal(mesh, clean))

    def lay(places):
        return [uv for _, uv in finishes.lay_sheet(list(places))]

    def corner(mesh, material):
        at = mesh.v[mesh.points()]
        return ((at[:, :, 0] > CORNER[0][0]) & (at[:, :, 0] < CORNER[0][1]) & (at[:, :, 1] > CORNER[1][0])
                & (at[:, :, 1] < CORNER[1][1]) & (np.abs(at[:, :, 2]) > CORNER[2])).all(axis=1)

    report = '--report' in sys.argv
    paths = sorted(glob.glob(os.path.join(directory, '*.obj')))
    total = sum(acteeth.straighten(path, 'cowl', ('fuselage', 'deck'), MARK, may, lay, report) for path in paths)
    total += sum(acteeth.straighten(path, 'cowl', ('fuselage',), CORNERS, corner, lay, report) for path in paths)
    print('sopwith-pup: %d teeth %s' % (total, 'found' if report else 'mended'))


if __name__ == '__main__':
    main()
