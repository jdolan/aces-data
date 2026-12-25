#!/usr/bin/env python3
"""
The Sopwith Camel's forward fuselage in varnished plywood: from the nose's metal, which nose.py split off, back past
the cockpit, down the sides and over the decking, a red-brown ply with its grain along the fuselage and a row of brass
pins along each edge (photographs: Shuttleworth's D1851 and NASM's B6291 in sources.md; Hendon's F6314 has it
painted over, as some machines had). The source painted it in the fuselage's linen. And the belly in the cream of the
wings' undersides (finishes.py's CREAM), where the source had it a stark white that the weathering made blotchy;
the detail recipe's region over it softens its oil and grime to the wings'.

    ply.py clean    the ply and the belly into the clean side sheet, after acsurfaces.py and pc10.py, before acdetail.py
    ply.py maps     the varnish's flat relief and shine into the shipped side sheet's maps, after acdetail.py

Each texel is painted from its place on the model alone, never from what it held: a second run writes the same.
Run with Python's -I; needs numpy, scipy and Pillow. The rasteriser is acpainters.py's.
"""
import importlib.util, os, sys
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
X, UP, ACROSS = painters.X, painters.UP, painters.ACROSS

FRONT = 2.0                         # forward of this the fuselage's faces are all the nose's metal (nose.py)
PLY = (90.0, 50.0, 30.0)            # varnished ply, a step lighter than the airscrew's mahogany
BRASS = (150.0, 122.0, 66.0)
PITCH = 0.04                        # metres between pins
BELLY = (440, 60, 1700, 400)        # the belly's island on the side sheet, in texels: the detail recipe's region too


def rear(y):
    """The ply's rear edge, in x at a height: just behind the cockpit at the top longeron, raked forward below it."""
    return 0.93 + 0.15 * (0.6 - y)


def texels():
    """The side sheet's texels that the fuselage's linen faces sample, and each one's place and normal."""
    faces = painters.faces_of(os.path.join(FOLDER, 'sopwith-camel.obj'), 'camel_side')
    size = 2048
    pos, nrm = painters.raster(size, [uv for _, uv in faces], [p for p, _ in faces])
    used = Image.new('L', (size, size))
    draw = ImageDraw.Draw(used)
    for _, uv in faces:
        draw.polygon([(u * size - 0.5, (1 - v) * size - 0.5) for u, v in uv], fill=255, outline=255)
    return np.asarray(used) > 0, pos, nrm


def ply_mask():
    """The side sheet's texels within the ply, and each one's place."""
    used, pos, nrm = texels()
    x, y = pos[..., X], pos[..., UP]
    return used & (x <= FRONT) & (x >= rear(y)) & (nrm[..., UP] > -0.5), pos


def belly(a):
    """The belly's texels painted in the undersides' cream, faintly clouded. Returns how many."""
    spec = importlib.util.spec_from_file_location('camel_finishes', os.path.join(HERE, 'finishes.py'))
    F = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(F)
    used, pos, nrm = texels()
    x0, y0, x1, y1 = BELLY
    mask = np.zeros(used.shape, bool)
    mask[y0:y1, x0:x1] = True
    mask &= used & (nrm[..., UP] < -0.2)
    cloud = painters.noise(used.shape, 40, 1981)
    a[mask] = (np.array(F.CREAM) * (1 + 0.025 * cloud)[..., None])[mask]
    return mask.sum()


def pins(pos, mask):
    """Brass pins along the ply's front edge, where the metal panel meets it, its rear edge, and the longerons at
    its top and bottom."""
    x, y = pos[..., X], pos[..., UP]
    low, high, front = (np.full(x.shape, np.nan) for _ in range(3))
    bins = np.round(x / 0.02).astype(int)
    for b in np.unique(bins[mask]):
        m = mask & (bins == b)
        low[bins == b], high[bins == b] = y[m].min(), y[m].max()
    bins = np.round(y / 0.02).astype(int)
    for b in np.unique(bins[mask]):
        front[bins == b] = x[mask & (bins == b)].max()
    near = lambda a: np.abs(a) < 0.0025
    beat = lambda a: (a / PITCH) % 1 < 0.1
    along = (near(x - (front - 0.012)) | near(x - (rear(y) + 0.012))) & beat(y)
    across = (near(y - (high - 0.012)) | near(y - (low + 0.012))) & beat(x)
    return mask & (along | across)


def clean():
    mask, pos = ply_mask()
    path = os.path.join(CLEAN, 'camel_side.jpg')
    a = np.asarray(Image.open(path).convert('RGB')).astype(float)
    tile = 1024
    fibres, figure = painters.noise((tile, tile), (3.0, 40), 1971), painters.noise((tile, tile), (25, 90), 1972)
    rows = np.round(pos[..., UP] / 0.0006).astype(int) % tile
    columns = np.round(pos[..., X] / 0.002).astype(int) % tile
    colour = np.array(PLY) * (1 + 0.04 * fibres[rows, columns] + 0.08 * figure[rows, columns])[..., None]
    pinned = pins(pos, mask)
    colour[pinned] = BRASS
    a[mask] = colour[mask]
    under = belly(a)
    am.save_jpeg(Image.fromarray(np.clip(a, 0, 255).round().astype(np.uint8)), path)
    print('ply: %d texels, %d of them pins; the belly: %d texels' % (mask.sum(), pinned.sum(), under))


def maps():
    """The varnish: a flat relief with the grain's faint rise, where the linen had its weave; a brighter, tighter shine."""
    mask, pos = ply_mask()
    norm = os.path.join(FOLDER, 'camel_side_norm.jpg')
    n = np.asarray(Image.open(norm).convert('RGB')).astype(float)
    tile = 1024
    fibres = painters.noise((tile, tile), (3.0, 40), 1971)
    rows = np.round(pos[..., UP] / 0.0006).astype(int) % tile
    columns = np.round(pos[..., X] / 0.002).astype(int) % tile
    lean = 6 * fibres[rows, columns]
    n[mask] = np.stack([np.full(lean.shape, 128.0), 128 + lean, np.full(lean.shape, 255.0)], -1)[mask]
    am.save_jpeg(Image.fromarray(np.clip(n, 0, 255).round().astype(np.uint8)), norm)
    shine = os.path.join(FOLDER, 'camel_side_spec.png')
    s = np.asarray(Image.open(shine)).astype(float)
    s[..., :3][mask] = 60
    if s.shape[2] == 4:
        s[..., 3][mask] = 170
    Image.fromarray(np.clip(s, 0, 255).round().astype(np.uint8)).save(shine)
    print('ply: varnish on %d texels' % mask.sum())


if __name__ == '__main__':
    {'clean': clean, 'maps': maps}[sys.argv[1]]()
