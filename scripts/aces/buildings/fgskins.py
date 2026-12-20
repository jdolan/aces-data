#!/usr/bin/env python3
"""Paints the skins of FlightGear's church and farmhouses at 1024 px, from CC0 photographs.

    python3 -I scripts/aces/buildings/fgskins.py [--sources DIR] [--target DIR] [NAME...]

FlightGear's church and its four farmhouses (build_fg.sh) came with skins of 64 x 64 and 64 x 32
texels, which an upscale cannot raise without inventing what is not there. This paints each anew,
with the old skin as its map: where the old one had a wall, a window, a door, a roof or a spire, this
paints that, in the same place, filled with a photographed material at the size it has on the model.
The meshes and their texture coordinates are as they were.

The church's skin is an atlas, each of its faces drawn from a region of its own, and so each region
is painted at its own face's scale, in metres, and its windows, doors and louvres at their real
size. The farmhouses' walls and roofs tile: one region of a skin is drawn on several faces, at
scales that differ from face to face by as much as twice. Their materials are laid at the scale that
their faces average, weighted by area, a whole number of times across the skin, so that it still
tiles, and their windows and doors where the old skins had them, at a real size at that scale.

Each material is a CC0 photograph from Poly Haven (polyhaven.com), its diffuse map at 2048 px,
which SOURCES names with its size in metres and its SHA-256: a rerun from the same files writes the
same skins, byte for byte. Each is downloaded once into DIR (default $ACES_SOURCES/buildings-cc0, or
~/Coding/aces-sources/buildings-cc0), under polyhaven/; this script does not fetch them.

Each roof's winter skin is laid over its new summer skin by seasons.py's own roof cover, as
seasons.py would lay it. Writes into TARGET (default target/aces/models/mapobjects/buildings beside
this script). Requires Pillow and numpy.
"""
import argparse
import hashlib
import os
import sys
import zlib

import numpy as np
from PIL import Image, ImageDraw

HERE = os.path.dirname(os.path.abspath(__file__))
# seasons.py, in scripts/aces, lays the snow; -I does not put a script's directory on the path
sys.path.insert(0, os.path.dirname(HERE))
import seasons  # noqa: E402

LUMA = np.array((0.299, 0.587, 0.114), np.float32)

# Each photograph, by its name on Poly Haven (https://polyhaven.com/a/<name>), whose diffuse map at
# 2048 px, https://dl.polyhaven.org/file/ph-assets/Textures/png/2k/<name>/<name>_diff_2k.png, is
# polyhaven/<name>_diff_2k.png under the sources directory: its width and height in
# metres, as Poly Haven gives them, its SHA-256, and the box of it that is used, where not all is:
# whole courses and columns of its tiles, between their joints, so that it still tiles.
SOURCES = {
    'sandstone_blocks_05':        (3.0, 3.0, 'f533a9e478bf329530d227023df0f7146182d72f7b0d07eec7744b2c8878d11c', None),
    'white_sandstone_blocks_02':  (2.0, 2.0, '2c7084e2d8981445162775fd5d2da078cb7c90e772a13ecd46cd656bfd94a711', None),
    'plastered_wall':             (2.0, 2.0, 'c48f826da619d824a7954add6bba7a7c23eb077b240c139a721dfc6283f629df', None),
    'clay_plaster':               (2.0, 2.0, '8fb329338dc74a33934c9efad1eaeda45b338e99087444bc95e319128e143912', None),
    'grey_plaster':               (1.0, 1.0, '45dfd548f58d8d6b7a46e79cba870dd250a57b5eff6f109f16f507937daa27bc', None),
    'red_brick':                  (1.4, 1.4, '4b814528cb900a65e2a2600254a06326d2966a6188b325283fdf74891e7e1f04', None),
    # the top rows are the ridge: the 27 courses below it
    'roof_slates_03':             (3.0, 3.0, 'a0ad641313a0afd0ebe59fa3578439d59df585ffd5c08cadf926eb689aa23852', (0, 135, 2048, 2044)),
    # pantiles: the top rows are the ridge; 14 columns and 10 courses below it, 2.44 by 2.81 m
    'ceramic_roof_01':            (3.5, 3.5, '126d9320094a3d21814eea3b200156417450a0c187cee212681666ec18426c6e', (127, 225, 1556, 1870)),
    'clay_roof_tiles_03':         (2.6, 2.6, 'caadbd591702e3f7d07d57994a255fb8d2ee30a67507049b08b20286cfa6f968', None),
    'roof_tiles':                 (2.0, 2.0, '0ad6aa2356d4ceb808cdb2da3766b972deb12b345ba33d1b7e79028ba1148581', None),
    'distressed_painted_planks':  (1.6, 1.6, '353ade658d68eb7d8ba49182042d07c0151b2f3c21240c36086b6db07135925b', None),
    'wood_shutter':               (1.0, 1.0, 'bfdf56343bdc798beb356cc7eea41be3f331d21855203787daaede8a463fdd1a', None),
    'rough_pine_door':            (2.0, 2.0, '98302e8cb7bfaff94c7ab9021d7c7782c8af371cac65ab5170f7abbc8914ec18', None),
}


def srgb(*c):
    return np.array(c, np.float32) / 255.0


SLATE = srgb(78, 84, 92)


# ---------------------------------------------------------------------------------------------
# materials: a photograph, evened and coloured, and laid at a scale


def blur(a, sigma):
    """A Gaussian blur of sigma pixels that wraps, as the textures do: by the Fourier transform."""
    h, w = a.shape[:2]
    fy = np.fft.fftfreq(h)[:, None]
    fx = np.fft.rfftfreq(w)[None, :]
    g = np.exp(-2.0 * (np.pi * sigma) ** 2 * (fx ** 2 + fy ** 2))
    if a.ndim == 2:
        return np.fft.irfft2(np.fft.rfft2(a) * g, s=(h, w)).astype(np.float32)
    return np.stack([blur(a[..., c], sigma) for c in range(a.shape[2])], -1)


