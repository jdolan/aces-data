#!/usr/bin/env python3
"""
Paints the Bristol Scout's aluminium panels afresh in its fuselage's clean skin: the decking, the sides from the cowl
back past the cockpit and the belly's forward panel. The source drew them a pale grey, clouded and stained all over,
which the game's sun turned to plaster; the replica 1264 and the RAF Museum's A1742 (photos/bristol-scout) show plain
satin aluminium, with its seams, rivets and hatches. Each grey texel takes the cowl's colour (finishes.py) and keeps
only the fine lines of what the source drew there: the seams, the rivets, the hatch and the holes.

It darkens the Le Rhone's pale metal too: the source drew its crankcase and pushrods a light grey, which the sun
turned white; an engine's steel is far darker than that, so each pale grey texel of its sheet is brought down, and
its dark fins, its copper pipes and its stains are left.

    panels.py [OUT]

OUT defaults to build/aircraft/bristol-scout.work/Bristol1.png, which surfaces/bristol-scout.py names as the skin's
diffuse; Lerhone-9C.png and BScoutCp.png, the cockpit's, whose red wood it makes pale, are written beside it. Run with Python's -I, before acsurfaces.py; needs numpy, scipy and Pillow, and the sources (ACES_SOURCES).
"""
import os, sys
import numpy as np
from PIL import Image
from scipy import ndimage

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.normpath(os.path.join(HERE, '..', '..', '..', '..'))
UP = os.path.join(os.path.expanduser(os.environ.get('ACES_SOURCES', '~/Coding/aces-sources')), 'bristol-scout', 'up')
OUT = os.path.join(os.environ.get('ACES_OUT', os.path.join(ROOT, 'build', 'aircraft')), 'bristol-scout.work',
                   'Bristol1.png')
# The panels' aluminium: pale enough that acdetail.py classes it bare aluminium and not paint (which it chips to
# a paler metal), and as light in the sun, under the skin's finish, as the cowl is under its own.
METAL = (96.0, 98.0, 99.0)         # as dark as the cowl's tile (92,94,95), which stands beside it
# the windows that hold panels, in texels of the 2048 skin, and the least texels of a piece in each: the decking, the
# two sides with the strips at their noses, the rear decking's front and the strip beside the belly; and the belly's
# panel, which is whole
WINDOWS = ((13, 13, 640, 220, 20000), (5, 290, 1880, 592, 4000), (150, 548, 2045, 850, 4000),
           (790, 10, 900, 262, 4000), (1970, 970, 2045, 1170, 2000))
BELLY = (1405, 935, 1930, 1190)


def mask(im):
    """The panels' texels: the large grey pieces in each window, and the belly's panel whole."""
    hi, lo = im.max(-1), im.min(-1)
    lum = im @ np.array([0.2126, 0.7152, 0.0722], np.float32)
    grey = ((hi - lo) / np.maximum(hi, 1e-3) < 0.10) & (lum > 0.25) & (lum < 0.9)
    grey = ndimage.binary_closing(ndimage.binary_opening(grey, iterations=2), iterations=6)
    out = np.zeros(grey.shape, bool)
    for x0, y0, x1, y1, least in WINDOWS:
        lab, n = ndimage.label(grey[y0:y1, x0:x1])
        big = [k for k in range(1, n + 1) if (lab == k).sum() > least]
        out[y0:y1, x0:x1] |= ndimage.binary_fill_holes(np.isin(lab, big))
    x0, y0, x1, y1 = BELLY
    out[y0:y1, x0:x1] = True
    return out


LATE = os.path.join(os.path.dirname(UP), 'dl', 'Bristol-Scout', 'Models', 'Liveries', 'Bristol1_late.png')


def main():
    out = sys.argv[1] if len(sys.argv) > 1 else OUT
    im = np.asarray(Image.open(os.path.join(UP, 'Bristol1.png')).convert('RGB'), np.float32) / 255
    assert im.shape[0] == 2048, 'the skin is 2048 texels square'
    panel = mask(im)
    paint(linen(im), panel, out)
    wings = np.asarray(Image.open(os.path.join(UP, 'Bristol2.png')).convert('RGB'), np.float32) / 255
    Image.fromarray((np.clip(linen(wings), 0, 1) * 255 + 0.5).astype(np.uint8)).save(
        os.path.join(os.path.dirname(out), 'Bristol2.png'))
    # the khaki livery's fuselage, whose panels are where the default's are (liveries/bristol-scout.py)
    late = np.asarray(Image.open(LATE).convert('RGB').resize((2048, 2048), Image.LANCZOS), np.float32) / 255
    paint(late, panel, os.path.join(os.path.dirname(out), 'Bristol1_late.png'))
    engine(os.path.join(os.path.dirname(out), 'Lerhone-9C.png'))
    cockpit(os.path.join(os.path.dirname(out), 'BScoutCp.png'))


LINEN = np.array((226.0, 216.0, 186.0), np.float32) / 255     # clear doped linen: a pale cream (1264-unionflag-2015.jpg)


