#!/usr/bin/env python3
"""The Fokker E.III's relief and shine, drawn from what it is built of: its skin's normal and specular maps, the light
shading of the skin's colour that goes with them, and the maps of the smaller materials that were flat (the cowl's
turned aluminium, the airscrew's varnish, the tubes' paint, the wheel covers' linen, the floor). Run with the venv's
python3 -I -B, after crosses.py in rebuild.sh:

    relief.py [--base DIR] [--only norm|spec|small]

Every place is taken from the shipped OBJs (acstructure.Texels); nothing is read from the old maps, and the normal map
is the same bytes at every run. The skin's colour is shaded once: a shaded JPEG says so in its comment, and it and its
specular map are then left alone, so that a second run changes nothing. To make them anew, run crosses.py first, as
rebuild.sh does, which writes the picture afresh; or give --base, a folder holding texture.jpg as crosses.py left it
(git show fb0853f7:target/aces/models/aircraft/fokker-e3/texture.jpg).

What is drawn (~/Coding/aces-sources/photos/fokker-e3, looked at only: the Science Museum's uncovered 210/16 for the
structure, the replicas 246/16 and 105/15 for the cloth and the metal):

- the wing: a rib every 0.30 m from 0.37 m out (the recipe's stations, which the skin's painted rib lines stand on),
  each a low ridge under a doped tape with its stitching, the cloth sagging between them, more toward the trailing
  edge's wire; the two spars as faint ridges along the span (their places, 0.13 and 0.60 of the chord, by eye from
  210/16); a tape round the edge. The wing warps, and its outer pieces ("aileron" parts) are the same cloth: ribs,
  sag and tape run on across their joints, which are not drawn at all.
- the elevator: a rib every 0.22 m, on steel tube; the rudder: cloth on a tube rim with two cross tubes (their
  heights, 0.22 and 0.52 m, by eye). Both move whole: the cloth rolls into the gap where each meets the fuselage.
- the fuselage: cloth over a welded steel-tube girder with an upright every 0.48 m from -2.88 m (crosses.py's FRAME),
  the cloth sagging bay by bay on the sides, the deck and the belly, and laced along the lower longerons (a welt and
  a knot every 4 cm: where it is laced, by eye).
- nothing at a marking's edge: a cross is paint.

Shine: a dielectric's reflectance throughout (0.04, less in the gaps and under dirt); the gloss is clear dope's, more
on an underside, the crosses' enamel's a little less, higher on the tapes' extra dope and where hands polish the
cockpit's rim, lower under dust between the ribs of upper surfaces, and wet where the rotary's castor oil runs aft
along the fuselage, the belly and the wing's roots.

The cowl's turning is in its paint already (finishes.py's looping strokes): here its shine follows it. The polished
ground is bright aluminium with a sharp highlight; each stroke is a scrape that scatters, a little less bright and far
duller, and stands a hair lower in the normal map. No colour is changed.
"""
import argparse, os, sys
import numpy as np
from PIL import Image
from scipy import ndimage

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.normpath(os.path.join(HERE, '..', '..')))
import acstructure as st
from acstructure import smooth, bump

AIRCRAFT = 'fokker-e3'
FOLDER = os.path.normpath(os.path.join(HERE, '..', '..', '..', '..', 'target', 'aces', 'models', 'aircraft', AIRCRAFT))
MATERIAL = 'aircraft/%s/texture' % AIRCRAFT
MARK = b'relief.py: shaded'

# How much steeper than life the relief is drawn: true to scale, cloth reads flat in the game (nieuport-11/NOTES.md).
RAISE = 4.5
STEEPEST = 0.75                       # no slope past 37 degrees
SPECULARITY = 4.0                     # the sharpest exponent a map can hold: (1 + 4)^4 = 625

