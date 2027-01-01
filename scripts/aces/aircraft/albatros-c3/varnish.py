#!/usr/bin/env python3
"""The Albatros C.III's plywood fuselage is varnished: the varnish's sheen, for the fuselage's materials.

    varnish.py

acdetail.py writes each layered material with the specularity of its sharpest highlight. The fuselage's is guarded here,
after acdetail.py build, on the default and on the livery, whose fuselage is the same varnished plywood under its white
band: a highlight no duller than a specularity of 1.1 gives (its peak, normalized by (p + 2) / 8, matches the old sheen's,
with the wood's reflectance of 0.04), which acdetail.py's already exceeds. As the Albatros D.Va's default has
(aircraft/albatros-d5/varnish.py). Run with Python's -I. A rerun changes nothing.
"""
import glob, os, re, sys

SPECULARITY = 1.1
HERE = os.path.dirname(os.path.abspath(__file__))
FOLDER = os.path.join(HERE, '..', '..', '..', '..', 'target', 'aces', 'models', 'aircraft', 'albatros-c3')
for path in sorted(glob.glob(os.path.join(FOLDER, 'albatros_ciii_f*.mat'))):
    text = open(path).read()
    out, n = re.subn(r'(?m)^(\s*specularity\s+)(\S+)',
                     lambda m: m.group(1) + ('%g' % max(float(m.group(2)), SPECULARITY)), text)
    if n != 1:
        sys.exit('%s: no specularity to set' % path)
    if out != text:
        open(path, 'w').write(out)
