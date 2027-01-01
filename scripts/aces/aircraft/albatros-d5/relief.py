"""The Albatros D.Va as a built thing: the normal and specular maps of its plywood shell, its tail and its wings,
drawn from where each texel lies on the aircraft.

    python3 -I -B scripts/aces/aircraft/albatros-d5/relief.py [directory]

The fuselage's normal map was next to flat, and its specular map one dull grey for varnish, paint and cloth alike; the
wings' maps were an even comb of ridges 0.34 m apart, which lay at no rib of the model. Here the structure is placed
in metres on the model (acskinbake.py), as the photographs show it (photos/albatros-d5, looked at, nothing copied),
with the tools of aircraft/albatros.py, which says what an Albatros is built of:

- fuselage and fin: a shell of plywood panels, pinned round each former and along three longerons a side, two rows
  of pins and a fine dark joint where panels meet, each panel straight from former to former, so that the varnish's
  highlight breaks at every former; varnished, and so the sharpest shine on the aircraft, with the grain in it
  (Albatros-D-Va-replica-ZK-TGY-20640168676.jpg, Albatros-D-Va-10437095424.jpg);
- the nose's metal panels: laid over the wood's edge, a row of fasteners inside the edge, in grey-green paint, which
  shines less than the varnish (Nose-of-the-Albatross-DVa-at-the-Australian-War-Memorial-July-2015.jpg);
- tailplane: plywood, pinned along its ribs and its edge; elevator and rudder: clear-doped linen over steel tube,
  sagging between the ribs, with an open gap at each hinge;
- wings: printed linen that sags between the ribs to a wire trailing edge, a tape over each rib, the ailerons' hinge
  and ends open; underneath the same, and the spars on which the cloth lies (Albatros-D-Va-Ansicht-von-unten.jpg);
- spinner, undercarriage legs and axle fairing: paint, smooth.

From the model: the hull's outline, the wings' leading and trailing edges at every station, the ailerons' hinge, the
tail's pieces, and the ribs, which are the cusps of the scalloped trailing edges (0.27 to 0.36 m apart on the upper
wing, 0.33 on the lower; the elevator's four a side). By eye, after the photographs: the formers (0.4 to 0.5 m apart,
and at the joints that the source's paint has), the longerons, the spars, the rudder's cross tubes, every pin's pitch.

The wings' paint had a faint pale tape every 0.34 m from the centre line (lozenge.py's), at no rib: it is taken out
again, exactly as it was put in, and a tape shaded at each rib. The painted weave goes from the cloth. The fuselage's
colours take the joints and the pins, lightly; no marking moves, and nothing steps at a cross's edge.

The liveries share the fuselage's maps. The default is varnished, and the others painted over the same wood: each
livery's material has a lower `specularity`, which dulls the whole coat (LIVERIES below).

Which texels of the nose are metal is read from the default's own paint, once, into
src/aces/aircraft/albatros-d5/fuselage_metal.png, and from that file after.

The sheet is drawn from the side, so the deck's and the belly's texels are long round the hull. The rings are laid
over them all the same (albatros.laid), to meet on the spine and the keel; a pin there would be a smear, and has none.
A skin shaded before that takes the new joints alone (relief.json's `deck`).

The committed skins cannot be made again exactly. Those that shipped before this script (6f499d79^), put through it,
come out about 2 in 255 away from the committed ones all over, so the committed ones were shaded by a state of this
script that is gone, and the deck's joints were added on top of them. A rebuild from the sources (rebuild.sh) shades
each skin whole, once, and is right; it moves the sides by that much, which the eye does not see. Do not expect its
skins to match the committed bytes, and do not hunt the difference.

The script is the last painter in rebuild.sh; run again it changes nothing, as a stamp (relief.json) says which
diffuse maps are done. The maps are made for `roughness 1`.
"""
import json, os, sys
import numpy as np
from PIL import Image
from scipy import ndimage

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path[:0] = [os.path.join(HERE, '..', '..'), os.path.join(HERE, '..')]
import acskinbake as ab
from acskinbake import band, smoothstep
import albatros as al