RIBS = 0.37 + 0.30 * np.arange(0, 16)                     # the wing's, out from the centre line
ELEVATOR = 0.22 * np.arange(-8, 9)
SPARS = (0.13, 0.60)                                      # of the chord, from the leading edge
FRAMES = list(-2.88 + 0.48 * np.arange(0, 9)) + [1.36]    # the girder's uprights, and where the metal begins
CROSS_TUBES = (0.22, 0.52)                                # the rudder's, by height
COCKPIT = 1.0
# the fuselage's end is its own OBJ, and so are the warping wing's outer pieces: each is one surface with its neighbour
WING = ('wing', 'aileron', 'aileron-2', 'aileron-3')
WELDED = [(AIRCRAFT, 'tail')] + [(a.replace('-', side + '-', 1) if '-' in a else a + side,
                                  b.replace('-', side + '-', 1) if '-' in b else b + side)
                                 for side in ('-left', '-right') for i, a in enumerate(WING) for b in WING[i + 1:]]


class Clouds:
    """acstructure.fbm3 at half the skin's size, which is 4096 texels square: clouds are smooth, and a quarter of the
    work. The places are carried past the charts' edges first, so that nothing strange is drawn in at an edge."""

    def __init__(self, T):
        self.size = T.size
        self.P = st.pad(T.pos[::2, ::2], T.used[::2, ::2])

    def __call__(self, cell, name, octaves=3):
        a = st.fbm3(self.P, cell, st.seed_of(AIRCRAFT, name), octaves=octaves).astype(np.float32)
        return ndimage.zoom(a, 2, order=1)[:self.size[0], :self.size[1]]


def finish(rgb):
    """What paint each texel wears, by its colour: how much of it is a cross's enamel (its black, its white field);
    what is left is clear-doped linen."""
    c = rgb.astype(np.float32) / 255
    top, low = c.max(2), c.min(2)
    enamel = np.maximum(smooth(0.68, 0.76, low) * smooth(0.10, 0.05, top - low), smooth(0.32, 0.22, top))
    return ndimage.gaussian_filter(enamel, 1.5)


