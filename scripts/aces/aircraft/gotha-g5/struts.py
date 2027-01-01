#!/usr/bin/env python3
"""
Moves the Gotha G.V's wooden parts onto the shared spruce (woods.py): its interplane, cabane and
undercarriage struts and its tail skid, which the source model paints from a column ten texels wide of a
swatch of its skin, so that no grain could run along them.

    struts.py

Run with Python's -I; needs numpy and Pillow. It is rewood.py's work, by rules of the Gotha's own: a
face is wood where its texture coordinates lie in the skin's wood swatch, whatever is painted there, so a
repainted skin changes nothing; and a strut here is up to 20 cm across, where rewood.py takes 8. Run it
again and nothing moves: the faces it moved are no longer the skin's.
"""
import os, sys
import numpy as np

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..'))
import rewood

AIRCRAFT = 'gotha-g5'
SKIN = 'aircraft/gotha-g5/texture'
SWATCH = (0.125, 0.0, 0.25, 0.125)      # the skin's wood, in texture coordinates: u0, v0, u1, v1
# The little propellers of the wind-driven pumps on the fuselage's sides have a pale picture of their own there,
# flat and ghostly: wood too.
PUMPS = (0.795, 0.0, 0.925, 0.32)
ACROSS = 0.20                           # a strut's chord, at most, in metres


def in_swatch(skin, uv):
    """Whether a face's texture coordinates are all in the wood swatch, or in the pumps' propellers' picture."""
    uv = np.asarray(uv)
    return any(bool(((uv[:, 0] >= u0) & (uv[:, 0] <= u1) & (uv[:, 1] >= v0) & (uv[:, 1] <= v1)).all())
               for u0, v0, u1, v1 in (SWATCH, PUMPS))


def lay(faces, v, grain, rng):
    """Each face's texture coordinates on the wood: a strut's wrapped about it, the grain along its
    length; any other part's laid flat, the grain along its longest axis."""
    thin, flat = [], []
    for part in rewood.pieces(faces, v):
        p = np.array([v[int(c.split('/')[0]) - 1] for i in part for c in faces[i]])
        (thin if rewood.long_thin(p, ACROSS) else flat).extend(part)
    uvs = [None] * len(faces)
    for some, how in ((thin, lambda f: rewood.wrap(f, v, rng)), (flat, lambda f: flat_lay(f, v, grain, rng))):
        if some:
            for i, uv in zip(some, how([faces[i] for i in some])):
                uvs[i] = uv
    return uvs


flat_lay = rewood.lay


def main():
    rewood.RECIPES[AIRCRAFT] = [dict(material=SKIN, to='aircraft/common/spruce', wood='spruce', painted=True)]
    rewood.painted_wood = in_swatch
    rewood.lay = lay
    sys.argv[1:] = [AIRCRAFT]
    rewood.main()


if __name__ == '__main__':
    main()
