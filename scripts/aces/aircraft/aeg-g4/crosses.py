#!/usr/bin/env python3
"""
Opens the ends of the AEG G.IV's crosses, in its clean skins. The source borders each arm of a cross in white all
round, across its end too; the survivor's white runs along the arms' sides only, and the black arm runs out to the
end, flush with the ends of the white strips (Ottawa, AEG_G.IV_574_at_Canada_Aviation_and_Space_Museum_June_2025_
p1.jpg, AEG_GIV_57418_2011-10-08_Andre_Gerwing_Collection_ID_000008.jpg). The white across each end turns black.

    crosses.py

Run it after night.py and before acsurfaces.py build. A cross is found on the model, not in the skin: a wing's cross
lies over the aileron's hinge, in charts that the atlas turns and parts, so each texel is given its place on the
model, and a cross is measured in the plane that it is painted in. It paints only white that lies across the end of
a black arm: run again it finds none and writes nothing. Run with Python's -I; needs numpy, scipy and Pillow.
"""
import glob, os, sys
import numpy as np
from PIL import Image
from scipy import ndimage

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.normpath(os.path.join(HERE, '..', '..', '..', '..'))
sys.path.insert(0, os.path.join(ROOT, 'scripts', 'aces'))
sys.path.insert(0, HERE)
import acmaterials as am
from metals import faces_of, X, UP, ACROSS

# the folders, which a trial on copies names instead
CLEAN = os.environ.get('CROSSES_CLEAN') or os.path.join(ROOT, 'src', 'aces', 'aircraft', 'aeg-g4')
SHIPPED = os.environ.get('CROSSES_SHIPPED') or os.path.join(ROOT, 'target', 'aces', 'models', 'aircraft', 'aeg-g4')
MODEL = os.path.join(ROOT, 'target', 'aces', 'models', 'aircraft', 'aeg-g4')
SKINS = {'wings': True, 'fuselage': True, 'tail': False}       # each skin, and whether it must have a cross
WHITE, BLACK = 150.0, 21.0  # a texel brighter than the first is a marking's white; one darker than the second, its black
PAD = 6                     # texels about a chart that take its edge's place: the atlas's bleed is painted with it
CELL = 0.05                 # metres: white texels nearer than this are of one marking
SMALL = 0.3                 # metres: no cross is smaller across than this
SOFT = 2.0                  # texels: a JPEG's soft edge, from white to black
FEW = 12                    # white texels across an arm's end that are a JPEG's strays, not a cap


def places(size, faces):
    """Each texel's place on the model and the axis that its face most faces, signed (1 to 3, 0 where there is no
    face), from the faces' corners and texture coordinates. A texel within PAD of a chart takes its nearest's; and
    for each texel, the texel of a face that it has these from: itself, if it is on a face."""
    pos = np.zeros((size, size, 3))
    side = np.zeros((size, size), np.int8)
    for p, uv in faces:
        n = np.cross(p[1] - p[0], p[2] - p[0])
        axis = int(np.argmax(np.abs(n)))
        facing = (axis + 1) * (1 if n[axis] >= 0 else -1)
        for k in range(1, len(p) - 1):
            t, q = uv[[0, k, k + 1]], p[[0, k, k + 1]]
            x, y = t[:, 0] * size - 0.5, (1 - t[:, 1]) * size - 0.5
            gx, gy = np.meshgrid(np.arange(max(int(np.floor(x.min())), 0), min(int(np.ceil(x.max())), size - 1) + 1),
                                 np.arange(max(int(np.floor(y.min())), 0), min(int(np.ceil(y.max())), size - 1) + 1))
            det = (y[1] - y[2]) * (x[0] - x[2]) + (x[2] - x[1]) * (y[0] - y[2])
            if abs(det) < 1e-9 or not gx.size:
                continue
            a = ((y[1] - y[2]) * (gx - x[2]) + (x[2] - x[1]) * (gy - y[2])) / det
            b = ((y[2] - y[0]) * (gx - x[2]) + (x[0] - x[2]) * (gy - y[2])) / det
            c = 1 - a - b
            inside = (a >= -0.01) & (b >= -0.01) & (c >= -0.01)
            pos[gy[inside], gx[inside]] = (a[inside][:, None] * q[0] + b[inside][:, None] * q[1]
                                           + c[inside][:, None] * q[2])
            side[gy[inside], gx[inside]] = facing
    far, near = ndimage.distance_transform_edt(side == 0, return_indices=True)
    pos, side = pos[near[0], near[1]], side[near[0], near[1]]
    side[far > PAD] = 0
    return pos, side, near