def wrap_resize(a, w, h):
    """a resized to w x h by Lanczos, as a tile: the filter reads across each edge from the other."""
    sh, sw = a.shape[:2]
    pad = int(3 * max(sw / w, sh / h, 1.0)) + 2
    p = np.pad(a, ((pad, pad), (pad, pad), (0, 0)), mode='wrap')
    out = [np.asarray(Image.fromarray(p[..., c]).resize((w, h), Image.LANCZOS, box=(pad, pad, pad + sw, pad + sh)))
           for c in range(a.shape[2])]
    return np.stack(out, -1).astype(np.float32)


class Material:
    """A photograph as a tile of wm x hm metres: its large blotches evened out, which would repeat
    across a wall in a grid, and its colour moved to a mean of its own, its contrast and saturation
    scaled about it."""

    def __init__(self, sources, key, colour, contrast=1.0, saturation=1.0, even=0.25, even_amount=0.8):
        wm, hm, digest, box = SOURCES[key]
        path = os.path.join(sources, 'polyhaven', key + '_diff_2k.png')
        data = open(path, 'rb').read()
        got = hashlib.sha256(data).hexdigest()
        if got != digest:
            sys.exit('fgskins: %s is not the file this was made from (its SHA-256 is %s)' % (path, got))
        a = np.asarray(Image.open(path).convert('RGB'), np.float32) / 255.0
        if box:
            wm, hm = wm * (box[2] - box[0]) / a.shape[1], hm * (box[3] - box[1]) / a.shape[0]
            a = a[box[1]:box[3], box[0]:box[2]]
        self.wm, self.hm = wm, hm
        # even out blotches broader than `even` metres
        lum = a @ LUMA
        low = blur(lum, even * a.shape[1] / wm)
        a = a * ((float(lum.mean()) / np.maximum(low, 1e-3)) ** even_amount)[..., None]
        mean = a.reshape(-1, 3).mean(0)
        dev = a - mean
        dl = (dev @ LUMA)[..., None]
        dev = dl + (dev - dl) * saturation
        self.a = np.clip(np.asarray(colour, np.float32) + dev * contrast, 0, 1).astype(np.float32)
        self.cache = {}

    def patch(self, w, h, pu, pv, off=(0.0, 0.0)):
        """w x h pixels of the material at pu x pv pixels to the metre, its corner off metres into it."""
        # the tile, resized toward twice the scale wanted, then laid at exactly the scale wanted
        tw, th = max(8, int(round(self.wm * pu * 2))), max(8, int(round(self.hm * pv * 2)))
        tw, th = min(tw, self.a.shape[1]), min(th, self.a.shape[0])
        if (tw, th) not in self.cache:
            self.cache[(tw, th)] = wrap_resize(self.a, tw, th)
        t = self.cache[(tw, th)]
        su, sv = tw / self.wm, th / self.hm
        x0, y0 = (off[0] % self.wm) * su, (off[1] % self.hm) * sv
        x1, y1 = x0 + w / pu * su, y0 + h / pv * sv
        m = int(3 * max(su / pu, sv / pv)) + 3
        ix = np.arange(int(np.floor(x0)) - m, int(np.ceil(x1)) + m)
        iy = np.arange(int(np.floor(y0)) - m, int(np.ceil(y1)) + m)
        big = t[np.ix_(iy % th, ix % tw)]
        bx, by = x0 - ix[0], y0 - iy[0]
        out = [np.asarray(Image.fromarray(np.ascontiguousarray(big[..., c])).resize(
            (w, h), Image.LANCZOS, box=(bx, by, bx + (x1 - x0), by + (y1 - y0)))) for c in range(3)]
        return np.clip(np.stack(out, -1), 0, 1).astype(np.float32)


def noise(h, w, sigma, rng):
    """Smooth noise that tiles, of about sigma pixels, of mean 0 and deviation 1."""
    n = blur(rng.standard_normal((h, w)).astype(np.float32), sigma)
    return (n - n.mean()) / max(float(n.std()), 1e-6)


# ---------------------------------------------------------------------------------------------
# drawing: masks of coverage, from 0 to 1, laid over the skin


class Skin:
    def __init__(self, w, h, seed):
        self.w, self.h = w, h
        self.c = np.zeros((h, w, 3), np.float32)
        self.rng = np.random.default_rng(zlib.crc32(seed.encode()))

    def rect(self, x0, y0, x1, y1):
        """Coverage of an axis-aligned rectangle, in pixels, exact at its edges."""
        xs, ys = np.arange(self.w, dtype=np.float32), np.arange(self.h, dtype=np.float32)
        cx = np.clip(np.minimum(xs + 1, x1) - np.maximum(xs, x0), 0, 1)
        cy = np.clip(np.minimum(ys + 1, y1) - np.maximum(ys, y0), 0, 1)
        return cy[:, None] * cx[None, :]

    def poly(self, pts, ss=4):
        """Coverage of a polygon, drawn four times over and averaged."""
        xs, ys = [p[0] for p in pts], [p[1] for p in pts]
        x0, y0 = max(int(np.floor(min(xs))) - 1, 0), max(int(np.floor(min(ys))) - 1, 0)
        x1, y1 = min(int(np.ceil(max(xs))) + 1, self.w), min(int(np.ceil(max(ys))) + 1, self.h)
        m = np.zeros((self.h, self.w), np.float32)
        if x1 <= x0 or y1 <= y0:
            return m
        im = Image.new('L', ((x1 - x0) * ss, (y1 - y0) * ss), 0)
        ImageDraw.Draw(im).polygon([((x - x0) * ss, (y - y0) * ss) for x, y in pts], fill=255)
        m[y0:y1, x0:x1] = np.asarray(im.resize((x1 - x0, y1 - y0), Image.BOX), np.float32) / 255.0
        return m

    def paint(self, mask, value):
        """Lays value, a colour or an image the size of the skin, over the mask."""
        m = mask[..., None]
        self.c = self.c * (1 - m) + np.asarray(value, np.float32) * m

    def shade(self, mask, k):
        """Darkens (k < 1) or lightens what is under the mask."""
        self.c = self.c * (1 + (k - 1) * mask[..., None])

    def full(self, mat, pu, pv, off=(0.0, 0.0)):
        return mat.patch(self.w, self.h, pu, pv, off)


