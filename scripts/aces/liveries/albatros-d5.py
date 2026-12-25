"""The Albatros D.Va's liveries: see aclivery.py. The default is a plain machine as the factory sent it: a varnished
plywood fuselage, fin and tailplane, a clear-doped rudder and elevator, grey-green metal, and the Eisernes Kreuz on
the fuselage and the rudder. Its clean skin is the bare airframe (aircraft/albatros-d5/plywood.py), with no marking
on it, and every livery is painted whole over that, so that none shows another's through its paint.

The package's own skin is Kissenberth's: black, with the edelweiss. It is a livery here, painted whole from the
package's own skin. The others are painted from the bare airframe, and their crosses drawn on the model."""
import os
import numpy as np
from PIL import Image

AIRCRAFT = 'albatros-d5'
UP = os.path.expanduser(os.path.join(os.environ.get('ACES_SOURCES', '~/Coding/aces-sources'), 'albatros-d5a/up'))
PLAIN = os.path.join(UP, 'Albatros_DVa_fuselage_plain_seam.png')
KISSENBERTH = os.path.join(UP, 'Albatros_DVa_fuselage_remacri-4x.png')
NARROW = '/System/Library/Fonts/Supplemental/Arial Narrow Bold.ttf'

# Texels of fuselage.jpg, at 2048 px: where the plain skin's crosses are (the fuselage's two, then the rudder's two),
# and the serial's two places on the rudder.
PLAIN_CROSSES = [(1404, 68, 1584, 256), (892, 388, 1076, 584), (756, 1120, 1032, 1400), (1564, 1120, 1844, 1400)]
STENCIL = (1030, 150, 1152, 222)
SERIALS = [(1040, 1240, 1260, 1350), (1335, 1240, 1555, 1350)]
WHITE = (236, 234, 226)
BLACK = (34, 32, 30)
PLYWOOD = r'^fuselage, tailplane and fins$'
FABRIC = r'^elevator and rudder$'


def boxes(rects):
    """The texels of the rectangles, which are given at 2048 px, on a skin of any size."""
    def f(X, Y):
        k = 2048 / X.shape[1]
        return np.any([(X * k >= x0) & (X * k < x1) & (Y * k >= y0) & (Y * k < y1) for x0, y0, x1, y1 in rects],
                      axis=0)
    return f


def cross(rect, border):
    """An Eisernes Kreuz drawn on the model where the plain skin has one, within `rect` (texels at 2048 px), as seen
    from the side: as large as the skin's, its arms flared, with a white border `border` metres wide. It is drawn
    from each texel's place, so its edges are as sharp as the skin's texels, whatever the source's were."""
    def draw(P, N):
        h, w = P['x'].shape
        k = 2048 / w
        Y, X = np.mgrid[0:h, 0:w]
        x0, y0, x1, y1 = rect
        near = (X * k >= x0 - 40) & (X * k < x1 + 40) & (Y * k >= y0 - 40) & (Y * k < y1 + 40)
        img = Image.open(PLAIN).convert('L').resize((w, h), Image.LANCZOS)
        dark = (X * k >= x0) & (X * k < x1) & (Y * k >= y0) & (Y * k < y1) & (np.asarray(img) < 90) & \
            np.isfinite(P['x']) & ((P['x'] != 0) | (P['y'] != 0))
        # by percentiles: a few of the dark texels are a seam's or a shadow's, far from the cross
        (xa, xb), (ya, yb) = np.percentile(P['x'][dark], [1, 99]), np.percentile(P['y'][dark], [1, 99])
        cx, cy, R = (xa + xb) / 2, (ya + yb) / 2, 0.95 * (xb - xa + yb - ya) / 4      # its border within the panel
        side = np.sign(np.nanmean(N['z'][dark]))
        # whole, on the side: no taller than what of the airframe faces sideways at its station, so that no arm
        # runs under the belly or over the back
        flank = np.isfinite(P['x']) & (np.abs(P['x'] - cx) < 0.1) & (np.sign(N['z']) == side) & \
            (np.abs(N['z']) > 0.5) & (np.abs(P['y'] - cy) < 2 * R)
        lo, hi = np.percentile(P['y'][flank], [1, 99])
        R = min(R, (hi - lo) / 2 - border - 0.01)
        cy = float(np.clip(cy, lo + R + border + 0.01, hi - R - border - 0.01))
        u, v = np.abs(P['x'] - cx), np.abs(P['y'] - cy)

        def arm(a, b):
            half = R * (0.15 + 0.33 * np.clip(a / R, 0, 1) ** 1.7)
            return np.minimum(R - a, half - b)
        d = np.nan_to_num(np.maximum(arm(u, v), arm(v, u)), nan=-1.0)
        inner = np.clip(0.5 + d / 0.004, 0, 1)
        outer = np.clip(0.5 + (d + border) / 0.004, 0, 1) if border else inner
        colour = (np.array(WHITE, np.float32) * (1 - inner[..., None]) + np.array(BLACK, np.float32) * inner[..., None]) / 255
        reach = R + border + 0.02
        on = (np.sign(N['z']) == side) & (np.nan_to_num(u, nan=9) < reach) & (np.nan_to_num(v, nan=9) < reach)
        return colour, (outer * on).astype(np.float32)
    return draw


