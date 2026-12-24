#!/usr/bin/env python3
"""
The Caudrons' struts, booms and skids onto the shared spruce (woods.py), by rewood.py: each is a few texels of
the airframe's skin, which stretch along it.

    struts.py [caudron-g3 | caudron-g4]

rewood.py holds each aircraft's rules in its own table; the Caudrons' are given to it here, so that the shared
script is not changed. The skin paints some of the bracing wires as wood too: a piece under 15 mm across is a
wire, and stays as it is. Run with Python's -I. Run again it moves nothing.
"""
import os, sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.normpath(os.path.join(HERE, '..', '..')))
import rewood

for name in ('caudron-g3', 'caudron-g4'):
    rewood.RECIPES[name] = [dict(material='aircraft/%s/texture' % name, to='woods/spruce', wood='spruce',
                                 struts=True)]

WIRE = 0.015
long_thin = rewood.long_thin


def strut(p, across=0.08):
    """rewood's test of a strut, less the wires."""
    return long_thin(p, across) and rewood.lengths(p)[2][1] > WIRE


rewood.long_thin = strut

if __name__ == '__main__':
    if len(sys.argv) < 2:
        sys.argv.append('caudron-g3')
    rewood.main()
