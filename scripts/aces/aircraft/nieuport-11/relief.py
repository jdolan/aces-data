#!/usr/bin/env python3
"""The Nieuport 11's relief and shine, drawn from what it is built of: its skin's normal map, a specular map for each
livery's paint, and the light shading of the skin's colour that goes with them. Run with the venv's python3 -I -B,
last in rebuild.sh:

    relief.py [--base DIR] [--only norm|spec]

It also writes the airscrew's normal and specular maps (propeller) and the cowling's specular map (cowl), over
finishes.py's, whose pictures it leaves as they are.

Every place is taken from the shipped OBJs (acstructure.Texels), and the cheek panels' pressings from the clean skin
in src/aces/aircraft/nieuport-11: nothing is read from the old maps, and the normal map is the same bytes at every
run. A livery's specular map goes by its paint, and the skin's colour is shaded, once: a shaded JPEG says so in its
comment, and it and its specular map are then left alone, so that a second run changes nothing. To make them anew, run
acdetail.py's build first, as rebuild.sh does, which writes the pictures afresh; or give --base, a folder holding
them as acdetail.py left them (git show 113870da:target/aces/models/aircraft/nieuport-11/texture.jpg and the rest).

What is drawn, by the Musee de l'Air's original (c/n 976; ~/Coding/aces-sources/photos/nieuport-11, looked at only):

- wings: a rib every 0.279 m (nine bays to the interplane strut), each a low ridge under a doped tape with its
  stitching, the cloth sagging between them, more toward the trailing edge's wire; a tape round the edge.
- fuselage sides: the cloth drawn over the upright spacers of the girder, bay by bay, a tape along each longeron.
- rear decking: cloth over five stringers and the formers that carry them; forward decking and belly: sheet, with
  its screws and joints.
- tailplane, elevators and rudder: cloth on steel tube, slightly hollow between the tubes; the rudder has no ribs.
- the cheek panels behind the cowl: pressed louvres, flanged holes and rivet heads, where the paint draws them.
- every control surface's hinge line and end gaps: the cloth rolls into the gap, which is dark and dull.
- undersides: a rib shows through the cloth as a slightly darker line, in the colour alone.

Shine: a dielectric's reflectance throughout (0.04, less in the gaps and under dirt), bare aluminium on the cheek
panels; the gloss is each paint's own (matt camouflage, clear dope, the markings' enamel), higher on the tapes'
extra dope and where hands polish the cockpit's rim, lower under dust between the ribs of upper surfaces, and wet
where the rotary's castor oil runs aft along the fuselage, the belly and the lower wing's roots.
"""
import argparse, glob, os, sys
import numpy as np
from PIL import Image
from scipy import ndimage

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.normpath(os.path.join(HERE, '..', '..')))
import acstructure as st
from acstructure import smooth, bump

AIRCRAFT = 'nieuport-11'
FOLDER = os.path.normpath(os.path.join(HERE, '..', '..', '..', '..', 'target', 'aces', 'models', 'aircraft', AIRCRAFT))
CLEAN = os.path.normpath(os.path.join(HERE, '..', '..', '..', '..', 'src', 'aces', 'aircraft', AIRCRAFT, 'texture.jpg'))
MATERIAL = 'aircraft/%s/texture' % AIRCRAFT
MARK = b'relief.py: shaded'

# How much steeper than life the relief is drawn. A rib's sag of 3 mm in a bay of 28 cm is a slope of 2.5 degrees,
# which the game's sun does not show at all; at this it is 7, and the ribs read at 30 m without banding close by.
RAISE = 4.5
STEEPEST = 0.75                       # no slope past 37 degrees
SPECULARITY = 4.0                     # the sharpest exponent a map can hold: (1 + 4)^4 = 625

