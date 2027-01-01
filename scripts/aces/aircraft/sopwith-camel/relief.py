"""The Sopwith Camel's linen as a built thing: the normal and specular maps of its wings, tail and fuselage, drawn
from where each texel lies on the aircraft.

    python3 -I -B scripts/aces/aircraft/sopwith-camel/relief.py [directory]

The skin's maps were the paint's own mottle raised a little, a comb of faint lines for the ribs, and one grey finish:
the wings read as flat boards. Here the structure is placed in metres on the model (acskinbake.py), as the photographs
show it (photos/sopwith-camel, looked at, nothing copied), the cloth's relief five times its true depth, as the
S.E.5a's and the Fokker Dr.I's are, whose tools this uses:

- wings: linen that sags between the ribs, a doped tape and its stitches over each, riblets between the ribs ahead
  of the front spar, a tube at the trailing edge and round the tips; an open gap at each of the four ailerons' hinges
  and ends (tval-zk-jmu-flying-upper-surfaces.jpg, shuttleworth-d1851-uncovered.jpg);
- their undersides, clear-doped: the same ribs, and the two spars, on which the cloth lies, showing through
  (hendon-f6314-underside-three-quarter.jpg, shuttleworth-d1851-three-quarter-sun.jpg);
- tailplane and elevators: ribs every 0.24 m; fin and rudder: linen over a tube rim, flat but for the rudder's two
  cross tubes and its post (nasm-b6291-rudder-fin.jpg);
- rear fuselage: linen drawn over the longerons and the uprights between them, a tape along each longeron; the
  rounded decking's stringers only where its texels, drawn from the side, are fine enough to hold them, which is
  hardly anywhere (shuttleworth-d1851-flying-side.jpg);
- about the cockpit: plywood under the paint, flat, pinned along the longerons and the uprights
  (nasm-b6291-plywood-cockpit-rim.jpg).

From the model: each wing's chord, the ailerons' hinges and ends, the tail's outline, the fuselage's longerons (the
edges of its flat sides, measured in `outline`), and the ribs that must be where a strut stands: at the cabane
(0.72 m out), the ailerons' inboard ends and the interplane struts (2.98 m). By eye: the ribs between those (0.23 to
0.26 m apart; the source's paint had them 0.26 m apart), the spars (under the struts), the fuselage's uprights, and
every pin's pitch.

The cowling, the nose's panels and the engine are not touched (Jay, 1 January 2027: their look is to stay). The
nose's faces (camel_nose) share the side sheet's normal map, at a roughness of their own: their texels are kept as
they were, from src/aces/aircraft/sopwith-camel/camel_nose_norm.png, which is cut from the shipped map the first time
this runs and never again.

The specular maps' rgb is the reflectance (doped linen and paint 0.04, less under dirt and in the gaps), their alpha
the gloss, which is what differs from place to place: tapes and rubbed crests shine, hollows are dull with dust, the
rotary's castor oil lies wet along the fuselage and under the lower wing's roots, the clear-doped undersides shine
more than the PC10.

The diffuse maps, the liveries' too, lose the source's painted weave and take a paler tape, a darker hollow, the gaps
and the seams, lightly; their colours and markings stay, and the nose's texels are left alone. The script is the
last painter in rebuild.sh; run again it changes nothing, as a stamp (relief.json) says which diffuse maps are done.

`wing`, `tailplane`, `rudder`, `fin`, `outline`, `fuselage`, `slopes` and `finish` know no Camel: each takes its
measures as arguments (the dicts below), for another aircraft built the same way, as the Sopwith Pup is.
"""
import importlib.util, json, os, sys
import cv2
import numpy as np
from PIL import Image
from scipy import ndimage

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, '..', '..'))
import acskinbake as ab
from acskinbake import band, smoothstep

_spec = importlib.util.spec_from_file_location('dr1_relief', os.path.join(HERE, '..', 'fokker-dr1', 'relief.py'))
dr1 = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(dr1)
Field, dots, digest, interp, nearest, CLOTH = dr1.Field, dr1.dots, dr1.digest, dr1.interp, dr1.nearest, dr1.CLOTH

ROOT = os.path.join(HERE, '..', '..', '..', '..')
DIRECTORY = os.path.join(ROOT, 'target', 'aces', 'models', 'aircraft', 'sopwith-camel')
NOSE = os.path.join(ROOT, 'src', 'aces', 'aircraft', 'sopwith-camel', 'camel_nose_norm.png')
FILES = ['sopwith-camel.obj', 'tail.obj', 'wing-left.obj', 'wing-right.obj', 'aileron-left.obj', 'aileron-right.obj',
         'aileron-left-2.obj', 'aileron-right-2.obj', 'elevator.obj', 'rudder.obj']
