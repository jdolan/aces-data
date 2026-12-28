#!/usr/bin/env python3
"""
Cuts the Caudrons' plain linen, `cover`, from the skin that it lies beside, once `acdetail.py build` has weathered
that skin:

    cover.py [caudron-g3 | caudron-g4]

finishes.py moves the nacelle's stretched linen onto a plain linen of its own, which it writes in cream.py's cream.
The skin beside it is that cream weathered, darker and greener, with the weave's relief and a shine of its own, and
the nacelle read as two cloths, the join between them plain to see. The fabric is one cloth from the cowl to the
tail: so the plain linen is a tile of the built skin, half a metre of it as the plain linen is mapped, cut where the
skin beside it is at its most even, with its normal map and its specular map, and it takes the skin's finish. Its
broad shades are levelled to the middle colour of the skin in the faces that touch it, which no streak of oil or
shadow moves far, so that the tile repeats without a pattern.

Run with Python's -I, last: it is rebuild.sh's to run, after the skin is built. Run it again and nothing moves.
"""
import glob, os, re, sys
import numpy as np
from PIL import Image
from scipy import ndimage

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import finishes

SAMPLES = 40000         # how many places the skin is looked at, shared among its faces by their size
SIDE = 512              # the tile's size, in texels
NEAR = 30.0             # a texel is linen like its neighbours if its colour is within this of the middle colour


def beside(path, skin, cover):
    """The skin's faces that touch a face of the cover, in one OBJ: each as its corners' places and their texture
    coordinates."""
    v, vt, faces, material = [], [], [], None
    for line in open(path):
        if line.startswith('v '):
            v.append([float(a) for a in line.split()[1:4]])
        elif line.startswith('vt '):
            vt.append([float(a) for a in line.split()[1:3]])
        elif line.startswith('usemtl '):
            material = line.split()[1]
        elif line.startswith('f ') and material in (skin, cover):
            corners = [c.split('/') for c in line.split()[1:]]
            faces.append((material, [int(c[0]) - 1 for c in corners], [int(c[1]) - 1 for c in corners]))
    v, vt = np.array(v), np.array(vt)
    edge = {tuple(np.round(v[i], 4)) for material, at, _ in faces if material == cover for i in at}
    found = []
    for material, at, uv in faces:
        if material == skin and any(tuple(np.round(v[i], 4)) in edge for i in at):
            for k in range(1, len(at) - 1):                         # as triangles
                found.append((v[[at[0], at[k], at[k + 1]]], vt[[uv[0], uv[k], uv[k + 1]]]))
    return found


