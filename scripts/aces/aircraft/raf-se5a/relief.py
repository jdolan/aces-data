"""The S.E.5a's skin as a built thing: its normal and specular maps drawn from where each texel lies on the aircraft.

    python3 -I -B scripts/aces/aircraft/raf-se5a/relief.py [directory]

The skin's maps were the source's painted mottle raised as relief, a weave, and ribs as faint ridges: an even brown
sheet. Here every rib, tape, hinge, seam and fastener is placed in metres on the model (acskinbake.py), as the
Shuttleworth Collection's F904 shows them (photos/raf-se5a, looked at, nothing copied):

- wings and tail: linen that sags between the ribs, a doped tape with its stitches over each rib, riblets between
  the ribs ahead of the front spar, the spars under the lower surfaces, and an open gap at each aileron's, the
  elevator's and the rudder's hinge (f904-flying-wing-top-1.jpg, f904-ground-rear-wing-top.jpg);
- rear fuselage: linen drawn over the longerons and the frames' uprights, laced along the upper longeron with its
  hooks, cord and tape, and stringers under the decking (f904-fuselage-roundel-lacing.jpg);
- forward fuselage: plywood under the linen, pinned along its frames (f904-hangar-side-undercarriage.jpg);
- engine bay: painted sheet, slightly dished, with its seams and rows of dome-headed fasteners (f904-cowling-panel.jpg).

The specular map is the finish: its rgb the reflectance (doped linen and paint 0.04, soot and dirt less, bare metal
where paint has chipped at a fastener), its alpha the gloss, which is what differs from place to place: tapes carry
more dope and shine, handled and walked-on places are dull, the exhausts' soot is matt, the cowl's paint is satin.

The diffuse maps, the liveries' too, lose the source's painted weave, which was 2 cm to the thread and read as
sacking, and take the shade of the gaps, the seams and the soot; their colours and markings stay. The script is the last
step of rebuild.sh; run again it changes nothing, as a stamp (relief.json) says which diffuse maps are done.
"""
import hashlib, json, os, sys
import cv2
import numpy as np
from PIL import Image
from scipy import ndimage

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..'))
sys.path.insert(1, os.path.dirname(os.path.abspath(__file__)))
import acskinbake as ab
import charts
from acskinbake import band, smoothstep

ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..', '..', '..')
DIRECTORY = os.path.join(ROOT, 'target', 'aces', 'models', 'aircraft', 'raf-se5a')
SIZE = 2048
FILES = ['raf-se5a.obj', 'tail.obj', 'wing-left.obj', 'wing-right.obj', 'aileron-left.obj', 'aileron-right.obj',
         'aileron-left-2.obj', 'aileron-right-2.obj', 'elevator.obj', 'rudder.obj']
BODY, TAIL, ELEVATOR, RUDDER = 0, 1, 8, 9
SKINS = ['texture', 'texture-a8898', 'texture-mccudden']

# One specularity for the linen and the cowl's paint, which share the specular map: the sharpest highlight on it, a
# fastener's bare head, is (1 + 2.75)^4 = 198.
SPECULARITY = 2.75

# The structure, in the model's metres: x forward, y up, z along the span.
RIB_PITCH, TAIL_RIB_PITCH, FIN_RIB_PITCH = 0.30, 0.22, 0.20
UPPER = dict(lead=2.11, trail=0.62, hinge=1.135)
LOWER = dict(lead=1.655, trail=0.17, hinge=0.688)
AILERON_ROOT = 2.635                    # the ailerons' inboard ends
CENTRE = 0.35                           # the centre section's ends
ELEVATOR_HINGE, RUDDER_HINGE = -2.62, -2.73
BAY = 1.78                              # the engine bay's panels begin
PLY = 0.0                               # plywood under the linen forward of this; the laced linen aft
DECK = -0.9                             # the headrest's fairing ends; stringers under the decking aft
# The longerons, as the fuselage's side ends above and below.
TOP = ((-2.7, 0.21), (-0.9, 0.35), (-0.0, 0.42), (0.3, 0.44), (2.9, 0.44))
BOTTOM = ((-2.7, -0.01), (0.0, -0.36), (0.6, -0.38), (1.5, -0.40), (1.8, -0.40), (2.85, -0.32))
HALF = ((-2.7, 0.03), (-0.9, 0.20), (-0.45, 0.25), (2.9, 0.26))       # the fuselage's half width
FRAMES = (-0.45, -0.9, -1.35, -1.8, -2.2, -2.55)                       # the uprights aft of the cockpit
PINNED = (0.04, 0.62, 1.2, 1.74)                                       # the uprights under the plywood
EXHAUST = (-0.22, 0.28)                 # the pipes' open ends, each side