ROOT = os.path.join(HERE, '..', '..', '..', '..')
DIRECTORY = os.path.join(ROOT, 'target', 'aces', 'models', 'aircraft', 'albatros-d5')
METAL = os.path.join(ROOT, 'src', 'aces', 'aircraft', 'albatros-d5', 'fuselage_metal.png')
FILES = ['albatros-d5.obj', 'tail.obj', 'wing-left.obj', 'wing-right.obj', 'aileron-left.obj', 'aileron-right.obj',
         'elevator.obj', 'rudder.obj', 'wheels.obj']
BODY, TAIL, WING_L, WING_R, AIL_L, AIL_R, ELEVATOR, RUDDER, WHEELS = range(9)
SIZE = 2048

# The fuselage's materials and each one's specularity: the sharpest highlight of the varnished default is
# (1 + 3.75)^4 = 509, of a painted livery (1 + 2.75)^4 = 198. The maps are made for the first.
VARNISHED = 3.0
LIVERIES = {'fuselage': VARNISHED, 'fuselage-kissenberth': 2.4, 'fuselage-richthofen': 2.5, 'fuselage-schleich': 2.4}
WINGS = 2.75                            # the wings' linen: (1 + 2.75)^4 = 198
# A livery whose paint is matt has a specular map of its own, the shared one with this much of its reflectance: the
# highlight stays as narrow and is half as bright. Richthofen's red went pink under the varnish's stripe (Jay).
MATT = {'fuselage-richthofen': 0.5}

# The structure, in the model's metres: x forward, y up, z along the span.
# The shell: its formers, its longerons (the sine of each one's angle about the section's middle).
HULL = dict(frames=(-3.2, -2.85, -2.48, -2.08, -1.64, -1.17, -0.66, -0.10, 0.40, 0.85, 1.27, 1.78, 2.28, 2.72, 3.15, 3.42),
            longerons=(-0.62, 0.0, 0.62), depth=0.0035, pins=0.035)
UPPER_GAP = (-2.08, -1.64)              # two rings: between them the upper longeron lies on the spine, and is left out
NOSE = 1.0                              # the metal panels lie forward of this
SPINNER = 3.4
COCKPIT = (0.82, 0.62)                  # the middle of its rim, as seen from the side
# The wings. A rib at each cusp of the trailing edge; the upper wing's inboard of 0.765 by eye.
UPPER = dict(root=2.11, spars=(0.22, 0.84), depth=0.0022, riblets=0.0,
             ribs=(0.0, 0.40, 0.765, 1.052, 1.315, 1.593, 1.85, 2.137, 2.404, 2.693, 3.023, 3.373, 3.733, 3.993, 4.21))
LOWER = dict(root=99.0, spars=(0.30, ), depth=0.0022, riblets=0.0,
             ribs=(0.30, 0.635, 0.966, 1.303, 1.64, 1.99, 2.33, 2.666, 3.032, 3.337, 3.662, 3.96, 4.2))
LEVEL = 0.6                             # the upper wing is above this, the lower below
HINGE = (2.11, 1.141, 0.0955)           # the ailerons' hinge: x at its inboard end, and its sweep a metre of span
# The tail: the elevator's ribs (its cusps), the rudder's cross tubes, the tailplane's ribs under its plywood.
ELEVATOR_RIBS = (0.0, 0.18, 0.46, 0.83, 1.07)
RUDDER_RIBS = (0.50, 0.72, 0.94)
PLANE_RIBS = (0.16, 0.44, 0.72, 1.0)
# lozenge.py's tapes, which are taken out of the wings' paint: their pitch, half width, colour and how much showed
OLD_TAPES = dict(pitch=0.34, width=0.03, colour=(206, 200, 184), amount=0.08)
# the crosses on each wing sheet, as lozenge.py has them, in texels of 4096: no tape was painted over them
CROSSES = dict(wings_left=[(600, 110, 1620, 1110), (1620, 3300, 2330, 4010)],
               wings_right=[(2160, 50, 3170, 1050), (490, 3310, 1200, 4010)])
