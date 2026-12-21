#!/usr/bin/env python3
"""Paints the oil that an engine throws onto the pilot's goggles: castor oil and burnt oil, amber,
brown and black.

    goggles_oil.py

A hurt engine's oil is painted in three layers, three paintings of each, target/aces/pics/oil/
<layer>-<n>.png at 1280 x 720, which the client game's GogglesView lands on the goggles one at a time,
at random, each seen zoomed in on a region of its own, so that what is on the goggles at any moment is
a mix of its own:

- film: smears of it that the wind spreads out from the middle of the view, low down, with the
  streaks it draws out of them and a mist of specks;
- splash: splashes of drops, where the engine threw a gout of it, with the streaks of a few;
- spray: drops anywhere, fewer high in the view, a fine mist of it, and streaks.

Each carries enough oil to be seen on its own. A drop is drawn out away from the middle of the
view, the further the further out it struck, and leaves a thinning trail behind it; it is thicker at
its rim, where it beads, than in its middle, and a large one is wet, with a glint. There is more of
it low in the view, where the engine throws it from, than about the middle, where the pilot aims.

The paintings are 16:9; the sizes below are a 960 pixel wide painting's, scaled to each. Their color
is straight, not premultiplied, and where there is no oil it is brown, so that the edges of the drops
are filtered toward oil.

A rotary's total-loss lubrication throws its castor oil back at its pilot as it runs: a shower of
droplets, a few every few frames, each a sprite of its own, target/aces/sprites/oil/drop_<n>.png, which
the client game multiplies the view by (SPRITE_DARKEN), tinted to the oil's color. Each is a mask,
64 x 64, white where the droplet is, its head at the right and its tail thinning to the left, and black
where it is not; the client game turns it outward from the middle of the view. Each is a little
blurred, as a droplet on goggles is seen out of focus.

Each image is drawn from a seeded generator, so the script paints the same images each time. They are
drawn from nothing but noise, and carry no one's work.

Usage: python3 -I scripts/aces/goggles_oil.py, with numpy and Pillow (quetoo's venv has both).
"""
import math
import os
import sys

import numpy as np
from PIL import Image, ImageFilter

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.normpath(os.path.join(HERE, '..', '..', 'target', 'aces', 'pics', 'oil'))
SPRITES = os.path.normpath(os.path.join(HERE, '..', '..', 'target', 'aces', 'sprites', 'oil'))

LAYERS = ('film', 'splash', 'spray')
PAINTINGS, WIDTH = 3, 1280

# the droplets' sprites: how many, and their size
DROPLETS, DROPLET_SIZE = 6, 64

# the colors of oil, as they are seen against the sky: burnt oil, nearly black; dark brown; amber
# castor oil; and a yellower film of it
COLORS = np.array([
    [.1, .055, .015],
    [.3, .16, .04],
    [.6, .37, .07],
    [.78, .6, .14],
], np.float32)

GLINT = np.array([.9, .8, .5], np.float32)

# the width, in a 960 wide painting's pixels, over which the edge of a drop is smoothed; and the share
# of its rim's thickness that its middle has
EDGE = 1.2
MIDDLE = .85


def mix(a, b, t):
    return a + (b - a) * t


