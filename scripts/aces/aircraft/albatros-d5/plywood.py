#!/usr/bin/env python3
"""The Albatros D.Va's plain machine: a varnished plywood fuselage, fin and tailplane, a clear-doped rudder and
elevator, and grey-green metal, with no pilot's markings.

    plywood.py [ACES_SOURCES]

It is painted from the package's own 'Gisi' livery, the author's plywood, at the archive's 1024 px. Two skins are
written to albatros-d5a/up/, which runup.sh then upscales:

- Albatros_DVa_fuselage_plywood.png: the bare airframe, with no cross, letter or stencil on it. The clean skin that the
  relief and the wear are made from, so that no livery shows another's markings through its paint.
- Albatros_DVa_fuselage_plain.png: the same with the weight table, which the liveries recipe paints on the default,
  and the Eisernes Kreuz on the fuselage and the rudder, by which it places the crosses that it draws.

The pilot's name, the serial and the crosses are painted out from the wood about them, with the figure of clean wood
laid back over them. The tailplane's black is painted as plywood, the fuselage's own, laid as panels.
Run with Python's -I. Every step is a function of the source alone: a rerun writes the same bytes.
"""
import os, sys
import numpy as np
import cv2
from PIL import Image
from scipy import ndimage

S = os.path.expanduser(sys.argv[1] if len(sys.argv) > 1 else os.environ.get('ACES_SOURCES', '~/Coding/aces-sources'))
SRC = os.path.join(S, 'albatros-d5a/x/Albatros_DVa/liveries/Gisi/objects/Albatros_DVa_fuselage.png')
OUT = os.path.join(S, 'albatros-d5a/up')

# Texels of the 1024 px skin: (x0, y0, x1, y1).
# The pilot's name and the cross on each side of the fuselage, and the serial on each side of the fin.
LETTERS = [(586, 40, 708, 128), (533, 200, 660, 286), (527, 618, 632, 674), (676, 618, 772, 674)]
# The weight table stencilled on the right side: painted out of both skins (the plain one drew it torn-edged).
STENCIL = [(517, 76, 590, 135)]
# The crosses: the fuselage's two, then the rudder's two.
FUSELAGE_CROSSES = [(708, 40, 786, 122), (452, 200, 532, 286)]
RUDDER_CROSSES = [(384, 566, 510, 694), (788, 566, 916, 694)]
# The fin and rudder's two sides, and of each the part aft of the hinge: the rudder.
RUDDERS = [((330, 540, 650, 720), (330, 540, 525, 720)), ((650, 540, 970, 720), (774, 540, 970, 720))]
# The tailplane's two faces, above and below, whose black paint becomes plywood.
TAILPLANE = [(0, 240, 316, 524), (0, 526, 316, 812)]
# Clean plywood that the tailplane's is laid from: the fuselage's side, forward of the stencil.
CLEAN = (366, 47, 516, 83)
# Varnish: the source's pale birch, warmed and darkened to amber (the viewer's sun is strong). The surviving machines
# and the flying replicas are all amber to orange under a clear gloss: "Albatros D.Va (10437095424).jpg" (the
# Smithsonian's), "Albatros D.Va replica 'ZK-TGY' (20640168676).jpg" on Wikimedia Commons. Ours follows those two;
# the Australian War Memorial's is browner and more orange.
VARNISH = (0.80, 0.58, 0.33)
# The grey-green of the cowl, the spinner and the undercarriage, darkened: in the game's sun a mid grey reads white.
PANEL = 1500                    # texels of the source in the least of the metal's panels
SPILL = 8                       # texels of the source that the metal's paint is carried past its edge
METAL = (0.72, 0.74, 0.70)
# Clear-doped linen, the rudder's and the elevator's: the source's white, toward unbleached cloth.
LINEN = (0.86, 0.83, 0.74)


def luminance(rgb):
    return rgb @ np.array([0.2126, 0.7152, 0.0722], np.float32)


def box(rect, shape):
    m = np.zeros(shape, bool)
    m[rect[1]:rect[3], rect[0]:rect[2]] = True
    return m


def is_wood(rgb):
    mx, mn = rgb.max(-1), rgb.min(-1)
    return ((mx - mn) / np.maximum(mx, 1e-6) > 0.18) & (mx > 0.55) & (rgb[..., 0] > rgb[..., 2])


