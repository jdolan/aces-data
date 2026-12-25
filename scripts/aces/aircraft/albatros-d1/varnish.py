#!/usr/bin/env python3
"""The Albatros D.I's plywood is varnished: the varnish's sheen, for the fuselage material of the default and of each
livery whose fuselage is varnished wood (Jasta 16's is painted, and keeps the build's), and a gentler relief for all.

    varnish.py

acdetail.py writes each fuselage material with a hardness of 1, over a specular map made for wood. The hardness is
raised here, after the build, as the Albatros D.Va's varnish.py does: the flying D.II replica's plywood has a broad
satin sheen (photos/albatros-d1, tval-d2-zk-jnb-cavit-51008317136.jpg). Run with Python's -I. A rerun changes nothing.
"""
import os, re, sys

HARDNESS = '3.0'
# The relief as the engine draws it, for every fuselage material: at the recipe's 2 the wood's grain glinted white
# along the sunlit top of the fuselage and on the propeller, where the photographs show an even sheen.
ROUGHNESS = '0.8'
VARNISHED = ('albd2_f', 'albd2_f-jasta4', 'albd2_f-jasta7', 'albd2_f-jasta10')
PAINTED = ('albd2_f-jasta16',)
HERE = os.path.dirname(os.path.abspath(__file__))
FOLDER = os.path.join(HERE, '..', '..', '..', '..', 'target', 'aces', 'models', 'aircraft', 'albatros-d1')
for name in VARNISHED + PAINTED:
    path = os.path.join(FOLDER, name + '.mat')
    text = out = open(path).read()
    # (a glossy sheet carries no relief at all: the highlight shows the picture's 8 by 8 blocks otherwise)
    for key, value in ((('roughness', '0'), ('hardness', HARDNESS)) if name in VARNISHED else (('roughness', ROUGHNESS),)):
        out, n = re.subn(r'(?m)^(\s*%s\s+)\S+' % key, lambda m: m.group(1) + value, out)
        if n != 1:
            sys.exit('%s: no %s to set' % (path, key))
    if out != text:
        open(path, 'w').write(out)
