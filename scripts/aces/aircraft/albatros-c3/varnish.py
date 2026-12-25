#!/usr/bin/env python3
"""The Albatros C.III's plywood fuselage is varnished: the varnish's sheen, for the fuselage's materials.

    varnish.py

acdetail.py writes each layered material with a hardness of 1, a painted skin's. The fuselage's is raised here, after
acdetail.py build, on the default and on the livery, whose fuselage is the same varnished plywood under its white band:
a brighter sheen over the same specular map, as the Albatros D.Va's default has (aircraft/albatros-d5/varnish.py).
Run with Python's -I. A rerun changes nothing.
"""
import glob, os, re, sys

HARDNESS = '2'          # the D.Va's 3.25 sparkles white along this fuselage's upper edge
HERE = os.path.dirname(os.path.abspath(__file__))
FOLDER = os.path.join(HERE, '..', '..', '..', '..', 'target', 'aces', 'models', 'aircraft', 'albatros-c3')
for path in sorted(glob.glob(os.path.join(FOLDER, 'albatros_ciii_f*.mat'))):
    text = open(path).read()
    out, n = re.subn(r'(?m)^(\s*hardness\s+)\S+', lambda m: m.group(1) + HARDNESS, text)
    if n != 1:
        sys.exit('%s: no hardness to set' % path)
    if out != text:
        open(path, 'w').write(out)