def arch_points(x0, x1, ys, ya, n=24):
    """A pointed arch over x0..x1, springing at ys and peaking at ya, above it (at a smaller y): the
    equilateral arch's two arcs, each about the other's springing point, scaled to that rise."""
    w, k = x1 - x0, (ys - ya) / np.sin(np.pi / 3)
    t = np.linspace(0.0, np.pi / 3, n + 1)
    return ([(x1 - w * np.cos(a), ys - k * np.sin(a)) for a in t] +
            [(x0 + w * np.cos(a), ys - k * np.sin(a)) for a in t[::-1]])


def pointed(x0, x1, y_bottom, ys, ya):
    """A pointed opening: straight jambs from y_bottom up to ys, then the arch to ya."""
    arch = arch_points(x0, x1, ys, ya)
    return [(x0, y_bottom)] + arch + [(x1, y_bottom)]


class Style:
    def __init__(self, **kw):
        self.__dict__.update(kw)


def glass(s, mask, x0, y0, x1, y1, tint=(0.085, 0.10, 0.115)):
    """Dark glass that holds a little of the sky, lighter toward its top, each pane its own."""
    yy = (np.arange(s.h, dtype=np.float32)[:, None] - y0) / max(y1 - y0, 1)
    sky = np.clip(1 - yy, 0, 1) ** 2 * 0.10
    k = 0.85 + 0.3 * s.rng.random()
    col = np.asarray(tint, np.float32)[None, None] * k + (sky[..., None] * srgb(150, 170, 190)[None, None])
    s.paint(mask, np.broadcast_to(col, (s.h, s.w, 3)))


def casement(s, x0, y0, x1, y1, pu, pv, st):
    """A casement window's frame and panes in the opening x0..x1, y0..y1: st.leaves leaves, each
    st.rows panes high, the frame in st.frame."""
    f, b, mid = 0.06, 0.028, 0.075
    s.paint(s.rect(x0, y0, x1, y1), st.frame)
    leaves, rows = st.leaves, st.rows
    ix0, iy0, ix1, iy1 = x0 + f * pu, y0 + f * pv, x1 - f * pu, y1 - f * pv
    lw = (ix1 - ix0 - (leaves - 1) * mid * pu) / leaves
    for i in range(leaves):
        lx0 = ix0 + i * (lw + mid * pu)
        lx1 = lx0 + lw
        ph = (iy1 - iy0) / rows
        for r in range(rows):
            py0, py1 = iy0 + r * ph, iy0 + (r + 1) * ph
            pane = s.rect(lx0 + b / 2 * pu, py0 + b / 2 * pv, lx1 - b / 2 * pu, py1 - b / 2 * pv)
            glass(s, pane, lx0, iy0, lx1, iy1)
    # the shadow of the head inside the reveal
    s.shade(s.rect(x0, y0, x1, y0 + 0.09 * pv), 0.55)
    s.shade(s.rect(x0, y0, x0 + 0.05 * pu, y1), 0.75)


def planks(s, mat, x0, y0, x1, y1, pu, pv, colour=None, off=None):
    """mat (vertical boards) laid in x0..x1, y0..y1, tinted toward colour where given."""
    off = off if off is not None else (s.rng.random() * 10, s.rng.random() * 10)
    p = mat.patch(s.w, s.h, pu, pv, off)
    if colour is not None:
        lum = (p @ LUMA)[..., None]
        p = np.clip(np.asarray(colour, np.float32) * lum / max(float(lum.mean()), 1e-3), 0, 1)
    s.paint(s.rect(x0, y0, x1, y1), p)


def shutter(s, mats, x0, y0, x1, y1, pu, pv, colour):
    """An open shutter of boards, with its two ledges, against the wall beside a window."""
    planks(s, mats['boards'], x0, y0, x1, y1, pu, pv, colour)
    h = y1 - y0
    for t in (0.14, 0.80):
        s.shade(s.rect(x0, y0 + t * h, x1, y0 + t * h + 0.09 * pv), 0.78)
        s.shade(s.rect(x0, y0 + t * h + 0.09 * pv, x1, y0 + t * h + 0.11 * pv), 0.6)
    for e in (s.rect(x0, y0, x0 + 0.02 * pu, y1), s.rect(x1 - 0.02 * pu, y0, x1, y1),
              s.rect(x0, y0, x1, y0 + 0.02 * pv), s.rect(x0, y1 - 0.02 * pv, x1, y1)):
        s.shade(e, 0.55)
    # its shadow on the wall
    s.shade(s.rect(x1, y0 + 0.04 * pv, x1 + 0.04 * pu, y1 + 0.04 * pv), 0.8)


def sill(s, x0, x1, y, pu, pv, value, depth=0.07, over=0.06, stain=0.55):
    """A sill under an opening, its shadow, and the stain that rain off it leaves on the wall."""
    s.paint(s.rect(x0 - over * pu, y, x1 + over * pu, y + depth * pv), value)
    s.shade(s.rect(x0 - over * pu, y, x1 + over * pu, y + 0.015 * pv), 1.12)
    s.shade(s.rect(x0 - over * pu, y + depth * pv, x1 + over * pu, y + (depth + 0.09) * pv), 0.72)
    if stain:
        top = y + (depth + 0.09) * pv
        yy = np.arange(s.h, dtype=np.float32)[:, None]
        xx = np.arange(s.w, dtype=np.float32)[None, :]
        fade = np.clip(1 - (yy - top) / (stain * pv), 0, 1) ** 1.5
        streak = 0.6 + 0.4 * np.sin(xx / (0.07 * pu) + 1.3) * np.sin(xx / (0.031 * pu))
        s.shade(s.rect(x0 - over * pu * 0.5, top, x1 + over * pu * 0.5, top + stain * pv) * fade * streak, 0.9)


def lintel(s, x0, x1, y, pu, pv, value, height=0.18, over=0.10):
    """A head over an opening: a colour laid over the wall, or, where value is a number, the wall
    itself darkened by it, as a course of the wall's own bricks set on end."""
    m = s.rect(x0 - over * pu, y - height * pv, x1 + over * pu, y)
    if np.ndim(value) == 0:
        s.shade(m, value)
    else:
        s.paint(m, value)
    s.shade(s.rect(x0 - over * pu, y - height * pv, x1 + over * pu, y - (height - 0.015) * pv), 1.1)


