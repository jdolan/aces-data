"""The Fokker Dr.I's skin as a built thing: its normal and specular maps drawn from where each texel lies on the aircraft.

    python3 -I -B scripts/aces/aircraft/fokker-dr1/relief.py [directory]

The skin's maps were ridges at the paint's own bands, which lay at no rib, and one grey finish. Here the structure is
placed in metres on the model (acskinbake.py), as the photographs show it (photos/fokker-dr1, looked at, nothing
copied), with the cloth's relief five times its true depth, as the S.E.5a's is (aircraft/raf-se5a/relief.py, whose
tools this uses):

- wings: a plywood leading edge back to the box spar, smooth, whose rear edge is cut in teeth, a point on each rib,
  and shows through the cloth as a step; behind it linen that sags between the ribs to a wire trailing edge, a tape and
  its stitches over each rib; an open gap at the ailerons' hinges and ends (omaka-545-streaks-side-trailing-edge.jpg,
  carlson-403-plan-view-wing-top-streaks.jpg);
- tailplane, elevators and rudder: linen over steel tube, flat but for the tubes, and the elevators' hinge;
- fuselage: linen drawn over the four longerons and the frames' uprights and cross tubes, laced under the belly;
  plywood behind the cockpit; aluminium panels and the cowling forward, with their fasteners and seams
  (carlson-403-streaks-side-struts-wheels.jpg, oktav-f1-103-side-guns-cowl.jpg);
- the axle's wing: plywood, pinned along its ribs.

From the model: the wings' chords, the ailerons' hinge and ends, the tail's outline, the fuselage's longerons, and the
ribs' stations, which are the cusps of its scalloped trailing edges (a rib every 0.28 to 0.31 m). Judged by eye: the
upper wing's ribs inboard of the ailerons (the model's trailing edge is straight there: the ailerons' pitch carried
in), the plywood's reach (0.27 of the chord, 0.34 at a tooth), the fuselage's frames, the tail's tubes (0.2 m), and
every fastener's pitch.

The wings' undersides share one piece of the picture, and the middle and lower wings' tops another (NOTES.md): a texel
there is drawn where the last of them lies, so a wing can wear its neighbour's ribs, a few centimetres off its own
scallops.

The specular map's rgb is the reflectance (doped linen, paint and varnish 0.04, less under dirt; aluminium where the
paint has gone from a fastener or an edge), its alpha the gloss: rubbed crests and tapes shine, hollows are dull.

The diffuse maps, the liveries' too, take a paler tape, a darker hollow, the gaps and the seams, lightly; their
colours and markings stay. The script is the last painter in rebuild.sh; run again it changes nothing, as a stamp
(relief.json) says which diffuse maps are done.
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

_spec = importlib.util.spec_from_file_location('se5a_relief', os.path.join(HERE, '..', 'raf-se5a', 'relief.py'))
se5a = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(se5a)
Field, dots, hinge, digest, interp, CLOTH = se5a.Field, se5a.dots, se5a.hinge, se5a.digest, se5a.interp, se5a.CLOTH

ROOT = os.path.join(HERE, '..', '..', '..', '..')
DIRECTORY = os.path.join(ROOT, 'target', 'aces', 'models', 'aircraft', 'fokker-dr1')
SIZE = 2048
FILES = ['fokker-dr1.obj', 'tail.obj', 'wing-left.obj', 'wing-right.obj', 'aileron-left.obj', 'aileron-right.obj',
         'elevator.obj', 'rudder.obj', 'wheels.obj', 'propeller.obj']
BODY, TAIL, WING_L, WING_R, AIL_L, AIL_R, ELEVATOR, RUDDER, WHEELS, PROPELLER = range(10)
# dr1.mat wears the factory finish; dr1.jpg is the liveries' source, which no material wears
SKINS = ['dr1-factory', 'dr1-jacobs', 'dr1-jasta18', 'dr1-jasta26', 'dr1-lothar', 'dr1-richthofen', 'dr1-voss']
MATERIALS = {'dr1': 'dr1-factory'}
MATERIALS.update({s: s for s in SKINS[1:]})

# One specularity for all that shares the specular map: the sharpest highlight, bare aluminium, is (1 + 2.75)^4 = 198.
SPECULARITY = 2.75

# The structure, in the model's metres: x forward, y up, z along the span.
# Each wing's leading and trailing edge; the wings are told apart by their height.
UPPER, MIDDLE, LOWER = (2.345, 1.386), (2.214, 1.258), (1.862, 0.890)
AILERON_HINGE, AILERON_ROOT, AILERON_TRAIL = 1.575, 1.084, 1.21
# The ribs, from the cusps of the model's trailing edges. The upper wing's inboard of 1.41 are the same pitch, by eye.
UPPER_RIBS = [s * r for r in (0.19, 0.495, 0.80, 1.105, 1.41, 1.72, 2.01, 2.32, 2.62, 2.94, 3.28) for s in (-1, 1)]
LOWER_RIBS = [-2.98, -2.698, -2.421, -2.165, -1.884, -1.577, -1.296, -0.985, -0.708, -0.431, -0.154,
              0.085, 0.358, 0.635, 0.942, 1.211, 1.488, 1.803, 2.088, 2.403, 2.693, 2.98]
PLY, TOOTH = 0.27, 0.07                 # the plywood's reach from the leading edge, of the chord, and its teeth's
TAIL_PITCH = 0.2
ELEVATOR_HINGE, RUDDER_POST = -2.04, -2.19
HORN = 1.095                            # the elevators' horns lie outboard of this, beside the tailplane's tips
COWL = 2.43                             # the cowling's rear edge
PANEL_TOP, PANEL_BOTTOM = 2.05, 1.72    # the side panels' rear edge, at the upper and the lower longeron
COCKPIT = (0.62, 1.53)                  # the cockpit's opening, along the fuselage
DECKING = 0.0                           # plywood decking from the cockpit back to here
TOP = ((-2.2, 0.27), (-1.7, 0.30), (-1.13, 0.36), (-0.28, 0.39), (0.55, 0.42), (1.09, 0.43), (2.16, 0.39), (2.8, 0.39))
BOTTOM = ((-2.2, -0.02), (-1.98, -0.05), (-1.41, -0.15), (-0.85, -0.25), (-0.28, -0.35), (0.28, -0.45), (0.82, -0.49),
          (1.36, -0.46), (1.9, -0.41), (2.16, -0.33), (2.8, -0.30))
HALF = ((-2.2, 0.02), (-1.6, 0.12), (-0.8, 0.22), (0.0, 0.33), (0.8, 0.40), (1.6, 0.43), (2.4, 0.45))
FRAMES = (0.55, 0.10, -0.35, -0.80, -1.22, -1.62, -1.98)       # the uprights and cross tubes aft of the cockpit, by eye
# The picture's pieces that no structure lies under: the cockpit's dials, each a few centimetres drawn very large.
DIAL = 0.001                            # metres a texel, under which a piece is a dial


def nearest(z, stations):
    """The distance from z to the nearest of `stations`, and the width of the bay that z lies in."""
    st = np.sort(np.asarray(stations, np.float32))
    i = np.searchsorted(st, z)
    lo, hi = st[np.clip(i - 1, 0, len(st) - 1)], st[np.clip(i, 0, len(st) - 1)]
    d = np.minimum(np.abs(z - lo), np.abs(hi - z))
    bay = np.where((i > 0) & (i < len(st)), hi - lo, 0.3)
    return d, np.maximum(bay, 0.1)


def cloth(d, bay, along, amount, depth, tape=0.038):
    """Linen over ribs: its height, its tapes, the crests' rubbed line and how far each texel hangs (0 to 1). `d` is
    the distance to the nearest rib, `bay` that bay's width, `along` the place along the rib, for its stitches, and
    `amount` how much of the sag there is: none on plywood or at a tube."""
    t = d / (bay / 2)
    t = np.sqrt(t * t + 0.18 ** 2) - 0.18                            # the cloth turns over the cap, not an edge
    sag = (1 - (1 - np.clip(t, 0, 1)) ** 2) * amount
    h = -CLOTH * depth * sag
    h = h + 0.10 * CLOTH * depth * np.exp(-(d / 0.018) ** 2) * amount
    tapes = band(d, tape / 2, 0.007) * smoothstep(0.0, 0.3, amount)
    h = h + 0.0016 * tapes
    knots = dots(along, d, 0.075, 0.008) * band(d, 0.006, 0.004) * smoothstep(0.2, 0.6, amount)
    h = h + 0.0006 * knots
    crest = band(d, 0.003, 0.004) * smoothstep(0.2, 0.6, amount)
    return h, tapes, crest, sag


def wings(b, x, y, z):
    """The three wings and the ailerons: height, tape, gap, crest, hollow, and where the plywood lies."""
    upper, lower = y > 1.0, y < 0.1
    lead = np.where(upper, UPPER[0], np.where(lower, LOWER[0], MIDDLE[0]))
    trail = np.where(upper, UPPER[1], np.where(lower, LOWER[1], MIDDLE[1]))
    c = (lead - x) / (lead - trail)                                  # 0 at the leading edge, 1 at the trailing
    du, bu = nearest(z, UPPER_RIBS)
    dl, bl = nearest(z, LOWER_RIBS)
    d, bay = np.where(upper, du, dl), np.where(upper, bu, bl)
    aileron = (b.part == AIL_L) | (b.part == AIL_R)
    t = np.clip(d / (bay / 2), 0, 1)
    edge = PLY + TOOTH * (1 - t)                                     # the plywood's rear edge: a tooth on each rib
    ply = smoothstep(edge + 0.012, edge - 0.012, c) * ~aileron
    amount = smoothstep(edge, edge + 0.16, c) * (0.8 + 0.5 * smoothstep(0.75, 1.0, c))
    # the plywood is thin, and dished between its nose ribs under the taped cloth: less than the linen, but it shows
    amount = np.maximum(amount, 0.65 * smoothstep(0.03, 0.12, c))
    # an aileron is linen over a tube frame: taut at its own leading tube and at its trailing one
    ca = (AILERON_HINGE - x) / (AILERON_HINGE - AILERON_TRAIL)
    amount = np.where(aileron, smoothstep(0.0, 0.25, ca) * smoothstep(1.0, 0.85, ca), amount)
    h, tape, crest, hollow = cloth(d, bay, x, amount, 0.0095)
    # the plywood stands proud of the cloth behind it by its own thickness
    h = h + 0.0040 * ply
    # the tape round the leading edge
    strip = band(c - 0.03, 0.012, 0.006) * ~aileron
    h = h + 0.0005 * strip
    tape = np.maximum(tape, 0.7 * strip)
    # the ailerons' hinge, open, and their inboard ends; the tube either side of the hinge
    span = np.abs(z)
    outboard = upper & (span > AILERON_ROOT - 0.004)
    gap = np.maximum(hinge(x, AILERON_HINGE) * outboard,
                     band(span - AILERON_ROOT, 0.004, 0.004) * upper * (x < AILERON_HINGE + 0.004))
    roll = band(x - (AILERON_HINGE - 0.03), 0.012, 0.025) + band(x - (AILERON_HINGE + 0.035), 0.012, 0.025)
    h = h + 0.0012 * roll * outboard
    return h, tape, gap, crest, hollow, ply


def tailplane(b, x, y, z):
    """The tailplane and the elevators: linen over tubes, ribs every 0.2 m, taut at the leading and trailing tubes."""
    span = np.abs(z)
    d = np.abs((span + TAIL_PITCH / 2) % TAIL_PITCH - TAIL_PITCH / 2)
    elevator = b.part == ELEVATOR
    lead = -0.8 - (np.clip(span, 0.27, 1.10) - 0.27) / 0.92          # the tailplane's swept leading tube
    amount = smoothstep(0.0, 0.10, lead - x) * smoothstep(0.0, 0.06, x - ELEVATOR_HINGE)
    horn = elevator & (x > ELEVATOR_HINGE)
    amount = np.where(elevator, smoothstep(0.0, 0.06, ELEVATOR_HINGE - x) * smoothstep(-2.44, -2.36, x), amount)
    amount = np.where(horn, smoothstep(-1.72, -1.80, x) * smoothstep(0.0, 0.05, span - HORN), amount)
    h, tape, crest, hollow = cloth(d, TAIL_PITCH, x, amount, 0.0062, tape=0.032)
    gap = np.maximum(hinge(x, ELEVATOR_HINGE) * (span < HORN + 0.004),
                     band(span - HORN, 0.004, 0.004) * (x > ELEVATOR_HINGE - 0.004))
    h = h + 0.0010 * (band(x - (ELEVATOR_HINGE - 0.03), 0.01, 0.02) + band(x - (ELEVATOR_HINGE + 0.03), 0.01, 0.02))
    return h, tape, gap, crest, hollow


def rudder(b, x, y, z, rim):
    """The comma rudder: linen over a tube rim and a few tubes across it, its post a ridge. `rim` is each texel's
    distance from its piece's edge, in metres."""
    pitch = 0.30
    d = np.abs((y - 0.13 + pitch / 2) % pitch - pitch / 2)
    amount = smoothstep(0.0, 0.07, rim) * smoothstep(0.0, 0.05, np.abs(x - RUDDER_POST))
    h, tape, crest, hollow = cloth(d, pitch, x, amount, 0.0016, tape=0.024)
    h = h + 0.0012 * band(x - RUDDER_POST, 0.012, 0.02)
    return h, 0.5 * tape, np.zeros_like(h), 0.2 * crest, 0.4 * hollow


