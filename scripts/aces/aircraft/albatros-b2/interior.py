#!/usr/bin/env python3
"""
The Albatros B.II's cockpits in plain varnished plywood: the interior's skin is a bright orange plank, which shows
through both openings. Its hue goes to the fuselage's honey-brown, darker (it is the inside, unlit and unpolished),
with half its contrast, so that the stretched grain no longer swirls.

    interior.py

Reads the skin as it was shipped before this script ($ACES_SOURCES/albatros-b2-up/interior-orig.jpg, a copy of it) and
writes the shipped one: run again it writes the same. Run it last, with Python's -I; needs numpy and Pillow.
"""
import os
import numpy as np
from PIL import Image

S = os.path.expanduser(os.environ.get('ACES_SOURCES', '~/Coding/aces-sources'))
OUT = os.path.normpath(os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..', '..', '..',
                                    'target', 'aces', 'models', 'aircraft', 'albatros-b2', 'interior.jpg'))
PLY = np.array((112.0, 80.0, 50.0), np.float32)     # the fuselage's varnish (crosses.py), in the cockpit's shade

rgb = np.asarray(Image.open(os.path.join(S, 'albatros-b2-up', 'interior-orig.jpg')).convert('RGB')).astype(np.float32)
lum = rgb @ np.array([0.299, 0.587, 0.114], np.float32)
sat = (rgb.max(-1) - rgb.min(-1)) / np.maximum(rgb.max(-1), 1.0)
wood = np.clip((sat - 0.25) / 0.2, 0, 1)[..., None] * (rgb[..., 0] > rgb[..., 2])[..., None]     # the orange alone
tone = (0.5 + 0.5 * lum / max(float(np.median(lum[wood[..., 0] > 0.5])), 1.0))[..., None]
out = rgb * (1 - wood) + PLY[None, None] * tone * wood
Image.fromarray(np.clip(out, 0, 255).astype(np.uint8)).save(OUT, quality=92, subsampling=0)

# the instrument board (panel.jpg, its lower left quarter an orange plank whose grain swirls on the board): the same
# plywood, with a fine straight grain and no figure
board = np.asarray(Image.open(os.path.join(S, 'albatros-b2-up', 'panel-orig.jpg')).convert('RGB')).astype(np.float32)
h, w = board.shape[:2]
rng = np.random.default_rng(1915)
lines = np.repeat(rng.normal(0, 1, (h - h // 2, 1)), w // 2, 1)
lines = (lines + np.roll(lines, 1, 0) + np.roll(lines, -1, 0)) / 3
board[h // 2:, :w // 2] = PLY[None, None] * 1.1 * (1 + 0.04 * lines)[..., None]
Image.fromarray(np.clip(board, 0, 255).astype(np.uint8)).save(OUT.replace('interior.jpg', 'panel.jpg'), quality=92, subsampling=0)
print('the cockpits in plain plywood')