def window(s, mats, cx, cy, wm, hm, pu, pv, st):
    """A window of wm x hm metres centred at cx, cy pixels: lintel, sill, frame and panes, and open
    shutters beside it where st.shutter names their colour."""
    x0, x1 = cx - wm / 2 * pu, cx + wm / 2 * pu
    y0, y1 = cy - hm / 2 * pv, cy + hm / 2 * pv
    if st.shutter is not None:
        shutter(s, mats, x0 - wm / 2 * pu, y0, x0, y1, pu, pv, st.shutter)
        shutter(s, mats, x1, y0, x1 + wm / 2 * pu, y1, pu, pv, st.shutter)
    if st.lintel is not None:
        lintel(s, x0, x1, y0, pu, pv, st.lintel, st.lintel_height, 0.10 if st.shutter is None else 0.02)
    casement(s, x0, y0, x1, y1, pu, pv, st)
    sill(s, x0, x1, y1, pu, pv, st.sill)


def door(s, mats, cx, y1, wm, hm, pu, pv, st):
    """A door of wm x hm metres, its foot at y1 and centred at cx: frame, boards, a glazed head where
    st.glazed, a lintel and a threshold."""
    x0, x1, y0 = cx - wm / 2 * pu, cx + wm / 2 * pu, y1 - hm * pv
    if st.lintel is not None:
        lintel(s, x0, x1, y0, pu, pv, st.lintel, st.lintel_height, 0.12)
    s.paint(s.rect(x0, y0, x1, y1), st.frame)
    f = 0.07
    ix0, iy0, ix1 = x0 + f * pu, y0 + f * pv, x1 - f * pu
    planks(s, mats['boards'], ix0, iy0, ix1, y1 - 0.12 * pv, pu, pv, st.colour)
    if st.glazed:
        gy1 = iy0 + 0.38 * (y1 - iy0)
        s.paint(s.rect(ix0, iy0, ix1, gy1), st.colour * 0.9)
        b = 0.03
        gw = (ix1 - ix0 - 0.18 * pu)
        for i in range(2):
            for r in range(2):
                px0 = ix0 + 0.09 * pu + i * gw / 2
                py0 = iy0 + 0.09 * pv + r * (gy1 - iy0 - 0.18 * pv) / 2
                m = s.rect(px0 + b * pu, py0 + b * pv, px0 + gw / 2 - b * pu, py0 + (gy1 - iy0 - 0.18 * pv) / 2 - b * pv)
                glass(s, m, px0, iy0, px0 + gw / 2, gy1)
        s.shade(s.rect(ix0, gy1, ix1, gy1 + 0.05 * pv), 0.7)
    # handle, threshold, and the shadow of the head
    s.paint(s.rect(ix1 - 0.12 * pu, y0 + 0.52 * hm * pv, ix1 - 0.07 * pu, y0 + 0.56 * hm * pv), srgb(30, 28, 26))
    s.paint(s.rect(x0 - 0.05 * pu, y1 - 0.12 * pv, x1 + 0.05 * pu, y1), st.sill)
    s.shade(s.rect(x0 - 0.05 * pu, y1 - 0.12 * pv, x1 + 0.05 * pu, y1 - 0.105 * pv), 1.15)
    s.shade(s.rect(x0, y0, x1, y0 + 0.10 * pv), 0.6)


def barn_door(s, mats, x0, y0, x1, y1, pu, pv, st):
    """Two leaves of boards, each ledged and braced, in a heavy timber frame under a beam: painted
    boards tinted st.colour, or, where it is None, bare boards."""
    beam = st.beam
    s.paint(s.rect(x0 - 0.15 * pu, y0 - 0.25 * pv, x1 + 0.15 * pu, y0), beam)
    s.shade(s.rect(x0 - 0.15 * pu, y0 - 0.02 * pv, x1 + 0.15 * pu, y0), 0.6)
    s.paint(s.rect(x0, y0, x0 + 0.15 * pu, y1), beam)
    s.paint(s.rect(x1 - 0.15 * pu, y0, x1, y1), beam)
    ix0, ix1 = x0 + 0.15 * pu, x1 - 0.15 * pu
    mid = (ix0 + ix1) / 2
    for lx0, lx1, hinge in ((ix0, mid - 0.015 * pu, 0), (mid + 0.015 * pu, ix1, 1)):
        planks(s, mats['boards'] if st.colour is not None else mats['barn'], lx0, y0, lx1, y1, pu, pv, st.colour)
        h = y1 - y0
        ledges = (y0 + 0.12 * h, y1 - 0.12 * h - 0.16 * pv)
        for ly in ledges:
            s.shade(s.rect(lx0, ly, lx1, ly + 0.16 * pv), 0.82)
            s.shade(s.rect(lx0, ly + 0.16 * pv, lx1, ly + 0.185 * pv), 0.55)
        # the brace, from the foot by the hinge up to the top ledge at the latch
        bw = 0.15
        if hinge == 0:
            a, b = (lx0, ledges[1]), (lx1, ledges[0] + 0.16 * pv)
        else:
            a, b = (lx1, ledges[1]), (lx0, ledges[0] + 0.16 * pv)
        brace = s.poly([(a[0], a[1]), (b[0], b[1]), (b[0], b[1] + bw * pv * 1.4), (a[0], a[1] + bw * pv * 1.4)])
        brace *= s.rect(lx0, y0, lx1, y1)
        s.shade(brace, 0.8)
    s.shade(s.rect(mid - 0.015 * pu, y0, mid + 0.015 * pu, y1), 0.25)
    s.shade(s.rect(ix0, y0, ix1, y0 + 0.12 * pv), 0.6)


def damp(s, x0, x1, y_foot, pu, pv, rise=0.7, k=0.78):
    """The foot of a wall, darkened by splash and rising damp, patchily, toward its foot."""
    yy = np.arange(s.h, dtype=np.float32)[:, None]
    t = np.clip((yy - (y_foot - rise * pv)) / (rise * pv), 0, 1) ** 1.6
    n = noise(s.h, s.w, 0.25 * pu, s.rng)
    m = s.rect(x0, y_foot - rise * pv, x1, y_foot) * np.clip(t * (0.75 + 0.35 * n), 0, 1)
    s.shade(m, k)


def weather(s, mask, pu, k_large=0.05, k_small=0.03):
    """Broad and finer patches of light and dark over the mask."""
    n = noise(s.h, s.w, 1.2 * pu, s.rng) * k_large + noise(s.h, s.w, 0.3 * pu, s.rng) * k_small
    s.c = s.c * (1 + n[..., None] * mask[..., None])