def build(T, clouds):
    """The skin's height in metres, and the fields that the shine and the shading go by."""
    P = T.pos
    x, y, z = P[..., 0], P[..., 1], P[..., 2]
    # the edges of the cloth, but for the few texels that a wire's fitting takes out of it: no tape runs round those
    rim, n = ndimage.label(T.boundary(), structure=np.ones((3, 3)))
    edge = T.edge_distance(np.isin(rim, 1 + np.nonzero(ndimage.sum_labels(np.ones(T.size), rim, np.arange(1, n + 1)) > 600)[0]))
    blur = lambda a: ndimage.gaussian_filter(a, 6)          # an edge's own steps, texel by texel, would show in a fade
    is_ = lambda test: T.select(test)
    flat = lambda s: abs(s['normal'][1]) > 0.9
    wing = is_(lambda s: s['part'].startswith(('wing', 'aileron')) and flat(s))
    elevator = is_(lambda s: s['part'] == 'elevator')
    rudder = is_(lambda s: s['part'] == 'rudder')
    hull = lambda s: s['part'] in (AIRCRAFT, 'tail')
    sides = is_(lambda s: hull(s) and abs(s['normal'][2]) > 0.9)
    deck = is_(lambda s: hull(s) and s['normal'][1] > 0.9)
    belly = is_(lambda s: hull(s) and s['normal'][1] < -0.9)
    cloth = T.used
    F = dict(wing=wing, elevator=elevator, rudder=rudder, sides=sides, deck=deck, belly=belly, edge=edge,
             under=T.nrm[..., 1] < -0.5)

    h = np.zeros(T.size, np.float32)
    tape = np.zeros(T.size, np.float32)                 # where a tape is doped on
    hollow = np.zeros(T.size, np.float32)               # how far a texel is into a bay's sag, 0 to 1
    ridge = np.zeros(T.size, np.float32)                # on a member

    # the wing: ribs along the chord, at stations of the span; two spars along it
    chord = ndimage.gaussian_filter(1 - T.fraction(wing, 2, 0), 8)      # 0 at the leading edge; blurred, as it is found in steps
    d, mid = st.members(np.abs(z), RIBS)
    deep = smooth(0.02, 0.22, chord) * (0.75 + 0.4 * smooth(0.5, 1.0, chord)) * blur(smooth(0.0, 0.06, edge))
    hh, on = st.covering(d, mid, run=x, cap=0.0013, width=0.030, tape=0.00015, sag=0.011 * deep, knot=0.00022, turn=0.004)
    for at in SPARS:
        hh += 0.0009 * bump((chord - at) * 1.78, 0.012, 0.035) * (0.4 + 0.6 * mid) * smooth(4.2, 3.9, np.abs(z))   # not into the raked tip
    h[wing] += hh[wing]
    tape[wing] = on[wing]
    hollow[wing] = (mid * deep)[wing]
    ridge[wing] = bump(d, 0.006, 0.012)[wing]
    # the elevator: ribs on steel tube
    d, mid = st.members(z, ELEVATOR)
    deep = blur(smooth(0.0, 0.07, edge))
    hh, on = st.covering(d, mid, run=x, cap=0.0006, width=0.024, tape=0.00015, sag=0.0065 * deep, knot=0.0002, turn=0.004)
    h[elevator] += hh[elevator]
    tape[elevator] = on[elevator]
    hollow[elevator] = (mid * deep)[elevator]
    ridge[elevator] = bump(d, 0.006, 0.012)[elevator]
    # the rudder: a tube rim and two cross tubes; the cloth a little hollow between them
    across = np.min([np.abs(y - t) for t in CROSS_TUBES], axis=0)
    deep = blur(smooth(0.0, 0.12, edge)) * smooth(0.0, 0.12, across)
    h[rudder] += (-0.0030 * deep + 0.0005 * bump(across, 0.006, 0.012))[rudder]
    hollow[rudder] = deep[rudder]
    ridge[rudder] = bump(across, 0.006, 0.012)[rudder]
    # the fuselage: cloth over the girder's uprights and cross tubes, bay by bay
    d, mid = st.members(x, FRAMES)
    aft = x < FRAMES[-1]
    for part, run, sag, fade in ((sides, y, 0.0050, 0.20), (deck, z, 0.0045, 0.14), (belly, z, 0.0045, 0.14)):
        deep = blur(smooth(0.0, fade, edge)) * aft
        hh, on = st.covering(d, mid, run=run, cap=0.0006, width=0.040, tape=0.0, sag=sag * deep, knot=0.0)
        h[part] += hh[part]
        hollow[part] = (mid * deep)[part]
        ridge[part] = bump(d, 0.008, 0.014)[part]
    F['frame'] = d
    # the lacing along the lower longerons: a welt, and a knot every 4 cm
    low = (T.fraction(sides, 0, 1) < 0.3) & sides
    welt = bump(edge - 0.028, 0.004, 0.006) * low
    lace = welt * (0.0004 + 0.0005 * bump(((x / 0.04) % 1 - 0.5) * 0.04, 0.003, 0.005))
    h += lace.astype(np.float32)
    F['lace'] = welt.astype(np.float32)
    # a tape along every edge of the flying surfaces' cloth
    band = (bump(edge - 0.018, 0.016, 0.005) * (wing | elevator | rudder)).astype(np.float32)
    h += 0.00015 * band
    tape = np.maximum(tape, band)
    # the dope's own unevenness, in the cloth: brush marks a hand across
    h += cloth * 0.00022 * clouds(0.05, 'dope')
    # scuffs, where hands and boots come: about the cockpit, on the wing's roots where the pilot climbs in, at its tips
    # and leading edge where the machine is walked out, along the rear fuselage where its tail is lifted
    where = 0.12 + 1.0 * bump(x - COCKPIT, 0.4, 0.4) * (sides | deck) + 0.9 * smooth(0.12, 0.0, edge) * (wing | elevator) \
        + 0.8 * smooth(4.0, 4.5, np.abs(z)) * wing + 0.9 * smooth(1.1, 0.4, np.abs(z)) * wing * ~F['under'] \
        + 0.8 * smooth(-1.6, -2.4, x) * sides * smooth(0.25, -0.1, y)
    scuff = T.strokes((where * cloth).astype(np.float32), 1500, (0.015, 0.08), (1, 0, 0), 0.3, st.seed_of(AIRCRAFT, 'scuffs'))
    h -= 0.00006 * scuff
    F['scuff'] = scuff
    # the elevator and the rudder move whole: the cloth rolls into the gap where each meets the fuselage
    joint = T.joints(('elevator', 'rudder'))
    g = T.edge_distance(joint) if joint.any() else np.full(T.size, 1.0, np.float32)
    h -= 0.004 * (1 - smooth(0.0, 0.014, g))
    F.update(tape=tape, hollow=hollow, ridge=ridge, gap=(1 - smooth(0.0, 0.008, g)).astype(np.float32))
    return h, F