class Painting:
    """A buffer of premultiplied color, and the generator that paints it."""

    def __init__(self, width, height, seed):
        self.w, self.h = width, height
        self.scale = width / 960
        self.rgba = np.zeros((height, width, 4), np.float32)
        self.rng = np.random.default_rng(seed)

    def random(self):
        return float(self.rng.random())

    def spread(self):
        """A number in (-1, 1), most often near 0, as a spread about a point is."""
        return self.random() + self.random() - 1

    def color(self):
        """Oftenest brown, then amber, then the yellower film, then black, a little lighter or darker."""
        r = self.random()
        kind = 1 if r < .35 else 2 if r < .67 else 3 if r < .85 else 0
        return np.clip(COLORS[kind] * (.85 + .3 * self.random()), 0, 1)

    def blend(self, x0, y0, color, alpha):
        """Lays oil, of the color and the alpha (an array over a box at x0, y0), over the buffer."""
        h, w = alpha.shape
        box = self.rgba[y0:y0 + h, x0:x0 + w]
        a = alpha[..., None]
        box[..., :3] = color * a + box[..., :3] * (1 - a)
        box[..., 3:] = a + box[..., 3:] * (1 - a)

    def box(self, x0, x1, y0, y1):
        x0, y0 = max(0, int(math.floor(x0))), max(0, int(math.floor(y0)))
        x1, y1 = min(self.w - 1, int(math.ceil(x1))), min(self.h - 1, int(math.ceil(y1)))
        if x1 < x0 or y1 < y0:
            return None
        ys, xs = np.mgrid[y0:y1 + 1, x0:x1 + 1].astype(np.float32)
        return x0, y0, xs + .5, ys + .5

    def drop(self, ax, ay, bx, by, ra, rb, color, alpha_a, alpha_b):
        """A drop drawn out from its trail, at a, of radius ra, to its head, at b, of radius rb."""
        r = max(ra, rb) + 2
        b = self.box(min(ax, bx) - r, max(ax, bx) + r, min(ay, by) - r, max(ay, by) + r)
        if b is None:
            return
        x0, y0, xs, ys = b

        abx, aby = bx - ax, by - ay
        length = abx * abx + aby * aby
        px, py = xs - ax, ys - ay
        t = np.clip((px * abx + py * aby) / length, 0, 1) if length > 0 else np.ones_like(px)

        dx, dy = px - t * abx, py - t * aby
        distance = np.sqrt(dx * dx + dy * dy)
        radius = mix(ra, rb, t)

        coverage = np.clip((radius - distance) / (EDGE * self.scale) + .5, 0, 1)
        rim = np.clip(distance / np.maximum(radius, .01), 0, 1)
        alpha = mix(alpha_a, alpha_b, t) * mix(MIDDLE, 1, rim * rim) * coverage

        self.blend(x0, y0, color, alpha)

    def smear(self, cx, cy, rx, ry, angle, color, alpha):
        """A film that the wind spreads, an ellipse of the radii turned by the angle, thinning to its edge."""
        r = max(rx, ry)
        b = self.box(cx - r, cx + r, cy - r, cy + r)
        if b is None:
            return
        x0, y0, xs, ys = b

        c, s = math.cos(angle), math.sin(angle)
        dx, dy = xs - cx, ys - cy
        u, v = (dx * c + dy * s) / rx, (dy * c - dx * s) / ry
        e = u * u + v * v
        self.blend(x0, y0, color, np.where(e < 1, alpha * (1 - e) * (1 - e), 0))

    def drop_at(self, x, y):
        """A drop that struck at the point, its size and kind by chance, blown on out from the middle."""
        s = self.scale
        radius = s * (1.4 + 4.5 * self.random() ** 2.5)
        if self.random() < .07:
            radius = s * (5 + 5 * self.random())

        cx, cy = .5 * self.w, .5 * self.h
        dx, dy = x - cx, y - cy
        distance = math.hypot(dx, dy)

        turn = (self.random() - .5) * .5 + (math.atan2(dy, dx) if distance > 1 else 0)
        reach = min(1, distance / (.5 * self.w))
        run = radius * (1 + 6 * self.random()) * math.sqrt(reach)
        hx, hy = x + math.cos(turn) * run, y + math.sin(turn) * run

        color = self.color()
        alpha = mix(.75, 1, self.random())
        self.drop(x, y, hx, hy, .35 * radius, radius, color, .4 * alpha, alpha)

        if radius > 3.5 * s:
            gx, gy = hx - .3 * radius, hy - .3 * radius
            self.drop(gx, gy, gx, gy, .25 * radius, .25 * radius, GLINT, .3, .3)

    def streak(self, x, y):
        """A streak that the wind has drawn out of the oil: thin, faint and long, out from the middle."""
        s = self.scale
        turn = math.atan2(y - .5 * self.h, x - .5 * self.w) + (self.random() - .5) * .3
        length = s * mix(20, 70, self.random())
        radius = s * mix(.6, 1.4, self.random())
        color = self.color()
        alpha = mix(.2, .4, self.random())
        self.drop(x, y, x + math.cos(turn) * length, y + math.sin(turn) * length, .4 * radius, radius,
                  color, .1 * alpha, alpha)

    def low(self):
        """A height down the view, more often low, where the engine throws the oil from."""
        return self.h * math.sqrt(self.random())

    def specks(self, count):
        for _ in range(count):
            x, y = self.w * self.random(), self.low()
            radius = self.scale * mix(.6, 1.3, self.random())
            color = self.color()
            alpha = mix(.25, .5, self.random())
            self.drop(x, y, x, y, radius, radius, color, alpha, alpha)

    def streaks(self, count):
        for _ in range(count):
            self.streak(self.w * self.random(), self.low())

    def film(self):
        for _ in range(2 + int(2 * self.random())):
            x, y = self.w * mix(.15, .85, self.random()), self.h * mix(.62, .95, self.random())
            angle = math.atan2(y - .5 * self.h, x - .5 * self.w)
            color = COLORS[2 + int(2 * self.random())]
            rx = self.scale * mix(90, 200, self.random())
            ry = self.scale * mix(30, 70, self.random())
            alpha = mix(.2, .32, self.random())
            self.smear(x, y, rx, ry, angle, color, alpha)
        self.streaks(40 + int(30 * self.random()))
        self.specks(120 + int(80 * self.random()))

    def splash(self):
        for _ in range(4 + int(3 * self.random())):
            x, y = self.w * mix(.08, .92, self.random()), self.h * mix(.3, .95, math.sqrt(self.random()))
            spread = self.scale * mix(40, 110, self.random())
            for _ in range(20 + int(20 * self.random())):
                self.drop_at(x + spread * self.spread(), y + spread * self.spread())
        self.streaks(10 + int(10 * self.random()))

    def spray(self):
        for _ in range(70 + int(30 * self.random())):
            self.drop_at(self.w * self.random(), self.low())
        self.specks(150 + int(100 * self.random()))
        self.streaks(15 + int(10 * self.random()))

    def image(self):
        alpha = np.clip(self.rgba[..., 3:], 0, 1)
        rgb = np.where(alpha > 0, np.clip(self.rgba[..., :3] / np.maximum(alpha, 1e-6), 0, 1), COLORS[1])
        out = np.concatenate([rgb, alpha], axis=-1)
        return Image.fromarray(np.round(out * 255).astype(np.uint8), 'RGBA')


