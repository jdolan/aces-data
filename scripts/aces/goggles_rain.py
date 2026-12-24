#!/usr/bin/env python3
"""Paints the rain on the pilot's goggles: clear droplets, each a sprite that covers a little of what is
behind it.

    goggles_rain.py

A drop of water on glass is a lens, seen out of focus: it is all but clear, dark about its rim, where it
bends the light away, and bright inside that, where it gathers the sky. So each sprite, 64 x 64,
target/aces/sprites/rain/drop_<n>.png, is a drop's color and its alpha: little of either in its middle, a thin
dark rim, a bright line within it, and a glint at its head. Its head is at the right, and the trail that the wind
draws out of it thins to the left; the client game turns it outward from the middle of the view, and lights it by
the day (cg_aces_weather.c). The last two are beads with no trail, as the smallest are.

Each is drawn from a seeded generator, so the script paints the same images each time. They are drawn from
nothing but arithmetic, and carry no one's work.

Usage: python3 -I scripts/aces/goggles_rain.py, with numpy, scipy and Pillow (quetoo's venv has them).
"""
import os
import sys

import numpy as np
from PIL import Image
from scipy.ndimage import gaussian_filter

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.normpath(os.path.join(HERE, '..', '..', 'target', 'aces', 'sprites', 'rain'))

# how many there are, their size, and how many times as large they are drawn before they are reduced
DROPS, SIZE, OVER = 6, 64, 4

# the alphas of the drop's middle, of its dark rim, of the bright line within that, and of its glint
MIDDLE, RIM, LINE, GLINT = .06, .5, .55, .9


def smooth(a, b, x):
    t = np.clip((x - a) / (b - a), 0, 1)
    return t * t * (3 - 2 * t)


def drop(n):
    rng = np.random.default_rng(7000 + n)
    size = SIZE * OVER
    ys, xs = (np.mgrid[0:size, 0:size].astype(np.float32) + .5) / OVER

    c = SIZE / 2
    bead = n >= DROPS - 2
    radius = rng.uniform(9, 13) if bead else rng.uniform(8, 12)
    trail = 0 if bead else rng.uniform(.5, 1) * (c - 6)
    hx, hy = c + (0 if bead else .45 * radius), c

    # the distance within the drop's edge, as a share of its radius there, which thins along its trail; its edge
    # wanders a little, as water on glass does
    t = np.clip((hx - xs) / trail, 0, 1) if trail else np.zeros_like(xs)
    along = np.maximum(xs - hx, 0) if trail else xs - hx
    angle = np.arctan2(ys - hy, xs - hx)
    wander = 1 + .05 * np.sin(2 * angle + rng.uniform(0, 6.3)) + .04 * np.sin(3 * angle + rng.uniform(0, 6.3))
    width = radius * wander * (1 - .82 * smooth(0, 1, t))
    far = np.sqrt(along ** 2 + (ys - hy) ** 2)
    if trail:
        far = np.where(xs < hx - trail, np.sqrt((hx - trail - xs) ** 2 + (ys - hy) ** 2), far)
    r = far / np.maximum(width, .5)

    inside = 1 - smooth(.92, 1.04, r)
    thin = 1 - .65 * t

    dark = RIM * smooth(.62, .92, r) * inside * thin
    bright = LINE * np.exp(-((r - .7) / .1) ** 2) * inside * thin * (.45 + .55 * np.cos(angle - rng.uniform(-.5, .5)) ** 2)
    gx, gy = hx + .38 * radius, hy - .3 * radius
    glint = GLINT * np.exp(-(((xs - gx) / (.17 * radius)) ** 2 + ((ys - gy) / (.11 * radius)) ** 2)) * inside
    middle = MIDDLE * inside * thin

    # what is bright covers what is dark, and both the clear middle; premultiplied, as light adds
    light = 1 - (1 - bright) * (1 - glint) * (1 - middle)
    alpha = light + dark * (1 - light)
    color = np.where(alpha > 1e-4, (light * 1. + dark * (1 - light) * .06) / np.maximum(alpha, 1e-4), 1.)

    rgba = np.stack([color, color, color, alpha], -1)
    image = Image.fromarray(np.round(np.clip(rgba, 0, 1) * 255).astype(np.uint8), 'RGBA')

    # reduced with its color premultiplied, so that its edge takes none of the color of what is empty
    premultiplied = np.asarray(image).astype(np.float32) / 255
    premultiplied[..., :3] *= premultiplied[..., 3:]
    small = premultiplied.reshape(SIZE, OVER, SIZE, OVER, 4).mean((1, 3))
    small = gaussian_filter(small, (.6, .6, 0))
    a = small[..., 3:]
    small[..., :3] = np.where(a > 1e-4, small[..., :3] / np.maximum(a, 1e-4), 1.)

    return Image.fromarray(np.round(np.clip(small, 0, 1) * 255).astype(np.uint8), 'RGBA')


def main():
    os.makedirs(OUT, exist_ok=True)
    for n in range(DROPS):
        path = os.path.join(OUT, f'drop_{n}.png')
        drop(n).save(path, optimize=True)
        print(path)


if __name__ == '__main__':
    sys.exit(main())
