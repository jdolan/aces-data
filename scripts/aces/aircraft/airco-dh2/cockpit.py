#!/usr/bin/env python3
"""
Tones the Airco D.H.2's cockpit wood down. The source's nacelle walls, floor, seat and shelf are one bright orange board,
which the viewer showed as orange planks. Varnished spruce and ash in the replicas' cockpits are a duller honey brown:
the same pictures with just over half their colour and three quarters of their light, written beside the skin in
`$ACES_SOURCES/dh2/up/`, which surfaces/airco-dh2.py names as these skins' diffuse.

    cockpit.py

Run with Python's -I, before acsurfaces.py; needs numpy and Pillow. Run again, it writes the same files.
"""
import os
import numpy as np
from PIL import Image

S = os.environ.get('ACES_SOURCES', os.path.expanduser('~/Coding/aces-sources'))
MODELS = os.path.join(S, 'dh2/dl/x/Airco-DH2/Models')
UP = os.path.join(S, 'dh2/up')
BOARDS = (('Interior/interior.png', 'interior.png'), ('Interior/Seat/seat.png', 'seat.png'),
          ('Interior/Panel/panel.png', 'panel.png'))      # the shelf under the gun, seen through the bulkhead's notch
COLOUR, LIGHT = 0.55, 0.72


def main():
    os.makedirs(UP, exist_ok=True)
    for source, name in BOARDS:
        a = np.asarray(Image.open(os.path.join(MODELS, source)).convert('RGB'), float)
        grey = a.mean(2, keepdims=True)
        orange = ((a[..., 0] > 1.25 * a[..., 2]) & (a[..., 0] > a[..., 1]))[..., None]     # the wood, not the metal
        toned = (grey + COLOUR * (a - grey)) * LIGHT
        Image.fromarray(np.clip(np.where(orange, toned, a) + 0.5, 0, 255).astype(np.uint8)).save(os.path.join(UP, name))
        print('wrote', os.path.join(UP, name))


if __name__ == '__main__':
    main()