def interp(table, x):
    t = np.array(table)
    return np.interp(x, t[:, 0], t[:, 1])


class Field:
    """Smooth noise over a plane of the aircraft, in metres, so that it is the same wherever two charts meet."""

    def __init__(self, seed, cell=0.004, size=1024):
        self.cell, self.size, self.seed = cell, size, seed
        self.cache = {}

    def __call__(self, a, b, scale, stretch=1.0, octaves=3):
        """Noise in -1 to 1 at the places (a, b), its features `scale` metres across and `stretch` times that along a."""
        key = (scale, stretch, octaves)
        if key not in self.cache:
            self.cache[key] = ab.noise((self.size, self.size), scale / self.cell, hash((self.seed,) + key) % (2 ** 31),
                                       octaves, (1.0, stretch))
        c = [np.mod(b / self.cell, self.size), np.mod(a / self.cell, self.size)]
        return ndimage.map_coordinates(self.cache[key], c, order=1, mode='grid-wrap')


def dots(along, across, pitch, radius, offset=0.0):
    """Round domes along a line: 1 at each centre, 0 beyond `radius`; `along` and `across` in metres."""
    s = (along - offset + pitch / 2) % pitch - pitch / 2
    return np.clip(1.0 - (s * s + across * across) / (radius * radius), 0.0, 1.0)


# The cloth's sag is drawn several times deeper than it hangs: at its true depth, 6 mm in a 30 cm bay, the light
# hardly turns on it, and the aircraft reads as a flat board from any distance that it is seen from.
CLOTH = 5.0


def surface(x, span, lead, trail, pitch, depth, tape=0.038, riblets=True):
    """The height of linen over ribs `pitch` apart along `span`, and how much of each texel is tape.

    Between two ribs the cloth hangs as a shallow parabola, deepest at mid bay, and shallower toward the leading edge,
    where the riblets halve the bay and the cloth wraps the nose. Over each rib lies a doped tape, and under it the
    stitches' knots."""
    d = np.abs((span + pitch / 2) % pitch - pitch / 2)              # to the nearest rib
    # the cloth turns over the rib's cap and its tape, a hand wide, and not over an edge
    t = d / (pitch / 2)
    t = np.sqrt(t * t + 0.18 ** 2) - 0.18
    sag = 1 - (1 - np.clip(t, 0, 1)) ** 2
    chord = np.clip((lead - x) / (lead - trail), 0.0, 1.0)           # 0 at the leading edge
    amount = smoothstep(0.0, 0.10, chord) * (0.8 + 0.5 * smoothstep(0.75, 1.0, chord))
    if riblets:
        d2 = np.abs(span % pitch - pitch / 2)                         # to the nearest riblet
        front = 1.0 - smoothstep(0.12, 0.17, chord)                   # the riblets reach the front spar
        t2 = np.minimum(d, d2) / (pitch / 4)
        sag = sag * (1 - front) + front * 0.35 * (1 - (1 - t2) ** 2)
        riblet = band(d2, 0.011, 0.006) * front
    else:
        riblet = 0.0
    h = -CLOTH * depth * sag * amount
    # the cap's own ridge under the tape, rounded
    h = h + 0.10 * CLOTH * depth * np.exp(-(d / 0.018) ** 2) * amount
    tapes = np.maximum(band(d, tape / 2, 0.007), riblet)
    h = h + 0.0016 * tapes
    knots = dots(x, d, 0.075, 0.008) * band(d, 0.006, 0.004)
    h = h + 0.0006 * knots * smoothstep(0.03, 0.08, chord)
    crest = band(d, 0.003, 0.004) * smoothstep(0.04, 0.10, chord)
    return h, tapes, crest, sag * amount


