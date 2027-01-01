#!/usr/bin/env python3
"""The Albatros D.I's plywood is varnished: the varnish's sheen, for the fuselage material of the default and of each
livery whose fuselage is varnished wood (Jasta 16's is painted, and keeps the build's), and a gentler relief for all.

The build's relief is the source picture's speckle behind its own lines, which showed in the highlight as blocks, so it
had been switched off. It keeps only the long lines, joints, hatches and fittings, and gains the plywood's joints and
pins where the paint draws them (Jay, 25 December: the normal maps had next to none).

    varnish.py

acdetail.py writes each fuselage material with the specularity of its sharpest highlight, over a specular map made for
wood. The varnished ones are guarded here, after the build, as the Albatros D.Va's varnish.py does: the flying D.II
replica's plywood has a broad satin sheen (photos/albatros-d1, tval-d2-zk-jnb-cavit-51008317136.jpg), which a
specularity of 1.0 gives at the old sheen's peak, normalized by (p + 2) / 8, and which acdetail.py's already exceeds.
Run with Python's -I. A rerun changes nothing.
"""
import os, re, sys
import numpy as np
from PIL import Image
from scipy import ndimage

SPECULARITY = 1.0
# The relief as the engine draws it, for every fuselage material: at the recipe's 2 the wood's grain glinted white
# along the sunlit top of the fuselage and on the propeller, where the photographs show an even sheen.
ROUGHNESS = '0.8'
VARNISHED = ('albd2_f', 'albd2_f-jasta4', 'albd2_f-jasta7', 'albd2_f-jasta10')
PAINTED = ('albd2_f-jasta16',)
JOINTS = (200, 525, 822, 1125, 1390, 1662)      # the columns of the sheet where the paint draws the plywood's joints
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, '..', '..'))
import acrelief
FOLDER = os.path.join(HERE, '..', '..', '..', '..', 'target', 'aces', 'models', 'aircraft', 'albatros-d1')
def relief():
    """The fuselage's normal map, its speckle flattened and the plywood laid in; nothing once it has been."""
    path = os.path.join(FOLDER, 'albd2_f_norm.jpg')
    colour = np.asarray(Image.open(os.path.join(FOLDER, 'albd2_f.jpg')).convert('RGB'), float)
    r, g, b = colour[..., 0], colour[..., 1], colour[..., 2]
    wood = (r > 60) & (r > b * 1.3) & (g < r * 0.9)
    n = np.asarray(Image.open(path).convert('RGB'), float) / 127.5 - 1
    slope = np.hypot(n[..., 0], n[..., 1]) / np.maximum(n[..., 2], 0.05)
    if np.median(slope[wood]) > 0.015:
        return
    labels, _ = ndimage.label(slope > 0.07, structure=np.ones((3, 3)))
    long = np.array([False] + [max(s[0].stop - s[0].start, s[1].stop - s[1].start) >= 30
                              for s in ndimage.find_objects(labels)])
    keep = ndimage.gaussian_filter(ndimage.binary_dilation(long[labels], iterations=2).astype(float), 1.0)[..., None]
    n = n * keep + np.array((0.0, 0.0, 1.0)) * (1 - keep)
    n /= np.linalg.norm(n, axis=2)[..., None]
    Image.fromarray(np.clip((n + 1) * 127.5, 0, 255).round().astype(np.uint8)).save(path, quality=92)
    # 354 texels to the metre of fuselage
    acrelief.compose(path, acrelief.plywood(wood.shape, 354, along=JOINTS), wood)


relief()
for name in VARNISHED + PAINTED:
    path = os.path.join(FOLDER, name + '.mat')
    text = out = open(path).read()
    out, n = re.subn(r'(?m)^(\s*roughness\s+)\S+', lambda m: m.group(1) + ROUGHNESS, out)
    if n != 1:
        sys.exit('%s: no roughness to set' % path)
    if name in VARNISHED:
        out, n = re.subn(r'(?m)^(\s*specularity\s+)(\S+)',
                         lambda m: m.group(1) + ('%g' % max(float(m.group(2)), SPECULARITY)), out)
        if n != 1:
            sys.exit('%s: no specularity to set' % path)
    if out != text:
        open(path, 'w').write(out)