def fuselage(b, x, y, z, fields):
    """The fuselage: height, tape, gap (seams), bare metal at fasteners, how far the cloth hangs, and its coverings."""
    top, bottom, half = interp(TOP, x), interp(BOTTOM, x), interp(HALF, x)
    n = b.N
    # by the place, not the facing alone: the decking's and the fairings' faces slant every way
    deck = (y > top - 0.012) & (n[..., 1] > 0.2)
    belly = (y < bottom + 0.012) & (n[..., 1] < -0.2)
    side = ~deck & ~belly
    t = np.clip((y - bottom) / np.maximum(top - bottom, 1e-3), 0.0, 1.0)
    cowl = x > COWL
    # aluminium behind the cowling: each side's panel, back to a line that slants aft and down, and the guns' deck
    rear = PANEL_BOTTOM + (PANEL_TOP - PANEL_BOTTOM) * t
    panel = ~cowl & ((side & (x > rear)) | (deck & (x > COCKPIT[1])) | (belly & (x > PANEL_BOTTOM)))
    ply = ~cowl & ~panel & deck & (x > DECKING)                      # the decking about the cockpit and behind it
    linen = ~cowl & ~panel & ~ply
    h = np.zeros_like(x)
    tape = np.zeros_like(x)

    # --- linen over the tubes: it hangs between the longerons and between the frames
    frames = np.min([np.abs(x - f) for f in FRAMES], axis=0)
    across = np.where(side, 4 * t * (1 - t), 1 - np.clip(np.abs(z) / np.maximum(half, 1e-3), 0, 1) ** 2)
    # taut cloth: it drops off a tube within a hand's breadth and lies nearly flat between, so each tube shows as a ridge
    sag = np.clip(across, 0, 1) ** 0.6 * smoothstep(0.0, 0.13, frames) ** 0.8
    fade = np.where(side, smoothstep(rear, rear - 0.15, x), np.where(deck, smoothstep(DECKING, DECKING - 0.15, x),
                                                                 smoothstep(PANEL_BOTTOM, PANEL_BOTTOM - 0.15, x)))
    fade = fade * smoothstep(-2.18, -2.05, x)
    hollow = np.where(linen, sag * fade, 0.0)
    h = h - CLOTH * 0.0036 * hollow
    tape = np.maximum(tape, np.where(linen, band(frames, 0.012, 0.006) * fade, 0.0))
    # a frame's own line, where the cloth touches its tube
    h = h + np.where(linen, CLOTH * 0.0007 * band(frames, 0.008, 0.012) * fade * np.sqrt(np.clip(across, 0, 1)), 0.0)
    # the lacing under the belly, along the middle: two hems meeting, hooks either side, and the cord from hook to hook
    run = belly & linen & (x > -2.0)
    q = z
    strip = band(q, 0.034, 0.004) * run
    h = h + 0.0008 * strip - 0.0010 * band(q, 0.002, 0.002) * run
    hooks = np.maximum(dots(x, q - 0.010, 0.056, 0.0055), dots(x, q + 0.010, 0.056, 0.0055, 0.028)) * run
    h = h + 0.0022 * hooks
    zig = 0.010 * (np.abs(((x / 0.056) % 1.0) * 2 - 1) * 2 - 1)
    cord = band(q - zig, 0.0018, 0.002) * run
    h = h + 0.0012 * cord * (1 - hooks)
    tape = np.maximum(tape, strip)
    # the decking's plywood: never quite flat, and pinned along its rear edge
    h = h + np.where(ply, 0.0006 * fields['panel'](x, z, 0.25), 0.0)
    pins = dots(z, x - (DECKING + 0.02), 0.05, 0.0045) * ply
    h = h + 0.0009 * pins

    # --- the aluminium: the panels' edges are seams, with fasteners along them, and the sheet is dished between
    seams = np.zeros_like(x)
    studs = np.zeros_like(x)
    for f in (COWL + 0.006, ):
        seams = np.maximum(seams, band(x - f, 0.0025, 0.0025))
        for off in (-0.022, 0.022):
            studs = np.maximum(studs, dots(np.where(side, y, z), x - f - off, 0.07, 0.0055))
    slant = (x - rear) * side
    seams = np.maximum(seams, band(slant, 0.0025, 0.0025) * side)
    studs = np.maximum(studs, dots(y, slant - 0.022, 0.07, 0.0055) * side)
    for line in (top - 0.02, bottom + 0.02):
        studs = np.maximum(studs, dots(x, y - line, 0.07, 0.0055) * side * panel)
    # the guns' deck: a seam along the middle and one across, ahead of the cockpit
    seams = np.maximum(seams, (band(z, 0.0025, 0.0025) + band(x - (COCKPIT[1] + 0.25), 0.0025, 0.0025)) * deck * panel)
    studs = np.maximum(studs, dots(x, np.abs(z) - 0.022, 0.07, 0.0055) * deck * panel)
    metal_sheet = panel | cowl
    seams, studs = seams * metal_sheet, studs * metal_sheet
    # the cowling's own: a row of rivets behind its front lip, and its halves' joint along each side
    ring = np.hypot(y - 0.09, z)
    studs = np.maximum(studs, dots(np.arctan2(z, y - 0.09) * 0.45, x - 2.70, 0.06, 0.005) * cowl * (ring > 0.3))
    h = h - 0.0022 * seams + 0.0020 * studs
    h = h + np.where(metal_sheet, 0.0010 * fields['panel'](x, np.where(side, y, z), 0.16), 0.0)
    bare = studs * (fields['chips'](x, y, 0.03) > 0.1)
    return h, tape, seams, bare, hollow, dict(cowl=cowl, panel=panel, ply=ply, linen=linen, side=side, deck=deck,
                                              belly=belly, top=top, pins=pins, studs=studs, lace=strip)


