#!/usr/bin/env python3
"""
Runs after the builders: the cockpit's wood (interior.jpg, seat.jpg) read bright orange; the photographs
(photos/spad-s7/bourget-s254-cockpit-2.jpg) show a tan-brown, so the orange is darkened and greyed.
Idempotent only if the builders have just rewritten the pictures, as rebuild.sh does.
"""
import os, numpy as np
from PIL import Image

FOLDER = os.path.normpath(os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..', '..', '..',
                                       'target', 'aces', 'models', 'aircraft', 'spad-s7'))

for name in ('interior', 'seat'):
    path = os.path.join(FOLDER, name + '.jpg')
    if not os.path.exists(path):
        continue
    a = np.asarray(Image.open(path).convert('RGB'), float)
    orange = (a[..., 0] > 1.4 * a[..., 2])[..., None]
    grey = a.mean(-1, keepdims=True)
    tan = (0.55 * a + 0.45 * grey) * (0.8, 0.78, 0.74)
    Image.fromarray(np.clip(np.where(orange, tan, a), 0, 255).astype(np.uint8)).save(path, quality=92)
    print('%s: the orange wood toned to tan' % name)
