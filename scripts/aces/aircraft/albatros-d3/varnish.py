#!/usr/bin/env python3
"""The Albatros D.III's plain machine is varnished, and its liveries painted: the varnish's sheen for the default's
fuselage material alone, as the D.Va's (aircraft/albatros-d5/varnish.py), so that the two aircraft match.

    varnish.py [ACES_DATA]

Every livery shares the fuselage's specular map, which acdetail.py makes for painted wood, and writes each material
with the specularity of its sharpest highlight. The default's fuselage is varnished: a highlight no duller than a
specularity of 1.1 gives (its peak, normalized by (p + 2) / 8, matches the old sheen's, with the wood's reflectance of
0.04), which acdetail.py's already exceeds, so that this only guards it, on fuselage.mat and on no livery's.
Run with Python's -I. A rerun changes nothing.
"""
import os, re, sys

SPECULARITY = 1.1
HERE = os.path.dirname(os.path.abspath(__file__))
DATA = sys.argv[1] if len(sys.argv) > 1 else os.environ.get(
    'ACES_DATA', os.path.join(HERE, '..', '..', '..', '..', 'target', 'aces'))
path = os.path.join(DATA, 'models', 'aircraft', 'albatros-d3', 'fuse.mat')
text = open(path).read()
out, n = re.subn(r'(?m)^(\s*specularity\s+)(\S+)',
                 lambda m: m.group(1) + ('%g' % max(float(m.group(2)), SPECULARITY)), text)
if n != 1:
    sys.exit('%s: no specularity to set' % path)
if out != text:
    open(path, 'w').write(out)
