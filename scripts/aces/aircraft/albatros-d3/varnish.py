#!/usr/bin/env python3
"""The Albatros D.III's plain machine is varnished, and its liveries painted: the varnish's sheen for the default's
fuselage material alone, as the D.Va's (aircraft/albatros-d5/varnish.py), so that the two aircraft match.

    varnish.py [ACES_DATA]

Every livery shares the fuselage's specular map, which acdetail.py makes for painted wood, and writes each material
with a hardness of 1. The default's hardness is raised here, after acdetail.py build: a brighter sheen over the same
map, on fuse.mat and on no livery's. Run with Python's -I. A rerun changes nothing.
"""
import os, re, sys

HARDNESS = '3.25'
HERE = os.path.dirname(os.path.abspath(__file__))
DATA = sys.argv[1] if len(sys.argv) > 1 else os.environ.get(
    'ACES_DATA', os.path.join(HERE, '..', '..', '..', '..', 'target', 'aces'))
path = os.path.join(DATA, 'models', 'aircraft', 'albatros-d3', 'fuse.mat')
text = open(path).read()
out, n = re.subn(r'(?m)^(\s*hardness\s+)\S+', lambda m: m.group(1) + HARDNESS, text)
if n != 1:
    sys.exit('%s: no hardness to set' % path)
if out != text:
    open(path, 'w').write(out)