BODY, TAIL, WING_L, WING_R, ELEVATOR, RUDDER = 0, 1, 2, 3, 8, 9
AILERONS = (4, 5, 6, 7)
SIDES = ['camel_side', 'camel_side-aero148', 'camel_side-barker', 'camel_side-brown', 'camel_side-mcewen']

# One specularity for every sheet of linen: the sharpest highlight a map can ask for is (1 + 2.75)^4 = 198.
SPECULARITY = 2.75

# The structure, in the model's metres: x forward, y up, z along the span.
# A wing: its leading and trailing edge, its ailerons' hinge and inboard end, its spars behind the leading edge, and
# its ribs. The upper wing's stand at the cabane (0.72) and the interplane struts (2.98), the lower wing's at its root
# fittings (0.36) and the struts; both have one at the ailerons' inboard end.
UPPER = dict(lead=2.357, trail=0.978, hinge=1.464, root=2.52, spars=(0.20, 0.81), depth=0.0065,
             ribs=(0.205, 0.46, 0.72, 0.977, 1.234, 1.491, 1.748, 2.005, 2.262, 2.52, 2.75, 2.98, 3.23, 3.48, 3.73, 3.98))
LOWER = dict(lead=1.915, trail=0.538, hinge=1.027, root=2.475, spars=(0.20, 0.81), depth=0.0065,
             ribs=(0.36, 0.62, 0.885, 1.15, 1.415, 1.68, 1.945, 2.21, 2.475, 2.73, 2.98, 3.23, 3.48, 3.73, 3.98))
LEVEL = 0.6                             # the upper wing is above this, the lower below
PLANE = dict(lead=-1.711, trail=-2.73, hinge=-2.27, depth=0.0048, ribs=(0.16, 0.40, 0.64, 0.88, 1.12))
VANE = dict(hinge=-2.315, post=0.03, ribs=(0.20, 0.52), depth=0.0022)      # the rudder: its post and cross tubes
# The fuselage: plywood under the paint forward of PLY, linen aft of it; the uprights between the longerons.
HULL = dict(ply=0.93, frames=(0.93, 0.50, 0.08, -0.33, -0.73, -1.12, -1.50, -1.86, -2.20), pinned=(0.95, 1.28, 1.60),
            stringers=(0.0, 0.36, 0.68, 0.92), stern=-2.30, cockpit=(1.25, 0.45))
FITTINGS = 2.0                          # forward of this the side sheet's own faces are fittings on the metal nose
AXLE = -0.9                             # below this, on the plan sheet: the axle's fairing


# --- tools that know no aircraft ---------------------------------------------------------------------------------

def slopes(h, b, limit=1.2, carry=6, stretch=(3.0, 6.0)):
    """The slopes of a height in metres, a metre: along the columns and down the rows. A difference is taken only
    between two texels that lie side by side on the model too, so that nothing steps where two pieces meet in the
    picture alone, or at a piece's edge. Where a texel is drawn out, several times longer on the model one way than
    the other (a decking seen edge on from the side), nothing can be drawn truly, and the slopes fade to flat between
    `stretch`'s two ratios. The slopes are carried `carry` texels past each piece, for the smaller mipmaps, and are
    flat beyond."""
    out = []
    ratio = np.maximum(b.su, b.sv) / np.maximum(np.minimum(b.su, b.sv), 1e-6)
    true = 1.0 - smoothstep(stretch[0], stretch[1], ratio)
    true = np.minimum(true, ndimage.gaussian_filter(np.where(b.inside, true, 1.0), 3))      # no step from face to face
    # a drawn-out texel at the very edge of its piece is half off it, and what it holds is no measure of anything
    true = true * np.where(ratio > 1.5, np.clip((ndimage.distance_transform_edt(b.inside) - 1.5) / 2.0, 0.0, 1.0), 1.0)
    for axis, size in ((1, b.su), (0, b.sv)):
        fwd, back = np.roll(h, -1, axis), np.roll(h, 1, axis)
        near_f = b.inside & np.roll(b.inside, -1, axis) & (np.abs(np.roll(b.P, -1, axis) - b.P).sum(2) < 0.03)
        near_b = b.inside & np.roll(b.inside, 1, axis) & (np.abs(np.roll(b.P, 1, axis) - b.P).sum(2) < 0.03)
        d = np.where(near_f, fwd - h, 0.0) + np.where(near_b, h - back, 0.0)
        n = near_f.astype(np.float32) + near_b
        s = np.where(n > 0, d / np.maximum(n, 1), 0.0) / np.maximum(size, 1e-5)
        s = np.clip(np.where(b.inside, s * true, 0.0), -limit, limit)
        out.append(ab.pad(s, b.inside, reach=carry))
    return out