def wet(T, F, clouds):
    """Where castor oil lies, 0 to 1: thrown from the cowl and carried aft in streaks, along the fuselage's sides
    (most low down), the belly and the wing's roots."""
    P = T.pos
    x, y, z = P[..., 0], P[..., 1], P[..., 2]
    streak = clouds((0.6, 0.05, 0.05), 'oil')
    blot = clouds(0.09, 'oil blots')
    aft = np.exp(-np.clip(1.4 - x, 0, None) / 1.5)
    low = smooth(0.45, -0.25, y)
    amount = F['sides'] * aft * (0.25 + 0.75 * low) + F['belly'] * np.exp(-np.clip(1.4 - x, 0, None) / 2.4) \
        + F['wing'] * smooth(1.3, 0.3, np.abs(z)) * np.where(F['under'], 0.85, 0.55)
    return np.clip(0.5 * smooth(0.55, 0.1, 1 - 0.7 * amount * (0.75 + 0.6 * streak + 0.35 * blot)), 0, 1).astype(np.float32)


def shine(T, F, rgb, oil, clouds):
    """The skin's reflectance (linear) and gloss (a Blinn exponent), texel by texel."""
    P = T.pos
    enamel = finish(rgb)
    top = T.nrm[..., 1] > 0.5
    gloss = 80 ** enamel * (np.where(top, 95, 130) ** (1 - enamel))
    broad = clouds(0.45, 'gloss')
    fine = clouds(0.07, 'gloss fine', 2)
    gloss = gloss * 2 ** (1.6 * broad + 0.6 * fine)
    gloss = gloss * (1 + 1.1 * F['tape'])                                   # a tape's extra coats of dope
    gloss = gloss * (1 + 0.35 * F['ridge'])                                 # cloth rubbed over a member
    gloss = gloss * (1 - 0.45 * F['hollow'] * top)                          # dust lies in the hollows of upper surfaces
    scuff = F['scuff']
    gloss = gloss * (1 - 0.8 * scuff) + 40 * 0.8 * scuff                    # a scuff dulls dope
    x, y = P[..., 0], P[..., 1]
    hands = bump(x - COCKPIT, 0.35, 0.3) * smooth(0.25, 0.45, y) * (F['sides'] | F['deck'])
    gloss = gloss * (1 + 1.5 * hands * (0.5 + 0.5 * fine))
    gloss = gloss * (1 - 0.5 * F['lace'])                                   # cord, and the dirt it holds
    f0 = np.full(T.size, 0.04, np.float32)
    f0 *= 1 - 0.3 * F['hollow'] * top * (0.5 + 0.5 * broad)
    gloss = gloss * (1 - oil) + (240 + 160 * fine) * oil                    # castor oil: wet, whatever the paint
    f0 = f0 * (1 - oil) + 0.045 * oil
    gap = F['gap']                                                          # the gaps: dull and dark
    gloss = gloss * (1 - gap) + 6 * gap
    f0 = f0 * (1 - 0.6 * gap)
    return np.repeat(f0[..., None], 3, 2), np.clip(gloss, 2, 620)


