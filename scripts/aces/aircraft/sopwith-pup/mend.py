#!/usr/bin/env python3
"""
Straightens the edges of the Sopwith Pup's cowl, which ended in teeth.

finishes.py gives each face of the fuselage's skin to the cowl's aluminium or to the plywood decking, or leaves it the
canvas, whole and by its middle. Where a row of the model's faces straddles the place where one of them ends, a face is
in and the next is out: the ring of faces 22 mm wide at x = 1.50, between the decking and the panels ahead of it, was
orange and grey by turns, and the rows that the panels' paint ends across on the fuselage's sides kept slivers of the
source's pale paint in the aluminium. The first shows from the seat (the Orchestrator's frames of 29 December).

A face with the cowl's faces on two of its sides is a tooth, if it is of the decking and lies in that ring, or of the
canvas and wears the source's grey paint, the metal's, over most of itself. It goes to the cowl,
laid on the aluminium as finishes.py lays it, and that is done again until no tooth is left. A face of the canvas that
is painted as canvas stays, whatever is beside it. No point moves and no face is added: only the faces' material and
their texture coordinates change.

    mend.py [--report] [directory]

Run it after finishes.py and before acocclusion.py and acthin.py, with Python's -I; needs numpy, and what finishes.py
needs. A thinned OBJ is mended as well, and stays marked as thinned: nothing is seen or hidden that was not. An OBJ
mended once is marked, and isn't mended again.
"""
import glob, importlib.util, os, sys
import numpy as np
from PIL import Image

HERE = os.path.dirname(os.path.abspath(__file__))
SCRIPTS = os.path.dirname(os.path.dirname(HERE))
sys.path.insert(0, SCRIPTS)
import acthin, acmend

_spec = importlib.util.spec_from_file_location('pup_finishes', os.path.join(HERE, 'finishes.py'))
finishes = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(finishes)

MARK = '# sopwith-pup/mend.py: the cowl\'s edges straightened'
COWL = 'cowl'
TEETH = ('fuselage', 'deck')        # the skins whose faces the cowl's edge left in teeth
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


def sides(mesh):
    """Each triangle's neighbours across its three edges: the triangles that share both of an edge's points."""
    points = mesh.points()
    key = np.sort(np.stack([points, np.roll(points, -1, axis=1)], axis=2), axis=2).reshape(-1, 2)
    triangle = np.repeat(np.arange(len(points)), 3)
    order = np.lexsort((key[:, 1], key[:, 0]))
    key, triangle = key[order], triangle[order]
    same = np.nonzero((key[1:] == key[:-1]).all(axis=1))[0]
    return triangle[same], triangle[same + 1]


def mend(path, clean, report):
    mesh = acthin.Mesh(path)
    if MARK in mesh.head or not len(mesh.f):
        return 0
    material = np.array([mesh.material(g).split('/')[-1] for g in range(len(mesh.groups))])
    cowl = np.nonzero(material == COWL)[0]
    if not len(cowl):
        return 0
    a, b = sides(mesh)
    group = mesh.group.copy()
    is_tooth = np.where(material[group] == 'deck', (mesh.v[mesh.points()][:, :, 0] > RING).all(axis=1), metal(mesh, clean))
    teeth = []
    for _ in range(16):
        of = material[group]
        beside = np.zeros(len(group), int)                      # the cowl's faces on each face's sides
        np.add.at(beside, a[of[b] == COWL], 1)
        np.add.at(beside, b[of[a] == COWL], 1)
        more = np.nonzero(np.isin(of, TEETH) & (beside >= 2) & is_tooth)[0]
        if not len(more):
            break
        group[more] = cowl[0]
        teeth += list(more)
    if not teeth:
        return 0
    name = os.path.basename(path)
    was = material[mesh.group[teeth]]
    area = mesh.normals()[1][teeth] / 2
    at = mesh.v[mesh.points()[teeth]].reshape(-1, 3)
    print('%s: %d teeth to the cowl (%s), %.0f cm2, x %.2f to %.2f' % (
        name, len(teeth), ', '.join('%d of the %s' % ((was == t).sum(), t) for t in TEETH if (was == t).any()),
        area.sum() * 1e4, at[:, 0].min(), at[:, 0].max()))
    if report:
        return len(teeth)
    places = mesh.v[mesh.points()[teeth]]                       # (n, 3, 3)
    laid = np.array([uv for _, uv in finishes.lay_sheet(list(places))], float)
    start = len(mesh.vt)
    mesh.vt = np.concatenate([mesh.vt, laid.reshape(-1, 2)])
    mesh.f[teeth, :, 1] = start + np.arange(3 * len(teeth)).reshape(-1, 3)
    mesh.group = group
    if acthin.thinned(path):
        mesh.head.append(MARK)
        mesh.write()
    else:
        acmend.write(mesh, MARK)
    return len(teeth)


def main():
    arguments = [x for x in sys.argv[1:] if not x.startswith('--')]
    directory = arguments[0] if arguments else finishes.FOLDER
    clean = np.asarray(Image.open(os.path.join(finishes.CLEAN, 'fuselage.jpg')).convert('RGB')).astype(int)
    total = sum(mend(path, clean, '--report' in sys.argv)
                for path in sorted(glob.glob(os.path.join(directory, '*.obj'))))
    print('sopwith-pup: %d teeth %s' % (total, 'found' if '--report' in sys.argv else 'mended'))


if __name__ == '__main__':
    main()