def rim(mask, b):
    """Each texel's distance, in metres, from the edge of the piece `mask` in the picture."""
    return ndimage.distance_transform_edt(mask) * np.where(mask, np.minimum(b.su, b.sv), 0.0)


def cloth(d, bay, along, amount, depth, riblets=0.0, tape=0.038, thick=0.0016):
    """Linen over ribs: its height, its tapes, the crests' rubbed line and how far each texel hangs (0 to 1). `d` is
    the distance to the nearest rib, `bay` that bay's width, `along` the place along the rib, for its stitches,
    `amount` how much of the sag there is (none at a tube or a spar), and `riblets` how much of a riblet stands
    midway between the ribs (1 ahead of the front spar, 0 behind it): it halves the bay, and the cloth hangs a third
    as deep."""
    t = d / (bay / 2)
    t = np.sqrt(t * t + 0.18 ** 2) - 0.18                            # the cloth turns over the cap, not an edge
    sag = 1 - (1 - np.clip(t, 0, 1)) ** 2
    d2 = np.abs(bay / 2 - d)                                         # to the riblet
    t2 = np.minimum(d, d2) / (bay / 4)
    t2 = np.sqrt(t2 * t2 + 0.18 ** 2) - 0.18
    sag = (sag * (1 - riblets) + riblets * 0.35 * (1 - (1 - np.clip(t2, 0, 1)) ** 2)) * amount
    h = -CLOTH * depth * sag
    h = h + 0.10 * CLOTH * depth * np.exp(-(d / 0.018) ** 2) * amount
    on = smoothstep(0.0, 0.3, amount)
    tapes = np.maximum(band(d, tape / 2, 0.007), band(d2, 0.011, 0.006) * riblets) * on
    h = h + thick * tapes
    knots = dots(along, d, 0.075, 0.008) * band(d, 0.006, 0.004) * smoothstep(0.2, 0.6, amount)
    h = h + 0.0006 * knots
    crest = band(d, 0.003, 0.004) * smoothstep(0.2, 0.6, amount)
    return h, tapes, crest, sag


def wing(b, x, z, W, aileron, edge):
    """A wing's linen and its ailerons', above or below: height, tape, gap, crest, hollow, and where its spars lie.
    `W` is the wing's measures, `aileron` the ailerons' texels, `edge` each texel's distance from its piece's edge.
    A measure may be a number or, for a wing whose edges are no straight lines, the picture's size, a value a texel;
    `riblets`, if given, is how much of the riblets a wing has (none: 0)."""
    span = np.abs(z)
    chord = W['lead'] - W['trail']
    c = (W['lead'] - x) / chord                                      # 0 at the leading edge, 1 at the trailing
    d, bay = nearest(span, W['ribs'])
    outboard = span > W['root'] - 0.004
    # the cloth wraps the leading edge, lies on the tube at the trailing edge and round the tip, and on the false
    # spar ahead of an aileron
    amount = smoothstep(0.0, 0.10, c) * smoothstep(1.0, 0.93, c) * smoothstep(0.0, 0.07, edge)
    amount = amount * np.where(outboard, smoothstep(W['hinge'], W['hinge'] + 0.09, x), 1.0)
    # an aileron is a frame of its own: taut at its spar, behind the hinge, and at its trailing tube
    ca = (W['hinge'] - x) / (W['hinge'] - W['trail'])
    amount = np.where(aileron, smoothstep(0.0, 0.22, ca) * smoothstep(1.0, 0.85, ca) * smoothstep(0.0, 0.05, edge), amount)
    front = W['spars'][0] / chord
    riblets = (1.0 - smoothstep(front - 0.02, front + 0.03, c)) * ~aileron * W.get('riblets', 1.0)
    h, tape, crest, hollow = cloth(d, bay, x, amount, W['depth'], riblets)
    # the tape round the leading edge
    strip = band(c - 0.03, 0.012, 0.006) * ~aileron
    h = h + 0.0005 * strip
    tape = np.maximum(tape, 0.7 * strip)
    # the ailerons' hinge, open, and their inboard ends; the false spar ahead of the hinge and the aileron's behind it
    gap = np.maximum(band(x - W['hinge'], 0.004, 0.004) * outboard,
                     band(span - W['root'], 0.004, 0.004) * (x < W['hinge'] + 0.004))
    roll = band(x - (W['hinge'] - 0.035), 0.012, 0.03) + band(x - (W['hinge'] + 0.04), 0.012, 0.03)
    h = h + 0.0012 * roll * outboard
    spars = np.zeros_like(x)
    for back in W['spars']:
        spars = np.maximum(spars, band(x - (W['lead'] - back), 0.016, 0.02))
    return h, tape, gap, crest, hollow, spars * ~aileron