def hinge(x, at, width=0.004):
    """An open gap along a hinge at x = `at`: 1 in the gap."""
    return band(x - at, width, 0.004)


def wings(b, x, y, z, fields):
    """The wings and the ailerons: height, tape, gap, and marks for the specular map."""
    upper = y > 0.6
    span = np.abs(z)
    lead = np.where(upper, UPPER['lead'], LOWER['lead'])
    trail = np.where(upper, UPPER['trail'], LOWER['trail'])
    at = np.where(upper, UPPER['hinge'], LOWER['hinge'])
    h, tape, crest, hollow = surface(x, span, lead, trail, RIB_PITCH, 0.0058)
    under = b.N[..., 1] < 0
    # the spars show through the lower surface, where the cloth lies on them
    for back in (0.22, 0.98):
        h = h + np.where(under, 0.0010 * band(x - (lead - back), 0.012, 0.03), 0.0)
    outboard = span > AILERON_ROOT
    gap = np.maximum(hinge(x, at) * (span > AILERON_ROOT - 0.004),
                     band(span - AILERON_ROOT, 0.004, 0.004) * (x < at + 0.004))
    # the aileron's own spar, a tube just behind the hinge, and the wing's false spar ahead of it
    roll = np.where(outboard, band(x - (at - 0.035), 0.012, 0.03) + band(x - (at + 0.04), 0.012, 0.03), 0.0)
    h = h + 0.0012 * roll
    # the upper wing's panels meet the centre section under a doped strip
    joint = np.where(upper, band(span - (CENTRE - 0.02), 0.035, 0.007), 0.0)
    h = h + 0.0009 * joint
    tape = np.maximum(tape, joint)
    # a tape round the leading edge and the tips' bow
    chord = (lead - x) / (lead - trail)
    edge = band(chord - 0.035, 0.012, 0.006)
    h = h + 0.0005 * edge
    tape = np.maximum(tape, 0.7 * edge)
    return h, tape, gap, crest, hollow


def tailplane(b, x, y, z):
    span = np.abs(z)
    h, tape, crest, hollow = surface(x, span, -1.78, -3.14, TAIL_RIB_PITCH, 0.0042, tape=0.032, riblets=False)
    gap = hinge(x, ELEVATOR_HINGE)
    h = h + 0.0010 * (band(x - (ELEVATOR_HINGE - 0.035), 0.01, 0.025) + band(x - (ELEVATOR_HINGE + 0.035), 0.01, 0.025))
    return h, tape, gap, crest, hollow


def fin(b, x, y, z):
    """The fin and the rudder: their ribs lie along the fuselage, and hardly stand (f904-ground-rear-wing-top.jpg)."""
    h, tape, crest, hollow = surface(x, y, -1.78, -3.2, FIN_RIB_PITCH, 0.0020, tape=0.032, riblets=False)
    gap = hinge(x, RUDDER_HINGE)
    h = h + 0.0010 * (band(x - (RUDDER_HINGE - 0.03), 0.01, 0.02) + band(x - (RUDDER_HINGE + 0.03), 0.01, 0.02))
    return h, tape, gap, 0.4 * crest, hollow