PLATES = dict(wings_right=(1930, 40, 2048, 170))       # the strut plates' own square, in texels of 2048

# The parts sheet (the materials `parts` and `cockpit`): a sheet of small swatches, each of one stuff, which the
# faces of the cockpit, the engine bay, the wires and the fittings sample. What each swatch is, by eye, as boxes in
# texels of 2048 (x0, y0, x1, y1); the faces that sample a swatch can be found by it (finishes.py's SWATCHES does so).
# Each stuff: its reflectance at normal incidence, linear, its gloss as an exponent, and whether it is bare metal.
STUFF = dict(aluminium=(0.62, 85.0, True), steel=(0.50, 110.0, True), blued=(0.30, 70.0, True),
             sheet=(0.33, 32.0, True), wood=(0.04, 70.0, False), board=(0.04, 12.0, False),
             leather=(0.04, 20.0, False), cloth=(0.04, 8.0, False), paint=(0.04, 55.0, False))
PARTS = dict(
    # riveted sheet: the tanks' ends and the boxes behind the engine, the wheels' hub plates
    aluminium=[(1237, 1380, 1368, 1490), (1239, 278, 1531, 532), (1044, 269, 1181, 530), (1192, 271, 1225, 531),
               (994, 277, 1027, 535), (961, 777, 1064, 914), (375, 576, 438, 641)],
    # wires and turnbuckles, tubes and rods, a cylinder in the engine bay, small fittings
    steel=[(1212, 1920, 1621, 1943), (1210, 1955, 1627, 2000), (264, 1484, 571, 1506), (869, 1220, 896, 1350),
           (1973, 1539, 2016, 1585), (1767, 1518, 1816, 1585), (200, 1465, 253, 1516), (1759, 1956, 1811, 2004),
           (982, 1400, 995, 1494), (576, 1626, 912, 1646)],
    # what is left of the guns' fittings on this sheet: blued steel
    blued=[(1139, 1186, 1903, 1310), (1186, 628, 1243, 1005), (1273, 652, 1291, 1000), (1175, 1030, 1530, 1088),
           (1538, 1032, 1642, 1089), (1651, 1029, 1756, 1088), (1784, 1027, 1833, 1173), (1842, 1078, 1903, 1109),
           (1842, 1119, 1892, 1166), (1931, 1211, 1992, 1308)],
    # the firewall and the engine's bed: dull, stained sheet
    sheet=[(15, 628, 339, 1047), (1812, 734, 2001, 993)],
    # the fuselage's inside, the cockpit's frames and floor: varnished plywood and spruce
    wood=[(216, 1172, 424, 1427), (1829, 186, 1996, 535), (11, 1108, 36, 1619), (12, 1075, 527, 1101),
          (1858, 41, 1969, 167), (1843, 104, 1848, 127), (663, 1224, 741, 1295)],
    # the engine bay's inside: grey, weathered boards
    board=[(497, 490, 759, 759)],
    leather=[(309, 1536, 552, 1770), (48, 1780, 277, 2005), (330, 1768, 564, 2015)],
    # the belts, the cord bound round the struts' ends, the bungee of the axle and the skid
    cloth=[(1841, 1963, 1978, 1989), (1212, 1871, 1623, 1912), (1081, 802, 1166, 969), (1084, 983, 1167, 1099)],
    # paint: grey-green fittings, black tubes and cranks, a red pipe
    paint=[(588, 1024, 987, 1105), (961, 1761, 1033, 1840), (408, 874, 751, 897), (97, 1171, 125, 1515),
           (1749, 1418, 1830, 1504), (1971, 1432, 2013, 1492), (70, 1125, 441, 1145), (919, 1762, 948, 1839),
           (1831, 1452, 1832, 1456), (1877, 1524, 1921, 1573)])
