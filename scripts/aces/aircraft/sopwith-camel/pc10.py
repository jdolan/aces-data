#!/usr/bin/env python3
"""
Repaints the Sopwith Camel's doped linen from the source's grey-green to PC10, a drab olive halfway between that
green and the brown of the surviving machines in the sun, which Jay chose (photographs: see sources.md). Each green texel
of the clean sheets keeps its lightness and takes the brown's hue; the roundels, letters and metal are no green and
stay. A sheet already brown has no green texel, so a second run changes nothing.

    pc10.py

Run with Python's -I; needs numpy and Pillow.
"""
import os
import numpy as np
from PIL import Image

HERE = os.path.dirname(os.path.abspath(__file__))
CLEAN = os.path.join(HERE, '..', '..', '..', '..', 'src', 'aces', 'aircraft', 'sopwith-camel')
GREEN = np.array((71.0, 84.0, 77.0))        # the source's linen
BROWN = np.array((79.5, 80.0, 64.5))        # PC10, halfway from that green to the photographs' brown
LUMA = np.array((0.299, 0.587, 0.114))


def repaint(path):
    a = np.asarray(Image.open(path).convert('RGB')).astype(float)
    light = np.maximum(a @ LUMA, 1.0)
    # green: more green than red, and no bluer than green by much (the roundel's blue is)
    green = np.clip(((a[..., 1] - a[..., 0]) / light - 0.04) / 0.08, 0, 1)
    green *= np.clip((0.10 - (a[..., 2] - a[..., 1]) / light) / 0.08, 0, 1)
    green *= np.clip((200.0 - light) / 40.0, 0, 1)                      # the pale ground between the parts is none
    brown = (light / (GREEN @ LUMA))[..., None] * (BROWN * (GREEN @ LUMA) / (BROWN @ LUMA))
    out = a + green[..., None] * (brown - a)
    changed = float(green.mean())
    if changed > 0.01:              # less is the fringe that a JPEG leaves, not paint
        Image.fromarray(np.clip(out, 0, 255).round().astype(np.uint8)).save(path, quality=95)
    return changed


def main():
    for name in ('camel_plan.jpg', 'camel_side.jpg'):
        print('%s: %.1f%% of its texels were green' % (name, 100 * repaint(os.path.join(CLEAN, name))))


if __name__ == '__main__':
    main()
