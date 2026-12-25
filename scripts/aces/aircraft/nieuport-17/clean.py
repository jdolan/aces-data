#!/usr/bin/env python3
"""
Paints the Nieuport 17's two skins plain, for surfaces/nieuport-17.py to build from: build/aircraft/nieuport-17/
ALI.png and FUSO.png.

The package's skins are one Italian pilot's machine, soiled: brown blotches over the whole of it, a black horse on
each side, a green, white and red rudder with his serial, and green and red under the upper wing's tips. A default
is a plain machine, and every livery shared the blotches. Here the fabric and the panels become one aluminium dope,
as the photographs show a silver Nieuport (photos/nieuport-17/sources.md): each texel keeps what the author drew
that is of the airframe (rib lines, panel lines, rivets, the wires' holes, the step), which is neutral grey, at a
part of its strength, and loses what is dirt, which is brown, and the markings. Every marking is then a livery's
(liveries/nieuport-17.py), the default's too.

    clean.py

Run with Python's -I; needs numpy, scipy and Pillow, and the sources (ACES_SOURCES). No pixel of a photograph is
used.
"""
import os, sys
import numpy as np
from PIL import Image
from scipy import ndimage

HERE = os.path.dirname(os.path.abspath(__file__))
SCRIPTS = os.path.dirname(os.path.dirname(HERE))
sys.path.insert(0, SCRIPTS)
from acmaps import noise

S = os.path.expanduser(os.environ.get('ACES_SOURCES', '~/Coding/aces-sources'))
OUT = os.path.normpath(os.path.join(SCRIPTS, '..', '..', 'build', 'aircraft', 'nieuport-17'))
DOPE = np.array((150.0, 152.0, 150.0))          # the aluminium dope; finishes.py's struts and legs wear the same
KEEP = 0.6                                      # how much of the author's lines stays
RIBS = 0.3                                      # and of the dark bands along the wings' ribs: the Fantasy of Flight's
                                                # machine shows its ribs from above as faint lines, no more
# Boxes are in texels of a skin 2048 square (left, top, right, bottom), as the liveries' are.
# The fuselage's sides and its underside, the unused swatches beside it, and the rudder.
HULL = [(0, 0, 2048, 540), (850, 540, 2048, 600), (0, 592, 2048, 1145), (0, 1145, 1132, 1615)]
RUDDER = (1462, 1490, 2048, 1805)
HORSES = [(940, 80, 1250, 460), (940, 680, 1250, 1060)]
# The wings, the centre sections, the tailplane and the elevators.
WINGS = [(0, 0, 2048, 1655), (900, 1655, 2048, 2048)]
WOOD = (955, 1665, 2048, 1790)                  # the struts' wood, among them: left as it is


def boxes(shape, rects):
    k = shape[0] / 2048
    m = np.zeros(shape, bool)
    for x0, y0, x1, y1 in rects:
        m[int(y0 * k):int(y1 * k), int(x0 * k):int(x1 * k)] = True
    return m


def plain(rgb, fabric, holes, seed, keep=KEEP):
    """The fabric's texels in the dope: the author's neutral lines kept, brown dirt and `holes` lost."""
    k = rgb.shape[0] / 2048
    lum = rgb @ np.array((0.2126, 0.7152, 0.0722))
    known = (fabric & ~holes).astype(float)
    sigma = 6 * k
    low = ndimage.gaussian_filter(lum * known, sigma) / np.maximum(ndimage.gaussian_filter(known, sigma), 1e-3)
    detail = np.where(holes, 0, lum - low)
    # dirt is brown: red over blue by more than a twentieth of the texel's light
    brown = (rgb[..., 0] - rgb[..., 2]) / np.maximum(lum, 30)
    line = np.clip(1 - (ndimage.gaussian_filter(brown, 0.8 * k) - 0.035) / 0.05, 0.12, 1)
    cloud = noise(lum.shape, 110 * k, seed)
    out = DOPE * (1 + 0.02 * cloud)[..., None] + (keep * line * detail)[..., None]
    return np.where(fabric[..., None], np.clip(out, 0, 255), rgb)


def main():
    os.makedirs(OUT, exist_ok=True)
    source = os.path.join(S, 'nieuport-n17', 'x', 'Nieuport XVII_12_0_4', 'objects', 'FUSO.png')
    im = Image.open(source).convert('RGBA')
    a = np.asarray(im, float)
    rgb = a[..., :3]
    shape = rgb.shape[:2]
    lum = rgb @ np.array((0.2126, 0.7152, 0.0722))
    sat = (rgb.max(-1) - rgb.min(-1)) / np.maximum(rgb.max(-1), 1)
    rudder = boxes(shape, [RUDDER])
    # the gun's trough, the gilt rail and the wood keep their colour: what is strongly coloured and not the rudder
    fabric = (boxes(shape, HULL) & ~((sat > 0.3) & (rgb[..., 0] > rgb[..., 2]) & (lum > 70))) | rudder
    horses = ndimage.binary_dilation(boxes(shape, HORSES) & (lum < 140), iterations=int(10 * shape[0] / 2048))
    out = plain(rgb, fabric, horses | rudder, 1916)
    Image.fromarray(np.dstack((out, a[..., 3])).astype(np.uint8), 'RGBA').save(os.path.join(OUT, 'FUSO.png'))

    source = os.path.join(S, 'nieuport-n17', 'up', 'ALI_ultrasharp-4x.png')
    a = np.asarray(Image.open(source).convert('RGBA'), float)
    rgb = a[..., :3]
    shape = rgb.shape[:2]
    fabric = boxes(shape, WINGS) & ~boxes(shape, [WOOD])
    sat = (rgb.max(-1) - rgb.min(-1)) / np.maximum(rgb.max(-1), 1)
    # the Italian green and red: their own mottle is no line of the airframe
    out = plain(rgb, fabric, ndimage.binary_dilation(fabric & (sat > 0.45), iterations=3), 1917, keep=RIBS)
    Image.fromarray(np.dstack((out, a[..., 3])).astype(np.uint8), 'RGBA').save(os.path.join(OUT, 'ALI.png'))
    print('plain skins in', OUT)


def cockpit():
    """The cockpit's skin with its wood calmer: the package's is a saturated orange and yellow, which reads as
    plastic beside the struts' honey varnish. Its wood keeps three quarters of its colour and loses a tenth of its
    light; nothing else changes."""
    source = os.path.join(S, 'nieuport-n17', 'x', 'Nieuport XVII_12_0_4', 'objects', 'DENTRO.png')
    im = Image.open(source).convert('RGBA')
    a = np.asarray(im, float)
    rgb = a[..., :3]
    top = rgb.max(-1, keepdims=True)
    sat = (top[..., 0] - rgb.min(-1)) / np.maximum(top[..., 0], 1)
    wood = ndimage.gaussian_filter(((sat > 0.35) & (rgb[..., 0] > 1.3 * rgb[..., 2])).astype(float), 1.0)[..., None]
    calm = (top - (top - rgb) * 0.75) * 0.9
    a[..., :3] = rgb * (1 - wood) + calm * wood
    Image.fromarray(np.clip(a, 0, 255).astype(np.uint8), 'RGBA').save(os.path.join(OUT, 'DENTRO.png'))


if __name__ == '__main__':
    main()
    cockpit()