def shade(F, oil):
    """What the relief does to the skin's colour, lightly: the gaps are dark, a tape's edge and the lacing catch dirt,
    dust greys the hollows of upper surfaces a touch, and oil darkens what it wets. The ribs' and the frames' own
    lines are crosses.py's."""
    edges = np.clip(np.abs(ndimage.sobel(F['tape'], 0)) + np.abs(ndimage.sobel(F['tape'], 1)), 0, 4) / 4
    return 1 - 0.55 * F['gap'] - 0.04 * edges - 0.05 * oil + 0.02 * F['ridge'] * ~F['under'] - 0.025 * F['hollow'] \
        - 0.07 * F['lace']


def scuffed(rgb, scuff):
    """A scuff on the skin's colour: black paint rubbed a little toward the linen under it, pale dope a little dirtied."""
    c = rgb.astype(np.float32)
    pale = smooth(0.35, 0.55, c.mean(2, keepdims=True) / 255)
    s = scuff[..., None]
    return c + s * ((1 - pale) * 0.11 * (np.array([192, 176, 140], np.float32) - c) - pale * 0.07 * c)


def skin(args):
    path = os.path.join(FOLDER, 'texture.jpg')
    im = Image.open(os.path.join(args.base, 'texture.jpg') if args.base else path)
    T = st.Texels(FOLDER, MATERIAL, im.size[::-1], welded=WELDED)
    clouds = Clouds(T)
    h, F = build(T, clouds)
    oil = wet(T, F, clouds)
    if args.only != 'spec':
        sx, sy = T.slopes(h)
        sx, sy = sx * RAISE, sy * RAISE
        steep = np.maximum(np.hypot(sx, sy) / STEEPEST, 1)
        st.write_normal(st.pad(sx / steep, T.used, 8, 0.0), st.pad(sy / steep, T.used, 8, 0.0),
                        os.path.join(FOLDER, 'texture_norm.jpg'))
        tilt = np.degrees(np.arctan(np.hypot(sx, sy)))[T.used]
        print('texture_norm: tilt mean %.1f, 95%% %.1f, 99.9%% %.1f degrees' % (tilt.mean(), *np.percentile(tilt, (95, 99.9))))
    if args.only == 'norm':
        return
    if im.info.get('comment') == MARK and not args.base:
        print('texture: shaded already, left as it is with its specular map')
        return
    rgb = np.asarray(im.convert('RGB'))
    f0, gloss = shine(T, F, rgb, oil, clouds)
    st.write_spec(f0, gloss, SPECULARITY, os.path.join(FOLDER, 'texture_spec.png'), T.used)
    write_mat('texture', SPECULARITY, maps=True)
    tone = shade(F, oil)[..., None]
    out = np.where(T.used[..., None], np.clip(scuffed(rgb, F['scuff']) * tone, 0, 255), rgb).round().astype(np.uint8)
    Image.fromarray(out).save(path, quality=92, subsampling=0, comment=MARK)
    print('texture: gloss median %.0f, 5%% %.0f, 95%% %.0f' % tuple(np.percentile(gloss[T.used], (50, 5, 95))))


def write_mat(name, specularity, roughness=1.0, metal=False, maps=False):
    lines = ['{', '\tdiffusemap aircraft/%s/%s' % (AIRCRAFT, name), '\troughness %g' % roughness,
             '\tspecularity %g' % specularity]
    if maps:
        lines += ['\tnormalmap aircraft/%s/%s_norm' % (AIRCRAFT, name), '\tspecularmap aircraft/%s/%s_spec' % (AIRCRAFT, name)]
    if metal:
        lines.append('\tsurface "metal"')
    open(os.path.join(FOLDER, name + '.mat'), 'w').write('\n'.join(lines + ['}']) + '\n')


def tile_slopes(height, tpm):
    """A repeating tile's slopes, from its height in metres."""
    return ((np.roll(height, -1, 1) - np.roll(height, 1, 1)) * 0.5 * tpm, (np.roll(height, -1, 0) - np.roll(height, 1, 0)) * 0.5 * tpm)