BAY = 2.51 / 9                        # the ribs' pitch: nine bays from the centre line to the interplane strut
FRAMES = [2.51, 2.0, 1.55, 0.95, 0.42, -0.10, -0.60, -1.08, -1.52, -1.90, -2.2]   # the girder's upright spacers, x
STRINGERS = [0.5, 0.29, 0.71, 0.1, 0.9]                                            # across the rear decking, 0 to 1
AXLE = (2.147, -0.985)                # x, y of the wheels' axle


def finish(rgb):
    """What paint each texel wears, by its colour: how much of it is clear-doped linen, a marking's enamel, or
    (what is left) matt camouflage."""
    c = rgb.astype(np.float32) / 255
    top, low = c.max(2), c.min(2)
    chroma = top - low
    enamel = np.maximum(smooth(0.30, 0.42, chroma) * smooth(0.25, 0.4, top), smooth(0.80, 0.9, low))
    clear = smooth(0.55, 0.72, top) * (1 - enamel)
    return ndimage.gaussian_filter(clear, 1.0), ndimage.gaussian_filter(enamel, 1.0)


def window(T, rows, cols, grow):
    return (slice(max(rows.start - grow, 0), min(rows.stop + grow, T.size[0])),
            slice(max(cols.start - grow, 0), min(cols.stop + grow, T.size[1])))


