#!/usr/bin/env python3
"""
The B.E.12's skins as acsurfaces.py takes them, from the upscales (upscale.sh):

- the wings', with the fin in the khaki of the wings' upper surfaces. The source paints the fin a yellow olive that
  no other part wears, so that it reads as a part of another aircraft: each texel keeps its own light and dark, and
  takes the wings' colour;
- both airframe skins, with their fabric evened (`even`). The source paints the linen in dark blotches a hand to a
  metre across, each rib as a bundle of three or four lines, and the fin in planks: in the game they read as dirt,
  corduroy and tartan, where the B.E.2s and the R.E.8 in the photographs (surfaces/raf-be12.py names them) wear an
  even khaki above and an even cream below, their ribs single and faint. A quarter of the paint's own light and
  dark is kept; markings, stencils and seams, which differ from the fabric about them by far more, are kept whole.
  The ribs are then the recipe's own, as relief;
- the cockpit's two, with their wood browner and a little darker. The source paints it a saturated orange, which the
  viewer's sun turns to the orange planks of a fruit crate: varnished spruce and ash are a honey brown.

    paint.py

Writes build/aircraft/raf-be12.paint/be12_fuse.png, be12_wings.png, cockpit_1.png and cockpit_2.png (or under
ACES_OUT), which surfaces/raf-be12.py names as those skins' diffuse. Run with Python's -I; needs numpy and Pillow, and the sources (ACES_SOURCES).
"""
import glob, importlib.util, os
import numpy as np
from PIL import Image
from scipy import ndimage

HERE = os.path.dirname(os.path.abspath(__file__))
spec = importlib.util.spec_from_file_location('acpainters', os.path.join(HERE, '..', '..', 'acpainters.py'))
painters = importlib.util.module_from_spec(spec)
spec.loader.exec_module(painters)
painters.M = 'aircraft/raf-be12/'
ROOT = os.path.normpath(os.path.join(HERE, '..', '..', '..', '..'))
UP = os.path.join(os.path.expanduser(os.environ.get('ACES_SOURCES', '~/Coding/aces-sources')), 'raf-be12', 'up')
OUT = os.path.join(os.environ.get('ACES_OUT', os.path.join(ROOT, 'build', 'aircraft')), 'raf-be12.paint')
FIN = (1000, 560, 2000, 780)            # the fin's two sides on the sheet: left, top, right, bottom, of 2048
WING = (100, 1150, 900, 1350)           # a stretch of the lower wing's upper surface, plain khaki
MODEL = os.path.join(ROOT, 'target', 'aces', 'models', 'aircraft', 'raf-be12')
GROUND = np.array((58.0, 60.0, 57.0))     # the sheets' ground, where no face is drawn
# How many levels a texel of khaki must differ by to be kept whole: the wings' painted stripes are as deep as 50, the
# fuselage's LIFT HERE stencil is only 30 above its fabric.
EDGE = {'be12_wings': 55.0, 'be12_fuse': 25.0}
BOARD = (0.0, 0.30, 0.36, 0.50)          # the instrument board on cockpit_2's sheet, as fractions of it
HONEY = (150.0, 112.0, 68.0)
CREAM = (192.0, 178.0, 140.0)            # clear-doped linen from below
RIBS = 0.33                             # the ribs' spacing, in metres, as surfaces/raf-be12.py's
KEPT = 0.12                             # how much of the fabric's own light and dark is kept


def facing(skin, size):
    """Which way each texel of a skin faces on the model: 1 up, 2 down, 0 to a side, from the shipped OBJs' faces
    (their winding gives one sign or the other: only that the two differ matters here)."""
    faces = [f for path in sorted(glob.glob(os.path.join(MODEL, '*.obj'))) for f in painters.faces_of(path, skin)]
    # the walls about the wings' edges, which finishes.py lays over a plain stretch of fabric, go first: where one
    # shares texels with the surface, the surface's way is the texel's
    faces.sort(key=lambda f: abs(painters.facing(f[0])[1]) > 0.5)
    place, normal = painters.raster(size, [uv % 1 for _, uv in faces], [p for p, _ in faces])
    return np.where(normal[..., 1] > 0.3, 1, np.where(normal[..., 1] < -0.3, 2, 0)), place


