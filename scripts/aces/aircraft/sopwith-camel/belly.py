#!/usr/bin/env python3
"""
The Sopwith Camel's belly in the cream of the wings' undersides (finishes.py's CREAM), where the source had it a
stark white that the weathering made blotchy; the detail recipe's region over it softens its oil and grime to the
wings'.

    belly.py    the belly into the clean side sheet, after acsurfaces.py and pc10.py, before acdetail.py

The forward fuselage, plywood from the nose's metal back past the cockpit, stays in the linen's PC10: Hendon's
F6314, which the default wears, has it painted over, as some machines had (Jay, 26 December 2026). Shuttleworth's
D1851 and NASM's B6291 have it varnished, a red-brown ply with brass pins along its edges (sources.md); this
script painted that until then, and a livery of such a machine would paint it for itself.

Each texel is painted from its place on the model alone, never from what it held: a second run writes the same.
Run with Python's -I; needs numpy and Pillow. The rasteriser is acpainters.py's.
"""
import importlib.util, os
import numpy as np
from PIL import Image, ImageDraw

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.normpath(os.path.join(HERE, '..', '..', '..', '..'))
FOLDER = os.path.join(ROOT, 'target', 'aces', 'models', 'aircraft', 'sopwith-camel')
CLEAN = os.path.join(ROOT, 'src', 'aces', 'aircraft', 'sopwith-camel')

spec = importlib.util.spec_from_file_location('acpainters', os.path.join(HERE, '..', '..', 'acpainters.py'))
painters = importlib.util.module_from_spec(spec)
spec.loader.exec_module(painters)
import acmaterials as am           # the builds' own JPEG saver, which the shared painter's path finds
painters.M = 'aircraft/sopwith-camel/'
UP = painters.UP

BELLY = (440, 60, 1700, 400)        # the belly's island on the side sheet, in texels: the detail recipe's region too


def texels():
    """The side sheet's texels that the fuselage's linen faces sample, and each one's normal."""
    faces = painters.faces_of(os.path.join(FOLDER, 'sopwith-camel.obj'), 'camel_side')
    size = 2048
    pos, nrm = painters.raster(size, [uv for _, uv in faces], [p for p, _ in faces])
    used = Image.new('L', (size, size))
    draw = ImageDraw.Draw(used)
    for _, uv in faces:
        draw.polygon([(u * size - 0.5, (1 - v) * size - 0.5) for u, v in uv], fill=255, outline=255)
    return np.asarray(used) > 0, nrm


def main():
    spec = importlib.util.spec_from_file_location('camel_finishes', os.path.join(HERE, 'finishes.py'))
    F = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(F)
    used, nrm = texels()
    x0, y0, x1, y1 = BELLY
    mask = np.zeros(used.shape, bool)
    mask[y0:y1, x0:x1] = True
    mask &= used & (nrm[..., UP] < -0.2)
    path = os.path.join(CLEAN, 'camel_side.jpg')
    a = np.asarray(Image.open(path).convert('RGB')).astype(float)
    cloud = painters.noise(used.shape, 40, 1981)
    a[mask] = (np.array(F.CREAM) * (1 + 0.025 * cloud)[..., None])[mask]
    am.save_jpeg(Image.fromarray(np.clip(a, 0, 255).round().astype(np.uint8)), path)
    print('the belly: %d texels' % mask.sum())


if __name__ == '__main__':
    main()