PARTS_SPECULARITY = 2.5                 # as it was: the sharpest highlight, (1 + 2.5)^4 = 150
PARTS_FILES = FILES + ['propeller.obj', 'propeller-hub.obj', 'elevator-2.obj']


SEEN = {}                               # what body() laid out, for albatros_joints.py and for main()


def body(b, fl, directory):
    """The fuselage sheet: the shell, the nose's metal, the fin and tailplane, the elevator and rudder, the spinner
    and the undercarriage."""
    x, y, z = b.P[..., 0], b.P[..., 1], b.P[..., 2]
    zero = np.zeros(x.shape, np.float32)
    none = zero > 1
    elevator, rudder = b.inside & (b.part == ELEVATOR), b.inside & (b.part == RUDDER)
    plane, fin, stern = none.copy(), none.copy(), none.copy()
    for m, lo, hi in al.pieces(b.inside & (b.part == TAIL), b):
        if hi[2] - lo[2] > 1.0:
            plane |= m
        elif hi[1] > 0.9 or (lo[1] < -0.1 and hi[2] - lo[2] < 0.2):
            fin |= m                                                 # the fin above, and the one below, at the skid
        else:
            stern |= m
    spinner = b.inside & (b.part == BODY) & (x > SPINNER)
    hull, legs, axle = stern.copy(), none.copy(), none.copy()
    for m, lo, hi in al.pieces(b.inside & np.isin(b.part, (BODY, WING_L, WING_R, WHEELS)) & ~spinner, b):
        if lo[1] > -0.9:
            hull |= m
        elif hi[2] - lo[2] > 1.0:
            axle |= m
        else:
            legs |= m
    lines = al.girth(b, hull)
    true = al.true_texels(b)

    # --- the shell, and the metal panels over its nose
    h, F = al.shell(b, x, y, fl, HULL, lines)
    h, joint, pins, hollow = (np.where(hull, v, 0.0) for v in (h, F['joint'], F['pins'], F['hollow']))
    # --- the joints over the deck and the belly
    # The sheet is drawn from the side, so a texel of the deck or the belly is several times longer round the hull
    # than along it, and albatros.shell fades every joint out there: each ring stopped at the shoulder, in open
    # ply, and from above the fuselage was one bare board. A ring is a station along the fuselage, which such a
    # texel holds as truly as any, so each is laid right over (albatros.laid), in the rows of panels that it is
    # in, and meets its other half on the spine and on the keel. The upper longeron, where the tail's round
    # section draws it out, is as wide round the hull as elsewhere, or a texel. Where a texel is true, which is
    # all that shows from the side, nothing is changed.
    frames, longerons = np.sort(np.asarray(HULL['frames'], np.float32)), np.sort(np.asarray(HULL['longerons'], np.float32))
    arcs = al.section(b, hull, lines)
    top, bottom = al.interp(lines[0], x), al.interp(lines[1], x)
    mid, half = (top + bottom) / 2, np.maximum((top - bottom) / 2, 0.02)
    # Between the rings of UPPER_GAP the upper longeron, a level about the section, dips to the spine and comes
    # back, at the fin's root: two lines a few centimetres apart across texels 2 cm long, which came out in pieces.
    # It ends at the ring at each end, and there the row below it runs to the spine.
    gap = (x > UPPER_GAP[0]) & (x < UPPER_GAP[1])
    upper = gap & (np.abs(y - (mid + half * longerons[-1])) < 0.012)
    row = np.searchsorted(longerons, F['s'])
    row = np.where((x > UPPER_GAP[0] + 0.01) & (x < UPPER_GAP[1] + 0.01), np.minimum(row, len(longerons) - 1), row)
    rings = zero.copy()
    for r in range(len(longerons) + 1):
        ring, _ = al.laid(b, arcs, [f for i, f in enumerate(frames) if (i + r) % 2 == 0], ())
        rings = np.maximum(rings, ring * (row == r))
    rise = np.maximum(np.abs(np.gradient(y, axis=0)), 1e-5)          # metres of height a row of texels
    round_hull = np.clip(b.sv / rise, 1.0, 8.0)                      # metres round the hull for each of height
    wide = np.maximum(0.0022, 0.5 * b.sv)                            # half a joint's width, or half a texel
    whole = rings
    for l in longerons:
        d = np.abs(y - (mid + half * l)) * round_hull
        whole = np.maximum(whole, (1.0 - smoothstep(wide, wide + 0.004, d)) * ~((l == longerons[-1]) & gap))
    within = hull * (x > frames[0]) * (x < frames[-1])
    laid_over = np.where(upper, 0.0, joint)
    laid_over = np.where(F['true'] < 1, np.maximum(laid_over, whole), laid_over) * within
    h, joint = h - 0.0006 * (laid_over - joint), laid_over
    if not os.path.exists(METAL):
        # the default's grey-green against its varnished wood, as it is painted: kept from now on
        rgb = np.asarray(Image.open(os.path.join(directory, 'fuselage.jpg')).convert('RGB')).astype(np.int16)
        grey = hull & (x > NOSE) & (rgb[..., 0] - rgb[..., 2] < 38)
        grey = ndimage.binary_closing(ndimage.binary_opening(grey, iterations=2), iterations=3)
        labels, count = ndimage.label(grey)
        sizes = ndimage.sum(grey, labels, range(1, count + 1))
        grey = np.isin(labels, np.flatnonzero(sizes > 1500) + 1)      # the panels, not the specks
        Image.fromarray((grey * 255).astype(np.uint8)).save(METAL, optimize=True)
    metal = hull & (np.asarray(Image.open(METAL).convert('L')) > 127)
    # the panels' edge, but not where the piece itself ends
    lap, studs, edges = al.overlay(b, metal | ~hull, x, y)
    near_hull = ndimage.binary_erosion(hull, iterations=6)
    studs, edges = studs * metal * near_hull * true, edges * near_hull * true
    h = np.where(metal, 0.0, h) + np.where(near_hull, lap, lap.max() * metal) + 0.0009 * studs
    joint, pins, hollow = (np.where(metal, 0.0, v) for v in (joint, pins, hollow))
    tone = np.where(hull & ~metal, F['tone'], 0.0)
    SEEN.update(joint=joint, hull=hull, shell=hull & ~metal, before=np.where(hull & ~metal, F['joint'], 0.0))
    ply = (hull & ~metal) | plane | fin

    # --- the tailplane and the fins: plywood on a flat frame, pinned
    edge = al.rim(plane | elevator, b)
    more = al.pinned(x + z, al.nearest(np.abs(z), PLANE_RIBS)[0], edge, true) * plane
    edge = al.rim(fin | rudder, b)
    more = more + al.pinned(x + y, None, edge, true) * fin
    pins = pins + more
    h = np.where(plane | fin, -0.0005 * more, h)

    # --- the elevator and the rudder: cloth over steel tube, and the open hinges
    tape, crest, gap = zero.copy(), zero.copy(), zero.copy()
    out = al.frame_cloth(b, np.abs(z), x, ELEVATOR_RIBS, al.rim(elevator, b), 0.0045)
    h, tape, crest, hollow = (np.where(elevator, new, old) for new, old in zip(out, (h, tape, crest, hollow)))
    out = al.frame_cloth(b, y, x, RUDDER_RIBS, al.rim(rudder, b), 0.0030)
    h, tape, crest, hollow = (np.where(rudder, new, old) for new, old in zip(out, (h, tape, crest, hollow)))
    gap = np.maximum(al.along_edge(elevator, plane, b) + al.along_edge(plane, elevator, b),
                     al.along_edge(rudder, fin, b) + al.along_edge(fin, rudder, b))
    h = h - 0.010 * gap

    # --- paint: the spinner, the legs, the axle's fairing
    plain = spinner | legs | axle
    h = np.where(plain, 0.0, h)

    # hands and boots about the cockpit; the belly's oil and dust, and the mud on the legs and the axle
    cx, cy = COCKPIT
    handled = np.where(hull, band(np.hypot(x - cx, y - cy), 0.12, 0.35), 0.0)
    grimy = np.where(hull, smoothstep(-0.45, -0.9, F['s']) * smoothstep(-2.6, 0.5, x), 0.0)
    grimy = np.maximum(grimy, np.where(legs | axle, 0.7 * smoothstep(-0.6, -1.15, y), 0.0))
    K = dict(ply=ply, metal=metal, plain=plain, fabric=elevator | rudder, under=(elevator & (b.N[..., 1] < 0)),
             upright=hull | fin | rudder | legs, joint=joint, pins=np.clip(pins, 0, 1), studs=studs, edges=edges,
             tape=tape, hollow=hollow, crest=crest, gap=gap, handled=handled, grimy=grimy, tone=tone)
    gloss, refl, shade = al.finish(b, fl, K, (1 + VARNISHED) ** 4)
    # a spinner is polished
    gloss = np.where(spinner, np.minimum(gloss * 1.6, (1 + VARNISHED) ** 4), gloss)
    return (al.maps(b, h, gloss, refl, shade, VARNISHED, sharp=(ply | metal | plain) & (gap <= 0)),
            ab.pad(elevator | rudder, b.inside, reach=4))