# ---------------------------------------------------------------------------------------------
# the farmhouses: their walls and roofs tile, and their windows are where the old skins had them,
# in the old skins' texels (64 x 32), sixteen of the new to each


def tiled(mat, w, h, wm_nominal, hm_nominal):
    """The pixels to the metre that lay mat a whole number of times across w x h pixels, as near
    as can be to its size at the skin's nominal size of wm_nominal x hm_nominal metres."""
    nu = max(1, int(round(wm_nominal / mat.wm)))
    nv = max(1, int(round(hm_nominal / mat.hm)))
    return w / (nu * mat.wm), h / (nv * mat.hm)


def farm_walls(name, wall, walls_m, features, st, mats, weathering=(0.05, 0.03)):
    """A farmhouse's walls: wall, a Material, over 1024 x 512, whose nominal size is walls_m, and
    each feature, (kind, old texel centre x, centre or foot y, width m, height m)."""
    s = Skin(1024, 512, name)
    pu, pv = tiled(wall, s.w, s.h, *walls_m)
    s.paint(np.ones((s.h, s.w), np.float32), s.full(wall, pu, pv))
    weather(s, np.ones((s.h, s.w), np.float32), pu, *weathering)
    # the features at the nominal scale, which the faces' own scales stretch, as the old skins'
    fu, fv = s.w / walls_m[0], s.h / walls_m[1]
    for kind, x, y, wm, hm, *rest in features:
        cx, cy = x * 16, y * 16
        if kind == 'window':
            window(s, mats, cx, cy, wm, hm, fu, fv, rest[0] if rest else st['window'])
        elif kind == 'door':
            door(s, mats, cx, cy, wm, hm, fu, fv, st['door'])
        elif kind == 'barn':
            barn_door(s, mats, cx - wm / 2 * fu, cy - hm * fv, cx + wm / 2 * fu, cy, fu, fv, st['barn'])
    return s


def farm_roof(name, mat, size, repeat_m):
    """A roof skin that tiles: mat laid a whole number of times across it, near its true size on the
    faces, which draw one repeat of the skin over repeat_m metres."""
    s = Skin(size, size, name)
    pu, pv = tiled(mat, size, size, *repeat_m)
    s.paint(np.ones((size, size), np.float32), s.full(mat, pu, pv))
    weather(s, np.ones((size, size), np.float32), pu, 0.035, 0.02)
    return s


# The farmhouses' windows and doors, in the old skins' texels: farmhouse1.png (farmhouse1 and
# farmhouse4), farmhouse2.png (farmhouse2's walls and farmhouse3's) and farmhouse3.png (farmhouse2's
# walls2). A window is centred where the old one was; a door and a barn door stand on the old one's
# foot. Sizes are in metres.
LONGHOUSE = [
    ('window', 7.5, 9.0, 0.9, 0.8, 'small'),
    ('window', 21.0, 9.0, 1.1, 1.35),
    ('window', 36.0, 9.0, 1.1, 1.35),
    ('barn', 8.5, 32.0, 2.95, 2.1),
    ('window', 41.0, 26.0, 1.1, 1.3),
    ('door', 52.75, 32.0, 0.95, 2.05),
]
FARMHOUSE2_PNG = [
    ('window', 5.5, 15.3, 0.95, 1.1),
    ('window', 19.5, 15.3, 0.95, 1.1),
    ('window', 33.5, 15.3, 0.95, 1.1),
    ('window', 13.0, 26.5, 1.5, 1.25, 'wide'),
    ('window', 26.5, 26.5, 1.5, 1.25, 'wide'),
    ('door', 49.0, 31.68, 0.95, 2.0),
    ('window', 56.0, 26.5, 0.7, 1.2),
]
FARMHOUSE3_PNG = [
    ('window', 10.5, 12.0, 1.5, 1.1, 'wide'),
    ('window', 38.0, 12.0, 1.5, 1.1, 'wide'),
    ('window', 8.5, 26.5, 0.95, 1.25),
    ('window', 25.5, 26.5, 0.95, 1.25),
    ('window', 36.5, 26.5, 0.95, 1.25),
    ('door', 49.0, 31.68, 0.95, 2.0),
]


def styles(frame, shutter, door_colour, sill, lintel, lintel_height=0.16, barn=None, beam=None):
    """A farmhouse's windows, its door and its barn door: their frames' colour, their shutters'
    (None for none), its door's, their sills', and their heads' (a colour, a number to darken the
    wall by, or None for none)."""
    w = Style(leaves=2, rows=3, frame=frame, shutter=shutter, sill=sill, lintel=lintel, lintel_height=lintel_height)
    small = Style(leaves=2, rows=2, frame=frame, shutter=None, sill=sill, lintel=lintel, lintel_height=lintel_height)
    wide = Style(leaves=3, rows=3, frame=frame, shutter=None, sill=sill, lintel=lintel, lintel_height=lintel_height)
    return {
        'window': w, 'small': small, 'wide': wide,
        'door': Style(colour=door_colour, frame=frame * 0.9, glazed=True, sill=sill, lintel=lintel,
                      lintel_height=lintel_height),
        'barn': Style(colour=barn if barn is not None else door_colour,
                      beam=beam if beam is not None else srgb(70, 55, 42)),
    }


def resolve(features, st):
    """The features, each window that names its style given that style."""
    out = []
    for f in features:
        if f[0] == 'window' and len(f) == 6:
            out.append(f[:5] + (st[f[5]],))
        else:
            out.append(f)
    return out


# ---------------------------------------------------------------------------------------------
# the church: an atlas, each region its own face's, in pixels of the 1024 skin, and its size in
# metres: (x0, y0, x1, y1), (width m, height m)