def tailplane(b, x, z, T, elevator, edge):
    """A tailplane and its elevators: ribs along the fuselage, the cloth taut at the leading edge, at the spars
    either side of the hinge and at the trailing tube."""
    span = np.abs(z)
    d, bay = nearest(span, T['ribs'])
    amount = smoothstep(0.0, 0.08, T['lead'] - x) * smoothstep(0.0, 0.07, x - T['hinge'])
    amount = np.where(elevator, smoothstep(0.0, 0.07, T['hinge'] - x) * smoothstep(0.0, 0.07, x - T['trail']), amount)
    amount = amount * smoothstep(0.0, 0.06, edge)
    h, tape, crest, hollow = cloth(d, bay, x, amount, T['depth'], tape=0.032)
    gap = band(x - T['hinge'], 0.004, 0.004)
    h = h + 0.0010 * (band(x - (T['hinge'] - 0.035), 0.01, 0.025) + band(x - (T['hinge'] + 0.035), 0.01, 0.025))
    return h, tape, gap, crest, hollow


def rudder(b, x, y, V, edge):
    """A rudder of linen over a tube rim: flat but for its cross tubes and its post, a tape over each."""
    d, bay = nearest(y, V['ribs'])
    post = V['hinge'] - V['post'] - x
    amount = smoothstep(0.0, 0.08, edge) * smoothstep(0.0, 0.06, np.abs(post))
    h, tape, crest, hollow = cloth(d, np.maximum(bay, 0.3), x, amount, V['depth'], tape=0.03, thick=0.0007)
    h = h + 0.0012 * band(post, 0.012, 0.02)
    # the cloth is sewn round the rim's tube, under a tape
    hem = band(edge - 0.025, 0.012, 0.006)
    h = h + 0.0006 * hem
    return h, np.maximum(0.6 * tape, 0.7 * hem), np.zeros_like(h), 0.3 * crest, 0.5 * hollow


def fin(b, x, y, V, edge):
    """A fin of linen over a tube rim: flat, and hemmed round the rim."""
    amount = smoothstep(0.0, 0.10, edge)
    h = -CLOTH * V['depth'] * 0.5 * amount
    hem = band(edge - 0.025, 0.012, 0.006)
    h = h + 0.0006 * hem
    return h, 0.7 * hem, np.zeros_like(h), np.zeros_like(h), 0.35 * amount


def outline(b, mask, step=0.1):
    """A fuselage's longerons and half width, measured on its flat sides: tables of (x, y) for the upper and the lower
    longeron and of (x, half width), from the texels of `mask` that face sideways."""
    x, y, z = b.P[..., 0], b.P[..., 1], b.P[..., 2]
    flat = mask & (np.abs(b.N[..., 2]) > 0.9)
    top, bottom, half = [], [], []
    lo, hi = x[flat].min(), x[flat].max()
    for a in np.arange(lo, hi, step):
        m = flat & (x >= a) & (x < a + step)
        if m.sum() < 30:
            continue
        top.append((a + step / 2, np.percentile(y[m], 99.5)))
        bottom.append((a + step / 2, np.percentile(y[m], 0.5)))
        half.append((a + step / 2, np.percentile(np.abs(z[m]), 50)))
    # a cockpit's cut-out is no longeron: the tables are smoothed along the fuselage, and the top never dips
    top, bottom, half = (np.array(t) for t in (top, bottom, half))
    top[:, 1] = ndimage.maximum_filter1d(top[:, 1], 5)
    for t in (top, bottom, half):
        t[:, 1] = ndimage.uniform_filter1d(t[:, 1], 3, mode='nearest')
    return top, bottom, half