def roundels(a):
    """The fuselage's roundels, which the source paints as a blue ring about a red centre: on PC10 the roundel was
    blue, white and red in the proportions 5 to 3 to 1 (be12-period-q63795 shows the white). Each is repainted so,
    in the source's own blue and red, keeping each texel's own light and dark. Returns how many."""
    r, g, b = a[..., 0], a[..., 1], a[..., 2]
    red = (r > 140) & (g < 80) & (b < 80)
    blue = (b > r + 20) & (b > g + 15) & (b > 60)
    labels, n = ndimage.label(red)
    done = 0
    for k in range(1, n + 1):
        ys, xs = np.nonzero(labels == k)
        if len(ys) < 400 * (a.shape[0] / 2048.0) ** 2:
            continue
        cy, cx, inner = ys.mean(), xs.mean(), np.sqrt(len(ys) / np.pi)
        y0, y1, x0, x1 = [int(v) for v in (cy - 3 * inner, cy + 3 * inner + 1, cx - 3 * inner, cx + 3 * inner + 1)]
        yy, xx = np.mgrid[y0:y1, x0:x1]
        d = np.hypot(yy - cy, xx - cx)
        ring = blue[y0:y1, x0:x1] & (d < 3 * inner)
        if ring.sum() < len(ys):
            continue
        outer = np.percentile(d[ring], 98)
        box = a[y0:y1, x0:x1]
        lum = box.mean(-1)
        tone = np.clip(lum / np.maximum(ndimage.gaussian_filter(lum, 6), 8.0), 0.85, 1.15)
        colours = np.array([box[(d < inner * 0.8)].mean(0), (196.0, 190.0, 172.0), box[ring].mean(0)])
        which = np.where(d < outer / 5, 0, np.where(d < outer * 3 / 5, 1, 2))
        inside = d < outer
        box[inside] = colours[which[inside]] * tone[inside][:, None]
        done += 1
    return done


def even(a, skin):
    """A skin with its doped linen evened: each texel of fabric keeps KEPT of its difference from the fabric about
    it, a texel that differs by more than a seam or a stencil does keeping all of it. Fabric is what
    is yellow to brown, neither the sheet's grey ground nor a marking's white, red, blue or black. What faces up, what
    faces down and what faces a side are evened apart, so that the khaki and the cream do not bleed into each other
    where they lie side by side on the sheet, and a dark stain on the cream is still cream."""
    r, g, b = a[..., 0], a[..., 1], a[..., 2]
    top = a.max(-1)
    fabric = (r >= g - 4) & (g > b + 6) & (b < 0.86 * r) & (g > 0.62 * r) & (top > 45)
    light = a.mean(-1)
    sigma = 40.0 * a.shape[0] / 2048
    way, place = facing(skin, a.shape[0])
    out = a.copy()
    for k in (0, 1, 2):
        part = fabric & (way == k)
        if not part.any():
            continue
        # the cream's stains are as deep as 60 levels, so only what differs by more still is kept whole there
        edge = 70.0 if light[part].mean() > 110 else EDGE[skin]
        weight = ndimage.gaussian_filter(part.astype(float), sigma)
        about = np.dstack([ndimage.gaussian_filter(a[..., k] * part, sigma) for k in range(3)]) / np.maximum(
            weight, 1e-3)[..., None]
        differs = np.abs(a - about).max(-1)
        keep = KEPT + (1 - KEPT) * np.clip((differs - edge) / 25, 0, 1)
        keep = ndimage.gaussian_filter(keep, 1.0)
        evened = about + (a - about) * keep[..., None]
        if k == 2 and light[part].mean() > 110:
            # The clear-doped linen below: the source's is a dull ochre that the game drew as khaki. The photographs'
            # (re8-duxford-f3556-b from below, be2c-g-awyi-flight) is a warm cream, with each rib a thin dark line
            # where the light through the linen is stopped: the cream is lifted to CREAM, and on the wings' sheet
            # the ribs are drawn, a third of a metre apart as the relief's are.
            # (only where the fabric about a texel is itself light: a seam's few khaki texels that face down stay)
            cream = part & (about.mean(-1) > 110)
            lifted = evened * (np.array(CREAM) / evened[cream].mean(0))
            if skin == 'be12_wings':
                span = np.abs(place[..., 2])
                offset = np.where(place[..., 0] < -2.0, 0.0, 0.32)          # the tailplane's ribs start at its root
                off = np.abs((span - offset + RIBS / 2) % RIBS - RIBS / 2)
                lifted = lifted * (1 - 0.14 * np.exp(-(off / 0.007) ** 2))[..., None]
            evened[cream] = lifted[cream]
        out[part] = evened[part]
    # The sheet's ground shows as a grey blur along a wing's leading edge, where a face's texels reach past its
    # island: the ground within a few texels of the paint takes its nearest paint.
    ground = np.abs(out - GROUND).max(-1) < 10
    far, near = ndimage.distance_transform_edt(ground, return_indices=True)
    pad = ground & (far < 24 * a.shape[0] / 2048)
    out[pad] = out[near[0][pad], near[1][pad]]
    return out


