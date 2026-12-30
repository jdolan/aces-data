"""Halves textures in place: a diffuse by Lanczos; a normal map (*_norm.png) by averaging its
decoded vectors over 2x2 texels and renormalizing, as a mip level does.
Usage: halve.py PNG [PNG ...]"""
import sys
import numpy as np
from PIL import Image

for path in sys.argv[1:]:
    im = Image.open(path)
    im.load()
    w, h = im.size
    if path.endswith('_norm.png'):
        n = np.asarray(im.convert('RGB')).astype(np.float64) / 127.5 - 1.0
        n = n.reshape(h // 2, 2, w // 2, 2, 3).mean(axis=(1, 3))
        n /= np.maximum(np.linalg.norm(n, axis=-1, keepdims=True), 1e-9)
        out = Image.fromarray(np.clip(np.round((n + 1.0) * 127.5), 0, 255).astype(np.uint8), 'RGB')
    else:
        out = im.resize((w // 2, h // 2), Image.LANCZOS)
    out.save(path, optimize=True)
    print('%s %dx%d -> %dx%d' % (path.rsplit('/', 1)[-1], w, h, out.width, out.height))