def fuselage(b, x, y, z, fields, H, lines):
    """A wire-braced box of four longerons: height, tape, seams, how far the cloth hangs, and its parts. `H` is its
    measures, `lines` its outline's tables."""
    top, bottom, half = (interp(t, x) for t in lines)
    ny = b.N[..., 1]
    belly = ny < -0.5
    deck = ~belly & (ny > 0.35) & (y > top - 0.03)
    side = ~belly & ~deck
    t = np.clip((y - bottom) / np.maximum(top - bottom, 1e-3), 0.0, 1.0)
    ply = x > H['ply']
    linen = ~ply
    h, tape, seams = np.zeros_like(x), np.zeros_like(x), np.zeros_like(x)
    across_z = np.clip(np.abs(z) / np.maximum(half, 1e-3), 0, 1)

    # --- linen over the frame: taut, it drops off a longeron or an upright within a hand's breadth
    frames = np.min([np.abs(x - f) for f in H['frames']], axis=0)
    across = np.where(side, 4 * t * (1 - t), 1 - across_z ** 2)
    # (the longerons' tables are smooth, and the side's own edge is not: the cloth comes up to the edge that is drawn)
    edge = rim(b.inside & side, b)
    sag = np.minimum(np.clip(across, 0, 1) ** 0.6, smoothstep(0.0, 0.2, edge)) * smoothstep(0.0, 0.13, frames) ** 0.8
    fade = smoothstep(H['ply'], H['ply'] - 0.12, x) * smoothstep(H['stern'], H['stern'] + 0.15, x)
    hollow = np.where(linen & ~deck, sag * fade, 0.0)
    # at its true depth, and not the wings' five times: a Camel's painted sides are taut and smooth, and no upright
    # shows on them but when the light rakes along the side (Jay, 1 January, beside D1851 in flight)
    h = h - H.get('sag', 0.0025) * hollow
    # a tape along each longeron, where the side's cloth is sewn to the decking's and the belly's
    strip = band(edge - 0.03, 0.017, 0.005) * side * linen * (frames > 0.03)
    h = h + 0.0006 * strip
    tape = np.maximum(tape, strip)
    # the decking: cloth over stringers, flat from one to the next, on formers at the uprights
    # (and on the longeron, where it meets the side: nothing steps there)
    d = np.min([np.abs(across_z - s) for s in tuple(H['stringers']) + (1.0, )], axis=0) * half
    between = 1 - (1 - np.clip(d / 0.045, 0, 1)) ** 2
    aft = deck & linen
    # a decking drawn from the side has texels a centimetre and more across: where they are too coarse to hold a
    # stringer, it is left smooth, and no tape is drawn on any: a line two texels wide is a row of dashes
    # (a texel's size steps from one face to the next, and what is drawn must not: it is taken smoothed)
    coarse = ndimage.gaussian_filter(np.where(b.inside, np.maximum(b.su, b.sv), 0.02), 5)
    drawn = fade * (1 - smoothstep(0.007, 0.013, coarse))
    # (nor in the last texels of the piece, along the crown, which are half off it)
    drawn = drawn * np.clip((ndimage.distance_transform_edt(b.inside) - 1.5) / 2.0, 0.0, 1.0)
    h = h - np.where(aft, CLOTH * 0.0018 * between * drawn, 0.0)
    hollow = np.where(aft, 0.5 * between * drawn, hollow)

    # --- plywood about the cockpit: flat, never quite, pinned along the longerons and the uprights, a tape over
    # its joint with the linen
    pins = np.zeros_like(x)
    for line in (top - 0.025, bottom + 0.025):
        pins = np.maximum(pins, dots(x, y - line, 0.05, 0.0045))
    for f in H['pinned']:
        pins = np.maximum(pins, dots(y, x - f, 0.05, 0.0045) * (y > bottom + 0.04) * (y < top - 0.04))
    pins = pins * ply * side
    h = h + 0.0009 * pins
    h = h + np.where(ply, 0.0007 * fields['panel'](x, np.where(side, y, z), 0.25), 0.0)
    joint = band(x - H['ply'], 0.02, 0.005) * ~belly
    h = h + 0.0006 * joint
    tape = np.maximum(tape, 0.8 * joint)
    return h, tape, seams, hollow, dict(ply=ply, linen=linen, side=side, deck=deck, belly=belly, top=top, bottom=bottom,
                                        t=t, pins=pins, frames=frames)


