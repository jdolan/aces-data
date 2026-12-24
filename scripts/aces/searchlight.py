"""Draws the searchlight's beam, target/aces/sprites/searchlight.png: across it, soft and brightest at its middle, and the
same all along it, so that the pieces that the client game draws a beam in meet without a seam.

Usage: python3 scripts/aces/searchlight.py
"""
import math
import os

from PIL import Image

SIZE = 64
PATH = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..', 'target', 'aces', 'sprites', 'searchlight.png')


def profile(x):
    """The light across the beam, from 0 at its edges to 1 at its middle: a cone of lit air is the thicker the nearer its
    middle that it is looked through, and its edge is soft."""
    d = abs(2 * x - 1)
    return math.sqrt(max(0.0, 1 - d * d)) * (1 - d) ** 0.6


def main():
    image = Image.new('RGBA', (SIZE, SIZE))
    for y in range(SIZE):
        v = round(255 * profile((y + 0.5) / SIZE))
        for x in range(SIZE):
            image.putpixel((x, y), (v, v, v, v))
    image.save(PATH)


if __name__ == '__main__':
    main()
