#!/usr/bin/env python3
"""
Gives the S.E.5a's radiator, its shell, its filler cap, its valve covers and its propeller hub textures of their own,
in the shipped OBJs. All wore the main skin, which drew them pale and soft. The radiator takes radiator, honeycomb
behind painted shutters, laid across it from the front; its shell takes noseshell, dark painted metal with a row of
rivets inside its outline; the cap takes fillercap, dull brass; the covers take valvecover, black enamel with ribs and
bolts, wrapped about each; the hub takes the Lewis's gunsteel.

    engine_bay.py

Run with Python's -I; needs numpy, scipy and Pillow. Run it after finishes.py and acgunmetal.py. Run it again and only
the textures are written.
"""
import glob, os, sys
import numpy as np
from PIL import Image, ImageDraw
from scipy import ndimage

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(os.path.dirname(HERE)))
from acmaps import noise, write_material
from acmaterials import DIELECTRIC, STEEL, ALUMINIUM, srgb

# Each specular map's rgb is a reflectance, and its alpha the gloss that the material's specularity makes an exponent
# of: (1 + specularity * alpha)^4. Paint and enamel are dielectrics; where they are worn through, the metal's own.
PAINT, DUSTY = 255 * DIELECTRIC, 255 * srgb(0.025)
WORN_STEEL, WORN_ALLOY = 255 * srgb(0.42), 255 * srgb(0.6)
BRASS_SHINE = 255 * np.array((srgb(0.55), srgb(0.40), srgb(0.17)))       # brass, tarnished
from materials import emptied

FOLDER = os.path.join(HERE, '..', '..', '..', '..', 'target', 'aces', 'models', 'aircraft', 'raf-se5a')
M = 'aircraft/raf-se5a/'
# the radiator's two panels, in metres: each one's width off the centre line, its height, and its opening
ACROSS, UP = (0.0790, 0.2464), (-0.2749, 0.3089)
INSIDE_ACROSS, INSIDE_UP = (0.0878, 0.2377), (-0.2669, 0.3011)
SLATS = [-0.2475 + 0.01959 * i for i in range(29)]            # the shutters' blades, as the model has them
SHELL = ((-0.262, 0.262), (-0.31, 0.585))                     # the shell's face: across, up


def bare(name):
    """Marks a material that write_material wrote as one that mirrors the sky, by its reflectance: bare metal, and the
    engine bay's glossy enamel and paint, which are dead in the shade without it."""
    path = os.path.join(FOLDER, name + '.mat')
    text = open(path).read()
    if 'surface' not in text:
        open(path, 'w').write(text.replace('\n}', '\n\tsurface "metal"\n}'))