def crosses(border, rudder_border=None):
    """The four crosses as steps: the fuselage's with `border`, the rudder's with `rudder_border` (the same if None)."""
    rb = border if rudder_border is None else rudder_border
    return [dict(op='draw', draw=cross(r, b)) for r, b in zip(PLAIN_CROSSES, (border, border, rb, rb))]


def painted(colour):
    """The whole airframe in one paint: the plywood and the metal keep a little of their light and dark, the seams
    of their panels; the linen of the rudder and elevator is plain."""
    return [dict(op='fill', to=colour, contrast=0.3, parts=PLYWOOD),
            dict(op='fill', to=colour, contrast=0, parts=FABRIC),
            dict(op='fill', to=colour, contrast=0.3, not_parts=PLYWOOD + '|' + FABRIC)]


# The plain machine: the weight table stencilled on its right side, a white-bordered cross on the plywood, and a plain one on the rudder's clear dope.
# No weight stencil: the package's is a few texels a letter, a smear at any size, and none is better than that.
DEFAULT = {'fuselage': crosses(0.035, 0)}

ABOUT, LIVERIES = {}, {}

# <<kissenberth>>
ABOUT['kissenberth'] = ("Otto Kissenberth's black Albatros D.Va D.2263/17 of Jasta 23b, 1918: a black fuselage and tail "
                        "with the edelweiss on both sides, and D.2263 on the rudder.")
# Its crosses and its serial are drawn anew over the package's, which were lumpy, with a ghost of another serial.
LIVERIES['kissenberth'] = {
    'fuselage': [dict(op='image', image=KISSENBERTH),
                 dict(op='fill', to=(22, 20, 18), contrast=0, texels=boxes(
                     [(x0 - 22, y0 - 22, x1 + 22, y1 + 22) for x0, y0, x1, y1 in PLAIN_CROSSES]))] + crosses(0.03) + [
        dict(op='text', rect=SERIALS[0], text='D.2263', font=NARROW, colour=WHITE, ground=(22, 20, 18), fill=0.8),
        dict(op='text', rect=SERIALS[1], text='D.2263', font=NARROW, colour=WHITE, ground=(22, 20, 18), fill=0.8),
    ],
}
# <</kissenberth>>

# <<richthofen>>
RED = (168, 30, 28)
ABOUT['richthofen'] = ("Manfred von Richthofen's Albatros D.V 1177/17 of Jasta 11, 1917: red fuselage, tail, spinner and "
                       "undercarriage, white-bordered crosses, and D.1177/17 on the rudder; the wings are the default's.")
LIVERIES['richthofen'] = {
    'fuselage': painted(RED) + crosses(0.045) + [
        dict(op='text', rect=SERIALS[0], text='D.1177/17', font=NARROW, colour=(24, 18, 18), fill=0.9),
        dict(op='text', rect=SERIALS[1], text='D.1177/17', font=NARROW, colour=(24, 18, 18), fill=0.9),
    ],
}
# <</richthofen>>

# <<schleich>>
FIELD = (22, 19, 14)


def band(P, N):
    """The white band all round the fuselage just aft of the cockpit, 0.12 m wide."""
    d = 0.06 - np.abs(P['x'] - 0.30)
    c = np.clip(0.5 + d / 0.004, 0, 1).astype(np.float32)
    return np.broadcast_to(np.array(WHITE, np.float32) / 255, P['x'].shape + (3,)), c


ABOUT['schleich'] = ("Eduard Ritter von Schleich's black Albatros D.Va, 'the Black Knight', Jasta 21 and 32b: a black "
                     "fuselage and tail with a white band behind the cockpit and white-bordered crosses.")
LIVERIES['schleich'] = {
    'fuselage': painted(FIELD) + crosses(0.045) + [dict(op='draw', draw=band, parts=PLYWOOD)],
}
# <</schleich>>