def finish(b, fields, K):
    """The gloss (an exponent), the reflectance and the shade of the colour, from what each texel is. `K` holds the
    masks and amounts (all the picture's size): fabric, under, body, upright, tape, hollow, crest, gap, seams, walked,
    oiled, boards, pins, plain."""
    x, y, z = b.P[..., 0], b.P[..., 1], b.P[..., 2]
    a = np.where(K['body'] | K['upright'], y, z)                     # across the airflow
    streak = fields['streak'](x, a, 0.05, stretch=6.0)
    cloud = fields['cloud'](x, a, 0.45)
    fine = fields['fine'](x, a, 0.012, octaves=2)
    wear = fields['wear'](x, a, 0.12)
    fabric, under, tape, hollow = K['fabric'], K['under'], K['tape'], np.clip(K['hollow'], 0, 1)
    flying = fabric & ~K['body']

    # Doped linen under PC10: a broad, soft sheen; clear-doped linen underneath shines more. The dope was brushed, and
    # its sheen is uneven: faintly on the wings, where the ribs are the pattern, more along the fuselage.
    brushed = np.where(flying, 0.12, 0.2)
    gloss = np.where(under, 48.0, 17.0) * np.exp(0.40 * cloud + brushed * streak + 0.12 * fine)
    refl = np.full(x.shape, 0.040, np.float32)
    # the tapes take more dope and stand proud, so they are rubbed smooth; the cloth is rubbed where it lies on a
    # rib, a tube or a longeron, and dull where it hangs, with the dust
    gloss = gloss * (1 + 0.8 * tape)
    gloss = gloss * np.where(fabric, np.exp(0.5 - 1.1 * hollow), 1.0)
    # a fuselage's flat side mirrors the sun to the eye all at once, where a wing's ribs break the sheen up: its dope
    # is taken duller, or the whole side turns to milk when seen from below
    gloss = gloss * np.where(K['body'], 0.6, 1.0)
    refl = refl * np.where(K['body'], 0.55, 1.0)
    gloss = gloss * (1 - 0.2 * (1 - tape) * flying * ~under)
    scuffs = smoothstep(0.42, 0.7, fields['fine'](x * 0.35 + a * 0.12, a - x * 0.05, 0.006, stretch=5.0, octaves=2)) \
        * smoothstep(-0.1, 0.5, wear)
    walked = K['walked'] * np.clip(0.55 + 0.9 * wear + 0.4 * fine, 0.0, 1.0)
    scuffs = scuffs * (0.35 + 0.65 * walked) * (fabric | K['boards'])
    gloss = gloss * (1 - 0.55 * scuffs) * (1 - 0.7 * walked)
    refl = refl * (1 - 0.3 * walked)
    # the leading edges are sanded by what the airscrew throws back
    sanded = K['sanded'] * (0.6 + 0.4 * fine)
    gloss = gloss * (1 - 0.45 * sanded)
    # a rotary throws its castor oil back: a wet film, which dust then dulls and darkens
    oiled = K['oiled'] * np.clip(0.5 + 0.9 * fields['streak'](y, x, 0.05, stretch=5.0) + 0.5 * cloud, 0, 1)
    gloss = gloss * (1 + 0.5 * oiled)
    refl = refl * (1 + 0.15 * oiled)
    # plywood under taut doped linen and paint: the smoothest skin on the aircraft; its pins' heads are dull
    gloss = np.where(K['boards'], gloss * 1.3 * (1 - 0.5 * K['pins']), gloss)
    # struts' fairings and fittings in paint, plainly
    gloss = np.where(K['plain'], 42.0 * np.exp(0.3 * cloud + 0.15 * streak) * (1 - 0.4 * scuffs), gloss)

    dark = np.clip(np.maximum(K['gap'], K['seams']), 0, 1)
    refl = refl * (1 - 0.9 * dark)
    gloss = gloss * (1 - 0.8 * dark)
    gloss = np.clip(gloss, 4.0, (1 + SPECULARITY) ** 4)

    # the shade that the colour takes, lightly: the gaps, a paler tape, a darker hollow, the crests rubbed thin
    shade = 1 - 0.7 * np.clip(K['gap'], 0, 1)
    tops = fabric & ~under
    shade = shade * (1 + 0.08 * tape * tops - 0.12 * hollow * tops * ~K['body'] + 0.08 * scuffs)
    rubbed = K['crest'] * ~under * np.clip(0.45 + 1.1 * fields['wear'](x, a, 0.05, stretch=4.0), 0.0, 1.0)
    shade = shade * (1 + 0.22 * rubbed)
    # clear-doped linen lets the light through: what lies on it from within shows as a darker line
    shade = shade * np.where(under, 1 - 0.07 * tape - 0.06 * K['spars'], 1.0)
    shade = shade * (1 - 0.45 * K['seams']) * (1 - 0.08 * walked) * (1 - 0.10 * oiled)
    return gloss, refl, shade


def maps(b, h, gloss, refl, shade, hinges):
    """The picture's slopes, its specular map's reflectance and alpha, and the shade, each carried past its pieces."""
    sx, sy = slopes(h - 0.012 * hinges, b)                           # a hinge's gap is open to the dark inside
    alpha = ab.gloss_alpha(gloss, SPECULARITY)
    refl = ab.pad(np.where(b.inside, refl, 0.04), b.inside)
    alpha = ab.pad(np.where(b.inside, alpha, 0.4), b.inside)
    shade = ab.pad(np.where(b.inside, shade, 1.0), b.inside, reach=3)
    return (sx, sy), refl, alpha, shade


# --- the Camel's three sheets of linen -----------------------------------------------------------------------------

