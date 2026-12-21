#!/usr/bin/env python3
"""Paints the lens of a level bomber's bomb sight, which the client game's BombSightView lays over the
view while the pilot looks through it.

    bombsight.py

target/aces/pics/bombsight.png, 2048 x 1024, of which the view sees the middle, as wide as the
screen's shape allows, so that its field is round on any screen up to 2:1 and is cropped top and
bottom on a wider one:

- the barrel: the dark of the sight's tube about the field, opaque, with a worn metal rim;
- the field: round, nine tenths of the painting's height across, darkening toward its edge as a lens
  vignettes;
- the glass: a faint green tint, a soft glare from the upper left, and a little dust;
- the cross: thin black wires through the middle, along the aircraft's way and across it, with a
  finer crosshatch of wires parallel to them, and ticks along the cross.

The camera centres the cross on where a bomb released now would fall in still air, and turns the sight
with the airframe, so that the way the aircraft flies is up the view: the wires along it are its drift
wires, and the target comes down them to the cross. Allowing for the wind is the aimer's.

Its color is straight, not premultiplied. It is drawn from a seeded generator, so the script paints the
same image each time, from nothing but geometry and noise, and carries no one's work.

Usage: python3 -I scripts/aces/bombsight.py, with numpy and Pillow (quetoo's venv has both).
"""
import os
import sys

import numpy as np
from PIL import Image

WIDTH, HEIGHT = 2048, 1024

# the field's radius, in pixels, and the width of its vignette, as a share of it
RADIUS = .45 * HEIGHT
VIGNETTE = .28

# the rim of worn metal about the field, in pixels
RIM = 10

BARREL = (14, 12, 10)
METAL = (58, 52, 44)
GLASS = (190, 214, 200)
WIRE = (6, 6, 6)


def smoothstep(edge0, edge1, x):
    t = np.clip((x - edge0) / (edge1 - edge0), 0., 1.)
    return t * t * (3. - 2. * t)


def line(distance, width):
    """Coverage of an anti-aliased line `width` pixels wide, by each pixel's distance from its middle."""
    return np.clip(width / 2. + .5 - np.abs(distance), 0., 1.)


class Layers:
    """Straight-alpha layers, each laid over those below."""

    def __init__(self):
        self.color = np.zeros((HEIGHT, WIDTH, 3))
        self.alpha = np.zeros((HEIGHT, WIDTH))

    def over(self, color, alpha):
        color = np.broadcast_to(np.asarray(color, dtype=float), (HEIGHT, WIDTH, 3))
        out = alpha + self.alpha * (1. - alpha)
        safe = np.where(out > 0., out, 1.)
        self.color = (color * alpha[..., None] + self.color * (self.alpha * (1. - alpha))[..., None]) / safe[..., None]
        self.alpha = out

    def image(self):
        rgba = np.dstack([np.clip(self.color, 0, 255), np.clip(self.alpha * 255., 0, 255)])
        return Image.fromarray(np.round(rgba).astype(np.uint8), "RGBA")


def paint(rng):
    y, x = np.mgrid[0:HEIGHT, 0:WIDTH].astype(float) + .5
    cx, cy = WIDTH / 2., HEIGHT / 2.
    dx, dy = x - cx, y - cy
    r = np.hypot(dx, dy)

    inside = np.clip(RADIUS + .5 - r, 0., 1.)
    layers = Layers()

    # the glass: a faint tint over the whole field, and a soft glare from the upper left
    layers.over(GLASS, .07 * inside)

    gx, gy = cx - .45 * RADIUS, cy - .5 * RADIUS
    glare = np.exp(-(((x - gx) / (.55 * RADIUS)) ** 2 + ((y - gy) / (.3 * RADIUS)) ** 2))
    layers.over((255, 255, 255), .06 * glare * inside)

    # the cross, along the aircraft's way and across it, and a finer crosshatch of wires parallel to them
    wires = np.maximum(line(dx, 2.2), line(dy, 2.2)) * .9
    for k in (-2, -1, 1, 2):
        offset = k * RADIUS / 3.
        wires = np.maximum(wires, np.maximum(line(dx - offset, 1.2), line(dy - offset, 1.2)) * .5)

    # ticks along the cross, longer at every third
    step = RADIUS / 12.
    for k in range(-11, 12):
        if k == 0:
            continue
        length = 14. if k % 3 == 0 else 7.
        along = k * step
        tick_x = line(dx - along, 1.6) * (np.abs(dy) <= length)
        tick_y = line(dy - along, 1.6) * (np.abs(dx) <= length)
        wires = np.maximum(wires, np.maximum(tick_x, tick_y) * .8)

    # a small ring about the middle, which the eye finds the cross by
    wires = np.maximum(wires, line(r - 18., 1.4) * .8)

    layers.over(WIRE, wires * inside)

    # dust on the glass
    dust = np.zeros((HEIGHT, WIDTH))
    for _ in range(60):
        px, py = rng.uniform(cx - RADIUS, cx + RADIUS), rng.uniform(cy - RADIUS, cy + RADIUS)
        size = rng.uniform(.6, 2.2)
        dust = np.maximum(dust, np.exp(-((x - px) ** 2 + (y - py) ** 2) / (size * size)) * rng.uniform(.15, .4))
    layers.over((30, 26, 20), dust * inside)

    # the lens darkens toward its edge
    vignette = smoothstep(RADIUS * (1. - VIGNETTE), RADIUS, r)
    layers.over((0, 0, 0), .85 * vignette * inside)

    # the barrel about the field, opaque, and its rim of worn metal, brightest at the upper left
    outside = 1. - inside
    layers.over(BARREL, outside)

    light = .5 + .5 * np.clip((-dx - dy) / np.maximum(r, 1.) / np.sqrt(2.), -1., 1.)
    rim = np.clip(1. - np.abs(r - RADIUS - RIM / 2.) / (RIM / 2.), 0., 1.) * outside
    metal = np.asarray(METAL, dtype=float)[None, None, :] * (.6 + .6 * light[..., None])
    layers.over(metal, rim)

    return layers.image()


def main():
    root = os.path.normpath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", ".."))
    path = os.path.join(root, "target", "aces", "pics", "bombsight.png")

    image = paint(np.random.default_rng(1918))
    image.save(path, optimize=True)

    print(f"wrote {path}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