def cowl():
    """The cowl's turned aluminium, a tile half a metre square: its shine and a hair of relief, after its paint's
    strokes (see above)."""
    lum = np.asarray(Image.open(os.path.join(FOLDER, 'cowl.jpg')).convert('L')).astype(np.float32)
    size = lum.shape
    ground = ndimage.gaussian_filter(lum, 40, mode='wrap')
    stroke = smooth(1.0, 7.0, ndimage.gaussian_filter(lum - ground, 0.8, mode='wrap'))       # 0 to 1: how much a scrape
    tpm = size[0] / 0.5
    sx, sy = tile_slopes(-0.00003 * ndimage.gaussian_filter(stroke, 1.5, mode='wrap'), tpm)
    st.write_normal(sx * RAISE, sy * RAISE, os.path.join(FOLDER, 'cowl_norm.jpg'))
    broad = st.image_noise(size, 60, st.seed_of(AIRCRAFT, 'cowl broad'))
    fine = st.image_noise(size, (2, 14), st.seed_of(AIRCRAFT, 'cowl fine'))
    polished = 330 * 2 ** (0.7 * broad + 0.35 * fine)
    scraped = 42 * 2 ** (0.5 * broad)
    gloss = polished ** (1 - stroke) * scraped ** stroke
    f0 = (0.88 - 0.10 * stroke) * (1 - 0.10 * np.clip(-broad, 0, None))
    st.write_spec(np.repeat(f0[..., None], 3, 2), np.clip(gloss, 6, 620), SPECULARITY, os.path.join(FOLDER, 'cowl_spec.png'))
    write_mat('cowl', SPECULARITY, metal=True)
    print('cowl: strokes over %.0f%%; gloss median %.0f, 5%% %.0f, 95%% %.0f' % (100 * stroke.mean(), *np.percentile(gloss, (50, 5, 95))))


def propeller():
    """The airscrew: varnished laminated wood. Its normal map is the grain that the varnish follows, along the blade;
    its gloss is fresh varnish's, in clouds, dulled along the edges and toward the tips where grit strikes it, and
    smeared a third of the way out, where it is swung by hand; the boss's plate is steel."""
    rgb = np.asarray(Image.open(os.path.join(FOLDER, 'propeller.jpg')).convert('RGB')).astype(np.float32) / 255
    T = st.Texels(FOLDER, 'aircraft/%s/propeller' % AIRCRAFT, rgb.shape[:2])
    P = T.pos
    hub = [float(np.median(P[..., k][T.used])) for k in (1, 2)]
    r = np.hypot(P[..., 1] - hub[0], P[..., 2] - hub[1])
    reach = float(r[T.used].max())
    edge = T.edge_distance()
    rows = float(np.median(1 / np.maximum(np.linalg.norm(T.dv, axis=2)[T.used], 1e-9)))     # texels a metre, down
    cols = float(np.median(1 / np.maximum(np.linalg.norm(T.du, axis=2)[T.used], 1e-9)))
    down = np.median(np.abs(T.dv[..., 1:][T.used]).sum(1)) > np.median(np.abs(T.du[..., 1:][T.used]).sum(1))
    sigma = (0.05 * rows, 0.0012 * cols) if down else (0.0012 * rows, 0.05 * cols)           # long along the blade
    grain = st.image_noise(T.size, sigma, st.seed_of(AIRCRAFT, 'airscrew grain'))
    sx, sy = T.slopes((0.00004 * grain * T.used).astype(np.float32))
    st.write_normal(st.pad(sx * RAISE, T.used, 8, 0.0), st.pad(sy * RAISE, T.used, 8, 0.0),
                    os.path.join(FOLDER, 'propeller_norm.jpg'))
    clouds = st.fbm3(P, 0.12, st.seed_of(AIRCRAFT, 'varnish'), octaves=3)
    fine = st.fbm3(P, 0.02, st.seed_of(AIRCRAFT, 'varnish fine'), octaves=3)
    gloss = 400 * 2 ** (0.6 * clouds + 0.12 * grain)
    worn = np.clip(smooth(0.012, 0.0, edge) * (0.35 + 0.65 * smooth(0.45 * reach, reach, r))
                   + smooth(0.8 * reach, reach, r) * (0.3 + 0.5 * fine), 0, 1)
    gloss = gloss * (1 - worn) + 60 * worn
    hands = bump(r - 0.38 * reach, 0.08 * reach, 0.12 * reach) * np.clip(0.5 + 1.2 * fine, 0, 1)
    gloss = gloss * (1 - 0.6 * hands) + 150 * 0.6 * hands
    f0 = np.full(T.size, 0.04, np.float32) * (1 - 0.3 * worn)
    plate = (rgb.max(2) - rgb.min(2) < 0.08) & (rgb.max(2) < 0.4) & T.used
    gloss = np.where(plate, 180 * 2 ** (0.8 * clouds), gloss)
    f0 = np.where(plate, 0.45, f0)
    st.write_spec(np.repeat(f0[..., None], 3, 2), np.clip(gloss, 2, 620), SPECULARITY,
                  os.path.join(FOLDER, 'propeller_spec.png'), T.used)
    write_mat('propeller', SPECULARITY)
    print('propeller: plate over %d texels; gloss median %.0f, 5%% %.0f, 95%% %.0f'
          % (plate.sum(), *np.percentile(gloss[T.used], (50, 5, 95))))