def radiator():
    w, h = 256, 896
    across = ACROSS[0] + (np.arange(w) + 0.5) / w * (ACROSS[1] - ACROSS[0])
    up = UP[1] - (np.arange(h) + 0.5) / h * (UP[1] - UP[0])
    a, u = np.meshgrid(across, up)
    fine, broad = noise((h, w), 0.9, 1917), noise((h, w), 25, 1918)
    # the core: a honeycomb of 7 mm cells
    cell = 0.007
    row = np.round(u / (cell * 0.866))
    col = np.round(a / cell - (row % 2) * 0.5)
    r = np.hypot(a - (col + (row % 2) * 0.5) * cell, u - row * cell * 0.866) / (cell * 0.5)
    wall = np.clip((r - 0.55) / 0.35, 0, 1)
    colour = np.array((7.0, 6.0, 5.0)) + wall[..., None] * np.array((50.0, 36.0, 22.0))
    height = 1.2 * wall
    # the core's brass is dull with oxide and road dust, and dark in its cells
    shine = DUSTY + (255 * srgb(0.12) - DUSTY) * wall
    gloss = 90 + 50 * wall
    # the blades across it, their upper edges lit
    for s in SLATS:
        d = u - s
        blade = (d >= -0.003) & (d < 0.004)
        colour[blade] = (40.0, 41.0, 38.0)
        colour[(d >= 0.0025) & (d < 0.004)] = (92.0, 90.0, 82.0)
        colour[(d >= -0.0055) & (d < -0.003)] = (2.0, 2.0, 2.0)
        height[blade] = 2.5 + (d[blade] + 0.003) / 0.007 * 2
        shine[blade] = PAINT
        gloss[blade] = 185
    # the frame, painted and riveted
    edge = np.minimum(np.minimum(a - INSIDE_ACROSS[0], INSIDE_ACROSS[1] - a),
                      np.minimum(u - INSIDE_UP[0], INSIDE_UP[1] - u))
    frame = edge < 0
    colour[frame] = (np.array((50.0, 50.0, 46.0)) * (1 + 0.06 * fine + 0.1 * broad)[..., None])[frame]
    height[frame] = 5
    shine[frame] = PAINT
    gloss[frame] = (200 * (1 + 0.12 * broad))[frame]
    rivets = [(c, r) for c in (ACROSS[0] + 0.0044, ACROSS[1] - 0.0044) for r in np.arange(-0.24, 0.30, 0.045)] + \
             [(c, r) for r in (UP[0] + 0.004, UP[1] - 0.004) for c in np.arange(0.10, 0.23, 0.03)]
    for c, r in rivets:
        d = np.hypot(a - c, u - r) / 0.003
        head = d < 1
        height[head] = 5 + 2 * np.sqrt(1 - d[head] ** 2)
        colour[head] = (96.0, 94.0, 86.0)
        shine[head] = WORN_STEEL
        gloss[head] = 225
        colour[(d >= 1) & (d < 1.5)] *= 0.5
    write_material(FOLDER, M, 'radiator', colour, height, np.dstack((shine,) * 3), gloss, (1.25, 2.0))
    bare('radiator')


def valvecover():
    """A cover unrolled: its length across, its top in the middle row, and its underside at the top and bottom."""
    w, h = 1024, 512
    u, v = np.meshgrid((np.arange(w) + 0.5) / w, 1 - (np.arange(h) + 0.5) / h)
    fine, broad = noise((h, w), 1.0, 1919), noise((h, w), 30, 1920)
    streak = noise((h, w), (2, 40), 1921)
    colour = np.array((27.0, 26.0, 24.0)) * (1 + 0.03 * fine + 0.12 * broad + 0.07 * streak)[..., None]
    # black stove enamel: glossy, dulled in streaks where oil and dust lie
    shine = np.full((h, w), PAINT)
    gloss = 225 * (1 + 0.08 * broad + 0.07 * streak)
    height = 0.15 * fine
    for at in (0.39, 0.5, 0.61):                            # ribs along the top, worn to the metal here and there
        d = np.abs(v - at) / 0.022
        rib = (d < 1) & (u > 0.06) & (u < 0.94)
        height[rib] += 5 * np.sqrt(1 - d[rib] ** 2)
        worn = rib & (d < 0.45) & (broad + 0.6 * streak > 0.3)
        colour[worn] = (66.0, 62.0, 55.0)
        shine[worn] = WORN_ALLOY
        gloss[worn] = 200
    flange = (u < 0.035) | (u > 0.965)
    colour[flange] = (34.0, 33.0, 30.0)
    gloss[flange] = 205
    height[flange] = 3                                      # no grain: the caps draw it very large
    for at in (0.14, 0.86):                                 # the bolts of its lower flanges
        for c in np.linspace(0.08, 0.92, 8):
            d = np.hypot((u - c) * 0.71, (v - at) * 0.41) / 0.008
            head = d < 1
            height[head] = 3 * np.sqrt(1 - d[head] ** 2) + 2
            colour[head] = (105.0, 100.0, 90.0)
            shine[head] = WORN_STEEL
            gloss[head] = 230
            colour[(d >= 1) & (d < 1.6)] *= 0.5
    write_material(FOLDER, M, 'valvecover', colour, height, np.dstack((shine,) * 3), gloss, (1.0, 2.0))
    bare('valvecover')


