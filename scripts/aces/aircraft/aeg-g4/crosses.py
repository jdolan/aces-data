#!/usr/bin/env python3
"""
Opens the ends of the AEG G.IV's crosses, in its clean skins. The source borders each arm of a cross in white all
round, across its end too; the survivor's white runs along the arms' sides only, and the black arm runs out to the
end, flush with the ends of the white strips (Ottawa, AEG_G.IV_574_at_Canada_Aviation_and_Space_Museum_June_2025_
p1.jpg, AEG_GIV_57418_2011-10-08_Andre_Gerwing_Collection_ID_000008.jpg). The white across each end turns black.

    crosses.py

Run it after night.py and before acsurfaces.py build. A cross is found on the model, not in the skin: a wing's cross
lies over the aileron's hinge, in charts that the atlas turns and parts, so each texel is given its place on the
model, and a cross is measured in the plane that it is painted in. A cross is a white one with a black one laid over
it, each with texels of its own: the white's are painted black wherever they lie within the black arms' width, out
past its ends and under it too, where the black has gaps that showed white. Run again it finds no such white and
writes nothing. Run with Python's -I; needs numpy, scipy and Pillow.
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
PAD = 3                     # texels about a face that take its edge's place: the game draws the edge from them
CELL = 0.05                 # metres: a marking's texels nearer than this are of one marking
SMALL = 0.3                 # metres: no cross is smaller across than this
DEEP = 2.0                  # texels: white this far within an arm's edge is surely within the arm
FABRIC = 28.0               # a texel brighter than this, within an arm, is white or fabric still to be painted
FEW = 12                    # white texels within an arm that are a JPEG's strays, not paint to be done


def places(size, faces):
    """Each texel's place on the model, the axis that its face most faces, signed (1 to 3, 0 where there is no
    face), how far it is from that face in texels, 0 if it is on it, and which face that is, from the faces' corners
    and texture coordinates. A texel that is on no face is given the nearest point of the nearest face within PAD.
    The crosses' ends are fans of faces under a texel wide: no texel's middle is on one, yet the game draws each
    from the texels about it, so those are its texels."""
    pos = np.zeros((size, size, 3))
    side = np.zeros((size, size), np.int8)
    far = np.full((size, size), np.inf)
    owner = np.full((size, size), -1, np.int32)
    for index, (p, uv) in enumerate(faces):
        n = np.cross(p[1] - p[0], p[2] - p[0])
        axis = int(np.argmax(np.abs(n)))
        facing = (axis + 1) * (1 if n[axis] >= 0 else -1)
        for k in range(1, len(p) - 1):
            t, q = uv[[0, k, k + 1]], p[[0, k, k + 1]]
            x, y = t[:, 0] * size - 0.5, (1 - t[:, 1]) * size - 0.5
            gx, gy = np.meshgrid(
                np.arange(max(int(np.floor(x.min())) - PAD, 0), min(int(np.ceil(x.max())) + PAD, size - 1) + 1),
                np.arange(max(int(np.floor(y.min())) - PAD, 0), min(int(np.ceil(y.max())) + PAD, size - 1) + 1))
            if not gx.size:
                continue
            gx, gy = gx.ravel(), gy.ravel()
            # each texel's weights of the three corners: its own if it is on the face, else those of the nearest
            # point of the face's edges
            weights = np.zeros((gx.size, 3))
            away = np.full(gx.size, np.inf)
            det = (y[1] - y[2]) * (x[0] - x[2]) + (x[2] - x[1]) * (y[0] - y[2])
            if abs(det) > 1e-9:
                a = ((y[1] - y[2]) * (gx - x[2]) + (x[2] - x[1]) * (gy - y[2])) / det
                b = ((y[2] - y[0]) * (gx - x[2]) + (x[0] - x[2]) * (gy - y[2])) / det
                inside = (a >= -0.01) & (b >= -0.01) & (a + b <= 1.01)
                weights[inside] = np.stack((a, b, 1 - a - b), 1)[inside]
                away[inside] = 0
            for i, j in ((0, 1), (1, 2), (2, 0)):
                ex, ey = x[j] - x[i], y[j] - y[i]
                w = np.clip(((gx - x[i]) * ex + (gy - y[i]) * ey) / max(ex * ex + ey * ey, 1e-12), 0, 1)
                d = np.hypot(gx - x[i] - w * ex, gy - y[i] - w * ey)
                nearer = d < away
                weights[nearer] = 0
                weights[nearer, i], weights[nearer, j] = 1 - w[nearer], w[nearer]
                away[nearer] = d[nearer]
            take = (away < far[gy, gx]) & (away <= PAD)
            gx, gy = gx[take], gy[take]
            pos[gy, gx] = weights[take] @ q
            side[gy, gx], far[gy, gx], owner[gy, gx] = facing, away[take], index
    return pos, side, far, owner


def markings(pos, marks):
    """Marked texels as markings: those whose places on the model touch. A label for each texel, from 1."""
    at = np.floor((pos[marks] - pos[marks].min(0)) / CELL).astype(int) + 1
    cells = np.zeros(at.max(0) + 2, bool)
    cells[tuple(at.T)] = True
    labels, count = ndimage.label(cells, structure=np.ones((3, 3, 3)))
    return labels[tuple(at.T)], count


def measure(u, v, white, black, texel):
    """One arm of a cross, which runs along +u from the cross's middle: where its black ends, where its white ends,
    the black's two edges across it and the white's width beside it. The arm from three tenths to eight tenths of
    its length is clear of the other arms' white and of its own end. The edges are measured each for itself: the
    fuselage's crosses turn onto its deck and its belly, so the middle of what shows is not the black's middle."""
    reach = np.percentile(u[white], 99.5)
    along = (u > 0.3 * reach) & (u < 0.8 * reach)
    if (black & along).sum() <= FEW or (white & along).sum() <= FEW:
        return None
    low, high = np.percentile(v[black & along], (1, 99)) + (-0.5 * texel, 0.5 * texel)
    pale = np.percentile(v[white & along], (1, 99)) + (-0.5 * texel, 0.5 * texel)
    border = ((pale[1] - pale[0]) - (high - low)) / 2
    # the black's end, by the texels down the arm's middle at each step along it. Under the black arm lies the
    # white, a layer of its own, so a step there holds as many black texels as white; past the black's end it holds
    # only white, or, once this has run, only black: then the black ends where the white does.
    core = (np.abs(v - (low + high) / 2) < 0.25 * (high - low)) & (u > 0.3 * reach) & (white | black)
    step = np.floor(u[core] / texel).astype(int)
    first = step.min()
    dark = np.bincount(step[black[core]] - first, minlength=step.max() - first + 1)
    pale = np.bincount(step[white[core]] - first, minlength=step.max() - first + 1)
    black_to = np.nonzero(dark > 0.3 * (dark + pale))[0]
    if not len(black_to):
        return None
    white_to = np.percentile(u[white & (u > 0.8 * reach)], 99.5) + 0.5 * texel
    return (first + black_to[-1] + 1) * texel, white_to, low, high, border


def open_ends(image, pos, side, far, owner, faces, name):
    """Paints the white of each cross black wherever it lies within the black arms' width: across their ends, and
    under them, where it shows through the gaps that the black has. The crosses found and the texels painted."""
    value = image.mean(-1)
    # a cross is found and measured by the texels on faces. The texels about a face are painted with it where they
    # are white and the face is of a marking, white or black at its middle: the empty atlas is smeared white beside
    # the fabric's faces too, and those are left.
    size = side.shape[0]
    at = np.array([uv.mean(0) for _, uv in faces])
    tone = value[np.clip(((1 - at[:, 1]) * size).astype(int), 0, size - 1),
                 np.clip((at[:, 0] * size).astype(int), 0, size - 1)]
    marked = (tone > WHITE) | (tone < BLACK)
    on = far == 0
    bleed = (side != 0) & ~on & (value > WHITE) & marked[owner]
    # a marking's texels, white and black: once a cross's white is painted, only its black joins its four corners
    marks = on & ((value > WHITE) | (value < BLACK))
    if not (on & (value > WHITE)).any():
        return 0, 0
    label, count = markings(pos, marks)
    where = np.nonzero(marks)
    found = painted = 0
    for k in range(1, count + 1):
        mine = (label == k) & (value[where] > WHITE)
        if mine.sum() <= FEW:
            continue                                    # black alone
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
        # every texel about it, but those that face the other way, the wing's other surface. A cross is three layers a
        # few millimetres apart, each with texels of its own: the fabric, the white, all of it white, and the black
        # over it. In its plane they are one. Its ends turn with the fuselage onto the deck and the belly, on faces
        # that face up, down and along as much as aside: they are of it all the same.
        reach = (high - low) / 2
        depth = max(high[facing] - low[facing], 0.1)
        near = ((on | bleed) & (side != -sign * (facing + 1))
                & (np.abs(pos[..., a] - middle[a]) < 1.1 * reach[a])
                & (np.abs(pos[..., b] - middle[b]) < 1.1 * reach[b])
                & (np.abs(pos[..., facing] - middle[facing]) < depth))
        rr, cc = np.nonzero(near)
        u, v = pos[rr, cc, a] - middle[a], pos[rr, cc, b] - middle[b]
        tone = value[rr, cc]
        measured = on[rr, cc]
        is_white, is_black = measured & (tone > WHITE), measured & (tone < BLACK)
        # a cross has black at its middle, one layer of the three or, once painted, two; the IV and the stencils none
        heart = measured & (np.abs(u) < 0.08 * reach[a]) & (np.abs(v) < 0.08 * reach[b])
        if heart.sum() <= FEW or (is_black & heart).sum() < 0.25 * heart.sum():
            continue
        # a texel's size on the model, from those of the three layers that cover the middle
        texel = np.sqrt(3 * 0.16 * reach[a] * 0.16 * reach[b] / heart.sum())
        black = np.median(image[rr, cc][is_black & heart], axis=0)
        alpha = np.zeros(len(rr))
        deep = np.zeros(len(rr), bool)
        inside = np.zeros(len(rr), bool)                # within an arm's length, to where its white ends
        arms = []
        for s, t in ((u, v), (-u, v), (v, u), (-v, u)):         # its four arms: each along +s, across t
            arm = measure(s, t, is_white, is_black, texel)
            if arm is None:
                continue
            arms.append(arm)
            # the arm's width, from the middle out past the white's end; its sides soft by a texel, as a painted edge is
            within = np.minimum(t - arm[2], arm[3] - t)         # how far within the black's edges
            alpha = np.maximum(alpha, np.clip(within / texel + 0.5, 0, 1) * (s > 0))
            deep |= (within > DEEP * texel) & (s > 0)
            inside |= (s > 0) & (s < arm[1] - 0.5 * texel)
        if len(arms) < 4:
            continue
        found += 1
        # The black is left. The fabric between the arms' edges is painted too: where the black layer and the white
        # have a hole (a wing's cross lies over the aileron's hinge), the fabric under shows as a dark slit.
        alpha[tone <= BLACK] = 0
        alpha[(tone <= WHITE) & ~inside] = 0            # not past the arms' ends, where it is the wing's own
        # white well within an arm is paint to be done. Its edge is not: it is soft once painted, and the width
        # measured moves by a part of a texel from one run to the next, which would paint the edge again each time.
        strays = int((measured & deep & (tone > FABRIC)).sum())      # a JPEG's ringing is darker than any fabric
        if strays <= FEW:
            alpha[:] = 0                                # painted already: a JPEG's stray texels at the most
        n = int((alpha > 0).sum())
        painted += n
        image[rr, cc] = image[rr, cc] * (1 - alpha[:, None]) + black * alpha[:, None]
        black_to, white_to, low, high, border = np.median(arms, axis=0)
        print('  %s: a cross at x %.2f, up %.2f, across %.2f, facing %s%s: its black %.3f m long from the middle, '
              'its white %.3f, the arm %.3f half wide, the white %.3f wide; %d texels painted%s'
              % (name, middle[X], middle[UP], middle[ACROSS], '+' if sign > 0 else '-', ('x', 'up', 'across')[facing],
                 black_to, white_to, (high - low) / 2, border, n, ', %d stray white texels left' % strays if strays and not n else ''))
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
        pos, side, far, owner = places(image.shape[0], faces)
        found, painted = open_ends(image, pos, side, far, owner, faces, skin)
        if needed and not found:
            sys.exit('crosses.py: found no cross in %s, which should have them' % file)
        if painted:
            out = Image.fromarray(np.clip(image, 0, 255).round().astype(np.uint8))
            for folder in (CLEAN, SHIPPED):
                am.save_jpeg(out, os.path.join(folder, skin + '.jpg'))
        print('%s: %s, %d texels painted' % (skin, '%d crosses' % found if found else 'no cross', painted))


if __name__ == '__main__':
    main()