def axle(b, x, y, z, fields):
    """The axle's wing: plywood over five ribs, pinned along each, and never quite flat."""
    d = np.abs((np.abs(z) + 0.15) % 0.30 - 0.15)
    pins = dots(x, d, 0.05, 0.0045)
    h = 0.0006 * pins + 0.0007 * fields['panel'](x, z, 0.2) + 0.0003 * band(d, 0.018, 0.006)
    return h, 0.5 * band(d, 0.018, 0.006), pins


def build(directory):
    b = ab.bake(directory, FILES, ('dr1', ), SIZE)
    x, y, z = b.P[..., 0], b.P[..., 1], b.P[..., 2]
    rows = np.arange(SIZE)[:, None] + np.zeros((1, SIZE), int)
    cols = np.arange(SIZE)[None, :] + np.zeros((SIZE, 1), int)
    fields = dict(panel=Field(11), chips=Field(12), streak=Field(13), cloud=Field(14), wear=Field(15),
                  fine=Field(16, cell=0.002))
    up = np.abs(b.N[..., 1]) > 0.5

    # what each texel is
    dial = b.inside & (np.minimum(b.su, b.sv) < DIAL)
    real = b.inside & ~dial
    propeller = real & (b.part == PROPELLER)
    wheel = real & (b.part == WHEELS)
    rud = real & (b.part == RUDDER)
    wing = real & (cols >= 1267) & (rows < 1460) & np.isin(b.part, (BODY, WING_L, WING_R, AIL_L, AIL_R))
    rest = real & ~wing & np.isin(b.part, (BODY, TAIL, WING_L, WING_R, ELEVATOR))
    strut = rest & (((b.part == WING_L) | (b.part == WING_R)) | ((y < -0.55) & ~((y < -1.0) & up)))
    axlewing = rest & ~strut & (y < -1.0)
    half = interp(HALF, x)
    plane = rest & ~strut & ((b.part == ELEVATOR) | ((b.part == TAIL) & up & (np.abs(z) > half + 0.015) & (x < -0.7)))
    body = rest & ~strut & ~axlewing & ~plane

    h = np.zeros((SIZE, SIZE), np.float32)
    tape, gap, crest, hollow, ply = (np.zeros_like(h) for _ in range(5))
    rim = ndimage.distance_transform_edt(rud) * np.where(rud, b.su, 0.0)

    def place(mask, hh, tt, gg, cc, oo):
        nonlocal h, tape, gap, crest, hollow
        h, tape, gap = np.where(mask, hh, h), np.where(mask, tt, tape), np.where(mask, gg, gap)
        crest, hollow = np.where(mask, cc, crest), np.where(mask, oo, hollow)

    hh, tt, gg, cc, oo, pp = wings(b, x, y, z)
    place(wing, hh, tt, gg, cc, oo)
    ply = np.where(wing, pp, 0.0)
    place(plane, *tailplane(b, x, y, z))
    place(rud, *rudder(b, x, y, z, rim))
    hh, tt, seams, bare, oo, F = fuselage(b, x, y, z, fields)
    place(body, hh, tt, 0.0, 0.0, oo)
    seams, bare = seams * body, bare * body
    ha, ta, pins = axle(b, x, y, z, fields)
    place(axlewing, ha, ta, 0.0, 0.0, 0.0)
    cowl, panel = F['cowl'] & body, F['panel'] & body
    metal = cowl | panel
    boards = (F['ply'] & body) | axlewing                            # plywood, bare of cloth or under it
    fabric = wing | plane | rud | (body & F['linen'])

    hinges = np.clip(gap, 0, 1)
    h = h - 0.012 * hinges
    sx, sy = ab.normals(h, b.su, b.sv, b.inside)
    # where two wings' texels meet in one chart, or an edge's own faces, the height steps by no part's shape: flat there
    level = np.where(b.inside, y, 0.0)
    torn = (ndimage.maximum_filter(level, 5) - ndimage.minimum_filter(level, 5) > 0.15) | (np.abs(b.N[..., 1]) < 0.5)
    torn = (wing | plane) & ndimage.binary_dilation(torn, iterations=2)
    torn &= ~ndimage.binary_dilation(hinges > 0.05, iterations=5)      # but a hinge's gap keeps its walls
    sx, sy = np.where(torn, 0.0, sx), np.where(torn, 0.0, sy)
    # past a piece's edge its slopes for a few texels, for the smaller mipmaps, and flat beyond
    sx, sy = (ab.pad(np.where(b.inside, v, 0.0), b.inside, reach=6) for v in (sx, sy))

    # ---- the finish
    under = (b.N[..., 1] < -0.3) & (wing | plane | axlewing)
    a = np.where(body | rud, y, z)
    streak = fields['streak'](x, a, 0.05, stretch=6.0)
    cloud = fields['cloud'](x, a, 0.45)
    fine = fields['fine'](x, a, 0.012, octaves=2)
    wear = fields['wear'](x, a, 0.12)

    # Doped linen: a broad, soft sheen; the pale blue underneath is smoother. The dope was brushed, slanting across
    # the wings and upright on the fuselage, and its sheen is uneven as its colour is.
    brushed = np.where(wing | plane, 0.12, 0.35)
    gloss = np.where(under, 45.0, 17.0) * np.exp(0.40 * cloud + brushed * streak + 0.12 * fine)
    refl = np.full_like(h, 0.040)
    gloss = gloss * (1 + 0.8 * tape)
    # rubbed smooth where the cloth lies on a rib, a tube or the plywood, dull where it hangs, with the dust
    gloss = gloss * np.where(fabric, np.exp(0.5 - 1.1 * np.clip(hollow, 0, 1)), 1.0)
    gloss = gloss * (1 + 0.5 * ply)
    scuffs = smoothstep(0.42, 0.7, fields['fine'](x * 0.35 + a * 0.12, a - x * 0.05, 0.006, stretch=5.0, octaves=2)) \
        * smoothstep(-0.1, 0.5, wear)

    # the lower wing's roots are stepped on, the cockpit's sides and the upper wing's middle are handled
    walked = np.zeros_like(h)
    tops = wing & ~under
    walked = np.maximum(walked, np.where(tops & (y < 0.1), 1 - smoothstep(0.5, 1.0, np.abs(z)), 0.0))
    walked = np.maximum(walked, np.where(tops & (y > 1.0), (1 - smoothstep(0.2, 0.6, np.abs(z))) * smoothstep(0.5, 0.9, (UPPER[0] - x)), 0.0))
    walked = np.maximum(walked, np.where(body, band(np.hypot(x - 1.0, y - 0.42), 0.15, 0.3), 0.0))
    walked = walked * np.clip(0.55 + 0.9 * wear + 0.4 * fine, 0.0, 1.0)
    scuffs = scuffs * (0.35 + 0.65 * walked) * (fabric | boards)
    gloss = gloss * (1 - 0.55 * scuffs) * (1 - 0.7 * walked)
    refl = refl * (1 - 0.3 * walked)

    # a rotary throws its castor oil back: down the fuselage's sides and belly and under the lower wing's roots, a wet
    # film that dust then dulls
    oiled = np.where(body, smoothstep(-0.6, 2.2, x) * smoothstep(0.35, -0.35, y), 0.0)
    oiled = np.maximum(oiled, np.where(wing & under & (y < 0.1), 1 - smoothstep(0.4, 1.3, np.abs(z)), 0.0))
    oiled = np.maximum(oiled, np.where(axlewing, 0.6, 0.0))
    oiled = oiled * np.clip(0.5 + 0.9 * fields['streak'](y, x, 0.05, stretch=5.0) + 0.5 * cloud, 0, 1)
    gloss = gloss * (1 + 1.6 * oiled)
    refl = refl * (1 + 0.15 * oiled)

    # plywood, varnished or under taut doped linen: smooth
    gloss = np.where(boards, gloss * 1.6 * (1 - 0.5 * np.where(axlewing, pins, F['pins'])), gloss)

    # the aluminium's paint: satin, rubbed by hands along its edges; at a fastener's head and along a seam's edge the
    # paint is gone, and the aluminium shows, greyed
    satin = 80.0 * np.exp(0.35 * fields['cloud'](x, y, 0.2) + 0.22 * streak) * (1 + 0.8 * oiled)
    gloss = np.where(metal, satin, gloss)
    refl = np.where(metal, 0.045, refl)
    chipped = np.clip(bare + 0.8 * band(seams, 0.5, 0.5) * (fields['chips'](x, y, 0.02) > 0.35), 0, 1) * metal
    refl = refl + (0.6 - refl) * chipped
    gloss = gloss * (1 + 0.6 * chipped)

    # the struts, the legs and the wheels' covers: paint, plainly; the propeller's varnish
    plain = strut | wheel
    gloss = np.where(plain, 40.0 * np.exp(0.3 * fields['cloud'](x, y, 0.2)), gloss)
    gloss = np.where(propeller, 140.0 * np.exp(0.25 * fields['cloud'](y, z, 0.15)), gloss)
    # a dial's face under its glass
    gloss = np.where(dial, 90.0, gloss)

    dark = np.clip(np.maximum(hinges, seams), 0, 1)
    refl = refl * (1 - 0.9 * dark)
    gloss = gloss * (1 - 0.8 * dark)
    gloss = np.clip(gloss, 4.0, (1 + SPECULARITY) ** 4)
    alpha = ab.gloss_alpha(gloss, SPECULARITY)
    refl = ab.pad(np.where(b.inside, refl, 0.04), b.inside)
    alpha = ab.pad(np.where(b.inside, alpha, 0.4), b.inside)

    # ---- the shade that the diffuse maps take, lightly: gaps and seams, paler tapes, darker hollows, rubbed crests
    shade = np.ones_like(h)
    shade = shade * (1 - 0.7 * hinges)
    tops = fabric & ~under
    shade = shade * (1 + 0.08 * tape * fabric - 0.12 * np.clip(hollow, 0, 1) * tops * ~body
                     - 0.10 * np.clip(hollow, 0, 1) * body + 0.08 * scuffs)
    rubbed = crest * ~under * np.clip(0.45 + 1.1 * fields['wear'](x, a, 0.05, stretch=4.0), 0.0, 1.0)
    shade = shade * (1 + 0.24 * rubbed)
    # the plywood's edge under the cloth: a thin shadow behind the step, a rubbed line along it
    stepped = np.clip(np.abs(ndimage.sobel(ply, 0)) + np.abs(ndimage.sobel(ply, 1)), 0, 1) * wing * ~under
    shade = shade * (1 + 0.06 * stepped * (ply > 0.5) - 0.08 * stepped * (ply <= 0.5))
    shade = shade * (1 - 0.45 * seams) * (1 - 0.08 * walked) * (1 - 0.10 * oiled * ~metal)
    shade = shade * np.where(body, 1 - 0.25 * band(z, 0.002, 0.002) * (F['lace'] > 0), 1.0)
    shade = np.where(dial | propeller, 1.0, shade)
    shade = ab.pad(np.where(b.inside, shade, 1.0), b.inside, reach=3)
    return b, (sx, sy), refl, alpha, shade, ab.pad(fabric, b.inside, reach=4)