def linen(im):
    """The skin with its linen cleaned: the source painted yellow-brown clouds, stains and a pepper of specks into
    the dope, which read as mould under the wings and on the tailplane, where 1264's and A1742's linen is even. The
    linen's texels (cream: red over green over blue, neither grey nor strongly coloured) take one pale cream; their
    broad light and dark is kept at a third, their fine light (the rib tapes) whole and their fine dark at a third."""
    from scipy import ndimage
    r, g, b = im[..., 0], im[..., 1], im[..., 2]
    top = np.maximum(im.max(-1), 1e-3)
    sat = (top - im.min(-1)) / top
    lum = im.mean(-1)
    is_linen = (r >= g - 0.01) & (g >= b - 0.01) & (sat > 0.07) & (sat < 0.62) & (lum > 0.33) & (r - b < 0.5)
    is_linen = ndimage.binary_opening(is_linen, iterations=2)
    w = ndimage.gaussian_filter(is_linen.astype(np.float32), 1.0)
    if is_linen.sum() < 1000:
        return im
    weight = ndimage.gaussian_filter(is_linen.astype(np.float32), 10) + 1e-4
    broad = ndimage.gaussian_filter(lum * is_linen, 10) / weight
    mid = np.median(lum[is_linen])
    fine = lum - broad
    fine = np.where(fine < 0, 0.35 * fine, fine)
    new = (mid + 0.33 * (broad - mid) + fine)[..., None] * (LINEN / LINEN.mean()) * (LINEN.mean() / mid)
    print('linen: %.0f%% of the texels cleaned' % (100 * is_linen.mean()))
    return im * (1 - w[..., None]) + new * w[..., None]


def cockpit(out):
    """The cockpit's wood, which the source drew a red mahogany that the sun turned orange: pale varnished wood, as
    1264's board and decking are (1264-panel-2014.jpg). Its grain and shading are kept; the wicker seat, the leather
    and the metal are left."""
    im = np.asarray(Image.open(os.path.join(UP, 'BScoutCp.png')).convert('RGB'), np.float32) / 255
    lum = im @ np.array([0.2126, 0.7152, 0.0722], np.float32)
    ratio = im[..., 1] / np.maximum(im[..., 0], 1e-3)               # green to red: 0.4 on the mahogany, 0.7 on wicker
    red = np.clip((0.62 - ratio) / 0.12, 0, 1) * np.clip((im[..., 0] - 0.12) / 0.1, 0, 1)
    red = red * red * (3 - 2 * red)
    pale = np.array((150.0, 118.0, 78.0), np.float32) / 255 * (np.clip(lum / 0.28, 0.15, 1.6) ** 0.8)[..., None]
    new = im * (1 - red[..., None]) + pale * red[..., None]
    Image.fromarray((np.clip(new, 0, 1) * 255 + 0.5).astype(np.uint8)).save(out)
    print('the cockpit: %.0f%% of its texels to pale wood' % (100 * (red > 0.5).mean()))


def paint(im, panel, out):
    lum = im @ np.array([0.2126, 0.7152, 0.0722], np.float32)
    # the fine lines: what is darker or paler than its surroundings, 5 texels about, by more than the clouding is
    fine = lum - ndimage.gaussian_filter(lum, 5)
    fine = np.sign(fine) * np.clip(np.abs(fine) - 0.05, 0, None)
    # the holes, which the source draws black
    hole = ndimage.gaussian_filter((lum < 0.16).astype(np.float32), 1.0)
    rng = np.random.default_rng(1915)
    broad = ndimage.gaussian_filter(rng.standard_normal(lum.shape), 70)
    broad /= np.abs(broad).max()
    x0, y0, x1, y1 = BELLY
    fine[y0:y1, x0:x1] = 0                      # the belly's oil runs are acdetail.py's to lay, not hard black drips
    tone = np.clip(1 + 0.03 * broad + 2.2 * fine, 0.35, 1.5) * (1 - 0.8 * hole)
    metal = np.array(METAL, np.float32) / 255 * tone[..., None]
    edge = ndimage.gaussian_filter(panel.astype(np.float32), 0.8)[..., None]
    new = im * (1 - edge) + metal * edge
    os.makedirs(os.path.dirname(out), exist_ok=True)
    Image.fromarray((np.clip(new, 0, 1) * 255 + 0.5).astype(np.uint8)).save(out)
    print('%s: %d texels of aluminium' % (os.path.basename(out), panel.sum()))


def engine(out):
    im = np.asarray(Image.open(os.path.join(UP, 'Lerhone-9C.png')).convert('RGB'), np.float32) / 255
    hi, lo = im.max(-1), im.min(-1)
    lum = im @ np.array([0.2126, 0.7152, 0.0722], np.float32)
    grey = np.clip(1 - (hi - lo) / np.maximum(hi, 1e-3) / 0.25, 0, 1)       # 1 where a texel has no colour
    pale = np.clip((lum - 0.25) / 0.35, 0, 1)
    pale = pale * pale * (3 - 2 * pale)
    gain = 1 - 0.7 * pale * grey
    Image.fromarray((np.clip(im * gain[..., None], 0, 1) * 255 + 0.5).astype(np.uint8)).save(out)
    print('the engine: %.0f%% of its texels darkened' % (100 * (gain < 0.9).mean()))


if __name__ == '__main__':
    main()