def shelled(p):
    """A shell face's texture coordinates: its front from ahead, and its edge in the plain margin beside that."""
    n = np.abs(np.cross(p[1] - p[0], p[2] - p[0]))
    across, up = SHELL
    v = [(q[1] - up[0]) / (up[1] - up[0]) for q in p]
    if n[0] < 0.6 * np.linalg.norm(n):
        return [(0.01 + 0.6 * (q[0] - 2.9), t) for q, t in zip(p, v)]
    return [(0.1 + 0.9 * (q[2] - across[0]) / (across[1] - across[0]), t) for q, t in zip(p, v)]


def noseshell(faces):
    """Paints the shell, its rivets set inside the outline that its faces draw."""
    w, h = 640, 960
    mask = Image.new('1', (w, h))
    for p in faces:
        uv = shelled(p)
        if uv[0][0] > 0.09:
            ImageDraw.Draw(mask).polygon([(u * w, (1 - v) * h) for u, v in uv], fill=1, outline=1)
    inside = ndimage.distance_transform_edt(ndimage.binary_fill_holes(np.array(mask)))
    fine, broad = noise((h, w), 1.0, 1922), noise((h, w), 40, 1923)
    streak = noise((h, w), (30, 3), 1924)
    colour = np.array((48.0, 49.0, 45.0)) * (1 + 0.025 * fine + 0.09 * broad + 0.05 * streak)[..., None]
    # painted sheet: a satin, streaked down its face by rain and oil
    shine = np.full((h, w), PAINT)
    gloss = 195 * (1 + 0.10 * broad + 0.08 * streak)
    height = 0.03 * fine
    y, x = np.mgrid[0:h, 0:w]
    rivets = []
    for r, c in zip(*np.nonzero(np.abs(inside - 11) < 0.6)):
        if all((r - i) ** 2 + (c - j) ** 2 > 40 ** 2 for i, j in rivets):
            rivets.append((r, c))
    for r, c in rivets:
        d = np.hypot(x - c, y - r) / 4.5
        head = d < 1
        height[head] = 2.5 * np.sqrt(1 - d[head] ** 2) + 1
        colour[head] = (100.0, 98.0, 88.0)
        shine[head] = WORN_STEEL
        gloss[head] = 225
        colour[(d >= 1) & (d < 1.5)] *= 0.55
    write_material(FOLDER, M, 'noseshell', colour, height, np.dstack((shine,) * 3), gloss, (1.0, 2.0))
    bare('noseshell')


def fillercap():
    fine, broad = noise((64, 64), 0.8, 1925), noise((64, 64), 8, 1926)
    tone = (1 + 0.05 * fine + 0.14 * broad)[..., None]
    write_material(FOLDER, M, 'fillercap', np.array((104.0, 78.0, 38.0)) * tone, 0.2 * fine,
                   BRASS_SHINE * (1 + 0.05 * broad)[..., None], 200 * (1 + 0.08 * broad), (1.0, 2.0))
    bare('fillercap')


def is_cap(p):
    return p[:, 1].min() > 0.546 and np.hypot(p[:, 0] - 2.94, p[:, 2]).max() < 0.035


def is_shell(p):
    return p[:, 0].min() > 2.86 and not is_cap(p)


def faces_of(path, material):
    """The corners of a file's faces of one material."""
    v, found, current = [], [], None
    for line in open(path):
        if line.startswith('v '):
            v.append([float(a) for a in line.split()[1:4]])
        elif line.startswith('usemtl '):
            current = line.split()[1]
        elif line.startswith('f ') and current == M + material:
            found.append(np.array([v[int(c.split('/')[0]) - 1] for c in line.split()[1:]]))
    return found


def planar(p):
    """A radiator face's texture coordinates, seen from the front."""
    return [((abs(q[2]) - ACROSS[0]) / (ACROSS[1] - ACROSS[0]), (q[1] - UP[0]) / (UP[1] - UP[0])) for q in p]


def wrapped(p, axes, lengths):
    """A cover face's texture coordinates, about its cover's axis, the seam underneath."""
    axis = axes[p[:, 2].mean() > 0]
    n = np.abs(np.cross(p[1] - p[0], p[2] - p[0]))
    if n[0] > 0.18 * np.linalg.norm(n):                 # a rounded end cap, on the flange's plain colour
        return [(0.017 + 0.2 * (q[2] - axis[1]), 0.5 + 0.5 * (q[1] - axis[0])) for q in p]
    around = [np.arctan2(q[2] - axis[1], q[1] - axis[0]) / (2 * np.pi) + 0.5 for q in p]
    if max(around) - min(around) > 0.5:
        around = [a + 1 if a < 0.5 else a for a in around]
    return [((q[0] - lengths[0]) / (lengths[1] - lengths[0]), a) for q, a in zip(p, around)]


