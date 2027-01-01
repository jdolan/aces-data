"""A skin's texels by every part that wears them, for a map drawn from where a texel lies on the aircraft.

A skin's charts lie on one another more often than not: an elevator's top on its tailplane's, one stretch of a wing
on the next, the middle of the upper wing on the lower. A bake keeps the last face drawn on a texel, and a map drawn
from that alone stamps one part's outline on the middle of another's cloth (the B.E.12's tail and lower wing, first
time). So:

- every wearer is kept (acskinbake.layers);
- a texel's ribs are those of the wearer whose chart is the largest, so a chart is whole and a small one laid on it
  takes what is there, as it did in the old maps and does in the paint;
- a rim is drawn only where every wearer has one: the distance to the rim is the greatest of theirs. Where a chart
  runs on alone past the shared texels, the distance comes back to its own within a few centimetres, so nothing steps;
- the distance to a rim is measured on the model: each surface's faces, flat on its plane, 2 mm a cell, read between
  cells. Not from the texels' places, which step.

    w = worn.wear(directory, files, materials, size, group, surfaces)

`group` is acskinbake.layers' (a face's surface, or -1); `surfaces` are, in that order, (name, axes), the two axes
(0 x, 1 y, 2 z) of the plane that the surface is seen square on. `w.bake` is a bake whose places and normals are the
chosen wearers'; `w.surface` the surface of each texel, or -1; `w.rim` the distance to the rim, metres; `w.shared`
the texels with more than one wearer; `w.layers` all of them.
"""
import os, sys
import numpy as np
from PIL import Image, ImageDraw
from scipy import ndimage

sys.path[:0] = [os.path.join(os.path.dirname(os.path.abspath(__file__)), '..')]
import acskinbake as ab

CELL = 0.002
BACK = 1.5                              # a rim's distance comes back to a chart's own at this much a metre of chart


class Worn:
    pass


class Outline:
    """A surface's outline, its faces laid flat on two axes: `rim(P)` is each place's distance to it, metres."""

    def __init__(self, faces, axes):
        self.axes = axes
        flat = faces[:, :, list(axes)]
        self.low = flat.reshape(-1, 2).min(0) - 0.05
        size = np.ceil((flat.reshape(-1, 2).max(0) + 0.05 - self.low) / CELL).astype(int) + 1
        img = Image.new('L', (int(size[0]), int(size[1])), 0)
        draw = ImageDraw.Draw(img)
        for t in (flat - self.low) / CELL:
            draw.polygon([(float(a), float(b)) for a, b in t], fill=255, outline=255)
        grid = np.asarray(img) > 0
        grid = ndimage.binary_closing(grid, iterations=2)          # hairlines between faces are no rim
        self.distance = (ndimage.distance_transform_edt(grid) * CELL).astype(np.float32)

    def rim(self, P):
        c = (P[..., list(self.axes)] - self.low) / CELL
        return ndimage.map_coordinates(self.distance, [c[..., 1], c[..., 0]], order=1, mode='nearest')


def wear(directory, files, materials, size, group, surfaces):
    L = ab.layers(directory, files, materials, size, group)
    b = ab.bake(directory, files, materials, size)
    deep = L.group.shape[0]
    there = L.group >= 0
    outlines = [Outline(L.faces[g], axes) if g in L.faces else None for g, (name, axes) in enumerate(surfaces)]
    rim = np.zeros(L.group.shape, np.float32)
    for g, o in enumerate(outlines):
        m = L.group == g
        if o is not None and m.any():
            rim[m] = o.rim(L.P[m])
    # the wearer whose chart is the largest
    weight = np.where(there, L.charts[np.maximum(L.chart, 0)], -1)
    first = weight.argmax(0)
    any_ = there.any(0)
    take = lambda a: np.take_along_axis(a, first[None].reshape((1, ) + first.shape + (1, ) * (a.ndim - 3)), 0)[0]
    P, N, surface, own = take(L.P), take(L.N), take(L.group).astype(np.int16), take(rim)
    # a rim only where every wearer has one; back to a chart's own where it runs on alone
    most = np.where(there, rim, 0.0).max(0)
    shared = L.count > 1
    texel = np.where(any_, 0.5 * (b.su + b.sv), 0.0)
    limit = np.full(first.shape, np.inf, np.float32)
    for c in np.unique(L.chart[:, shared]):
        if c < 0:
            continue
        mine = (L.chart == c).any(0)
        alone = mine & ~shared
        if not alone.any():
            continue
        box = np.nonzero(mine)
        r0, r1, c0, c1 = box[0].min(), box[0].max() + 1, box[1].min(), box[1].max() + 1
        far = ndimage.distance_transform_edt(~alone[r0:r1, c0:c1])
        for layer in range(deep):
            m = (L.chart[layer, r0:r1, c0:c1] == c) & shared[r0:r1, c0:c1]
            if m.any():
                scale = float(np.median(texel[r0:r1, c0:c1][m]))
                view = limit[r0:r1, c0:c1]
                view[m] = np.minimum(view[m], rim[layer, r0:r1, c0:c1][m] + BACK * far[m] * scale)
    most = np.minimum(most, limit)
    # the texels at a chart's edge, which no face's middle reaches but the picture's filter does, take their neighbour's
    b.P, b.N = ab.pad(P, any_, 2.5) * b.inside[..., None], ab.pad(N, any_, 2.5) * b.inside[..., None]
    w = Worn()
    w.bake, w.layers, w.outlines = b, L, outlines
    w.surface = np.where(b.inside, ab.pad(surface, any_, 2.5), -1).astype(np.int16)
    w.rim = ab.pad(most, any_, 2.5) * (w.surface >= 0)
    w.own = ab.pad(own, any_, 2.5) * (w.surface >= 0)
    w.shared = shared
    return w


def report(w, surfaces, along, ribs):
    """Says, a surface, how many of its texels are shared, on how many the wearers' ribs are not the same ones (more
    than 15 mm apart), and on how many a rim was left out because not every wearer has it there. `along` and `ribs`
    are, a surface, the function of the places that counts its ribs, and their stations."""
    L = w.layers
    offset = np.full(L.group.shape, np.nan, np.float32)
    for g in range(len(surfaces)):
        m = L.group == g
        if m.any():
            d = along[g](L.P[m])[..., None] - np.asarray(ribs[g], np.float32)
            offset[m] = np.take_along_axis(d, np.abs(d).argmin(-1)[..., None], -1)[..., 0]
    with np.errstate(invalid='ignore'):
        import warnings
        with warnings.catch_warnings():
            warnings.simplefilter('ignore')
            spread = np.nan_to_num(np.nanmax(offset, 0) - np.nanmin(offset, 0))
    for g, (name, axes) in enumerate(surfaces):
        all_ = w.surface == g
        if not all_.any():
            continue
        mine = all_ & w.shared
        print('%-16s %7d texels, %6d shared; ribs not the same on %6d; a rim left out on %5d'
              % (name, all_.sum(), mine.sum(), (mine & (spread > 0.015)).sum(),
                 (mine & (w.own < 0.08) & (w.rim > w.own + 0.02)).sum()))