def flying(b, fields, under):
    """The wings', the tailplane's and the elevators' linen, on the plan sheet (their tops) or the undersides'."""
    x, y, z = b.P[..., 0], b.P[..., 1], b.P[..., 2]
    zero = np.zeros(x.shape, np.float32)
    axle = b.inside & (y < AXLE)
    tail = b.inside & ((b.part == TAIL) | (b.part == ELEVATOR))
    wings = b.inside & ~tail & ~axle
    upper = y > LEVEL
    aileron = np.isin(b.part, AILERONS)
    K = dict(fabric=wings | tail, under=(wings | tail) & under, body=zero > 1, upright=zero > 1, plain=axle,
             boards=zero > 1, pins=zero, seams=zero)
    h, tape, gap, crest, hollow, spars = (zero.copy() for _ in range(6))
    for mask, W in ((wings & upper, UPPER), (wings & ~upper, LOWER)):
        out = wing(b, x, z, W, aileron, rim(mask, b))
        h, tape, gap, crest, hollow, spars = (np.where(mask, new, old) for new, old in zip(out, (h, tape, gap, crest, hollow, spars)))
    out = tailplane(b, x, z, PLANE, b.part == ELEVATOR, rim(tail, b))
    h, tape, gap, crest, hollow = (np.where(tail, new, old) for new, old in zip(out, (h, tape, gap, crest, hollow)))
    if under:
        # the cloth lies on the spars from below, and they show
        h = h + 0.0010 * spars
    else:
        spars = zero
    # the axle's fairing: painted, and never quite flat
    h = np.where(axle, 0.0005 * fields['panel'](x, z, 0.2), h)
    lower = wings & ~upper
    span = np.abs(z)
    walked = zero.copy()
    if not under:
        # the lower wing's roots are stepped on, and the upper wing's middle, behind its spar, is what hands hold
        walked = np.where(lower, (1 - smoothstep(0.55, 1.05, span)) * smoothstep(0.2, 0.5, LOWER['lead'] - x), 0.0)
        walked = np.maximum(walked, np.where(wings & upper, (1 - smoothstep(0.3, 0.7, span)) * smoothstep(0.75, 1.0, UPPER['lead'] - x), 0.0))
    lead = np.where(upper, UPPER['lead'], LOWER['lead'])
    sanded = np.where(wings, 1 - smoothstep(0.0, 0.12, lead - x), 0.0)
    oiled = zero.copy()
    if under:
        oiled = np.where(lower, 1 - smoothstep(0.4, 1.4, span), 0.0)
        oiled = np.maximum(oiled, np.where(tail, 0.6 * (1 - smoothstep(0.15, 0.7, span)), 0.0))
    K.update(tape=tape, hollow=hollow, crest=crest, gap=gap, spars=spars, walked=walked, sanded=sanded, oiled=oiled)
    gloss, refl, shade = finish(b, fields, K)
    return maps(b, h, gloss, refl, shade, np.clip(gap, 0, 1)), ab.pad(wings | tail, b.inside, reach=4)


def side(b, fields):
    """The fuselage's, the fin's and the rudder's linen, on the side sheet. Also gives the nose's texels, which are
    another material's (camel_nose) and stay as they are."""
    x, y, z = b.P[..., 0], b.P[..., 1], b.P[..., 2]
    zero = np.zeros(x.shape, np.float32)
    nose = b.inside & (b.mat == 1)
    mine = b.inside & ~nose
    rud = mine & (b.part == RUDDER)
    # the fin is the tail's piece that stands above the fuselage; the rest of the tail is the fuselage's end
    pieces, count = ndimage.label(mine & (b.part == TAIL))
    tall = [i for i in range(1, count + 1) if y[pieces == i].max() > 0.6]
    vane = np.isin(pieces, tall)
    fittings = mine & (b.part == BODY) & (x > FITTINGS)
    body = mine & ~rud & ~vane & ~fittings
    lines = outline(b, body & (x < 1.5))

    h, tape, seams, hollow, F = fuselage(b, x, y, z, fields, HULL, lines)
    h, tape, seams, hollow = (np.where(body, v, 0.0) for v in (h, tape, seams, hollow))
    crest, gap = zero.copy(), zero.copy()
    for mask, draw in ((rud, rudder), (vane, fin)):
        out = draw(b, x, y, VANE, rim(mask, b))
        h, tape, gap, crest, hollow = (np.where(mask, new, old) for new, old in zip(out, (h, tape, gap, crest, hollow)))
    boards = body & F['ply']
    fabric = rud | vane | (body & F['linen'])
    # hands and boots about the cockpit; the rotary's oil along the lower sides and the belly, thinning aft
    cx, cy = HULL['cockpit']
    walked = np.where(body & ~F['belly'], band(np.hypot(x - cx, y - cy), 0.15, 0.3), 0.0)
    oiled = np.where(body, smoothstep(-1.2, 1.6, x) * np.where(F['belly'], 1.0, smoothstep(0.75, 0.1, F['t'])), 0.0)
    # the fuselage's sag is in the normal map alone: no band at an upright in the gloss or in the colour
    K = dict(fabric=fabric, under=zero > 1, body=body | fittings, upright=rud | vane, plain=fittings, boards=boards,
             pins=F['pins'], seams=seams, tape=tape, hollow=np.where(body, 0.0, hollow), crest=crest, gap=gap, spars=zero, walked=walked,
             sanded=zero, oiled=oiled)
    gloss, refl, shade = finish(b, fields, K)
    shade = np.where(nose, 1.0, shade)
    out = maps(b, np.where(mine, h, 0.0), gloss, refl, shade, zero)
    # a texel beyond every piece is the nose's if the nose is nearer
    idx = ndimage.distance_transform_edt(~b.inside, return_indices=True)[1]
    theirs = nose[idx[0], idx[1]]
    return out, ab.pad(fabric | boards, b.inside, reach=4) & ~theirs, theirs