def boxed(p):
    """A hub face's texture coordinates, across it, a repeat to a quarter of a metre."""
    n = np.abs(np.cross(p[1] - p[0], p[2] - p[0]))
    a, b = [i for i in range(3) if i != int(np.argmax(n))]
    return [(q[a] / 0.25, q[b] / 0.25) for q in p]


def move(path, source, target, coords, where=None):
    """Moves a file's faces of one material, or those of them that `where` takes, to another material, at new texture
    coordinates."""
    lines = open(path).read().split('\n')
    v = np.array([[float(a) for a in l.split()[1:4]] for l in lines if l.startswith('v ')])
    vts = sum(l.startswith('vt ') for l in lines)
    mine, kept, material = [], [], None
    for line in lines:
        if line.startswith('usemtl '):
            material = line.split()[1]
        if line.startswith('f ') and material == M + source:
            corners = [c.split('/') for c in line.split()[1:]]
            if where is None or where(v[[int(c[0]) - 1 for c in corners]]):
                mine.append(corners)
                continue
        kept.append(line)
    if not mine:
        return 0
    faces = [v[[int(c[0]) - 1 for c in corners]] for corners in mine]
    mapped, moved = [], []
    for corners, uv in zip(mine, coords(faces)):
        for c, at in zip(corners, uv):
            mapped.append('vt %.5f %.5f' % tuple(at))
            c[1] = str(vts + len(mapped))
        moved.append('f ' + ' '.join('/'.join(c) for c in corners))
    kept = [l for i, l in enumerate(kept) if not (l.startswith('usemtl ') and emptied(kept, i))]
    while kept and not kept[-1]:
        kept.pop()
    open(path, 'w').write('\n'.join(kept + mapped + ['usemtl ' + M + target] + moved) + '\n')
    return len(moved)


def covers(paths):
    """The covers' texture coordinates, about axes and along a length found from all of their faces: the breakable
    wings' files hold some of them."""
    found = [p for path in paths for p in faces_of(path, 'texture_engine')]
    if not found:
        return None
    points = np.concatenate(found)
    axes = {side: ((q[:, 1].min() + q[:, 1].max()) / 2, (q[:, 2].min() + q[:, 2].max()) / 2)
            for side, q in ((s, points[(points[:, 2] > 0) == s]) for s in (False, True))}
    lengths = points[:, 0].min(), points[:, 0].max()
    return lambda faces: [wrapped(p, axes, lengths) for p in faces]


def main():
    radiator()
    valvecover()
    fillercap()
    total = [0, 0, 0, 0, 0]
    paths = sorted(glob.glob(os.path.join(FOLDER, '*.obj')))
    wrap = covers(paths)
    body = os.path.join(FOLDER, 'raf-se5a.obj')
    shell = [p for p in faces_of(body, 'texture_cowl') if is_shell(p)] or faces_of(body, 'noseshell')
    noseshell(shell)
    total[3] = move(body, 'texture_cowl', 'fillercap', lambda faces: [boxed(p) for p in faces], is_cap)
    total[4] = move(body, 'texture_cowl', 'noseshell', lambda faces: [shelled(p) for p in faces], is_shell)
    for path in paths:
        total[0] += move(path, 'texture_radiator', 'radiator', lambda faces: [planar(p) for p in faces])
        total[1] += move(path, 'texture_engine', 'valvecover', wrap)
        if os.path.basename(path) == 'propeller-hub.obj':
            total[2] += move(path, 'texture_cowl', 'gunsteel', lambda faces: [boxed(p) for p in faces])
    print('%d radiator faces, %d valve cover faces, %d hub faces, %d cap faces, %d shell faces' % tuple(total)
          if any(total) else 'the engine bay has its textures')


if __name__ == '__main__':
    main()
