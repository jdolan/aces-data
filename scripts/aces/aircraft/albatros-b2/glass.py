#!/usr/bin/env python3
"""
Makes the Albatros B.II's windscreen clear. Its picture was a sky blue at three tenths' cover, which with the sky's
reflection over it read as a pane of blue plastic. Now a faint grey-green at an eighth: one sees the pilot through it.

    glass.py

Run with Python's -I; needs Pillow. Run again and the same file is written.
"""
import os
from PIL import Image

FOLDER = os.path.normpath(os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..', '..', '..',
                                       'target', 'aces', 'models', 'aircraft', 'albatros-b2'))
TINT = (206, 214, 212, 32)      # red, green, blue, and how much of it covers what is behind (of 255)


def main():
    path = os.path.join(FOLDER, 'texture_glass.png')
    Image.new('RGBA', Image.open(path).size, TINT).save(path)
    print('the windscreen is clear')


if __name__ == '__main__':
    main()