def fittings(directory):
    """The parts sheet's specular map, texel by texel, from what each swatch is (PARTS): bare metal reflects as
    metal, and wood, leather, cloth and paint as they do. Within a swatch a darker texel is a stain, oil or dirt,
    and reflects less and duller; a paler one a rubbed edge or a rivet's head. Returns the bare metal's share of
    the faces that wear the sheet, of their area on the model, and of the texels they use."""
    img = np.asarray(Image.open(os.path.join(directory, 'parts.jpg')).convert('RGB')).astype(np.float32)
    lum = img @ np.array((0.2126, 0.7152, 0.0722), np.float32)
    refl = np.full(lum.shape + (3, ), 0.04, np.float32)
    gloss = np.full(lum.shape, 30.0, np.float32)
    metal = np.zeros(lum.shape, bool)
    for stuff, boxes in PARTS.items():
        r, g, bare = STUFF[stuff]
        for x0, y0, x1, y1 in boxes:
            box = (slice(max(y0 - 3, 0), y1 + 4), slice(max(x0 - 3, 0), x1 + 4))
            rel = np.clip(lum[box] / max(float(np.median(lum[box])), 1.0), 0.35, 1.3)
            if bare:
                # a metal's own colour tints what it reflects, a little; dirt on it is a dielectric
                tint = img[box] / np.maximum(lum[box][..., None], 1.0)
                clean = smoothstep(0.55, 0.95, rel)
                refl[box] = 0.04 + (r * (0.75 + 0.25 * tint) * np.clip(rel, 0.6, 1.15)[..., None] - 0.04) * clean[..., None]
                gloss[box] = g * (0.25 + 0.75 * clean) * rel
            else:
                refl[box] = 0.04 * np.clip(rel, 0.5, 1.0)[..., None]
                gloss[box] = g * rel ** 1.5
            metal[box] = bare
    gloss = np.clip(gloss, 4.0, (1 + PARTS_SPECULARITY) ** 4)
    ab.save_specular(refl, ab.gloss_alpha(gloss, PARTS_SPECULARITY), os.path.join(directory, 'parts_spec.png'))
    # the cockpit's faces sample the same picture under a material of their own, which is to take the same maps
    for name in ('parts', 'cockpit'):
        with open(os.path.join(directory, name + '.mat'), 'w') as f:
            f.write('{\n\tdiffusemap aircraft/albatros-d5/parts\n\tnormalmap aircraft/albatros-d5/parts_norm\n'
                    '\tspecularmap aircraft/albatros-d5/parts_spec\n\troughness 2\n\tspecularity %g\n}\n' % PARTS_SPECULARITY)
    for stale in ('cockpit_norm.jpg', 'cockpit_spec.png'):
        if os.path.exists(os.path.join(directory, stale)):
            os.remove(os.path.join(directory, stale))
    # the bare metal's share
    faces = area = texels = 0
    bare = [0, 0.0, 0]
    for name in PARTS_FILES:
        P, T, N, M = ab.read_obj(os.path.join(directory, name))
        k = np.isin(M, ('parts', 'cockpit', 'parts-metal', 'cockpit-metal'))      # metal.py's two are of the sheet too
        P, T = P[k], T[k]
        if not len(P):
            continue
        t = T - np.floor(T.min(1, keepdims=True) + 1e-6)
        c = t.mean(1)
        on = metal[np.clip(((1 - c[:, 1]) * SIZE).astype(int), 0, SIZE - 1), np.clip((c[:, 0] * SIZE).astype(int), 0, SIZE - 1)]
        a = np.linalg.norm(np.cross(P[:, 1] - P[:, 0], P[:, 2] - P[:, 0]), axis=1) / 2
        e1, e2 = t[:, 1] - t[:, 0], t[:, 2] - t[:, 0]
        px = np.abs(e1[:, 0] * e2[:, 1] - e1[:, 1] * e2[:, 0]) / 2 * SIZE * SIZE
        faces, area, texels = faces + len(P), area + a.sum(), texels + px.sum()
        bare = [bare[0] + int(on.sum()), bare[1] + a[on].sum(), bare[2] + px[on].sum()]
    print('parts and cockpit: bare metal is %d of %d faces (%.0f%%), %.1f of %.1f m2 (%.0f%%), %.0f%% of the texels drawn'
          % (bare[0], faces, 100 * bare[0] / faces, bare[1], area, 100 * bare[1] / area, 100 * bare[2] / texels))