def main():
    a = np.asarray(Image.open(os.path.join(UP, 'be12_wings.png')).convert('RGB'), float)
    scale = a.shape[0] / 2048.0
    l, t, r, b = [int(round(k * scale)) for k in FIN]
    wl, wt, wr, wb = [int(round(k * scale)) for k in WING]
    khaki = np.median(a[wt:wb, wl:wr].reshape(-1, 3), axis=0)
    fin = a[t:b, l:r]
    olive = (fin[..., 0] - fin[..., 2] > 25) & (fin[..., 1] - fin[..., 2] > 25)     # not the sheet's grey ground
    light = fin.mean(-1)
    tone = light / np.median(light[olive])
    fin[olive] = np.clip(khaki[None] * tone[olive][:, None], 0, 255)
    # the fin's planks and the stain at its post: the fin holds no marking, so all of it that is not the sheet's
    # ground takes the khaki, with a tenth of its own light and dark
    cloth = np.abs(fin - GROUND).max(-1) > 12
    fin[cloth] = np.clip(khaki[None] * (1 + 0.1 * (np.clip(tone[cloth], 0.5, 1.5) - 1))[:, None], 0, 255)
    os.makedirs(OUT, exist_ok=True)
    Image.fromarray(np.clip(even(a, 'be12_wings'), 0, 255).round().astype(np.uint8)).save(os.path.join(OUT, 'be12_wings.png'))
    print('the fin: %d texels to %s' % (olive.sum(), khaki.round()))
    a = np.asarray(Image.open(os.path.join(UP, 'be12_fuse.png')).convert('RGB'), float)
    print('the fuselage: %d roundels given their white ring' % roundels(a))
    Image.fromarray(np.clip(even(a, 'be12_fuse'), 0, 255).round().astype(np.uint8)).save(os.path.join(OUT, 'be12_fuse.png'))
    for name in ('cockpit_1', 'cockpit_2'):
        a = np.asarray(Image.open(os.path.join(UP, name + '.png')).convert('RGB'), float)
        r, g, b = a[..., 0], a[..., 1], a[..., 2]
        # how orange a texel is: 0 for a grey or a yellow straw, 1 for the wood's full orange
        orange = np.clip((r - b) / np.maximum(r, 1) * 1.6 - 0.35, 0, 1) * np.clip((r - g) / np.maximum(r, 1) * 5, 0, 1)
        grey = a.mean(-1, keepdims=True)
        brown = (grey + (a - grey) * 0.6) * (0.86, 0.92, 0.96)          # less saturated, its red taken down most
        a = a + (brown - a) * orange[..., None]
        if name == 'cockpit_2':
            # The instrument board: the source's is dark red planks with black gaps and a shadow painted across
            # them; the replicas' (be2e-replica-a2767-cockpit) is one sheet of honey plywood. Its wood takes that
            # colour, with the fine grain of the source's and a third of its plank lines.
            h, w = a.shape[:2]
            l, t, r_, b_ = [int(round(k * s)) for k, s in zip(BOARD, (w, h, w, h))]
            board = a[t:b_, l:r_]
            wood = orange[t:b_, l:r_] > 0.3
            lum = board.mean(-1)
            fine = np.clip(lum / np.maximum(ndimage.gaussian_filter(lum, 12.0 * w / 2048), 8.0), 0.7, 1.2)
            board[wood] = (np.array(HONEY)[None] * (1 + 0.35 * (fine[wood] - 1))[:, None])
        Image.fromarray(np.clip(a, 0, 255).round().astype(np.uint8)).save(os.path.join(OUT, name + '.png'))
        print('%s: %.0f%% of it wood, browner' % (name, 100 * (orange > 0.5).mean()))


if __name__ == '__main__':
    main()
