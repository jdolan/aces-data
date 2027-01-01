#!/usr/bin/env python3
"""The cloth of a Sopwith that mgg8.py converted (the Pup, the Triplane): the relief and shine of its wings, its tail
and its fuselage, drawn from what each is built of, on acstructure.py. An aircraft's own relief.py says where its
members are, as a plan (see sopwith-pup/relief.py, which holds every key), and calls `run(plan)`; this file holds what
the two have in common, and no place of either.

What a Sopwith of 1916 is, under its cloth (photos/sopwith-pup and photos/sopwith-triplane, looked at only):

- wings: spruce ribs close together, a doped tape with its stitching over each, the linen drawn tight and sagging a
  little between them, more toward the trailing edge's wire, which it pulls into scallops; two spars, which the cloth
  lies on underneath; ailerons on an open hinge line;
- tailplane and elevator: the same, on fewer ribs; fin and rudder: a steel tube rim with a tape doped round it and a
  few ribs across;
- fuselage: a wire-braced box of four longerons and uprights, with flat linen on its sides and belly, which sags bay
  by bay; the side's cloth is laced, with eyelets and a cord, along a seam under the upper longeron and down one
  upright seam; behind the cockpit a rounded decking on stringers, over which the cloth lies in flat strips.

Nothing is drawn at a marking's edge: a roundel is paint.

The conversion gave each colour of the source's paint charts of its own, so a roundel's rings are islands apart from
the wing about them. Every height here is a function of the place on the aircraft alone, so it runs on under them.

The maps are those the lighting reads (acstructure.py): the normal map at `roughness 1`, the specular map's rgb the
reflectance, which is a dielectric's throughout, and its alpha the gloss. What the finish is goes by the paint's
colour: PC10 is matt, clear-doped linen shines, a marking's enamel lies between.

What a plan may also hold, which the Triplane's does (sopwith-triplane/relief.py): `knots`, the stitching drawn
larger than life; `lace_scale`, the lacing likewise; `fin_span`, for a rudder that reaches below the tailplane;
`specs`, for a livery whose paint shines otherwise; a function as `unline`; `seamless`, which mends the
fuselage's sag at the edges of its charts; `taut`, for painted sides through which no frame shows; and `lace_y`,
the Snipe's, for a lacing that lies at one height of the model along a side that is rounded. Without them the maps
are those the Pup was given, to the byte.

Run again, it changes nothing: the normal map is the same bytes, and a skin's colour, once shaded, says so in its
JPEG comment and is left alone with its specular map, which goes by the paint as it was before the shading. To make
them anew, bring back the pictures as the conversion left them.
"""
import os
import cv2
import numpy as np
from PIL import Image
from scipy import ndimage

import acstructure as st
from acstructure import smooth, bump