def fuselage(b, x, y, z, fields, deck):
    """The fuselage's sides and decking. Returns height, tape, gap (seams), metal (chipped fasteners), and the masks
    of its three coverings. `deck` is the decking, on charts of its own (charts.py)."""
    up = np.where(deck, z, y)                                        # across the sheet, on the sides and the decking
    top, bottom, half = interp(TOP, x), interp(BOTTOM, x), interp(HALF, x)
    t = np.clip((y - bottom) / np.maximum(top - bottom, 1e-3), 0.0, 1.0)
    side = y < top
    bay = x > BAY
    ply = (x > PLY) & ~bay
    cloth = x <= PLY
    h = np.zeros_like(x)
    tape = np.zeros_like(x)
    gap = np.zeros_like(x)
    metal = np.zeros_like(x)

    # --- the laced linen aft of the cockpit
    frames = np.min([np.abs(x - f) for f in FRAMES], axis=0)
    sag = 4 * t * (1 - t) * (1.0 - 0.55 * band(frames, 0.0, 0.11))
    fade = smoothstep(PLY, PLY - 0.15, x)
    h = h - np.where(cloth & side, CLOTH * 0.0032 * sag * fade, 0.0)
    # the uprights' own line, where the cloth touches
    h = h + np.where(cloth & side, CLOTH * 0.0005 * band(frames, 0.008, 0.012) * np.sin(np.pi * t) ** 0.5, 0.0)
    # the lacing under the upper longeron: two tapes' edges meeting, hooks either side, and the cord from hook to hook
    q = y - (top - 0.045)
    run = (x < PLY - 0.03) & (x > -2.62)
    strip = band(q, 0.034, 0.004) * run
    h = h + 0.0008 * strip - 0.0010 * band(q, 0.002, 0.002) * run
    hooks = np.maximum(dots(x, q - 0.010, 0.056, 0.0055), dots(x, q + 0.010, 0.056, 0.0055, 0.028)) * run
    h = h + 0.0022 * hooks
    zig = 0.010 * (np.abs(((x / 0.056) % 1.0) * 2 - 1) * 2 - 1)
    cord = band(q - zig, 0.0018, 0.002) * run
    h = h + 0.0012 * cord * (1 - hooks)
    tape = np.maximum(tape, strip)
    # the upright seam where the linen is laced to the plywood's, behind the cockpit
    q = x - (PLY - 0.03)
    run = side & (y > bottom + 0.02)
    strip = band(q, 0.03, 0.004) * run
    h = h + 0.0008 * strip - 0.0010 * band(q, 0.002, 0.002) * run
    hooks = np.maximum(dots(y, q - 0.010, 0.056, 0.0055), dots(y, q + 0.010, 0.056, 0.0055, 0.028)) * run
    h = h + 0.0022 * hooks
    tape = np.maximum(tape, strip)
    # the decking's stringers, aft of the headrest's fairing: the cloth lies flat from one to the next
    aft = (~side) & (x < DECK)
    f = np.abs(z) / np.maximum(half, 1e-3)
    d = np.min([np.abs(f - s) for s in (0.0, 0.42, 0.78)], axis=0) * half
    h = h - np.where(aft, CLOTH * 0.0016 * (1 - (1 - np.clip(d / 0.04, 0, 1)) ** 2), 0.0)

    # --- plywood under the linen: flat, pinned along the longerons and the uprights
    pins = np.zeros_like(x)
    for line in (top - 0.028, bottom + 0.028):
        pins = np.maximum(pins, dots(x, y - line, 0.05, 0.0045))
    for f in PINNED:
        pins = np.maximum(pins, dots(y, x - f, 0.05, 0.0045) * (y > bottom + 0.03) * (y < top - 0.03))
        h = h + np.where(ply & (side | deck), 0.0004 * band(x - f, 0.02, 0.004), 0.0)       # the tape over the panels' joint
        tape = np.maximum(tape, np.where(ply & (side | deck), 0.6 * band(x - f, 0.02, 0.004), 0.0))
    h = h + np.where(ply & side, 0.0009 * pins, 0.0)
    # the plywood is never quite flat between its frames
    h = h + np.where(ply, 0.0006 * fields['panel'](x, up, 0.25), 0.0)

    # --- the engine bay's sheet: a side panel either side of an upright seam, the lower cowl under a seam along the
    # engine's bearer, fasteners along every edge, and the sheet dished between them
    seams = np.zeros_like(x)
    studs = np.zeros_like(x)
    for f in (BAY + 0.012, 2.34, 2.895):
        seams = np.maximum(seams, band(x - f, 0.0025, 0.0025))
        for off in (-0.022, 0.022):
            studs = np.maximum(studs, dots(up, x - f - off, 0.075, 0.0055) * (deck | (y > bottom + 0.03) & (y < top - 0.02)))
    for line, pitch in ((bottom * 0 - 0.06, 0.075), (top - 0.018, 0.075)):
        seams = np.maximum(seams, band(y - line, 0.0025, 0.0025))
        studs = np.maximum(studs, dots(x, y - line + 0.022, pitch, 0.0055))
        studs = np.maximum(studs, dots(x, y - line - 0.022, pitch, 0.0055) * (line < 0.2))
    seams, studs = seams * (bay & (side | deck)), studs * (bay & (side | deck))
    h = h - 0.0022 * seams + 0.0020 * studs
    h = h + np.where(bay, 0.0011 * fields['panel'](x, up, 0.16), 0.0)
    gap = np.maximum(gap, seams)
    metal = studs * (fields['chips'](x, up, 0.03) > 0.25)
    return h, tape, gap, metal, cloth, ply, bay, dict(t=t, top=top, bottom=bottom, side=side, studs=studs, pins=pins,
                                                  hollow=np.where(cloth & side, sag * fade, 0.0))