def tiles():
    """The small repeating materials whose specular maps were one value: the tubes' grey-green paint (a dielectric: it
    was written as half a metal), chipped to steel here and there; the wheel covers' doped linen; the floor's worn
    boards. Their pictures and normal maps stay."""
    def noise(name, size, sigma):
        return st.image_noise(size, sigma, st.seed_of(AIRCRAFT, name))

    size = Image.open(os.path.join(FOLDER, 'tube.jpg')).size[::-1]
    broad, fine = noise('tube broad', size, 24), noise('tube fine', size, 2.0)
    chip = smooth(0.62, 0.75, fine * 0.8 + 0.2 * broad)
    gloss = 150 * 2 ** (0.9 * broad + 0.4 * fine) * (1 - chip) + 70 * chip
    f0 = 0.04 * (1 - chip) + 0.45 * chip
    st.write_spec(np.repeat(f0[..., None], 3, 2), gloss, 3.0, os.path.join(FOLDER, 'tube_spec.png'))
    write_mat('tube', 3.0, roughness=0.6)

    size = Image.open(os.path.join(FOLDER, 'linen.jpg')).size[::-1]
    broad, fine = noise('linen broad', size, 40), noise('linen fine', size, 5)
    gloss = 100 * 2 ** (1.2 * broad + 0.5 * fine)
    f0 = np.full(size, 0.04) * (1 - 0.15 * np.clip(-broad, 0, None))
    st.write_spec(np.repeat(f0[..., None], 3, 2), gloss, 3.0, os.path.join(FOLDER, 'linen_spec.png'))
    write_mat('linen', 3.0)

    lum = np.asarray(Image.open(os.path.join(FOLDER, 'floor.jpg')).convert('L')).astype(np.float32)
    size = lum.shape
    broad = noise('floor broad', size, 50)
    worn = smooth(-0.1, 0.5, broad)                                     # boots: bare, dusty wood
    grain = (lum - ndimage.gaussian_filter(lum, 6, mode='wrap')) / 12
    gloss = (110 * 2 ** (0.4 * np.clip(grain, -1, 1))) * (1 - worn) + 22 * worn
    f0 = 0.04 * (1 - 0.35 * worn)
    st.write_spec(np.repeat(f0[..., None], 3, 2), gloss, 3.0, os.path.join(FOLDER, 'floor_spec.png'))
    write_mat('floor', 3.0)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--base', help="a folder holding texture.jpg before any shading; it is shaded from there")
    ap.add_argument('--only', choices=('norm', 'spec', 'small'))
    args = ap.parse_args()
    if args.only in (None, 'small'):
        cowl()
        propeller()
        tiles()
    if args.only != 'small':
        skin(args)


if __name__ == '__main__':
    main()