CHURCH_REGIONS = {
    'front': ((0, 272, 256, 656), (15.0, 10.0)),      # the front's wall, under its gable: +X
    'back': ((272, 352, 528, 656), (15.0, 10.0)),     # the back's wall
    'gables': ((272, 256, 528, 464), (15.0, 7.5)),    # both gables, the triangle above each end's wall
    'spire': ((528, 256, 656, 656), (3.9, 16.0)),     # each of the spire's three faces
    'annex_w': ((656, 464, 1024, 656), (11.0, 9.0)),  # the annex's ends: the one turned to the back
    'annex_e': ((656, 256, 1024, 464), (11.0, 9.0)),  # and the one beside the front
    'nave': ((0, 656, 1024, 1024), (30.0, 10.0)),     # both sides of the nave
    'roof': ((0, 0, 528, 256), (30.0, 10.9)),         # the nave's roof (to v 0.984) and the annex's
    'annex_s': ((528, 0, 1024, 256), (16.0, 8.0)),    # the annex's long side
}


def region(name):
    (x0, y0, x1, y1), (wm, hm) = CHURCH_REGIONS[name]
    return x0, y0, x1, y1, (x1 - x0) / wm, (y1 - y0) / hm


def at(name, h, z):
    """The pixel h metres from the left of a church region and z metres above its foot."""
    x0, y0, x1, y1, pu, pv = region(name)
    return x0 + h * pu, y1 - z * pv


def lancet(s, mats, name, h, z0, wm, hm, lights, dressing):
    """A pointed window of wm x hm metres, its sill at z0, h metres along the region: dressed stone
    about it, and leaded glass of muted colours, in lights divided by a mullion."""
    x0, y0, x1, y1, pu, pv = region(name)
    cx, yb = at(name, h, z0)
    rise = wm * 0.866 * 0.9
    yt = yb - hm * pv
    ys = yt + rise * pv
    d = 0.24
    outer = s.poly(pointed(cx - (wm / 2 + d) * pu, cx + (wm / 2 + d) * pu, yb, ys, yt - d * pv * 1.1))
    s.paint(outer, dressing)
    inner = s.poly(pointed(cx - wm / 2 * pu, cx + wm / 2 * pu, yb, ys, yt))
    # leaded glass: diamond quarries, each a little different, mostly dark from outside
    yy, xx = np.mgrid[0:s.h, 0:s.w].astype(np.float32)
    q = 0.16
    a = (xx - cx) / (q * pu) + (yy - yb) / (q * pv * 1.6)
    b = (xx - cx) / (q * pu) - (yy - yb) / (q * pv * 1.6)
    ia, ib = np.floor(a), np.floor(b)
    cell = ((ia.astype(np.int64) * 73856093) ^ (ib.astype(np.int64) * 19349663)) & 0xFFFF
    palette = np.array([srgb(26, 34, 58), srgb(70, 26, 30), srgb(78, 62, 28), srgb(30, 52, 38),
                        srgb(40, 42, 50), srgb(44, 46, 56), srgb(36, 38, 46), srgb(52, 40, 58)], np.float32)
    col = palette[cell % len(palette)]
    sky = np.clip(1 - (yy - yt) / max(yb - yt, 1), 0, 1)[..., None] * 0.05
    col = col * (0.85 + 0.3 * ((cell >> 4) % 7)[..., None] / 6.0) + sky
    lead = np.minimum(np.minimum(a - ia, 1 - (a - ia)), np.minimum(b - ib, 1 - (b - ib)))
    col = col * np.clip(lead * 9, 0.35, 1.0)[..., None]
    s.paint(inner, col)
    # the mullion, and the shadow of the head
    if lights == 2:
        s.paint(inner * s.rect(cx - 0.07 * pu, 0, cx + 0.07 * pu, s.h), dressing * 0.92)
    s.shade(inner * s.rect(0, yt, s.w, ys + 0.15 * pv), 0.7)
    sill(s, cx - (wm / 2 + d) * pu, cx + (wm / 2 + d) * pu, yb, pu, pv, dressing, 0.08, 0.04)


def louvre(s, name, h, z0, wm, hm, slats, dressing=None, pointed_head=True):
    """A belfry's opening, closed by slanting boards that shed the rain."""
    x0, y0, x1, y1, pu, pv = region(name)
    cx, yb = at(name, h, z0)
    yt = yb - hm * pv
    ys = yt + wm * 0.8 * pv if pointed_head else yt
    shape = pointed(cx - wm / 2 * pu, cx + wm / 2 * pu, yb, ys, yt) if pointed_head else \
        [(cx - wm / 2 * pu, yb), (cx - wm / 2 * pu, yt), (cx + wm / 2 * pu, yt), (cx + wm / 2 * pu, yb)]
    if dressing is not None:
        d = 0.18
        s.paint(s.poly(pointed(cx - (wm / 2 + d) * pu, cx + (wm / 2 + d) * pu, yb + 0.05 * pv, ys, yt - d * pv)), dressing)
    m = s.poly(shape)
    s.paint(m, srgb(14, 14, 15))
    yy = np.arange(s.h, dtype=np.float32)[:, None]
    pitch = 0.22 * pv
    t = ((yb - yy) / pitch) % 1.0
    board = np.clip((t - 0.25) / 0.6, 0, 1) * np.clip((0.98 - t) / 0.08, 0, 1)
    lum = 0.20 + 0.25 * board
    col = np.asarray(slats, np.float32)[None, None, :] * (lum / 0.4)[..., None]
    s.paint(m * (board > 0).astype(np.float32), np.broadcast_to(col, (s.h, s.w, 3)))
    s.shade(m * s.rect(0, yt, s.w, ys + 0.1 * pv), 0.6)