def louvres(T, lum, cheeks, height):
    """The cheek panels' pressings, found where the paint draws them: each dark slot is a louvre's mouth, with its
    hood on the side that the paint lights; each dark disc a flanged hole; each small dark ring a rivet's head.
    Adds their heights in metres, and gives the texels that are open to the dark inside."""
    dark = (lum < 62) & cheeks
    label, n = ndimage.label(dark)
    hole = np.zeros(T.size, bool)
    for i, box in enumerate(ndimage.find_objects(label), 1):
        rows, cols = box
        tall, wide = rows.stop - rows.start, cols.stop - cols.start
        area = int((label[box] == i).sum())
        tpm = float(T.tpm[rows.start + tall // 2, cols.start + wide // 2]) or 400.0
        if wide > 3 * tall and wide > 0.05 * tpm:                    # a louvre's mouth
            above = lum[max(rows.start - 6, 0):rows.start, cols].mean()
            below = lum[rows.stop:rows.stop + 6, cols].mean()
            reach = int(0.03 * tpm)
            ramp = smooth(0, 1, np.arange(reach) / reach) * 0.006    # the hood rises 6 mm toward its lip
            c = slice(max(cols.start - 4, 0), min(cols.stop + 4, T.size[1]))
            across = bump(np.arange(c.start, c.stop) - (cols.start + cols.stop - 1) / 2, wide / 2 - 3, 6)
            if above > below:
                height[rows.start - reach:rows.start, c] += ramp[:, None] * across[None, :]
            else:
                height[rows.stop:rows.stop + reach, c] += ramp[::-1][:, None] * across[None, :]
            height[rows, cols] -= 0.003
            hole[rows, cols] = True
        elif tall > 0.05 * tpm and 0.6 < tall / wide < 1.6:   # a hole, with a flange round it
            r0, c0 = (rows.start + rows.stop - 1) / 2, (cols.start + cols.stop - 1) / 2
            rad = (tall + wide) / 4
            sl = window(T, rows, cols, 12)
            y, x = np.mgrid[sl]
            r = np.hypot(y - r0, x - c0)
            height[sl] += 0.0015 * bump(r - rad - 4, 2.5, 3) - 0.004 * (1 - smooth(rad - 3, rad, r))
            hole[sl] |= r < rad - 1
    # rivets: small dark rings on the sheet
    local = ndimage.uniform_filter(lum, 15)
    spots, m = ndimage.label((lum < local - 14) & cheeks & ~ndimage.binary_dilation(dark, iterations=6))
    for i, box in enumerate(ndimage.find_objects(spots), 1):
        rows, cols = box
        tall, wide = rows.stop - rows.start, cols.stop - cols.start
        if 4 <= tall <= 12 and 4 <= wide <= 14:
            r0, c0 = (rows.start + rows.stop - 1) / 2, (cols.start + cols.stop - 1) / 2
            sl = window(T, rows, cols, 3)
            y, x = np.mgrid[sl]
            rad = 3.5
            height[sl] += \
                0.0012 * np.sqrt(np.clip(1 - ((y - r0) ** 2 + (x - c0) ** 2) / rad ** 2, 0, 1))
    return hole


def build(T, lum):
    """The skin's height in metres, and the fields that the shine and the shading go by."""
    P = T.pos
    x, y, z = P[..., 0], P[..., 1], P[..., 2]
    edge = T.edge_distance()
    is_ = lambda test: T.select(test)
    size = lambda s: s['hi'] - s['lo']
    upper = is_(lambda s: s['lo'][1] > 0.75 and s['hi'][1] < 1.1)
    lower = is_(lambda s: s['hi'][1] < -0.1 and s['lo'][1] > -0.45 and s['lo'][0] > 0.9 and s['hi'][0] < 1.7)
    sides = is_(lambda s: abs(s['normal'][2]) > 0.9 and s['part'] in (AIRCRAFT, 'tail') and size(s)[0] > 0.8
                and s['lo'][0] < 0)
    belly = is_(lambda s: abs(s['normal'][1]) > 0.9 and s['lo'][1] < -0.4 and s['part'] == AIRCRAFT and size(s)[0] > 4)
    decks = is_(lambda s: abs(s['normal'][1]) > 0.9 and s['lo'][1] > 0.3 and s['hi'][1] < 0.62 and size(s)[2] < 1
                and s['part'] in (AIRCRAFT, 'tail'))
    rear = decks & is_(lambda s: s['lo'][0] < 0.5)
    front = decks & ~rear
    cheeks = is_(lambda s: abs(s['normal'][2]) > 0.9 and s['lo'][0] > 1.9 and s['part'] == AIRCRAFT)
    tail = is_(lambda s: s['part'] in ('tail', 'elevator') and abs(s['normal'][1]) > 0.9 and size(s)[2] > 1)
    rudder = is_(lambda s: s['part'] == 'rudder')
    wheels = is_(lambda s: s['part'] == 'wheels')
    cloth = T.used & ~cheeks & ~front & ~belly
    F = dict(upper=upper, lower=lower, sides=sides, belly=belly, rear=rear, front=front, cheeks=cheeks, tail=tail,
             rudder=rudder, wheels=wheels, cloth=cloth, edge=edge)

    h = np.zeros(T.size, np.float32)
    tape = np.zeros(T.size, np.float32)                 # where a tape is doped on
    hollow = np.zeros(T.size, np.float32)               # how far a texel is into a bay's sag, 0 to 1
    ridge = np.zeros(T.size, np.float32)                # on a member

    # wings: ribs along the chord, at stations of the span
    stations = np.arange(-14, 15) * BAY
    for wing in (upper, lower):
        chord = 1 - T.fraction(wing, 2, 0)              # 0 at the leading edge
        d, mid = st.members(z, stations)
        deep = smooth(0.02, 0.22, chord) * (0.75 + 0.4 * smooth(0.5, 1.0, chord)) * smooth(0.0, 0.03, edge)
        hh, on = st.covering(d, mid, run=x, cap=0.0010, width=0.030, tape=0.00015, sag=0.0055 * deep, knot=0.0004, turn=0.003)
        h[wing] += hh[wing]
        tape[wing] = on[wing]
        hollow[wing] = (mid * deep)[wing]
        ridge[wing] = bump(d, 0.006, 0.012)[wing]
    # tailplane and elevators: three ribs a side, on steel tube
    d, mid = st.members(z, np.arange(-4, 5) * 0.33)
    deep = smooth(0.0, 0.06, edge)
    hh, on = st.covering(d, mid, run=x, cap=0.0006, width=0.024, tape=0.00015, sag=0.0035 * deep, knot=0.0003, turn=0.003)
    h[tail] += hh[tail]
    tape[tail] = on[tail]
    hollow[tail] = (mid * deep)[tail]
    ridge[tail] = bump(d, 0.006, 0.012)[tail]
    # rudder: two cross tubes and the frame round it; no ribs, the cloth a little hollow between the tubes
    near = np.minimum(edge, np.minimum(np.abs(y - 0.42), np.abs(y - 0.66)))
    deep = smooth(0.0, 0.11, near)
    h[rudder] += (-0.0016 * deep)[rudder]
    hollow[rudder] = deep[rudder]
    # fuselage sides: the cloth over the girder's upright spacers
    d, mid = st.members(x, FRAMES)
    deep = ndimage.gaussian_filter(smooth(0.0, 0.2, edge), 4)     # blurred: the edge's own steps, texel by texel, would show
    hh, on = st.covering(d, mid, run=y, cap=0.0006, width=0.040, tape=0.0, sag=0.006 * deep, knot=0.0)
    h[sides] += hh[sides]
    hollow[sides] = (mid * deep)[sides]
    ridge[sides] = bump(d, 0.008, 0.014)[sides]
    frame_d = d
    # rear decking: stringers fanning aft over the formers, which stand at the girder's spacers
    across = T.fraction(rear, 0, 2)
    width = np.clip(0.80 * smooth(-2.3, 1.0, x) + 0.04, 0.04, 0.84)       # the decking's girth, about, in metres
    sd = np.min([np.abs(across - s) for s in STRINGERS], axis=0) * width
    gap = 0.2 * width
    mid = np.clip(2 * sd / np.maximum(gap, 1e-3), 0, 1)
    hh, on = st.covering(sd, mid, cap=0.0008, width=0.022, tape=0.0, sag=0.0028 * smooth(0.0, 0.04, edge), knot=0.0)
    hh += 0.0005 * bump(frame_d, 0.006, 0.014)
    h[rear] += hh[rear]
    hollow[rear] = mid[rear] * 0.7
    ridge[rear] = bump(sd, 0.005, 0.01)[rear]
    # a tape along every edge of the cloth: round the wings and the tail, along the longerons
    band = (bump(edge - 0.018, 0.016, 0.005) * cloth * ~wheels).astype(np.float32)
    h += 0.00015 * band
    tape = np.maximum(tape, band)
    F['edgetape'] = band > 0.5
    F['under'] = T.nrm[..., 1] < -0.5
    # the dope's own unevenness, in the cloth: brush marks a hand across
    h += cloth * 0.00022 * st.fbm3(P, 0.05, st.seed_of(AIRCRAFT, 'dope'), octaves=3)
    # forward decking and belly: sheet, a little uneven, screwed down along its edges; the belly's joints at the spacers
    sheet = front | belly
    h += sheet * 0.0004 * st.fbm3(P, 0.12, st.seed_of(AIRCRAFT, 'sheet'), octaves=2)
    screws = bump(edge - 0.016, 0.0, 0.007) * bump(((x / 0.07) % 1 - 0.5) * 0.07, 0.0, 0.007) * (np.abs(z) > 0.3)
    h += front * 0.0009 * screws
    h += belly * (-0.0012 * bump(frame_d, 0.0, 0.012) + 0.0009 * bump(frame_d - 0.025, 0.0, 0.012)
                  * bump(((z / 0.08) % 1 - 0.5) * 0.08, 0.0, 0.012))
    # wheel covers: cloth laced to the rim, a stitch every 12 degrees
    r = np.hypot(x - AXLE[0], y - AXLE[1])
    angle = np.degrees(np.arctan2(y - AXLE[1], x - AXLE[0]))
    lace = bump(edge - 0.014, 0.0, 0.006)
    h += wheels * lace * (0.0004 + 0.0006 * bump(((angle / 12) % 1 - 0.5) * 12, 1.0, 2.0))
    h += wheels * 0.0012 * smooth(0.035, 0.02, r)                       # the hub's cap
    # scuffs, where hands and boots come: about the cockpit, at the wings' tips and leading edges where the machine is
    # walked out, along the rear fuselage where its tail is lifted, and a few everywhere
    chord_edge = smooth(0.12, 0.0, edge) * (upper | lower | tail)
    where = 0.12 + 1.0 * bump(x - 1.3, 0.4, 0.4) * (sides | front | rear) + 0.9 * chord_edge \
        + 0.8 * smooth(3.0, 3.6, np.abs(z)) * (upper | lower) + 0.8 * smooth(-1.3, -2.0, x) * sides * smooth(0.1, -0.2, y)
    scuff = T.strokes((where * cloth).astype(np.float32), 1500, (0.015, 0.08), (1, 0, 0), 0.3, st.seed_of(AIRCRAFT, 'scuffs'))
    h -= 0.00006 * scuff
    F['scuff'] = scuff
    # the cheek panels' pressings
    hole = louvres(T, lum, cheeks, h)
    # the tailplane's middle lies under the fuselage's end and the rudder's foot, on a few stretched texels: plain
    h *= 1 - tail * smooth(0.18, 0.1, np.abs(z))
    # hinge lines and the gaps at a control surface's ends: the cloth rolls into the gap
    joint = T.joints(('aileron-left', 'aileron-right', 'elevator', 'rudder'))
    g = T.edge_distance(joint) if joint.any() else np.full(T.size, 1.0, np.float32)
    g = np.where(cloth, g, 1.0)
    h -= 0.004 * (1 - smooth(0.0, 0.014, g))
    F.update(tape=tape, hollow=hollow, ridge=ridge, hole=hole, gap=(1 - smooth(0.0, 0.008, g)).astype(np.float32),
             frame=frame_d)
    return h, F


def wet(T, F):
    """Where castor oil lies, 0 to 1: thrown from the cowl and carried aft in streaks, along the fuselage's sides
    (most low down), the belly and the lower wing's roots."""
    P = T.pos
    x, y, z = P[..., 0], P[..., 1], P[..., 2]
    streak = st.fbm3(P, (0.6, 0.05, 0.05), st.seed_of(AIRCRAFT, 'oil'), octaves=3)
    blot = st.fbm3(P, 0.09, st.seed_of(AIRCRAFT, 'oil blots'), octaves=3)
    aft = np.exp(-np.clip(2.5 - x, 0, None) / 1.6)
    low = smooth(0.35, -0.35, y)
    amount = (F['sides'] | F['cheeks']) * aft * (0.25 + 0.75 * low) + F['belly'] * np.exp(-np.clip(2.5 - x, 0, None) / 2.6) \
        + F['lower'] * smooth(1.5, 0.45, np.abs(z)) * 0.8
    return np.clip(smooth(0.55, 0.1, 1 - amount * (0.75 + 0.6 * streak + 0.35 * blot)), 0, 1).astype(np.float32)


def shine(T, F, rgb, oil):
    """A livery's reflectance (linear) and gloss (a Blinn exponent), texel by texel."""
    P = T.pos
    clear, enamel = finish(rgb)
    matt = np.clip(1 - clear - enamel, 0, 1)
    top = T.nrm[..., 1] > 0.5
    # each paint's own gloss: matt camouflage, the markings' enamel, clear dope (more on an underside, out of the sun)
    gloss = 34 ** matt * 75 ** enamel * (np.where(top, 95, 130) ** clear)
    clouds = st.fbm3(P, 0.45, st.seed_of(AIRCRAFT, 'gloss'), octaves=3)
    fine = st.fbm3(P, 0.07, st.seed_of(AIRCRAFT, 'gloss fine'), octaves=2)
    gloss = gloss * 2 ** (1.6 * clouds + 0.6 * fine)
    gloss = gloss * (1 + 1.1 * F['tape'])                                   # a tape's extra coats of dope
    gloss = gloss * (1 + 0.35 * F['ridge'])                                 # cloth rubbed over a member
    gloss = gloss * (1 - 0.45 * F['hollow'] * top)                          # dust lies in the hollows of upper surfaces
    scuff = F['scuff']
    gloss = gloss * (1 - 0.8 * scuff) + 48 * 0.8 * scuff                    # a scuff burnishes matt paint, and dulls dope
    # hands on the cockpit's rim
    x, y = P[..., 0], P[..., 1]
    hands = bump(x - 1.3, 0.35, 0.3) * smooth(0.22, 0.4, y) * (F['sides'] | F['front'] | F['rear'])
    gloss = gloss * (1 + 1.5 * hands * (0.5 + 0.5 * fine))
    f0 = np.full(T.size, 0.04, np.float32)
    f0 *= 1 - 0.3 * F['hollow'] * top * (0.5 + 0.5 * clouds)
    # castor oil: wet, whatever the paint
    gloss = gloss * (1 - oil) + (260 + 240 * fine) * oil
    f0 = f0 * (1 - oil) + 0.045 * oil
    # the cheek panels: bare aluminium, dulled by oxide, handled and oily; the louvres' mouths and the holes are dark
    c = rgb.astype(np.float32) / 255
    cheeks = F['cheeks'] & (c.max(2) - c.min(2) < 0.09)          # where a livery leaves the panels bare
    brushed = st.fbm3(P, (0.3, 0.012, 0.012), st.seed_of(AIRCRAFT, 'brushed'), octaves=3)
    metal_gloss = 110 * 2 ** (1.3 * clouds + 0.8 * brushed) * (1 - oil) + 420 * oil
    metal_f0 = 0.62 * (1 - 0.35 * np.clip(0.5 - 0.8 * clouds, 0, 1)) * (1 - 0.3 * oil)
    gloss = np.where(cheeks, metal_gloss, gloss)
    f0 = np.where(cheeks, metal_f0, f0)
    dark = F['hole'] | False
    gloss = np.where(dark, 4, gloss)
    f0 = np.where(dark, 0.015, f0)
    # the gaps at the hinges: dull and dark
    gap = F['gap']
    gloss = gloss * (1 - gap) + 6 * gap
    f0 = f0 * (1 - 0.6 * gap)
    return np.repeat(f0[..., None], 3, 2), np.clip(gloss, 2, 620)


def shade(F, oil):
    """What the relief does to the skin's colour, lightly: the gaps at the hinges are dark, a tape's edge catches
    dirt, dust greys the hollows of upper surfaces a touch, and oil darkens what it wets."""
    edges = np.clip(np.abs(ndimage.sobel(F['tape'], 0)) + np.abs(ndimage.sobel(F['tape'], 1)), 0, 4) / 4
    under = F['under'] * (F['upper'] | F['lower'] | F['tail'])            # a rib shows through an underside's cloth
    return 1 - 0.55 * F['gap'] - 0.05 * edges - 0.04 * oil + 0.025 * F['ridge'] * ~under - 0.02 * F['hollow'] \
        - 0.075 * F['tape'] * under * ~F['edgetape']


def scuffed(rgb, scuff):
    """A scuff on the skin's colour: dark paint rubbed a little toward the linen under it, pale dope a little dirtied."""
    c = rgb.astype(np.float32)
    light = c.mean(2, keepdims=True) / 255
    pale = smooth(0.45, 0.65, light)
    s = scuff[..., None]
    return c + s * ((1 - pale) * 0.11 * (np.array([205, 190, 160], np.float32) - c) - pale * 0.07 * c)


def propeller():
    """The airscrew: varnished walnut and ash. Its normal map is the grain that the varnish follows, along the
    blade; its gloss is fresh varnish's, in clouds, dulled along the edges and toward the tips where grit strikes it,
    and smeared a third of the way out, where it is swung by hand; the boss's plate is steel."""
    path = os.path.join(FOLDER, 'propeller.jpg')
    rgb = np.asarray(Image.open(path).convert('RGB')).astype(np.float32) / 255
    T = st.Texels(FOLDER, 'aircraft/%s/propeller' % AIRCRAFT, rgb.shape[:2])
    P = T.pos
    r = np.hypot(P[..., 1], P[..., 2])
    reach = float(r[T.used].max())
    edge = T.edge_distance()
    tall = np.linalg.norm(T.dv, axis=2) < np.linalg.norm(T.du, axis=2)       # whether the blade runs down the rows
    rows = float(np.median(1 / np.maximum(np.linalg.norm(T.dv, axis=2)[T.used], 1e-9)))     # texels a metre, down
    cols = float(np.median(1 / np.maximum(np.linalg.norm(T.du, axis=2)[T.used], 1e-9)))
    grain = st.image_noise(T.size, (0.05 * rows, 0.0012 * cols), st.seed_of(AIRCRAFT, 'airscrew grain'))
    sx, sy = T.slopes((0.00004 * grain * T.used).astype(np.float32))
    st.write_normal(st.pad(sx * RAISE, T.used, 8, 0.0), st.pad(sy * RAISE, T.used, 8, 0.0),
                    os.path.join(FOLDER, 'propeller_norm.jpg'))
    clouds = st.fbm3(P, 0.12, st.seed_of(AIRCRAFT, 'varnish'), octaves=3)
    fine = st.fbm3(P, 0.02, st.seed_of(AIRCRAFT, 'varnish fine'), octaves=3)
    gloss = 400 * 2 ** (0.6 * clouds + 0.25 * grain)
    worn = np.clip(smooth(0.012, 0.0, edge) * (0.35 + 0.65 * smooth(0.45 * reach, reach, r))
                   + smooth(0.8 * reach, reach, r) * (0.3 + 0.5 * fine), 0, 1)
    gloss = gloss * (1 - worn) + 60 * worn
    hands = bump(r - 0.38 * reach, 0.08 * reach, 0.12 * reach) * np.clip(0.5 + 1.2 * fine, 0, 1)
    gloss = gloss * (1 - 0.6 * hands) + 150 * 0.6 * hands
    f0 = np.full(T.size, 0.04, np.float32) * (1 - 0.3 * worn)
    plate = (rgb.max(2) < 0.32) & (rgb.max(2) - rgb.min(2) < 0.06) & T.used
    gloss = np.where(plate, 180 * 2 ** (0.8 * clouds), gloss)
    f0 = np.where(plate, 0.45, f0)
    st.write_spec(np.repeat(f0[..., None], 3, 2), np.clip(gloss, 2, 620), SPECULARITY,
                  os.path.join(FOLDER, 'propeller_spec.png'), T.used)
    open(os.path.join(FOLDER, 'propeller.mat'), 'w').write(
        '{\n\tdiffusemap aircraft/%s/propeller\n\troughness 1\n\tspecularity %g\n}\n' % (AIRCRAFT, SPECULARITY))
    print('propeller: gloss median %.0f, 5%% %.0f, 95%% %.0f' % tuple(np.percentile(gloss[T.used], (50, 5, 95))))


def cowl():
    """The cowling's spun aluminium repeats round the nose (finishes.py), so its shine can say nothing of a place:
    the spinning's own streaks round it, some brighter and sharper than others, and the duller blotches of oxide. Its
    reflectance stays finishes.py's in the mean, which the game's sky was tried against (NOTES.md)."""
    path = os.path.join(FOLDER, 'cowl_spec.png')
    old = np.asarray(Image.open(os.path.join(FOLDER, 'cowl.jpg')).convert('L'))
    size = old.shape
    spun = st.image_noise(size, (1.0, 70), st.seed_of(AIRCRAFT, 'spun'))
    broad = st.image_noise(size, (5, 110), st.seed_of(AIRCRAFT, 'spun broad'))
    oxide = st.image_noise(size, 28, st.seed_of(AIRCRAFT, 'oxide'))
    gloss = 55 * 2 ** (1.1 * spun + 1.0 * broad - 0.9 * np.clip(oxide, 0, None))
    f0 = st.unsrgb(93 / 255) * (1 + 0.22 * spun + 0.15 * broad - 0.25 * np.clip(oxide, 0, None))
    st.write_spec(np.repeat(f0[..., None], 3, 2), np.clip(gloss, 6, 250), 3.0, path)
    open(os.path.join(FOLDER, 'cowl.mat'), 'w').write(
        '{\n\tdiffusemap aircraft/%s/cowl\n\troughness 0.5\n\tspecularity 3\n\tsurface "metal"\n}\n' % AIRCRAFT)
    print('cowl: gloss median %.0f, 5%% %.0f, 95%% %.0f' % tuple(np.percentile(gloss, (50, 5, 95))))


def write_mat(name, specular):
    path = os.path.join(FOLDER, name + '.mat')
    lines = ['{', '\tdiffusemap aircraft/%s/%s' % (AIRCRAFT, name), '\troughness 1', '\tspecularity %g' % SPECULARITY,
             '\tnormalmap aircraft/%s/texture_norm' % AIRCRAFT, '\tspecularmap aircraft/%s/%s' % (AIRCRAFT, specular), '}']
    open(path, 'w').write('\n'.join(lines) + '\n')


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--base', help="a folder of the skin's pictures before any shading; they are shaded from these")
    ap.add_argument('--only', choices=('norm', 'spec'))
    args = ap.parse_args()
    if not args.only:
        propeller()
        cowl()
    names = sorted(os.path.basename(p)[:-4] for p in glob.glob(os.path.join(FOLDER, 'texture*.jpg'))
                   if '_norm' not in p and '_spec' not in p)
    read = lambda n: Image.open(os.path.join(args.base or FOLDER, n + '.jpg'))
    first = np.asarray(Image.open(CLEAN).convert('RGB'))
    T = st.Texels(FOLDER, MATERIAL, first.shape[:2], welded=[(AIRCRAFT, 'tail'), (AIRCRAFT, 'wing-left'), (AIRCRAFT, 'wing-right'),
                                                            ('wing-left', 'wing-right')])
    h, F = build(T, first.astype(np.float32).mean(2))
    oil = wet(T, F)
    if args.only != 'spec':
        sx, sy = T.slopes(h)
        sx, sy = sx * RAISE, sy * RAISE
        steep = np.maximum(np.hypot(sx, sy) / STEEPEST, 1)
        st.write_normal(st.pad(sx / steep, T.used, 8, 0.0), st.pad(sy / steep, T.used, 8, 0.0), os.path.join(FOLDER, 'texture_norm.jpg'))
        tilt = np.degrees(np.arctan(np.hypot(sx, sy)))[T.used]
        print('texture_norm: tilt mean %.1f, 95%% %.1f, 99.9%% %.1f degrees' % (tilt.mean(), *np.percentile(tilt, (95, 99.9))))
    if args.only == 'norm':
        return
    tone = shade(F, oil)[..., None]
    for name in names:
        im = read(name)
        if im.info.get('comment') == MARK and not args.base:
            print('%s: shaded already, left as it is with its specular map' % name)
            continue
        rgb = np.asarray(im.convert('RGB'))
        f0, gloss = shine(T, F, rgb, oil)
        spec = name + '_spec'
        st.write_spec(f0, gloss, SPECULARITY, os.path.join(FOLDER, spec + '.png'), T.used)
        write_mat(name, spec)
        out = np.where(T.used[..., None], np.clip(scuffed(rgb, F['scuff']) * tone, 0, 255), rgb).round().astype(np.uint8)
        Image.fromarray(out).save(os.path.join(FOLDER, name + '.jpg'), quality=93, subsampling=0, comment=MARK)
        print('%s: gloss median %.0f, 5%% %.0f, 95%% %.0f' % (name, *np.percentile(gloss[T.used], (50, 5, 95))))


if __name__ == '__main__':
    main()