def even(picture, colour, side, found):
    """Where to cut the tile: the square of the skin's picture, `side` texels across and about one of the faces
    beside the plain linen, that is most nearly all linen of the middle colour, and the most even of those."""
    like = (np.abs(picture - colour).max(axis=2) < NEAR).astype(float)
    share = ndimage.uniform_filter(like, side, mode='constant')
    grey = ndimage.gaussian_filter(picture.mean(axis=2), side / 8.0)
    spread = np.sqrt(np.maximum(ndimage.uniform_filter(grey * grey, side) - ndimage.uniform_filter(grey, side) ** 2, 0))
    high, wide = picture.shape[:2]
    best = None
    for _, uv in found:
        x = int(np.clip(uv[:, 0].mean() % 1 * wide, side // 2, wide - side + side // 2 - 1))
        y = int(np.clip((1 - uv[:, 1].mean() % 1) * high, side // 2, high - side + side // 2 - 1))
        score = (round(share[y, x], 2), -spread[y, x])
        if best is None or score > best[0]:
            best = (score, x - side // 2, y - side // 2)
    return best[1], best[2], best[0][0]


def tile(cut, level=None):
    """The cut made to repeat: its broad shades taken out, to its mean or to `level`, and its edges folded into
    its middle, so that the left edge meets the right and the top the bottom."""
    cut = cut.astype(float)
    broad = np.dstack([ndimage.gaussian_filter(cut[:, :, k], len(cut) / 6.0, mode='reflect') for k in range(cut.shape[2])])
    mean = cut.reshape(-1, cut.shape[2]).mean(axis=0) if level is None else np.asarray(level, float)
    cut = cut - broad + mean
    n = len(cut)
    ramp = np.clip(1.5 - np.abs(np.arange(n) - (n - 1) / 2) / (n / 4.0), 0, 1)      # 1 in the middle half, 0 at the edges
    weight = np.minimum(ramp[:, None], ramp[None, :])[..., None]
    turned = np.roll(cut, (n // 2, n // 2), axis=(0, 1))
    return cut * weight + turned * (1 - weight)


def main():
    name = sys.argv[1] if len(sys.argv) > 1 else 'caudron-g3'
    folder = os.path.join(finishes.SCRIPTS, '..', '..', 'target', 'aces', 'models', 'aircraft', name)
    skin, cover = 'aircraft/%s/texture' % name, 'aircraft/%s/cover' % name
    found = [face for path in sorted(glob.glob(os.path.join(folder, '*.obj'))) for face in beside(path, skin, cover)]
    if not found:
        print('%s: no skin beside the plain linen, which is left as it is' % name)
        return
    picture = np.asarray(Image.open(os.path.join(folder, 'texture.jpg')).convert('RGB')).astype(float)
    size = np.array([np.linalg.norm(np.cross(p[1] - p[0], p[2] - p[0])) / 2 for p, _ in found])
    share = np.maximum(1, np.round(SAMPLES * size / size.sum())).astype(int)
    random = np.random.default_rng(1915)
    seen = []
    for (_, uv), count in zip(found, share):
        a, b = random.random(count), random.random(count)
        over = a + b > 1
        a[over], b[over] = 1 - a[over], 1 - b[over]
        at = uv[0] + a[:, None] * (uv[1] - uv[0]) + b[:, None] * (uv[2] - uv[0])
        x = (at[:, 0] % 1 * picture.shape[1]).astype(int) % picture.shape[1]
        y = ((1 - at[:, 1] % 1) * picture.shape[0]).astype(int) % picture.shape[0]
        seen.append(picture[y, x])
    colour = np.median(np.concatenate(seen), axis=0)
    # how many of the skin's texels cover a metre, in the faces beside the plain linen: the tile is finishes.TILE across
    paint = np.array([abs((uv[1] - uv[0])[0] * (uv[2] - uv[0])[1] - (uv[1] - uv[0])[1] * (uv[2] - uv[0])[0]) / 2
                      for _, uv in found]) * picture.shape[0] * picture.shape[1]
    fine = float(np.median(np.sqrt(paint[size > 1e-9] / size[size > 1e-9])))
    side = int(np.clip(round(finishes.TILE * fine), 64, min(picture.shape[:2]) // 2))
    x, y, linen = even(picture, colour, side, found)
    box = (x, y, x + side, y + side)
    grow = lambda image: np.asarray(image.crop(box).resize((SIDE, SIDE), Image.LANCZOS)).astype(float)
    save = lambda a, file: Image.fromarray(np.clip(a, 0, 255).round().astype(np.uint8)).save(os.path.join(folder, file), quality=92)
    save(tile(grow(Image.open(os.path.join(folder, 'texture.jpg')).convert('RGB')), colour), 'cover.jpg')
    normal = tile(grow(Image.open(os.path.join(folder, 'texture_norm.jpg')).convert('RGB')), (127.5, 127.5, 255.0)) / 127.5 - 1
    normal /= np.maximum(np.linalg.norm(normal, axis=2), 1e-6)[..., None]
    save((normal * 0.5 + 0.5) * 255, 'cover_norm.jpg')
    save(tile(grow(Image.open(os.path.join(folder, 'texture_spec.png')).convert('RGBA'))), 'cover_spec.png')
    # the skin's finish, for the plain linen
    finish = dict(re.findall(r'^\s*(roughness|hardness|specularity)\s+(\S+)', open(os.path.join(folder, 'texture.mat')).read(), re.M))
    open(os.path.join(folder, 'cover.mat'), 'w').write(
        '{\n\tdiffusemap %s\n%s\tnormalmap %s_norm\n\tspecularmap %s_spec\n}\n'
        % (cover, ''.join('\t%s %s\n' % (k, finish[k]) for k in ('roughness', 'hardness', 'specularity') if k in finish), cover, cover))
    print('%s: the plain linen is cut from the skin at (%d, %d), %d texels across (%.0f to the metre, %.0f%% linen there), '
          'about (%d, %d, %d), as the skin is in the %d faces beside it'
          % (name, x, y, side, fine, 100 * linen, *np.round(colour), len(found)))


if __name__ == '__main__':
    main()