def untaped(img, b, cloth, sheet):
    """The wings' paint without lozenge.py's tapes, every 0.34 m from the centre line: the blend undone."""
    T = OLD_TAPES
    span = np.abs(b.P[..., 2])
    off = np.abs((span + T['pitch'] / 2) % T['pitch'] - T['pitch'] / 2)
    off = np.where(span < T['pitch'] / 2, T['pitch'], off)
    t = np.clip(1.5 - off / (T['width'] / 3), 0, 1) * T['amount'] * cloth
    # a cross was painted over its tapes
    for x0, y0, x1, y1 in CROSSES[sheet]:
        box = np.zeros(cloth.shape, bool)
        box[y0 // 2:y1 // 2, x0 // 2:x1 // 2] = True
        lum, sat = img.mean(-1), img.max(-1).astype(int) - img.min(-1)
        t = np.where(box & (sat < 28) & ((lum < 75) | (lum > 185)), 0.0, t)
    t = ndimage.gaussian_filter(t, 0.7)[..., None]
    out = (img.astype(np.float32) - np.array(T['colour'], np.float32) * t) / (1 - t)
    return np.clip(np.round(out), 0, 255).astype(np.uint8)


MAT = """{
	diffusemap aircraft/albatros-d5/%s
	normalmap aircraft/albatros-d5/%s_norm
	specularmap aircraft/albatros-d5/%s_spec
	roughness 1
	specularity %g
}
"""


def main():
    directory = sys.argv[1] if len(sys.argv) > 1 else DIRECTORY
    fl = al.fields()
    stamp_path = os.path.join(directory, 'relief.json')
    stamp = json.load(open(stamp_path)) if os.path.exists(stamp_path) else {}

    b = ab.bake(directory, FILES, ('fuselage', ), SIZE, keep=al.no_caps())
    ((sx, sy), refl, alpha, shade), cloth = body(b, fl, directory)
    # a PNG, flat between the seams (albatros.save_normals); acsurfaces.py's JPEG, which a rebuild writes, goes
    al.save_normals(sx, sy, os.path.join(directory, 'fuselage_norm.png'))
    if os.path.exists(os.path.join(directory, 'fuselage_norm.jpg')):
        os.remove(os.path.join(directory, 'fuselage_norm.jpg'))
    al.save_specular(refl, alpha, os.path.join(directory, 'fuselage_spec.png'))
    # A skin that this script shaded before it laid the rings over the deck and the belly takes those alone, once
    # (the stamp's `deck` says which have them): the joints' shade as it is now, over what it was.
    decked = stamp.setdefault('deck', [])
    more = (1 - 0.24 * SEEN['joint']) / (1 - 0.24 * SEEN['before'])
    for skin, specularity in LIVERIES.items():
        path = os.path.join(directory, skin + '.jpg')
        if skin not in decked and (stamp.get(skin) == al.digest(path) or al.later(path)):
            reds = [name for name in al.LATER if os.path.exists(os.path.join(directory, name)) and al.later(path)]
            img = np.asarray(Image.open(path).convert('RGB')).astype(np.float32) * more[..., None]
            Image.fromarray(np.clip(img, 0, 255).astype(np.uint8)).save(path, quality=95, subsampling=0)
            stamp[skin] = al.digest(path)
            for name in reds:                                        # a later painter's stamp: the skin is still its work
                theirs = json.load(open(os.path.join(directory, name)))
                if os.path.basename(path) in theirs:
                    theirs[os.path.basename(path)] = al.digest(path)
                    with open(os.path.join(directory, name), 'w') as f:
                        json.dump(theirs, f, indent=1, sort_keys=True)
                        f.write('\n')
        else:
            al.shaded(directory, stamp, skin, shade, cloth)
        if skin not in decked:
            decked.append(skin)
        if skin in MATT:
            al.save_specular(refl * MATT[skin], alpha, os.path.join(directory, skin + '_spec.png'))
        with open(os.path.join(directory, skin + '.mat'), 'w') as f:
            f.write(MAT % (skin, 'fuselage', skin if skin in MATT else 'fuselage', specularity))

    for sheet in ('wings_left', 'wings_right'):
        b = ab.bake(directory, FILES, (sheet, ), SIZE, keep=al.no_caps())
        al.faced(b, np.isin(b.part, (AIL_L, AIL_R)))                     # the left one is drawn from both sides
        plates = np.zeros((SIZE, SIZE), bool)
        if sheet in PLATES:
            x0, y0, x1, y1 = PLATES[sheet]
            plates[y0:y1, x0:x1] = True
        ((sx, sy), refl, alpha, shade), padded, cloth = al.flying(b, fl, dict(
            upper=UPPER, lower=LOWER, level=LEVEL, hinge=HINGE, ailerons=(AIL_L, AIL_R), specularity=WINGS, plates=plates))
        ab.save_normals(ab.encode_normals(sx, sy), os.path.join(directory, sheet + '_norm.jpg'))
        ab.save_specular(refl, alpha, os.path.join(directory, sheet + '_spec.png'))
        al.shaded(directory, stamp, sheet, shade, padded, before=lambda img: untaped(img, b, cloth, sheet))
        with open(os.path.join(directory, sheet + '.mat'), 'w') as f:
            f.write(MAT % (sheet, sheet, sheet, WINGS))

    fittings(directory)

    with open(stamp_path, 'w') as f:
        json.dump(stamp, f, indent=1, sort_keys=True)
        f.write('\n')


if __name__ == '__main__':
    main()