def crosses(directory, fields):
    """The wings' crosses lie on quads of their own (dr1trans), a hair above the cloth, and hid its ribs under a flat
    patch: they take the relief, the gloss and the shade of the wing under them."""
    size = 1024
    b = ab.bake(directory, FILES, ('dr1trans', ), size)
    x, y, z = b.P[..., 0], b.P[..., 1], b.P[..., 2]
    real = b.inside & (np.minimum(b.su, b.sv) >= DIAL)
    h, tape, gap, crest, hollow, ply = wings(b, x, y, z)
    h, tape, crest, hollow, ply = (np.where(real, v, 0.0) for v in (h, tape, crest, hollow, ply))
    sx, sy = ab.normals(h, b.su, b.sv, b.inside)
    under = b.N[..., 1] < 0
    gloss = np.where(under, 40.0, 8.0) * np.exp(0.40 * fields['cloud'](x, z, 0.45) + 0.12 * fields['fine'](x, z, 0.012, octaves=2))
    gloss = gloss * (1 + 0.8 * tape) * np.exp(0.5 - 1.1 * np.clip(hollow, 0, 1)) * (1 + 0.2 * ply)
    alpha = ab.gloss_alpha(np.clip(gloss, 4.0, (1 + SPECULARITY) ** 4), SPECULARITY)
    shade = (1 + 0.06 * tape - 0.10 * np.clip(hollow, 0, 1) * ~under) * (1 + 0.08 * crest * ~under)
    shade = ab.pad(np.where(real, shade, 1.0), b.inside, reach=3)
    ab.save_normals(ab.encode_normals(sx, sy), os.path.join(directory, 'dr1trans_norm.jpg'))
    ab.save_specular(ab.pad(np.full_like(h, 0.04), b.inside), ab.pad(np.where(b.inside, alpha, 0.4), b.inside),
                     os.path.join(directory, 'dr1trans_spec.png'))
    old = os.path.join(directory, 'dr1trans_spec.jpg')               # one grey, which the .png now stands before
    if os.path.exists(old):
        os.remove(old)
    with open(os.path.join(directory, 'dr1trans.mat'), 'w') as f:
        f.write(TRANS % SPECULARITY)
    return shade