def unweave(img):
    """The paint without the source's weave, 2 cm to the thread: a bilateral filter smooths the cloth and keeps the
    markings' edges and the stencils."""
    return cv2.bilateralFilter(img, 7, 14, 3)


def shaded(directory, stamp, name, cloth, shade):
    """Shades a diffuse map, once: the stamp says which are done."""
    path = os.path.join(directory, name + '.jpg')
    if stamp.get(name) == digest(path):
        return
    img = np.asarray(Image.open(path).convert('RGB'))
    if cloth is not None:
        img = np.where(cloth[..., None], unweave(img), img)
    img = np.clip(img.astype(np.float32) * shade[..., None], 0, 255).astype(np.uint8)
    Image.fromarray(img).save(path, quality=95, subsampling=0)
    stamp[name] = digest(path)


MAT = """{
	diffusemap aircraft/sopwith-camel/%s
	normalmap aircraft/sopwith-camel/%s_norm
	specularmap aircraft/sopwith-camel/%s_spec
	roughness 1
	specularity %g
}
"""


def main():
    directory = sys.argv[1] if len(sys.argv) > 1 else DIRECTORY
    fields = dict(panel=Field(21), streak=Field(23), cloud=Field(24), wear=Field(25), fine=Field(26, cell=0.002))
    stamp_path = os.path.join(directory, 'relief.json')
    stamp = json.load(open(stamp_path)) if os.path.exists(stamp_path) else {}

    for name, size, under in (('camel_plan', 2048, False), ('underside', 1024, True)):
        b = ab.bake(directory, FILES, (name, ), size)
        ((sx, sy), refl, alpha, shade), cloth = flying(b, fields, under)
        ab.save_normals(ab.encode_normals(sx, sy), os.path.join(directory, name + '_norm.jpg'))
        ab.save_specular(refl, alpha, os.path.join(directory, name + '_spec.png'))
        shaded(directory, stamp, name, None if under else cloth, shade)
        with open(os.path.join(directory, name + '.mat'), 'w') as f:
            f.write(MAT % (name, name, name, SPECULARITY))

    b = ab.bake(directory, FILES, ('camel_side', 'camel_nose'), 2048)
    ((sx, sy), refl, alpha, shade), cloth, theirs = side(b, fields)
    normal = np.asarray(ab.encode_normals(sx, sy))
    if not os.path.exists(NOSE):
        # the nose's normals as they shipped, which Jay tuned its finish on: kept from now on
        old = np.asarray(Image.open(os.path.join(directory, 'camel_side_norm.jpg')).convert('RGB'))
        Image.fromarray(np.where(theirs[..., None], old, np.array((128, 128, 255), np.uint8)).astype(np.uint8)).save(NOSE, optimize=True)
    kept = np.asarray(Image.open(NOSE).convert('RGB'))
    ab.save_normals(Image.fromarray(np.where(theirs[..., None], kept, normal)), os.path.join(directory, 'camel_side_norm.jpg'))
    ab.save_specular(refl, alpha, os.path.join(directory, 'camel_side_spec.png'))
    for skin in SIDES:
        shaded(directory, stamp, skin, cloth, shade)
        with open(os.path.join(directory, skin + '.mat'), 'w') as f:
            f.write(MAT % (skin, 'camel_side', 'camel_side', SPECULARITY))

    with open(stamp_path, 'w') as f:
        json.dump(stamp, f, indent=1, sort_keys=True)
        f.write('\n')


if __name__ == '__main__':
    main()