def markings(pos, white):
    """The white texels as markings: those whose places on the model touch. A label for each texel, from 1."""
    at = np.floor((pos[white] - pos[white].min(0)) / CELL).astype(int) + 1
    cells = np.zeros(at.max(0) + 2, bool)
    cells[tuple(at.T)] = True
    labels, count = ndimage.label(cells, structure=np.ones((3, 3, 3)))
    return labels[tuple(at.T)], count


def measure(u, v, white, black, texel):
    """One arm of a cross, which runs along +u from the cross's middle: where its black ends, where its white ends,
    the black's half width and the white's width beside it. The arm from three tenths to eight tenths of its
    length is clear of the other arms' white and of its own end."""
    reach = np.percentile(u[white], 99.5)
    along = (u > 0.3 * reach) & (u < 0.8 * reach)
    if (black & along).sum() <= FEW or (white & along).sum() <= FEW:
        return None
    half = np.percentile(np.abs(v[black & along]), 99) + 0.5 * texel
    border = np.percentile(np.abs(v[white & along]), 99) + 0.5 * texel - half
    # the black's end, by the texels down the arm's middle at each step along it. Under the black arm lies the
    # white, a layer of its own, so a step there holds as many black texels as white; past the black's end it holds
    # only white, or, once this has run, only black: then the black ends where the white does.
    core = (np.abs(v) < 0.5 * half) & (u > 0.3 * reach) & (white | black)
    step = np.floor(u[core] / texel).astype(int)
    first = step.min()
    dark = np.bincount(step[black[core]] - first, minlength=step.max() - first + 1)
    pale = np.bincount(step[white[core]] - first, minlength=step.max() - first + 1)
    black_to = np.nonzero(dark > 0.3 * (dark + pale))[0]
    if not len(black_to):
        return None
    white_to = np.percentile(u[white & (u > 0.8 * reach)], 99.5) + 0.5 * texel
    return (first + black_to[-1] + 1) * texel, white_to, half, border