def build(directory):
    b = ab.bake(directory, FILES, ('texture', 'texture_cowl'), SIZE)
    x, y, z = b.P[..., 0], b.P[..., 1], b.P[..., 2]
    rows = np.arange(SIZE)[:, None] + np.zeros((1, SIZE), int)
    fields = dict(panel=Field(1), chips=Field(2), streak=Field(3), cloud=Field(4), wear=Field(5), fine=Field(6, cell=0.002))

    deck = charts.within(charts.deck_rect(), 2) | charts.within(charts.aft_rect(), 2)
    edge = charts.within(charts.cut_rect(), 2)
    body = (b.part == BODY) & ((rows < 800) | deck)
    flat = np.abs(b.N[..., 1]) > np.abs(b.N[..., 2])
    wing = ((b.part >= 2) & (b.part <= 7)) | ((b.part == BODY) & (rows >= 800) & (x > 0.3) & flat & ~deck)
    wing &= ~edge                                                     # the cut-out's edge: plain, taped
    plane = ((b.part == TAIL) & flat) | (b.part == ELEVATOR)
    upright = ((b.part == TAIL) & ~flat) | (b.part == RUDDER)          # what is left is the fuselage's end: plain

    h = np.zeros((SIZE, SIZE), np.float32)
    tape = np.zeros_like(h)
    gap = np.zeros_like(h)
    metal = np.zeros_like(h)
    crest = np.zeros_like(h)
    hollow = np.zeros_like(h)
    for mask, draw in ((wing, lambda: wings(b, x, y, z, fields)), (plane, lambda: tailplane(b, x, y, z)),
                       (upright, lambda: fin(b, x, y, z))):
        hh, tt, gg, cc, oo = draw()
        hollow = np.where(mask, oo, hollow)
        h, tape, gap, crest = np.where(mask, hh, h), np.where(mask, tt, tape), np.where(mask, gg, gap), np.where(mask, cc, crest)
    hh, tt, gg, mm, cloth, ply, bay, F = fuselage(b, x, y, z, fields, deck)
    h, tape, gap, metal = np.where(body, hh, h), np.where(body, tt, tape), np.where(body, gg, gap), np.where(body, mm, 0.0)
    # the cut-out's edge: a tape doped along it, its two edges proud of the cloth
    h = np.where(edge, 0.0009 * band(y - charts.CUT_Y[0] - 0.02 - 0.03, 0.014, 0.004) + 0.0004 * fields['fine'](x + z, y, 0.03), h)
    cloth, ply, bay = cloth & body, ply & body, bay & body
    linen = b.inside & ~bay

    # the gaps are deep: a hinge's is open to the dark inside
    hinges = gap * ~body
    h = h - 0.012 * hinges
    sx, sy = ab.normals(h, b.su, b.sv, b.inside)

    # ---- the finish
    under = (b.N[..., 1] < -0.3) & (wing | plane)
    # along the airflow on the flying surfaces, along the fuselage on its sides: a = across, c = along
    a = np.where((body | upright) & ~deck, y, z)
    streak = fields['streak'](x, a, 0.05, stretch=6.0)              # drawn out along x
    cloud = fields['cloud'](x, a, 0.45)
    fine = fields['fine'](x, a, 0.012, octaves=2)
    wear = fields['wear'](x, a, 0.12)

    # Doped linen under PC10: a broad, soft sheen that the sun lays across a whole panel. Clear-doped linen underneath
    # shines more. The sheen is uneven as the dope was brushed: along the ribs on a wing, along the fuselage on its sides.
    # On the flying surfaces the ribs are the pattern, and the brush's own streaks are faint beside them.
    brushed = np.where(wing | plane, 0.12, 0.40)
    gloss = np.where(under, 50.0, 17.0) * np.exp(0.40 * cloud + brushed * streak + 0.12 * fine)
    refl = np.full_like(h, 0.040)
    # the tapes take more dope and stand proud, so they are rubbed smooth
    gloss = gloss * (1 + 0.8 * tape)
    # the sheen breaks up along a wing as the light moves: the cloth is rubbed smooth where it lies on a rib or a
    # longeron, and is dull where it hangs, with the dust
    hollow = np.where(body, F['hollow'], hollow)
    gloss = gloss * np.exp(0.5 - 1.1 * np.clip(hollow, 0, 1)) ** np.where(wing | plane | upright | body, 1.0, 0.0)
    # dust lies in the bays between the ribs
    gloss = gloss * (1 - 0.2 * (1 - tape) * (wing | plane) * ~under)
    # scuffs: short dull marks, where boots, hands, tools and grit have been
    scuffs = smoothstep(0.42, 0.7, fields['fine'](x * 0.35 + a * 0.12, a - x * 0.05, 0.006, stretch=5.0, octaves=2)) \
        * smoothstep(-0.1, 0.5, wear)

    # the lower wing's roots are walked on, the upper wing's cut-out and the cockpit's sides are handled
    walked = np.zeros_like(h)
    lowerwing = wing & (y < 0.6) & ~under
    walked = np.maximum(walked, np.where(lowerwing, (1 - smoothstep(0.55, 1.05, np.abs(z))) * smoothstep(0.2, 0.5, LOWER['lead'] - x), 0.0))
    walked = np.maximum(walked, np.where(wing & (y > 0.6), (1 - smoothstep(0.3, 0.7, np.abs(z))) * (1 - smoothstep(0.75, 1.1, x)), 0.0))
    walked = np.maximum(walked, np.where(body, band(np.hypot(x - 0.3, y - 0.42), 0.12, 0.3), 0.0))
    walked = walked * np.clip(0.55 + 0.9 * wear + 0.4 * fine, 0.0, 1.0)
    scuffs = scuffs * (0.35 + 0.65 * walked) * linen
    gloss = gloss * (1 - 0.55 * scuffs)
    gloss = gloss * (1 - 0.72 * walked)
    refl = refl * (1 - 0.3 * walked)

    # the leading edges are sanded by what the airscrew throws back
    chord = np.where(y > 0.6, (UPPER['lead'] - x) / 1.49, (LOWER['lead'] - x) / 1.485)
    sanded = np.where(wing, (1 - smoothstep(0.0, 0.09, chord)) * (0.6 + 0.4 * fine), 0.0)
    gloss = gloss * (1 - 0.45 * sanded)

    # the exhausts' soot, aft of each pipe's end, widening and thinning: matt and dark
    dx = EXHAUST[0] - x
    width = 0.07 + 0.10 * np.clip(dx, 0, 2)
    soot = np.where(body & (dx > -0.05), np.exp(-((y - EXHAUST[1] + 0.03 * np.clip(dx, 0, 2)) / width) ** 2)
                    * smoothstep(-0.05, 0.1, dx) * np.exp(-np.clip(dx, 0, 3) / 0.9), 0.0)
    soot = np.clip(soot * (0.75 + 0.5 * streak + 0.3 * cloud), 0.0, 1.0)
    gloss = gloss * (1 - 0.8 * soot)
    refl = refl * (1 - 0.45 * soot)

    # mud and dust thrown up by the wheels, under the lower wing's roots and the fuselage's belly edge
    spatter = np.where((wing & under & (y < 0.6)), (1 - smoothstep(0.5, 1.6, np.abs(z))) * np.clip(0.5 + 1.2 * wear, 0, 1), 0.0)
    gloss = gloss * (1 - 0.6 * spatter)
    refl = refl * (1 - 0.3 * spatter)

    # the plywood's linen is the smoothest cloth on the aircraft: it shines a little more, and its pins' heads are dull
    gloss = np.where(ply, gloss * 1.6 * (1 - 0.5 * F['pins'] * F['side']), gloss)

    # the engine bay: satin paint on sheet, rubbed by hands along its edges and fasteners, oil wept down from the seams
    oil = np.clip(fields['streak'](y, x, 0.04, stretch=5.0) * 1.4 + 0.2, 0, 1) * smoothstep(0.25, -0.3, y)
    satin = 95.0 * np.exp(0.35 * fields['cloud'](x, y, 0.2) + 0.22 * streak) * (1 + 0.6 * oil)
    satin = satin * (1 - 0.5 * np.clip(wear * 2.0, 0, 1) * band(np.minimum(np.abs(y - F['top']), np.abs(x - 2.34)), 0.03, 0.1))
    gloss = np.where(bay, satin, gloss)
    refl = np.where(bay, 0.045 + 0.01 * oil, refl)
    # a fastener's head, turned by a screwdriver every day, is down to its steel
    refl = np.where(bay, refl + (0.42 - refl) * metal, refl)
    gloss = np.where(bay, gloss * (1 + 0.5 * metal), gloss)

    # the gaps and seams reflect nothing
    dark = np.clip(gap, 0, 1)
    refl = refl * (1 - 0.9 * dark)
    gloss = gloss * (1 - 0.8 * dark)

    gloss = np.clip(gloss, 4.0, (1 + SPECULARITY) ** 4)
    alpha = ab.gloss_alpha(gloss, SPECULARITY)
    # past the charts' edges, what is nearest
    refl = ab.pad(np.where(b.inside, refl, 0.04), b.inside)
    alpha = ab.pad(np.where(b.inside, alpha, 0.4), b.inside)

    # ---- the shade that the diffuse maps take: the gaps, the seams, the soot, and a little dust in the bays
    shade = np.ones_like(h)
    shade = shade * (1 - 0.7 * np.clip(hinges, 0, 1))
    # the tapes' crests are rubbed a little paler, the bays hold a little dust, and a scuff is a pale mark
    # the tapes a little paler and the hollows a little darker, as dust and the sky's light leave them: with the sun
    # along the ribs no relief shows, and this is all that draws them
    shade = shade * (1 + 0.07 * tape * linen - 0.09 * np.clip(hollow, 0, 1) * (wing | plane | upright) * ~under
                     - 0.04 * np.clip(hollow, 0, 1) * body + 0.10 * scuffs)
    # along a rib's crest the paint is rubbed thin, here and there, by covers, sleeves and the wind's grit
    rubbed = crest * ~under * np.clip(0.45 + 1.1 * fields['wear'](x, a, 0.05, stretch=4.0), 0.0, 1.0)
    shade = shade * (1 + 0.22 * rubbed)
    shade = shade * (1 - 0.45 * np.clip(gap * body, 0, 1))
    shade = shade * (1 - 0.30 * soot)
    shade = shade * (1 - 0.10 * walked - 0.12 * spatter)
    hooks = body & cloth
    shade = shade * np.where(hooks, 1 - 0.25 * band(y - (F['top'] - 0.045), 0.002, 0.002), 1.0)
    shade = ab.pad(np.where(b.inside, shade, 1.0), b.inside, reach=3)
    # The fuselage's belly and the cowl's are drawn edge on: each takes the one row of texels along its chart's lower
    # edge, drawn out across it, and that row was half the sheet's ground. The edge takes the paint just inside it.
    sides = body & ~deck
    core = ndimage.binary_erosion(sides, iterations=4)
    # the belly's faces are drawn edge-on along their chart's lower edge, and from any distance they read the
    # smaller mipmaps there, which take in the sheet's bare ground beside the chart: the paint is carried out
    # across it, where no other chart lies
    rim = ndimage.binary_dilation(sides, iterations=4) & ~core
    rim |= ndimage.binary_dilation(sides, iterations=40) & ~b.inside
    return b, (sx, sy), refl, alpha, shade, ab.pad(linen, b.inside, reach=6), (core, rim)