ROOT = os.path.normpath(os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..', '..'))
MARK = b'sopwith.py: shaded'

# How much deeper than life the cloth's sag and its members are drawn: true to scale, cloth reads flat in the game
# (../../../../aces-sources/plans/relief-brief.md).
CLOTH = 5.0
STEEPEST = 0.75                       # no slope past 37 degrees
SPECULARITY = 4.0                     # the sharpest exponent the maps can hold: (1 + 4)^4 = 625
X, Y, Z = 0, 1, 2


def folder(plan):
    return os.path.join(ROOT, 'target', 'aces', 'models', 'aircraft', plan['aircraft'])


class Clouds:
    """acstructure.fbm3 at half the skin's size: clouds are smooth, and a quarter of the work. The places are carried
    past the charts' edges first, so that nothing strange is drawn in at an edge."""

    def __init__(self, T, aircraft):
        self.size, self.aircraft = T.size, aircraft
        self.P = st.pad(T.pos[::2, ::2], T.used[::2, ::2])

    def __call__(self, cell, name, octaves=3):
        a = st.fbm3(self.P, cell, st.seed_of(self.aircraft, name), octaves=octaves).astype(np.float32)
        return ndimage.zoom(a, 2, order=1)[:self.size[0], :self.size[1]]


def extent(T, mask, along, across, step=0.02):
    """For each texel of `mask`, the least and the greatest of the coordinate `across` among the mask's texels at its
    place along the axis `along`: a wing's leading and trailing edges at each station, a fuselage's longerons at
    each frame. (acstructure.Texels.fraction gives their ratio alone.)"""
    a, c = T.pos[..., along][mask], T.pos[..., across][mask]
    i = np.floor((a - a.min()) / step).astype(int)
    n = i.max() + 1
    lo, hi = np.full(n, np.inf), np.full(n, -np.inf)
    np.minimum.at(lo, i, c)
    np.maximum.at(hi, i, c)
    ok = np.isfinite(lo)
    x = np.arange(n)
    lo, hi = np.interp(x, x[ok], lo[ok]), np.interp(x, x[ok], hi[ok])
    lo, hi = ndimage.minimum_filter1d(lo, 3), ndimage.maximum_filter1d(hi, 3)
    out_lo, out_hi = np.zeros(T.size, np.float32), np.ones(T.size, np.float32)
    out_lo[mask], out_hi[mask] = lo[i], hi[i]
    return out_lo, out_hi


def dots(along, across, pitch, radius, offset=0.0):
    """Round domes along a line: 1 at each centre, 0 beyond `radius`; `along` and `across` in metres."""
    s = (along - offset + pitch / 2) % pitch - pitch / 2
    return np.clip(1.0 - (s * s + across * across) / (radius * radius), 0.0, 1.0)


def fields(T):
    return {k: np.zeros(T.size, np.float32) for k in ('tape', 'hollow', 'ridge', 'gap', 'lace', 'frame', 'oil', 'worn', 'spar')}


def ribbed(T, F, h, mask, span, stations, run, chord, deep, sag, cap=0.0012, tape_width=0.04, spars=(), under=None,
           chord_len=1.0, knots=None):
    """Cloth over ribs at `stations` of the coordinate `span`, on the texels `mask`: into the height `h` and the
    fields `F`. `deep` is how much of the sag each texel has, 0 to 1; `chord` 0 at the leading edge and 1 at the
    trailing; `spars` the spars' places along it, which show most where `under` is. `knots`: the stitching's knots
    drawn larger than acstructure.covering's, which are life size and less than a texel of a coarse skin: how far
    apart, how high, and half their length along the rib and half their width across it, in metres."""
    d, mid = st.members(span, stations)
    hh, on = st.covering(d, mid, run=run, cap=cap, width=0.03, tape=0.0007, tape_width=tape_width,
                         sag=CLOTH * sag * deep, stitch=0.05, knot=0.0 if knots else 0.0006, turn=0.006)
    if knots:
        pitch, high, long, wide = knots
        hh = hh + high * bump(((run / pitch) % 1 - 0.5) * pitch, long, long) * bump(d, wide, wide)
    for at in spars:
        lift = 0.0012 if under is None else np.where(under, 0.0016, 0.0007)
        spar = bump((chord - at) * chord_len, 0.012, 0.035)
        hh = hh + lift * spar * (0.4 + 0.6 * mid)
        F['spar'][mask] = np.maximum(F['spar'], spar)[mask]
    h[mask] += hh[mask]
    F['tape'][mask] = on[mask]
    F['hollow'][mask] = (mid * deep)[mask]
    F['ridge'][mask] = bump(d, 0.006, 0.012)[mask]
    return d


def joint_lines(points, seed, tpm, tolerance=0.006, least=0.3):
    """The straight edges that a moving part's joints lie along, as segments (two ends each, in metres), found among
    the places of its edge texels, `tpm` of them to a metre: the line that most of them lie within `tolerance` of,
    then the next among the rest, and so on. An edge has a texel at every step along it, so a line through
    scattered texels (the charts of a roundel that a hinge crosses) is left out, and so is what is not `least`
    long: the clutter where a hinge meets a wing tip."""
    rng = np.random.default_rng(seed)
    left, out = np.asarray(points, np.float64), []
    for _ in range(16):
        if len(left) < 30:
            break
        best = None
        for _ in range(300):
            a, b = left[rng.choice(len(left), 2, replace=False)]
            along = b - a
            n = np.linalg.norm(along)
            if n < 0.05:
                continue
            along = along / n
            off = left - a
            near = np.linalg.norm(off - np.outer(off @ along, along), axis=1) < tolerance
            if best is None or near.sum() > best.sum():
                best = near
        if best is None or best.sum() < 30:
            break
        # the line through those texels, and the stretches of it that they cover
        mine = left[best]
        mid = mine.mean(0)
        along = np.linalg.svd(mine - mid, full_matrices=False)[2][0]
        off = left - mid
        near = np.linalg.norm(off - np.outer(off @ along, along), axis=1) < tolerance
        t = np.sort(off[near] @ along)
        for run in np.split(t, np.nonzero(np.diff(t) > 0.05)[0] + 1):
            if run[-1] - run[0] >= least and len(run) >= 0.6 * tpm * (run[-1] - run[0]):
                out.append((mid + run[0] * along, mid + run[-1] * along))
        left = left[~near]
    return out


def off(P, a, b):
    """The distance of each of the points `P` from the segment a to b."""
    along = b - a
    t = np.clip(((P - a) @ along) / (along @ along), 0, 1)
    return np.linalg.norm(P - a - np.outer(t, along), axis=1)


def hinges(T, F, h, moving):
    """The open joints of the moving parts: the cloth rolls over the lip at either side of each, and the lip is in
    shade. The model has the gap itself, a finger wide, so only the two lips are drawn: along the straight lines
    that the parts' edges lie on, by every texel's distance from them on the model, and not from the edge texels
    themselves, whose stair-steps it followed. Thin, straight, a texel soft, and ending where the edge's straight
    run ends."""
    d = np.full(T.size, 9.0, np.float32)
    for name in moving:
        joint = T.joints((name, ))
        if not joint.any():
            continue
        P = T.pos.reshape(-1, 3).astype(np.float64)
        mine = T.part == T.files.index(name)
        tpm = float(np.median(T.tpm[joint]))
        sides = [joint_lines(T.pos[joint & side], st.seed_of('hinge', name, k), tpm) for k, side in enumerate((mine, ~mine))]
        for k in (0, 1):
            for a, b in sides[k]:
                # a lip has the other part's lip across the gap: a marking's chart that ends near a hinge has none
                if min([off(((a + b) / 2)[None], *c)[0] for c in sides[1 - k]], default=1.0) > 0.027:
                    continue
                d = np.minimum(d, off(P, a, b).reshape(T.size).astype(np.float32))
    # a wing tip may be a fan of charts a few texels each, which a line three texels wide turns into a blot
    whole = T.used & (np.bincount(T.island.ravel())[T.island] >= 200)
    texel = 1 / np.maximum(T.tpm, 1.0)
    h -= (0.004 * (1 - smooth(0.0, 0.012, d)) * whole).astype(np.float32)
    F['gap'] = np.maximum(F['gap'], 0.7 * np.clip(1 - (d - 0.003) / texel, 0, 1) * whole).astype(np.float32)


# ---- the three skins' structure: each gives the height in metres and the fields that the shine and the shade go by

def wings(T, plan, clouds):
    P, F = T.pos, fields(T)
    x, y, z = P[..., X], P[..., Y], P[..., Z]
    h = np.zeros(T.size, np.float32)
    level = smooth(0.35, 0.75, np.abs(T.nrm[..., Y]))              # an edge's own strip of faces has no sag
    under = T.nrm[..., Y] < -0.3
    F['under'] = under
    F['chord'] = np.zeros(T.size, np.float32)
    for lo, hi in plan['tiers']:
        tier = T.used & (y > lo) & (y < hi)
        if not tier.any():
            continue
        trail, lead = extent(T, tier, Z, X)
        length = np.maximum(lead - trail, 1e-3)
        chord = np.clip((lead - x) / length, 0, 1)
        tip = float(np.abs(z[tier]).max())
        deep = smooth(0.015, 0.16, chord) * (0.75 + 0.45 * smooth(0.5, 1.0, chord)) * level \
            * smooth(tip - 0.03, tip - 0.25, np.abs(z))
        ribbed(T, F, h, tier, np.abs(z), plan['ribs'], x, chord, deep, plan['sag'], spars=plan['spars'], under=under,
               chord_len=length, knots=plan.get('knots'))
        # a tape round the leading edge
        band = bump((chord - 0.03) * length, 0.014, 0.008) * tier
        h += (0.0005 * band).astype(np.float32)
        F['tape'] = np.maximum(F['tape'], 0.7 * band).astype(np.float32)
        F['chord'][tier] = chord[tier]
        # where a boot comes: the lower wing's roots, by the cockpit
        if lo == min(t[0] for t in plan['tiers']):
            F['worn'][tier] = (smooth(plan['walk'] + 0.5, plan['walk'], np.abs(z)) * smooth(0.25, 0.5, chord) * ~under)[tier]
        F['oil'][tier] = (smooth(plan['walk'] + 0.9, 0.3, np.abs(z)) * np.where(under, 0.8, 0.35))[tier]
    hinges(T, F, h, plan['moving'])
    finish_height(T, F, h, clouds, 900, scuff=F['worn'] + 0.25 * smooth(0.1, 0.0, F['chord']) + 0.1)
    return h, F


def tail(T, plan, clouds):
    P, F = T.pos, fields(T)
    x, y, z = P[..., X], P[..., Y], P[..., Z]
    h = np.zeros(T.size, np.float32)
    edge = T.edge_distance()
    flat = np.abs(T.nrm[..., Y]) > 0.7
    plane = T.used & flat
    upright = T.used & (np.abs(T.nrm[..., Z]) > 0.7) & (y > plan['fin'])
    if 'fin_span' in plan:                                         # a rudder that reaches below the tailplane: the
        upright &= np.abs(z) < plan['fin_span']                    # tailplane's own tips face sideways too
    F['under'] = T.nrm[..., Y] < -0.3
    trail, lead = extent(T, plane, Z, X)
    chord = np.clip((lead - x) / np.maximum(lead - trail, 1e-3), 0, 1)
    tip = float(np.abs(z[plane]).max())
    deep = smooth(0.02, 0.2, chord) * smooth(tip - 0.02, tip - 0.2, np.abs(z)) * smooth(0.0, 0.05, edge)
    ribbed(T, F, h, plane, np.abs(z), plan['ribs'], x, chord, deep, plan['sag'], tape_width=0.034, knots=plan.get('knots'))
    # the fin and the rudder: a tube rim, a tape round it, a few ribs across; the cloth is drawn tight
    deep = smooth(0.0, 0.12, edge)
    ribbed(T, F, h, upright, y, plan['fin_ribs'], x, chord, deep, plan['fin_sag'], cap=0.0008, tape_width=0.03)
    band = bump(edge - 0.02, 0.016, 0.006) * upright
    h += (0.0006 * band).astype(np.float32)
    F['tape'] = np.maximum(F['tape'], band).astype(np.float32)
    hinges(T, F, h, plan['moving'])
    finish_height(T, F, h, clouds, 250, scuff=0.15 + 0.6 * smooth(0.1, 0.0, edge))
    return h, F


def fuselage(T, plan, clouds):
    P, F = T.pos, fields(T)
    x, y, z = P[..., X], P[..., Y], P[..., Z]
    h = np.zeros(T.size, np.float32)
    blur = lambda a: ndimage.gaussian_filter(a.astype(np.float32), 3)
    if plan.get('seamless'):
        # carried past each chart's edge first: the blur brought the unused texels' nought in at every edge, and a
        # marking that is a chart of its own (a roundel's ring) stood out of the side as if embossed
        blur = lambda a: ndimage.gaussian_filter(st.pad(a.astype(np.float32), T.used), 3)
    sides = T.select(lambda s: abs(s['normal'][Z]) > 0.7)
    deck = T.select(lambda s: s['normal'][Y] > 0.7)
    belly = T.select(lambda s: s['normal'][Y] < -0.7)
    F.update(sides=sides, deck=deck, belly=belly, under=belly)
    d, mid = st.members(x, plan['frames'])
    F['frame'] = d
    cloth = x < plan['metal']

    # the sides: flat linen from longeron to longeron, over the uprights
    bottom, top = extent(T, sides, X, Y)
    height = np.maximum(top - bottom, 1e-3)
    t = np.clip((y - bottom) / height, 0, 1)
    deep = blur(4 * t * (1 - t)) * cloth
    taut = plan.get('taut')
    if taut:
        # Painted sides are taut and smooth, and no frame shows through them (Jay, beside a Camel in flight): the
        # sag `taut` times life's, and no upright, no tape, and no band of them in the gloss or the shade
        hh, on = st.covering(d, mid, run=y, cap=0.0, width=0.03, tape=0.0, tape_width=0.03, sag=taut * plan['sag'] * deep,
                             knot=0.0, turn=0.03)
        h[sides] += hh[sides]
    else:
        hh, on = st.covering(d, mid, run=y, cap=0.0009, width=0.03, tape=0.0005, tape_width=0.03, sag=CLOTH * plan['sag'] * deep,
                             knot=0.0, turn=0.008)
        # an upright ends at the longerons: its line and its tape fade out there, and so under the decking's paint
        within = smooth(0.0, 0.08, t) * smooth(1.0, 0.88, t) * cloth
        hh = np.where(hh > 0, hh * within, hh)
        h[sides] += hh[sides]
        F['tape'][sides] = (0.6 * on * within)[sides]
        F['hollow'][sides] = (mid * deep)[sides]
        F['ridge'][sides] = (bump(d, 0.008, 0.014) * within)[sides]

    # the lacing: a seam along the side under the upper longeron, and one down an upright. Two doped edges meet, with
    # eyelets either side, and a cord from one to the next.
    x0, x1, at = plan['lace']
    q = (t - at) * height                                            # metres above the seam
    if 'lace_y' in plan:
        q = y - plan['lace_y']                                       # a rounded side's height is no guide: by the model's
    run = sides & (x > x0) & (x < x1)
    wide = plan.get('lace_scale', 1.0)
    strip, slit, eyes, cord = lacing(x, q, wide)
    seam = plan['seam']
    if seam is not None:
        run2 = sides & (t < at) & (t > 0.03)
        s2, l2, e2, c2 = lacing(y, x - seam, wide)
        strip, slit, eyes, cord = [np.where(run2 & (np.abs(x - seam) < 0.03 * wide), b, a * run)
                                   for a, b in ((strip, s2), (slit, l2), (eyes, e2), (cord, c2))]
    else:
        strip, slit, eyes, cord = [a * run for a in (strip, slit, eyes, cord)]
    h += (0.0009 * strip - 0.0012 * slit + 0.0022 * eyes + 0.0012 * cord * (1 - eyes)).astype(np.float32)
    F['tape'] = np.maximum(F['tape'], strip).astype(np.float32)
    F['lace'] = np.clip(slit + 0.7 * eyes, 0, 1).astype(np.float32)
    F['cord'] = (cord * (1 - eyes)).astype(np.float32)

    # the decking behind the cockpit: cloth in flat strips from stringer to stringer, and hardly a sag at the formers
    left, right = extent(T, deck, X, Z)
    width = np.maximum(right - left, 1e-3)
    s = np.clip((z - left) / width, 0, 1)
    ds = np.min([np.abs(s - k) for k in plan['stringers']], axis=0) * width
    strips = 1 - (1 - np.clip(ds / 0.04, 0, 1)) ** 2
    aft = deck & (x < plan['deck'])
    h[aft] -= (CLOTH * 0.0016 * strips * (0.8 + 0.2 * mid))[aft]
    F['hollow'][aft] = (0.6 * strips)[aft]
    F['ridge'][aft] = bump(ds, 0.005, 0.01)[aft]

    # the belly: flat linen, bay by bay
    left, right = extent(T, belly, X, Z)
    s = np.clip((z - left) / np.maximum(right - left, 1e-3), 0, 1)
    deep = blur(4 * s * (1 - s)) * cloth
    hh, on = st.covering(d, mid, run=z, cap=0.0009, width=0.03, tape=0.0, sag=CLOTH * plan['sag'] * deep, knot=0.0, turn=0.008)
    h[belly] += hh[belly]
    F['hollow'][belly] = (mid * deep)[belly]
    F['ridge'][belly] = bump(d, 0.008, 0.014)[belly]

    # the rotary's castor oil, thrown from the cowl and carried aft: low on the sides, and along the belly
    aft = np.exp(-np.clip(plan['metal'] - x, 0, None) / 1.3)
    F['oil'] = (sides * aft * (0.2 + 0.8 * smooth(0.6, 0.0, t)) + belly * np.exp(-np.clip(plan['metal'] - x, 0, None) / 2.2)).astype(np.float32)
    # hands at the cockpit's sides, and where the tail is lifted
    c0, c1 = plan['cockpit']
    F['worn'] = (sides * bump(x - (c0 + c1) / 2, (c1 - c0) / 2, 0.25) * smooth(0.55, 0.9, t)
                 + 0.7 * sides * smooth(plan['lift'] + 0.5, plan['lift'], x) * smooth(0.5, 0.1, t)).astype(np.float32)
    hinges(T, F, h, plan['moving'])
    finish_height(T, F, h, clouds, 700, scuff=F['worn'] + 0.08)
    return h, F


def lacing(along, q, wide=1.0):
    """A laced seam along a line, `q` metres off it: the doped strip, the slit where the two edges meet, the
    eyelets, and the cord's zigzag; `wide` times as large as life."""
    along, q = along / wide, q / wide
    strip = bump(q, 0.018, 0.004)
    slit = bump(q, 0.0015, 0.002)
    pitch = 0.03
    eyes = np.maximum(dots(along, q - 0.009, pitch, 0.0045), dots(along, q + 0.009, pitch, 0.0045, pitch / 2))
    zig = 0.009 * (np.abs(((along / pitch) % 1.0) * 2 - 1) * 2 - 1)
    cord = bump(q - zig, 0.0015, 0.002)
    return strip, slit, eyes, cord


def finish_height(T, F, h, clouds, count, scuff):
    """What every cloth has: the dope's own unevenness, a brush's width across, and scuffs where hands and boots come."""
    h += (T.used * 0.0005 * clouds(0.05, 'dope')).astype(np.float32)
    F['scuff'] = T.strokes((np.clip(scuff, 0, 2) * T.used).astype(np.float32), count, (0.015, 0.08), (1, 0, 0), 0.4,
                           st.seed_of(clouds.aircraft, 'scuffs', count))
    h -= (0.0002 * F['scuff']).astype(np.float32)


# ---- the finish

def paint(rgb):
    """What each texel wears, by its colour, 0 to 1 each: PC10 (a dark brown or khaki), and a marking's enamel (blue,
    red, white, black). What is neither is clear-doped linen."""
    c = rgb.astype(np.float32) / 255
    r, g, b = c[..., 0], c[..., 1], c[..., 2]
    top, low = c.max(2), c.min(2)
    pc10 = smooth(0.50, 0.38, top) * smooth(0.02, 0.06, r - b)
    enamel = np.maximum.reduce([smooth(0.04, 0.12, b - r), smooth(0.25, 0.4, r - g), smooth(0.78, 0.86, low),
                                smooth(0.16, 0.10, top)])
    blur = lambda a: ndimage.gaussian_filter(a, 1.5)
    return blur(pc10 * (1 - enamel)), blur(enamel)


def shine(T, F, rgb, clouds):
    """The reflectance (linear) and the gloss (a Blinn exponent) of a skin, texel by texel."""
    pc10, enamel = paint(rgb)
    gloss = 26.0 ** pc10 * 75.0 ** enamel * 95.0 ** np.clip(1 - pc10 - enamel, 0, 1)
    broad, fine = clouds(0.45, 'gloss'), clouds(0.07, 'gloss fine', 2)
    gloss = gloss * 2 ** (1.3 * broad + 0.5 * fine)
    top = ~F['under']
    # rubbed crests and tapes about 1.65 times the middle, dull hollows about 0.55
    gloss = gloss * (1 + 0.65 * np.maximum(F['tape'], F['ridge']))
    gloss = gloss * (1 - 0.45 * F['hollow'] * np.where(top, 1.0, 0.5))
    scuff = F['scuff']
    gloss = gloss * (1 - 0.8 * scuff) + 14 * 0.8 * scuff                    # a scuff dulls dope
    worn = F['worn'] * np.clip(0.55 + 0.9 * broad + 0.4 * fine, 0, 1)
    gloss = gloss * (1 - 0.6 * worn)
    f0 = np.full(T.size, 0.04, np.float32)
    f0 *= 1 - 0.3 * F['hollow'] * top * (0.5 + 0.5 * broad)                 # dust lies in the hollows of upper surfaces
    f0 *= 1 - 0.25 * worn
    streak = clouds((0.6, 0.05, 0.05), 'oil')
    oil = np.clip(0.55 * smooth(0.55, 0.1, 1 - 0.7 * F['oil'] * (0.75 + 0.6 * streak + 0.35 * clouds(0.09, 'oil blots'))), 0, 1)
    gloss = gloss * (1 - oil) + (240 + 160 * fine) * oil                    # castor oil: wet, whatever the paint
    f0 = f0 * (1 - oil) + 0.045 * oil
    lace = F['lace']
    gloss = gloss * (1 - 0.6 * lace)                                        # cord and eyelets, and the dirt they hold
    if 'sides' in F:
        # A fuselage's side is flat, so the sun mirrors in the whole of it at once, and at a dielectric's 0.04 it
        # turned milky, roundel, serial and all: dusty, and duller
        f0 = np.where(F['sides'], 0.55 * f0, f0)
        gloss = np.where(F['sides'], 0.6 * gloss, gloss)
    gap = F['gap']                                                          # the gaps: dull and dark
    gloss = gloss * (1 - gap) + 6 * gap
    f0 = f0 * (1 - 0.6 * gap)
    return np.repeat(f0[..., None], 3, 2), np.clip(gloss, 2, 620), oil


def shade(T, F, rgb, oil, structure):
    """What the relief does to a skin's colour, lightly: the gaps are dark, a tape's crest is rubbed a little paler on
    PC10, dust greys the hollows, oil darkens what it wets, the lacing's slit and eyelets are dark and its cord pale;
    and under clear linen the members show as a faint shadow (`structure`: where they lie, 0 to 1)."""
    pc10, enamel = paint(rgb)
    top = ~F['under']
    edges = np.clip(np.abs(ndimage.sobel(F['tape'], 0)) + np.abs(ndimage.sobel(F['tape'], 1)), 0, 4) / 4
    # a joint is dark from above, where the sun leaves it in shade; from below it is a fine line, finer across a marking
    joint = 0.6 * np.where(top, 1.0, 0.45) * (1 - 0.5 * enamel * ~top)
    tone = 1 - joint * F['gap'] - 0.05 * edges - 0.06 * oil - 0.05 * F['hollow'] * np.where(top, 1.0, 0.4) \
        + 0.06 * F['tape'] * pc10 * top + 0.05 * F['ridge'] * pc10 * top \
        - 0.22 * F['lace'] + 0.06 * F.get('cord', 0) - 0.05 * F['worn']
    tone = tone - 0.10 * structure * np.clip(1 - pc10 - enamel, 0, 1)
    c = rgb.astype(np.float32)
    s = F['scuff'][..., None]
    pale = smooth(0.35, 0.55, c.mean(2, keepdims=True) / 255)
    c = c + s * ((1 - pale) * 0.10 * (np.array([176, 160, 128], np.float32) - c) - pale * 0.06 * c)
    return np.where(T.used[..., None], np.clip(c * tone[..., None], 0, 255), rgb).round().astype(np.uint8)


def unlined(T, rgb, width):
    """A skin's colour without the source's thin painted lines, which are a square grid on the wings, along the span
    as well as across it: a median `width` texels across takes them out and keeps a marking's edge. Island by island,
    each carried past its own edge first, so that no neighbour's colour comes in."""
    out = rgb.copy()
    for i, s in T.islands.items():
        if s['texels'] < 400:
            continue
        box = tuple(slice(max(b.start - width, 0), b.stop + width) for b in s['box'])
        mine = T.island[box] == i
        idx = ndimage.distance_transform_edt(~mine, return_indices=True)[1]
        crop = np.ascontiguousarray(rgb[box][idx[0], idx[1]])
        out[box][mine] = cv2.medianBlur(crop, width)[mine]
    return out


# ---- a skin, whole

def skin(plan, name, build, material=None, unline=0, structure=None):
    """Writes one skin's normal and specular maps and .mat files, and shades its pictures: `plan[name]` is its plan,
    whose `skins` are the pictures that share the maps (the first gives the maps their name and the paint they go
    by), `build` the structure's function above. A livery whose paint shines otherwise is named in the plan's
    `specs`, with the skin whose specular map it wears, which may be itself. `unline` is unlined()'s width, or an
    aircraft's own function of the texels and the colour."""
    base = folder(plan)
    part = dict(plan[name], aircraft=plan['aircraft'])
    skins = part['skins']
    first = os.path.join(base, skins[0] + '.jpg')
    im = Image.open(first)
    T = st.Texels(base, 'aircraft/%s/%s' % (plan['aircraft'], material or skins[0]), im.size[::-1],
                  welded=plan.get('welded', ()))
    clouds = Clouds(T, plan['aircraft'])
    h, F = build(T, part, clouds)
    sx, sy = T.slopes(h)
    steep = np.maximum(np.hypot(sx, sy) / STEEPEST, 1)
    st.write_normal(st.pad(sx / steep, T.used, 8, 0.0), st.pad(sy / steep, T.used, 8, 0.0),
                    os.path.join(base, skins[0] + '_norm.jpg'))
    tilt = np.degrees(np.arctan(np.hypot(sx, sy)))[T.used]
    print('%s_norm: tilt mean %.1f, median %.1f, 95%% %.1f degrees' % (skins[0], tilt.mean(), *np.percentile(tilt, (50, 95))))
    for k, one in enumerate(skins):
        path = os.path.join(base, one + '.jpg')
        im = Image.open(path)
        own = part.get('specs', {}).get(one, skins[0])                  # the skin whose specular map this one wears
        write_mat(plan['aircraft'], one, SPECULARITY, maps=skins[0], spec=own)
        rgb = np.asarray(im.convert('RGB'))
        done = im.info.get('comment') == MARK
        if unline and not done:
            rgb = unline(T, rgb) if callable(unline) else unlined(T, rgb, unline)
        if done:
            print('%s: shaded already, left as it is, with its specular map' % one)
            continue
        f0, gloss, oil = shine(T, F, rgb, clouds)
        if own == one:
            st.write_spec(f0, gloss, SPECULARITY, os.path.join(base, one + '_spec.png'), T.used)
            print('%s_spec: gloss median %.0f, 5%% %.0f, 95%% %.0f' % ((one, ) + tuple(np.percentile(gloss[T.used], (50, 5, 95)))))
        lines = structure(T, F) if structure else 0
        Image.fromarray(shade(T, F, rgb, oil, lines)).save(path, quality=93, subsampling=0, comment=MARK)
    return T, F


def write_mat(aircraft, name, specularity, roughness=1.0, maps=None, metal=False, spec=None):
    lines = ['{', '\tdiffusemap aircraft/%s/%s' % (aircraft, name), '\troughness %g' % roughness,
             '\tspecularity %g' % specularity]
    if maps:
        lines += ['\tnormalmap aircraft/%s/%s_norm' % (aircraft, maps), '\tspecularmap aircraft/%s/%s_spec' % (aircraft, spec or maps)]
    if metal:
        lines.append('\tsurface "metal"')
    open(os.path.join(ROOT, 'target', 'aces', 'models', 'aircraft', aircraft, name + '.mat'), 'w').write('\n'.join(lines + ['}']) + '\n')


# ---- what is not cloth on the airframe: the wheel covers and the airscrew

def tile_slopes(height, tpm):
    """A repeating tile's slopes, from its height in metres."""
    return ((np.roll(height, -1, 1) - np.roll(height, 1, 1)) * 0.5 * tpm, (np.roll(height, -1, 0) - np.roll(height, 1, 0)) * 0.5 * tpm)


def disc(plan):
    """The wheel covers: doped linen laced over the spokes, a cone 57 cm across on a picture of 60 cm. The spokes
    show through as faint ridges, the cloth is laced to the rim, and the dope shines as dope does: it was as matt
    as felt. The picture stays."""
    base = folder(plan)
    size = Image.open(os.path.join(base, 'disc.jpg')).size[::-1]
    yy, xx = (np.mgrid[0:size[0], 0:size[1]] + 0.5) / size[0] - 0.5
    r, a = np.hypot(xx, yy) * 0.6, np.arctan2(yy, xx)                       # metres from the hub
    spoke = np.abs(((a / (2 * np.pi) * 20) % 1.0) - 0.5) * 2                # 0 on a spoke, 1 midway; twenty show
    between = 1 - (1 - spoke) ** 2
    on = smooth(0.045, 0.10, r) * smooth(0.285, 0.25, r)
    h = -CLOTH * 0.0010 * between * on * (r / 0.285)
    h += 0.0012 * bump(r - 0.272, 0.004, 0.006)                             # the rim's bead, where it is laced
    h += 0.0015 * bump(r, 0.035, 0.008)                                     # the hub's cap
    sx, sy = tile_slopes(h, size[0] / 0.6)
    st.write_normal(sx, sy, os.path.join(base, 'disc_norm.jpg'))
    broad = st.image_noise(size, 50, st.seed_of(plan['aircraft'], 'disc broad'))
    fine = st.image_noise(size, 5, st.seed_of(plan['aircraft'], 'disc fine'))
    gloss = 70 * 2 ** (1.1 * broad + 0.4 * fine) * (1 + 0.65 * (1 - between) * on) * (1 - 0.45 * between * on)
    gloss = gloss * (1 - 0.6 * smooth(0.20, 0.29, r))                       # the rim is dusty, from the ground
    f0 = 0.04 * (1 - 0.3 * smooth(0.20, 0.29, r))
    st.write_spec(np.repeat(f0[..., None], 3, 2), np.clip(gloss, 2, 620), 3.0, os.path.join(base, 'disc_spec.png'))
    write_mat(plan['aircraft'], 'disc', 3.0)


def propeller(plan, plates=True):
    """The airscrew's shine: varnished mahogany, in clouds, dulled along the edges and toward the tips, where grit
    strikes it, and smeared a third of the way out, where it is swung by hand; the boss's plates are steel, blued and
    oiled, not bare, where the picture holds them (`plates`: the Triplane's are a part of their own). Its picture
    stays, and so does its flat normal map: the blades are in many small charts, and any slope turned from one to
    the next and broke the highlight into flecks (the Pup's NOTES.md)."""
    base = folder(plan)
    rgb = np.asarray(Image.open(os.path.join(base, 'propeller.jpg')).convert('RGB')).astype(np.float32) / 255
    T = st.Texels(base, 'aircraft/%s/propeller' % plan['aircraft'], rgb.shape[:2])
    P = T.pos
    r = np.hypot(P[..., 1], P[..., 2])                                      # the file's origin is the hub
    reach = float(r[T.used].max())
    edge = T.edge_distance()
    clouds = st.fbm3(P, 0.12, st.seed_of(plan['aircraft'], 'varnish'), octaves=3)
    fine = st.fbm3(P, 0.02, st.seed_of(plan['aircraft'], 'varnish fine'), octaves=3)
    gloss = 380 * 2 ** (0.7 * clouds + 0.2 * fine)
    worn = np.clip(smooth(0.010, 0.0, edge) * (0.35 + 0.65 * smooth(0.45 * reach, reach, r))
                   + smooth(0.8 * reach, reach, r) * (0.3 + 0.5 * fine), 0, 1)
    gloss = gloss * (1 - worn) + 55 * worn
    hands = bump(r - 0.38 * reach, 0.08 * reach, 0.12 * reach) * np.clip(0.5 + 1.2 * fine, 0, 1)
    gloss = gloss * (1 - 0.6 * hands) + 140 * 0.6 * hands
    f0 = np.full(T.size, 0.04, np.float32) * (1 - 0.3 * worn)
    plate = (r < 0.098) & (np.abs(T.nrm[..., 0]) > 0.7) & T.used & plates  # finishes.py's plates
    gloss = np.where(plate, 150 * 2 ** (0.8 * clouds), gloss)
    f0 = np.where(plate, 0.18, f0)
    st.write_spec(np.repeat(f0[..., None], 3, 2), np.clip(gloss, 2, 620), 4.0, os.path.join(base, 'propeller_spec.png'), T.used)
    write_mat(plan['aircraft'], 'propeller', 4.0, roughness=0.75)
    print('propeller: plates over %d texels; gloss median %.0f, 5%% %.0f, 95%% %.0f'
          % (plate.sum(), *np.percentile(gloss[T.used], (50, 5, 95))))


def shadows(T, F):
    """Clear linen lets the light through, and what lies on it inside shows as a faint shadow: a wing's ribs and spars,
    seen from below. Where, 0 to 1."""
    return np.maximum(F['tape'], 0.8 * F['spar']) * F['under']


def run(plan, only=None):
    if only in (None, 'wings'):
        skin(plan, 'wings', wings, unline=plan['wings'].get('unline', 0), structure=shadows)
    if only in (None, 'tail'):
        skin(plan, 'tail', tail, unline=plan['tail'].get('unline', 0), structure=shadows)
    if only in (None, 'fuselage'):
        skin(plan, 'fuselage', fuselage, unline=plan['fuselage'].get('unline', 0))