def figure(rgb, shape):
    """Clean wood's fine figure (what a blur of 3 texels leaves), tiled by mirroring over the whole skin."""
    x0, y0, x1, y1 = CLEAN
    c = rgb[y0:y1, x0:x1]
    hp = c - np.stack([ndimage.gaussian_filter(c[..., k], 3) for k in range(3)], -1)
    tile = np.concatenate([np.concatenate([hp, hp[:, ::-1]], 1), np.concatenate([hp[::-1], hp[::-1, ::-1]], 1)], 0)
    ry, rx = -(-shape[0] // tile.shape[0]), -(-shape[1] // tile.shape[1])
    return np.tile(tile, (ry, rx, 1))[:shape[0], :shape[1]]


def paint_out(rgb, mask):
    """The masked texels filled in from the wood (or the dope) about them, with the wood's figure laid back."""
    u8 = np.round(rgb * 255).astype(np.uint8)
    filled = cv2.inpaint(u8, mask.astype(np.uint8) * 255, 6, cv2.INPAINT_TELEA).astype(np.float32) / 255
    soft = ndimage.gaussian_filter(mask.astype(np.float32), 1.0)[..., None]
    grain = figure(rgb, mask.shape) * is_wood(filled)[..., None]
    return rgb * (1 - soft) + np.clip(filled + grain, 0, 1) * soft


def marks(rgb, rects, grow, on_wood=True):
    """The texels of the rectangles that are a marking's, grown a little: on wood, whatever is not wood (a letter,
    a cross and its white border); on the rudder, what is dark."""
    paint = ~is_wood(rgb) if on_wood else luminance(rgb) < 0.5
    m = np.zeros(paint.shape, bool)
    for r in rects:
        m |= box(r, paint.shape) & ndimage.binary_dilation(paint & box(r, paint.shape), iterations=grow)
    return m


def panels(rgb, shape):
    """Plywood for the tailplane: the fuselage's clean wood at twice its size, laid as panels 0.65 m by 1.35 m
    (the texel is about 9 mm), each a mirrored piece of it at a tone of its own, as the fuselage's panels differ."""
    x0, y0, x1, y1 = CLEAN
    c = np.asarray(Image.fromarray(np.round(rgb[y0:y1, x0:x1] * 255).astype(np.uint8)).resize(
        (2 * (x1 - x0), 2 * (y1 - y0)), Image.BICUBIC), np.float32) / 255
    ph, pw = c.shape[0], 150
    rng = np.random.RandomState(1917)
    out = np.zeros(shape + (3,), np.float32)
    for j in range(-(-shape[0] // ph)):
        off = (j % 2) * (pw // 2)
        for i in range(-1, -(-shape[1] // pw) + 1):
            k = rng.randint(0, c.shape[1] - pw)
            p = c[:, k:k + pw]
            if rng.rand() < 0.5:
                p = p[:, ::-1]
            if rng.rand() < 0.5:
                p = p[::-1]
            p = p * (0.98 + 0.04 * rng.rand())
            ya, xa = j * ph, i * pw + off
            ys, xs = slice(max(ya, 0), min(ya + ph, shape[0])), slice(max(xa, 0), min(xa + pw, shape[1]))
            if ys.stop > ys.start and xs.stop > xs.start:
                out[ys, xs] = p[ys.start - ya:ys.stop - ya, xs.start - xa:xs.stop - xa]
    return out


def paint_metal(img):
    """The grey-green metal, painted smooth: its soft dents and brown blots go, its rivets and panel lines stay, a
    little oil is laid over it, and its edge against the wood, which the source drew in stairs, is cut clean."""
    lum = luminance(img)
    sat = (img.max(-1) - img.min(-1)) / np.maximum(img.max(-1), 1e-6)
    metal = (sat < 0.16) & (img[..., 1] >= img[..., 2]) & (lum > 0.3) & (lum < 0.8)
    metal = ndimage.binary_opening(metal, iterations=1)
    if not metal.any():
        return img
    # the paint: one colour, with what of the source is finer than a dent
    weight = ndimage.gaussian_filter(metal.astype(np.float32), 5)
    local = ndimage.gaussian_filter(lum * metal, 5) / np.maximum(weight, 1e-3)
    fine = np.clip(lum / np.maximum(local, 1e-3), 0.94, 1.04)
    rng = np.random.default_rng(1917)
    oil = ndimage.gaussian_filter(rng.standard_normal(lum.shape).astype(np.float32), (9, 1.5))    # thin streaks
    oil = np.clip(oil / np.abs(oil).max(), -1, 0)                              # darker streaks only
    base = np.median(img[metal], axis=0) * np.array(METAL, np.float32)
    paint = base[None, None] * (fine * (1 + 0.04 * oil))[..., None]
    # the edge: the mask drawn four times as fine, smoothed and cut again, so that a stair becomes a line
    big = ndimage.zoom(metal.astype(np.float32), 4, order=1)
    big = (ndimage.gaussian_filter(big, 14) > 0.5).astype(np.float32)
    h, w = lum.shape
    cover = big.reshape(h, 4, w, 4).mean((1, 3))
    # under a moved edge, the wood beside it
    wood = ndimage.binary_erosion(is_wood(img), iterations=2)
    _, (iy, ix) = ndimage.distance_transform_edt(~wood, return_indices=True)
    beside = ndimage.binary_dilation(wood, iterations=6) & ndimage.binary_dilation(metal, iterations=6)
    under = np.where(beside[..., None], img[iy, ix], img)
    cover = np.where(beside, cover, metal.astype(np.float32))[..., None]
    out = under * (1 - cover) + paint * cover
    # The metal's faces reach a little past its paint, onto the sheet's pale ground: a ragged white edge at the
    # engine's opening. The paint is carried SPILL texels out over the ground (bluish, as neither wood nor linen is).
    ground = (img[..., 2] > img[..., 1]) & (img[..., 2] > img[..., 0]) & ~ndimage.binary_dilation(is_wood(img), iterations=2)
    parts, n = ndimage.label(metal)                 # the panels alone: the ground has specks that pass for metal
    sizes = ndimage.sum(metal, parts, range(1, n + 1))
    panel = np.isin(parts, np.flatnonzero(sizes > PANEL) + 1)
    spill = ndimage.binary_dilation(panel, iterations=SPILL) & ground & ~metal
    out[spill] = paint[spill]
    return out


def main():
    rgb = np.asarray(Image.open(SRC).convert('RGB'), np.float32) / 255
    shape = rgb.shape[:2]

    # The tailplane's black, and the stripe of wood between, as plywood panels.
    ply = panels(rgb, shape)
    for r in TAILPLANE:
        inside = box(r, shape)
        black = inside & (luminance(rgb) < 0.35)
        black = ndimage.binary_closing(black, iterations=3) | (inside & is_wood(rgb))
        black = ndimage.binary_dilation(black, iterations=2) & inside
        rgb[black] = ply[black]

    # The rudder, aft of its hinge, is clear-doped linen all over, and the fin before it wood: the source's white
    # field leaves a wedge of wood on the rudder. Its crosses are kept for the plain machine.
    source = rgb.copy()
    lum = luminance(rgb)
    for (x0, y0, x1, y1), aft in RUDDERS:
        lens = box((x0, y0, x1, y1), shape) & ~(rgb[..., 2] > rgb[..., 0] + 0.04)
        white = lens & ~is_wood(rgb) & (lum > 0.8)
        rudder = ndimage.binary_dilation(lens, iterations=2) & box((x0, y0, x1, y1), shape) & box(aft, shape)
        rgb[rudder] = np.median(rgb[white], axis=0)
    cross = marks(source, RUDDER_CROSSES, 2, on_wood=False)
    # The fin's wood is the fuselage's own panels, as the tailplane's is: the source's fin is darker and brushed.
    for lens, aft in RUDDERS:
        fin = box(lens, shape) & ~box(aft, shape)
        soft = ndimage.gaussian_filter((fin & is_wood(rgb)).astype(np.float32), 0.7)[..., None] * fin[..., None]
        rgb[:] = rgb * (1 - soft) + ply * soft

    bare = paint_out(paint_out(rgb, marks(rgb, LETTERS, 3)), marks(rgb, FUSELAGE_CROSSES, 3) | marks(rgb, STENCIL, 2))
    marked = paint_out(rgb, marks(rgb, LETTERS, 3) | marks(rgb, STENCIL, 2))
    marked[cross] = source[cross]

    for name, img in (('plywood', bare), ('plain', marked)):
        wood = ndimage.gaussian_filter(is_wood(img).astype(np.float32), 0.7)[..., None]
        img = img * (1 - wood) + img * np.array(VARNISH, np.float32) * wood
        img = paint_metal(img)
        cloth = np.zeros(shape, bool)
        for r in TAILPLANE + [lens for lens, aft in RUDDERS]:
            cloth |= box(r, shape)
        cloth &= (luminance(img) > 0.7) & (img.max(-1) - img.min(-1) < 0.1)
        cloth = ndimage.gaussian_filter(cloth.astype(np.float32), 0.7)[..., None]
        img = img * (1 - cloth) + img * np.array(LINEN, np.float32) * cloth
        path = os.path.join(OUT, 'Albatros_DVa_fuselage_%s.png' % name)
        Image.fromarray(np.round(np.clip(img, 0, 1) * 255).astype(np.uint8), 'RGB').save(path)
        print(path)


if __name__ == '__main__':
    main()