def open_ends(image, pos, side, source, name):
    """Paints the white across the end of each cross's arms black. The crosses found and the texels painted."""
    value = image.mean(-1)
    # a cross is found and measured by the texels on faces. The atlas's bleed about a chart is painted with the
    # chart, where it is white about white: the empty atlas is smeared white beside charts of fabric too.
    rows, cols = np.indices(side.shape)
    on = (side != 0) & (source[0] == rows) & (source[1] == cols)
    bleed = (side != 0) & ~on & (value > WHITE) & (value[source[0], source[1]] > WHITE)
    white = on & (value > WHITE)
    if not white.any():
        return 0, 0
    label, count = markings(pos, white)
    where = np.nonzero(white)
    found = painted = 0
    for k in range(1, count + 1):
        mine = label == k
        rows, cols = where[0][mine], where[1][mine]
        # the plane it is painted in: across the axis that most of its texels' faces face
        facing = np.bincount(np.abs(side[rows, cols]), minlength=4).argmax() - 1
        sign = 1 if (side[rows, cols] > 0).mean() > 0.5 else -1
        a, b = [i for i in (X, UP, ACROSS) if i != facing]
        p = pos[rows, cols]
        low, high = np.percentile(p, 0.5, axis=0), np.percentile(p, 99.5, axis=0)
        if min(high[a] - low[a], high[b] - low[b]) < SMALL:
            continue                                    # a stencil
        middle = (low + high) / 2
        # every texel about it that faces as it does. A cross is three layers a few millimetres apart, each with
        # texels of its own: the fabric, the white, all of it white, and the black over it. In its plane they are one.
        reach = (high - low) / 2
        depth = max(high[facing] - low[facing], 0.1)
        near = ((on | bleed) & (side == sign * (facing + 1))
                & (np.abs(pos[..., a] - middle[a]) < 1.1 * reach[a])
                & (np.abs(pos[..., b] - middle[b]) < 1.1 * reach[b])
                & (np.abs(pos[..., facing] - middle[facing]) < depth))
        rr, cc = np.nonzero(near)
        u, v = pos[rr, cc, a] - middle[a], pos[rr, cc, b] - middle[b]
        tone = value[rr, cc]
        measured = on[rr, cc]
        is_white, is_black = measured & (tone > WHITE), measured & (tone < BLACK)
        # a cross has black over the white at its middle; the IV and the stencils have none
        heart = (np.abs(u) < 0.08 * reach[a]) & (np.abs(v) < 0.08 * reach[b])
        if (is_white & heart).sum() <= FEW or (is_black & heart).sum() < 0.5 * (is_white & heart).sum():
            continue
        # a texel's size on the model, from the white ones that cover the middle
        texel = np.sqrt(0.16 * reach[a] * 0.16 * reach[b] / (is_white & heart).sum())
        black = np.median(image[rr, cc][is_black & heart], axis=0)
        alpha = np.zeros(len(rr))
        arms, strays = [], 0
        for s, t in ((u, v), (-u, v), (v, u), (-v, u)):         # its four arms: each along +s, across t
            arm = measure(s, t, is_white, is_black, texel)
            if arm is None:
                continue
            black_to, white_to, half, border = arm
            arms.append(arm)
            cap = is_white & (s > black_to + texel) & (np.abs(t) < half - texel)
            if cap.sum() <= FEW:
                strays += int(cap.sum())
                continue                                # open already
            # the cap, from a little under the old black's end; its sides soft by a texel, as a painted edge is
            cover = np.clip((half - np.abs(t)) / texel + 0.5, 0, 1) * (s > black_to - SOFT * texel)
            alpha = np.maximum(alpha, cover)
        if len(arms) < 4:
            continue
        found += 1
        alpha[tone < 0.5 * (WHITE + BLACK)] = 0         # the fabric under it, and what is dark already, are left
        n = int((alpha > 0).sum())
        painted += n
        image[rr, cc] = image[rr, cc] * (1 - alpha[:, None]) + black * alpha[:, None]
        black_to, white_to, half, border = np.median(arms, axis=0)
        print('  %s: a cross at x %.2f, up %.2f, across %.2f, facing %s%s: its black %.3f m long from the middle, '
              'its white %.3f, the arm %.3f half wide, the white %.3f wide; %d texels painted%s'
              % (name, middle[X], middle[UP], middle[ACROSS], '+' if sign > 0 else '-', ('x', 'up', 'across')[facing],
                 black_to, white_to, half, border, n, ', %d stray white texels left' % strays if strays else ''))
    return found, painted


def main():
    paths = sorted(glob.glob(os.path.join(MODEL, '*.obj')))
    for skin, needed in SKINS.items():
        file = os.path.join(CLEAN, skin + '.jpg')
        image = np.array(Image.open(file).convert('RGB')).astype(float)
        if image.shape[0] != image.shape[1]:
            sys.exit('crosses.py: %s is not square' % file)
        faces = [f for path in paths for f in faces_of(path, skin)]
        if not faces:
            sys.exit('crosses.py: no face of the model wears %s' % skin)
        pos, side, source = places(image.shape[0], faces)
        found, painted = open_ends(image, pos, side, source, skin)
        if needed and not found:
            sys.exit('crosses.py: found no cross in %s, which should have them' % file)
        if painted:
            out = Image.fromarray(np.clip(image, 0, 255).round().astype(np.uint8))
            for folder in (CLEAN, SHIPPED):
                am.save_jpeg(out, os.path.join(folder, skin + '.jpg'))
        print('%s: %s, %d texels painted' % (skin, '%d crosses' % found if found else 'no cross', painted))


if __name__ == '__main__':
    main()
