#!/usr/bin/env python3
"""
The Caudrons' struts, booms and skids onto the shared spruce (woods.py), by rewood.py: each is a few texels of
the airframe's skin, which stretch along it.

    struts.py [caudron-g3 | caudron-g4]

rewood.py holds each aircraft's rules in its own table; the Caudrons' are given to it here, so that the shared
script is not changed. The skin paints some of the bracing wires as wood too: a piece under 15 mm across is a
wire, and stays as it is. rewood.py reads what is wood from the shipped skin, which acdetail.py weathers, so
that a rebuild chose other pieces than the first run had: here it reads the clean skin, src/aces/aircraft/<name>/,
which a rebuild leaves as it is. Run with Python's -I. Run again it moves nothing.
"""
import os, sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.normpath(os.path.join(HERE, '..', '..')))
import rewood

for name in ('caudron-g3', 'caudron-g4'):
    rewood.RECIPES[name] = [dict(material='aircraft/%s/texture' % name, to='aircraft/common/spruce', wood='spruce',
                                 struts=True)]

WIRE = 0.015
long_thin = rewood.long_thin


def strut(p, across=0.08):
    """rewood's test of a strut, less the wires."""
    return long_thin(p, across) and rewood.lengths(p)[2][1] > WIRE


rewood.long_thin = strut


class Clean:
    """PIL's Image for rewood.py, but that an aircraft's shipped skin opens as its clean one."""
    def __getattr__(self, key):
        return getattr(rewood_image, key)

    @staticmethod
    def open(path):
        folder, file = os.path.split(os.path.normpath(path))
        clean = os.path.join(rewood.ROOT, 'src', 'aces', 'aircraft', os.path.basename(folder), file)
        return rewood_image.open(clean if os.path.dirname(folder).endswith('aircraft') else path)


rewood_image, rewood.Image = rewood.Image, Clean()

if __name__ == '__main__':
    if len(sys.argv) < 2:
        sys.argv.append('caudron-g3')
    rewood.main()