def church(sources, mats):
    """The church: walls of ashlar, an annex of coursed chalk, slate on its roofs and its spire."""
    s = Skin(1024, 1024, 'church')
    stone = Material(sources, 'sandstone_blocks_05', srgb(186, 178, 160), contrast=0.85, saturation=0.55, even=0.5)
    chalk = Material(sources, 'white_sandstone_blocks_02', srgb(196, 190, 174), contrast=0.85, saturation=0.5, even=0.5)
    slate = Material(sources, 'roof_slates_03', SLATE, contrast=1.0, saturation=0.5, even=0.4, even_amount=1.0)
    dressing = srgb(204, 198, 182)
    # stone under everything, so that the texels no face draws, which mipmaps blend into those beside
    # them, are not black
    s.paint(np.ones((s.h, s.w), np.float32), s.full(stone, 34.0, 34.0))
    # the walls, each region at its own scale, from its own place in the stone
    for i, name in enumerate(('front', 'nave')):
        x0, y0, x1, y1, pu, pv = region(name)
        s.paint(s.rect(x0, y0, x1, y1), s.full(stone, pu, pv, (1.37 * i, 0.61 * i)))
        weather(s, s.rect(x0, y0, x1, y1), pu)
    # the east end's wall and the gables share texels, the top of the one the foot of the others, and
    # so are laid as one, at a height between their scales
    bx0, _, bx1, by1, bpu, bpv = region('back')
    _, gy0, _, gy1, _, gpv = region('gables')
    s.paint(s.rect(bx0, gy0, bx1, by1), s.full(stone, bpu, (bpv + gpv) / 2, (0.5, 0.2)))
    weather(s, s.rect(bx0, gy0, bx1, by1), bpu)
    for i, name in enumerate(('annex_w', 'annex_e', 'annex_s')):
        x0, y0, x1, y1, pu, pv = region(name)
        s.paint(s.rect(x0, y0, x1, y1), s.full(chalk, pu, pv, (0.83 * i, 0.47 * i)))
        weather(s, s.rect(x0, y0, x1, y1), pu)
    # the roofs: the nave's and the annex's, and the spire, all slate
    x0, y0, x1, y1, pu, pv = region('roof')
    s.paint(s.rect(x0, y0, x1, y1), s.full(slate, 20.0, pv))
    weather(s, s.rect(x0, y0, x1, y1), 20.0, 0.04, 0.02)
    ridge = 1024 * (1 - 0.98438)
    s.paint(s.rect(x0, ridge, x1, ridge + 0.28 * pv), srgb(70, 74, 78))
    s.shade(s.rect(x0, ridge + 0.28 * pv, x1, ridge + 0.34 * pv), 0.6)
    x0, y0, x1, y1, pu, pv = region('spire')
    s.paint(s.rect(x0, y0, x1, y1), s.full(slate, pu, pv, (0.3, 0.0)))
    weather(s, s.rect(x0, y0, x1, y1), pu, 0.04, 0.02)
    s.paint(s.rect(x0, y1 - 0.35 * pv, x1, y1), srgb(72, 76, 80))      # the lead where it meets the roof
    louvre(s, 'spire', 1.95, 7.2, 0.75, 1.7, srgb(92, 86, 78))
    # the front: its door up three steps, a lancet either side above it, and a small window; and the
    # louvred opening in both gables
    louvre(s, 'gables', 7.5, 4.1, 0.7, 1.8, srgb(110, 104, 96), dressing)
    x0, y0, x1, y1, pu, pv = region('front')
    for k in range(3):
        sw = 4.6 - 0.5 * k
        sx0, sy = at('front', 7.5 - sw / 2, 0.15 * (k + 1))
        sx1, sy0 = at('front', 7.5 + sw / 2, 0.15 * k)
        s.paint(s.rect(sx0, sy, sx1, sy0), dressing * (0.86 - 0.04 * k))
        s.shade(s.rect(sx0, sy, sx1, sy + 0.03 * pv), 1.12)
    cx, yb = at('front', 7.5, 0.45)
    dw, dh = 2.1, 3.9
    rise = dw * 0.866 * 0.85
    yt = yb - dh * pv
    ys = yt + rise * pv
    s.paint(s.poly(pointed(cx - (dw / 2 + 0.38) * pu, cx + (dw / 2 + 0.38) * pu, yb, ys, yt - 0.42 * pv)), dressing)
    inner = s.poly(pointed(cx - dw / 2 * pu, cx + dw / 2 * pu, yb, ys, yt))
    p = mats['oak'].patch(s.w, s.h, pu, pv, (0.4, 0.3))
    s.paint(inner, p)
    s.shade(inner * s.rect(cx - 0.02 * pu, 0, cx + 0.02 * pu, s.h), 0.35)
    for t in (0.25, 0.62):
        s.shade(inner * s.rect(0, yb - t * dh * pv, s.w, yb - t * dh * pv + 0.06 * pv), 0.45)
    s.shade(inner * s.rect(0, yt, s.w, ys + 0.2 * pv), 0.65)
    lancet(s, mats, 'front', 4.7, 5.4, 1.0, 3.3, 1, dressing)
    lancet(s, mats, 'front', 10.3, 5.4, 1.0, 3.3, 1, dressing)
    cx, cy = at('front', 12.3, 2.7)
    window(s, mats, cx, cy, 0.6, 0.9, pu, pv, Style(leaves=1, rows=2, frame=srgb(60, 52, 44), shutter=None,
                                                     sill=dressing, lintel=dressing, lintel_height=0.2))
    damp(s, x0, x1, y1, pu, pv)
    # the nave's sides: four two-light lancets
    x0, y0, x1, y1, pu, pv = region('nave')
    for h in (4.9, 11.7, 18.3, 25.1):
        lancet(s, mats, 'nave', h, 3.5, 1.6, 4.8, 2, dressing)
    damp(s, x0, x1, y1, pu, pv)
    x0, y0, x1, y1, pu, pv = region('back')
    damp(s, x0, x1, y1, pu, pv)
    # the annex, a presbytery of two floors
    frame = srgb(214, 210, 198)
    house = Style(leaves=2, rows=3, frame=frame, shutter=srgb(72, 88, 70), sill=dressing, lintel=dressing,
                  lintel_height=0.2)
    oak = Style(colour=srgb(82, 58, 40), frame=srgb(70, 54, 40), glazed=False, sill=dressing, lintel=dressing,
                lintel_height=0.22)
    for name, wins, doors in (('annex_s', ((2.6, 6.0), (8.0, 6.0), (13.7, 6.0), (13.7, 1.9)), (8.25,)),
                              ('annex_w', ((9.1, 6.0),), (3.6,)),
                              ('annex_e', ((2.9, 6.2), (8.6, 6.2)), ())):
        x0, y0, x1, y1, pu, pv = region(name)
        for h, z in wins:
            cx, cy = at(name, h, z)
            window(s, mats, cx, cy, 0.95, 1.45, pu, pv, house)
        for h in doors:
            cx, yb = at(name, h, 0.0)
            door(s, mats, cx, yb, 1.05, 2.25, pu, pv, oak)
        damp(s, x0, x1, y1, pu, pv)
    return s


