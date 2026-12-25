#!/usr/bin/env python3
"""
Cuts the seam between the Albatros D.Va's painted metal and its plywood clean, in the fuselage's upscaled sheets.
The package drew it at 1024 texels, in stairs, and the upscale left it a soft band. Within a few texels of where the
grey-green meets the wood, each texel is given to the side it is nearer in a smoothed outline, and takes that side's
colour from just beyond the band: one sharp line, at the sheet's 4096 texels.

    seam.py [ACES_SOURCES]

Reads albatros-d5a/up/Albatros_DVa_fuselage_{plywood,plain}_remacri-4x.png and writes ..._seam.png beside each, which
the surfaces and livery recipes take. Run with Python's -I, after the upscale; needs numpy, scipy and Pillow.
"""
import os, sys
import numpy as np
from PIL import Image
from scipy import ndimage

S = os.path.expanduser(sys.argv[1] if len(sys.argv) > 1 else os.environ.get('ACES_SOURCES', '~/Coding/aces-sources'))
UP = os.path.join(S, 'albatros-d5a/up')
BAND = 14           # texels either side of the seam that are redrawn
SMOOTH = 10.0       # the outline's smoothing, in texels: wider than a stair of the source's (4)


def main():
    for name in ('plywood', 'plain'):
        rgb = np.asarray(Image.open(os.path.join(UP, 'Albatros_DVa_fuselage_%s_remacri-4x.png' % name))
                         .convert('RGB'), np.float32) / 255
        mx, mn = rgb.max(-1), rgb.min(-1)
        sat = (mx - mn) / np.maximum(mx, 1e-6)
        lum = rgb @ np.array([0.2126, 0.7152, 0.0722], np.float32)
        wood = (sat > 0.3) & (mx > 0.35) & (rgb[..., 0] > rgb[..., 2] * 1.5)
        metal = (sat < 0.2) & (rgb[..., 1] >= rgb[..., 2]) & (lum > 0.18) & (lum < 0.5)
        wood, metal = ndimage.binary_opening(wood, iterations=3), ndimage.binary_opening(metal, iterations=3)
        band = ndimage.binary_dilation(wood, iterations=BAND) & ndimage.binary_dilation(metal, iterations=BAND)
        band = ndimage.binary_dilation(band, iterations=4)
        # which side: the smoothed share of metal among the two
        m, w = ndimage.gaussian_filter(metal.astype(np.float32), SMOOTH), ndimage.gaussian_filter(
            wood.astype(np.float32), SMOOTH)
        share = m / np.maximum(m + w, 1e-6)
        cover = np.clip(0.5 + (ndimage.gaussian_filter(share, 1.0) - 0.5) * 12, 0, 1)[..., None]
        out = rgb.copy()
        sides = []
        for side in (metal & ~band, wood & ~band):
            _, (iy, ix) = ndimage.distance_transform_edt(~side, return_indices=True)
            sides.append(ndimage.gaussian_filter(rgb[iy, ix], (2, 2, 0)))
        out[band] = (sides[0] * cover + sides[1] * (1 - cover))[band]
        path = os.path.join(UP, 'Albatros_DVa_fuselage_%s_seam.png' % name)
        Image.fromarray(np.round(np.clip(out, 0, 1) * 255).astype(np.uint8), 'RGB').save(path)
        print('%s: %d texels of seam cut' % (path, int(band.sum())))


if __name__ == '__main__':
    main()
