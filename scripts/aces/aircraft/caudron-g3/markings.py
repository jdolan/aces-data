#!/usr/bin/env python3
"""
Redraws the Caudrons' cockades sharp, and takes the "Avions Caudron" script off their rudders, in the clean skin,
src/aces/aircraft/<name>/texture.jpg, between `acsurfaces.py build`, which writes that skin afresh from the
source's, and `acdetail.py build`, which weathers it:

    markings.py [caudron-g3 | caudron-g4]

The source's skin is 1024 texels across, so its cockades' rings are soft and stair-stepped, and the script on its
rudders is a smear. A cockade is found as a ring of red, measured (its middle, and where its blue, white and red
end), and drawn again as three clean discs in its own colours. The script is painted out with the stripes it lies
on: it cannot be redrawn from what is left of it, and the rudder of the RAF Museum's G.3, no. 3066 (Wikimedia
Commons, "London RAF Museum Hendon Caudron G.3 01.jpg"), carries plain stencilled figures and no such script.

Run with Python's -I, after cream.py. It is rebuild.sh's to run, once for each build of the skin.
"""
import os, sys
import numpy as np
from PIL import Image, ImageDraw
from scipy import ndimage

HERE = os.path.dirname(os.path.abspath(__file__))
SCRIPTS = os.path.dirname(os.path.dirname(HERE))
sys.path[:0] = [SCRIPTS, os.path.join(SCRIPTS, 'surfaces')]
import acsurfaces

RUDDERS = ('couvre',)       # the source's parts that carry the script: derivecouvre, dirDcouvre and the rest
WHITE = (236.0, 232.0, 220.0)


def cockades(skin):
    """Each cockade as (x, y, blue's radius, white's, red's, blue, red)."""
    r, g, b = skin[..., 0], skin[..., 1], skin[..., 2]
    red = (r > 120) & (g < 0.6 * r) & (b < 0.6 * r)
    blue = (b > g) & (b > r + 15) & (r < 140)
    found = []
    labels, count = ndimage.label(ndimage.binary_closing(red, iterations=2))
    for i, box in enumerate(ndimage.find_objects(labels)):
        h, w = box[0].stop - box[0].start, box[1].stop - box[1].start
        ring = labels[box] == i + 1
        if min(h, w) < 40 or abs(h - w) > 0.12 * max(h, w) or ring.mean() > 0.62 or ring.mean() < 0.2:
            continue                                    # not a ring: a stripe, or a speck
        y, x = (box[0].start + box[0].stop - 1) / 2, (box[1].start + box[1].stop - 1) / 2
        outer = (h + w) / 4
        yy, xx = np.mgrid[box[0], box[1]]
        far = np.hypot(yy - y, xx - x)
        inside = far < outer
        # where red begins, and where blue ends: by the area of each, as discs about the middle
        white = np.sqrt(max(outer ** 2 - (ring & inside).sum() / np.pi, 0))
        core = blue[box] & (far < white)
        if core.sum() < 20:
            continue
        found.append((x, y, np.sqrt(core.sum() / np.pi), white, outer,
                      np.median(skin[box][core], axis=0), np.median(skin[box][ring & inside], axis=0)))
    return found


def disc(shape, x, y, radius):
    """A disc's coverage of each texel, its edge a texel wide."""
    yy, xx = np.mgrid[:shape[0], :shape[1]]
    return np.clip(radius + 0.5 - np.hypot(yy - y, xx - x), 0, 1)[..., None]


def rudders(name, size):
    """The texels of the source's parts that carry the script."""
    recipe = acsurfaces.load_recipe(os.path.join(SCRIPTS, 'surfaces', name + '.py'))
    image = Image.new('L', (size, size), 0)
    draw = ImageDraw.Draw(image)
    for path, tris in acsurfaces.source_objects(recipe, 'texture.png').items():
        if any(k in path.split('/')[-1] for k in RUDDERS):
            for tri in tris:
                draw.polygon([((u % 1) * size, (1 - v % 1) * size) for u, v in tri], fill=255)
    return ndimage.binary_dilation(np.asarray(image) > 0, iterations=4 * (size // 2048 or 1))     # and the script's edge beyond them


def main():
    name = sys.argv[1] if len(sys.argv) > 1 else 'caudron-g3'
    path = os.path.join(SCRIPTS, '..', '..', 'src', 'aces', 'aircraft', name, 'texture.jpg')
    skin = np.asarray(Image.open(path).convert('RGB')).astype(float)
    rings = cockades(skin)
    for x, y, blue, white, red, blue_paint, red_paint in rings:
        box = (slice(max(int(y - red) - 3, 0), int(y + red) + 4), slice(max(int(x - red) - 3, 0), int(x + red) + 4))
        part = skin[box]
        at = (x - box[1].start, y - box[0].start)
        for radius, paint in ((red, red_paint), (white, np.array(WHITE)), (blue, blue_paint)):
            cover = disc(part.shape, at[0], at[1], radius)
            part[:] = part * (1 - cover) + paint * cover
    # the script: what is dark on the rudders takes the colour of the nearest texel above or below it that is not,
    # which is of its own stripe, since the stripes run up the chart
    on = rudders(name, skin.shape[0])
    scale = skin.shape[0] // 2048 or 1              # the measures below are in texels of a 2048 skin
    dark = ndimage.binary_dilation(on & (skin.max(2) < 110), iterations=4 * scale) & on
    if dark.any():
        _, (iy, ix) = ndimage.distance_transform_edt(dark | ~on, sampling=(1, 1000), return_indices=True)
        filled = skin[iy, ix]
        soft = np.dstack([ndimage.gaussian_filter(filled[..., c], (3 * scale, 0.5)) for c in range(3)])
        skin[dark] = soft[dark]
    Image.fromarray(np.clip(skin, 0, 255).round().astype(np.uint8)).save(path, quality=95)
    print('%s: %d cockades redrawn, %d texels of script painted out' % (name, len(rings), int(dark.sum())))


if __name__ == '__main__':
    main()