def build(names, sources, target):
    mats = {
        'boards': Material(sources, 'distressed_painted_planks', srgb(150, 146, 134), contrast=1.0, saturation=0.3),
        'oak': Material(sources, 'rough_pine_door', srgb(74, 52, 36), contrast=0.9, saturation=0.8),
        'barn': Material(sources, 'wood_shutter', srgb(104, 80, 58), contrast=0.9, saturation=0.7),
    }
    out = {}
    if 'church' in names:
        out['church/skin'] = church(sources, mats)
    stone_sill = srgb(196, 190, 176)
    # a render's patches are fainter than a brick wall's
    PLASTER_WEATHERING = (0.025, 0.015)
    if 'farmhouse1' in names:
        # limewashed, with green shutters and an ox-blood barn door, under mossy pantiles
        wall = Material(sources, 'plastered_wall', srgb(212, 206, 190), contrast=0.9, saturation=0.6)
        st = styles(srgb(226, 224, 214), srgb(58, 84, 62), srgb(58, 84, 62), stone_sill, None,
                    barn=srgb(112, 38, 30))
        out['farmhouse1/walls'] = farm_walls('farmhouse1/walls', wall, (15.0, 7.5), resolve(LONGHOUSE, st), st,
                                             mats, PLASTER_WEATHERING)
        tiles = Material(sources, 'ceramic_roof_01', srgb(150, 86, 62),
                         contrast=0.95, saturation=0.75, even=0.25, even_amount=1.0)
        out['farmhouse1/roof'] = farm_roof('farmhouse1/roof', tiles, 1024, (2.40, 2.88))
    if 'farmhouse2' in names:
        # red brick, white frames, stone sills and brick heads, under interlocking tiles
        brick = Material(sources, 'red_brick', srgb(150, 88, 66), contrast=1.0, saturation=0.9, even=0.35)
        st = styles(srgb(222, 220, 212), None, srgb(92, 48, 36), stone_sill, 0.8, 0.15)
        out['farmhouse2/walls'] = farm_walls('farmhouse2/walls', brick, (9.1, 5.9), resolve(FARMHOUSE2_PNG, st), st, mats)
        out['farmhouse2/walls2'] = farm_walls('farmhouse2/walls2', brick, (9.2, 5.8), resolve(FARMHOUSE3_PNG, st), st, mats)
        tiles = Material(sources, 'roof_tiles', srgb(140, 78, 58),
                         contrast=0.95, saturation=0.85, even=0.2, even_amount=1.0)
        out['farmhouse2/roof'] = farm_roof('farmhouse2/roof', tiles, 1024, (1.55, 2.08))
    if 'farmhouse3' in names:
        # a buff render, grey shutters, under slate
        wall = Material(sources, 'grey_plaster', srgb(200, 182, 162), contrast=0.8, saturation=0.4, even=0.3)
        st = styles(srgb(224, 222, 214), srgb(150, 154, 150), srgb(50, 66, 60), stone_sill, None)
        out['farmhouse3/walls'] = farm_walls('farmhouse3/walls', wall, (12.0, 5.15), resolve(FARMHOUSE2_PNG, st), st,
                                             mats, PLASTER_WEATHERING)
        slate = Material(sources, 'roof_slates_03', SLATE, contrast=1.0, saturation=0.5, even=0.4, even_amount=1.0)
        out['farmhouse3/roof'] = farm_roof('farmhouse3/roof', slate, 1024, (1.74, 2.75))
    if 'farmhouse4' in names:
        # ochre limewash over cob, blue-grey shutters and an unpainted barn door, under plain tiles
        wall = Material(sources, 'clay_plaster', srgb(200, 172, 128), contrast=0.85, saturation=0.7)
        st = styles(srgb(214, 212, 202), srgb(96, 112, 122), srgb(96, 112, 122), stone_sill, None)
        st['barn'].colour = None
        out['farmhouse4/walls'] = farm_walls('farmhouse4/walls', wall, (15.0, 7.5), resolve(LONGHOUSE, st), st,
                                             mats, PLASTER_WEATHERING)
        tiles = Material(sources, 'clay_roof_tiles_03', srgb(136, 78, 58),
                         contrast=0.95, saturation=0.85, even=0.25, even_amount=1.0)
        out['farmhouse4/roof'] = farm_roof('farmhouse4/roof', tiles, 1024, (2.40, 2.88))

    for key, s in sorted(out.items()):
        path = os.path.join(target, key + '.png')
        img = np.clip(s.c * 255.0 + 0.5, 0, 255).astype(np.uint8)
        Image.fromarray(img, 'RGB').save(path, optimize=True)
        print('%s %dx%d' % (os.path.relpath(path), s.w, s.h))
    winter(names, target)


def winter(names, target):
    """Each roof's winter skin, from its summer skin and every face drawn from it, as seasons.py lays
    it: the faces of these buildings are the only ones that draw from their skins."""
    for name in names:
        d = os.path.join(target, name)
        v, vt, faces = seasons.read_obj(os.path.join(d, name + '.obj'))
        drawn = {}
        for mtl, corners in faces:
            if mtl and len(corners) >= 3 and min(t for _, t in corners) >= 0:
                drawn.setdefault(mtl, []).append((v[[i for i, _ in corners]], vt[[t for _, t in corners]]))
        for mtl in sorted(drawn):
            path = seasons.diffusemap(os.path.join(target, mtl.split('/')[-2]), mtl)
            if not path:
                continue
            rgba = seasons.load(path)
            cover = seasons.roof_cover(drawn[mtl], (rgba.shape[1], rgba.shape[0]))
            if cover is None:
                continue
            seasons.save(seasons.winter_roof(mtl, rgba, cover), os.path.splitext(path)[0] + '-winter.png')


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument('names', nargs='*', default=['church', 'farmhouse1', 'farmhouse2', 'farmhouse3', 'farmhouse4'])
    aces_sources = os.environ.get('ACES_SOURCES', os.path.expanduser('~/Coding/aces-sources'))
    ap.add_argument('--sources', default=os.path.join(aces_sources, 'buildings-cc0'))
    ap.add_argument('--target', default=os.path.join(HERE, '..', '..', '..', 'target', 'aces', 'models', 'mapobjects',
                                                     'buildings'))
    args = ap.parse_args()
    build(args.names, args.sources, os.path.normpath(args.target))


if __name__ == '__main__':
    main()