def unweave(img):
    """The paint without the source's weave, a texel to the thread, which the liveries keep from the model's own
    picture: a bilateral filter smooths the cloth and keeps the strokes' and the markings' edges."""
    return cv2.bilateralFilter(img, 7, 14, 3)


MAT = """{
	diffusemap aircraft/fokker-dr1/%s
	normalmap aircraft/fokker-dr1/dr1_norm
	specularmap aircraft/fokker-dr1/dr1_spec
	roughness 1
	specularity %g
}
"""


TRANS = """{
	diffusemap aircraft/fokker-dr1/dr1trans
	normalmap aircraft/fokker-dr1/dr1trans_norm
	specularmap aircraft/fokker-dr1/dr1trans_spec
	roughness 1
	specularity %g
	surface "alpha_test"
	alpha_test 0.5
}
"""


def main():
    directory = sys.argv[1] if len(sys.argv) > 1 else DIRECTORY
    b, (sx, sy), refl, alpha, shade, fabric = build(directory)
    fields = dict(cloud=Field(14), fine=Field(16, cell=0.002))
    cross_shade = crosses(directory, fields)
    ab.save_normals(ab.encode_normals(sx, sy), os.path.join(directory, 'dr1_norm.jpg'))
    ab.save_specular(refl, alpha, os.path.join(directory, 'dr1_spec.png'))

    stamp_path = os.path.join(directory, 'relief.json')
    stamp = json.load(open(stamp_path)) if os.path.exists(stamp_path) else {}
    for skin in SKINS:
        path = os.path.join(directory, skin + '.jpg')
        if stamp.get(skin) == digest(path):
            continue                                                 # shaded already
        img = np.asarray(Image.open(path).convert('RGB'))
        img = np.where(fabric[..., None], unweave(img), img).astype(np.float32)
        img = np.clip(img * shade[..., None], 0, 255).astype(np.uint8)
        Image.fromarray(img).save(path, quality=95, subsampling=0)
        stamp[skin] = digest(path)
    path = os.path.join(directory, 'dr1trans.png')
    if stamp.get('dr1trans') != digest(path):
        img = np.asarray(Image.open(path).convert('RGBA')).astype(np.float32)
        img[..., :3] = np.clip(img[..., :3] * cross_shade[..., None], 0, 255)
        Image.fromarray(img.astype(np.uint8)).save(path)
        stamp['dr1trans'] = digest(path)
    with open(stamp_path, 'w') as f:
        json.dump(stamp, f, indent=1, sort_keys=True)
        f.write('\n')
    for material, skin in MATERIALS.items():
        with open(os.path.join(directory, material + '.mat'), 'w') as f:
            f.write(MAT % (skin, SPECULARITY))


if __name__ == '__main__':
    main()