def droplet(n):
    """A droplet's mask: its head at the right, its tail thinning to the left, white on black."""
    painting = Painting(DROPLET_SIZE, DROPLET_SIZE, seed=5000 + n)
    painting.scale = 1

    c = DROPLET_SIZE / 2
    radius = mix(7, 12, painting.random())
    tail = mix(.3, 1, painting.random()) * (c - 4)
    hx, hy = c + .35 * radius, c + mix(-2, 2, painting.random())
    painting.drop(hx - tail, c, hx, hy, .3 * radius, radius, np.ones(3, np.float32), .35, 1)

    # a speck or two that it shed
    for _ in range(int(3 * painting.random())):
        x, y = mix(6, c, painting.random()), c + mix(-c + 8, c - 8, painting.random())
        r = mix(1.5, 3, painting.random())
        painting.drop(x, y, x, y, r, r, np.ones(3, np.float32), .8, .8)

    alpha = np.clip(painting.rgba[..., 3], 0, 1)
    mask = Image.fromarray(np.round(alpha * 255).astype(np.uint8), 'L')
    return mask.filter(ImageFilter.GaussianBlur(.8)).convert('RGB')


def main():
    os.makedirs(SPRITES, exist_ok=True)
    for n in range(DROPLETS):
        path = os.path.join(SPRITES, f'drop_{n}.png')
        droplet(n).save(path, optimize=True)
        print(path)

    os.makedirs(OUT, exist_ok=True)
    for l, layer in enumerate(LAYERS):
        for n in range(1, PAINTINGS + 1):
            painting = Painting(WIDTH, WIDTH * 9 // 16, seed=1000 * (l + 1) + n)
            getattr(painting, layer)()
            path = os.path.join(OUT, f'{layer}-{n}.png')
            painting.image().save(path, optimize=True)
            print(path)


if __name__ == '__main__':
    sys.exit(main())