def unweave(img):
    """The paint without the source's weave, which it drew 2 cm to the thread, and without its pencil lines: a median
    takes out what is a texel or two wide, and a bilateral filter smooths the cloth and keeps the markings' edges."""
    out = cv2.medianBlur(img, 5)
    return cv2.bilateralFilter(out, 9, 18, 4)


def digest(path):
    with open(path, 'rb') as f:
        return hashlib.sha1(f.read()).hexdigest()


MAT = """{
	diffusemap aircraft/raf-se5a/%s
	normalmap aircraft/raf-se5a/texture_norm
	specularmap aircraft/raf-se5a/texture_spec
	roughness 1
	specularity %s
}
"""


def main():
    directory = sys.argv[1] if len(sys.argv) > 1 else DIRECTORY
    b, (sx, sy), refl, alpha, shade, cloth, (core, rim) = build(directory)
    nearest = ndimage.distance_transform_edt(~core, return_indices=True)[1]
    ab.save_normals(ab.encode_normals(sx, sy), os.path.join(directory, 'texture_norm.jpg'))
    ab.save_specular(refl, alpha, os.path.join(directory, 'texture_spec.png'))

    stamp_path = os.path.join(directory, 'relief.json')
    stamp = json.load(open(stamp_path)) if os.path.exists(stamp_path) else {}
    for skin in SKINS:
        path = os.path.join(directory, skin + '.jpg')
        if stamp.get(skin) == digest(path):
            continue                                                 # shaded already
        img = np.asarray(Image.open(path).convert('RGB'))
        img = np.where(cloth[..., None], unweave(img), img)
        img = np.where(rim[..., None], img[nearest[0], nearest[1]], img).astype(np.float32)
        img = np.clip(img * shade[..., None], 0, 255).astype(np.uint8)
        Image.fromarray(img).save(path, quality=95, subsampling=0)
        stamp[skin] = digest(path)
    with open(stamp_path, 'w') as f:
        json.dump(stamp, f, indent=1, sort_keys=True)
        f.write('\n')

    # the linen and the cowl's panels wear the one sheet and its maps
    for skin in SKINS:
        for name in (skin, skin.replace('texture', 'texture_cowl')):
            with open(os.path.join(directory, name + '.mat'), 'w') as f:
                f.write(MAT % (skin, ('%g' % SPECULARITY)))
    old = os.path.join(directory, 'texture_cowl-a8898_spec.png')     # the cowl's own specular map, no longer read
    if os.path.exists(old):
        os.remove(old)


if __name__ == '__main__':
    main()
