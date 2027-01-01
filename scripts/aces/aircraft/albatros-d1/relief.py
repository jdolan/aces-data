"""The Albatros D.I as a built thing: the normal and specular maps of its plywood shell, its tail and its wings,
drawn from where each texel lies on the aircraft.

    python3 -I -B scripts/aces/aircraft/albatros-d1/relief.py [directory]

Its maps were next to flat between the pins: the fuselage's gloss was one value for varnish, paint, leather and
linen alike, and the wings' ridges were an even comb that stopped short of the trailing edge. Here the structure is
placed in metres on the model (acskinbake.py), with the tools of aircraft/albatros.py, which says what an Albatros is
built of.

This skin's author drew the shell's joints, but faintly, and as straight lines in the sheet: seven rings about a
metre apart, and a joint along each side above and below. The sheet is not the model: along one of its columns the
place along the fuselage wanders by up to 3.6 cm, and a ring's two ends, at the belly, were up to 1.6 cm apart. So
the joints are laid out on the model, as the D.Va's and the D.III's are (albatros.section, albatros.laid): a ring is
one station along x and goes right round, a lengthwise joint is an arc from the keel at each station, and both are
measured to from where a texel lies on the aircraft. They meet across the sheet's seams, on the spine abaft the
cockpit and on the belly, run through every cross and band, and end at a ring or a fitting only. Their places are
the author's, measured once (RINGS, LONGS, from WAS); his own lines are taken out of the colour, and each joint is
drawn there anew, as dark as the D.Va's on varnished wood and softer over paint (albatros.relined): left to the paint
they hardly show, and the side is an empty sheet. The paint has no pin, so the pins are drawn, a row either side of
each joint, in the relief and the colour. Each panel has a tone of its own, in the gloss and a little in the colour.
The metal, the leather and the openings are read from the paint, by their colour.

- fuselage and fins: varnished plywood, flat between its joints, one gloss a panel;
- the nose's panels, the hatches and the fittings, in grey-green: paint on metal, a lap at their edge;
- the cockpit's rim: leather, dull;
- rudder: linen over steel tube, with an open gap at its hinge; spinner, wheel covers and tailskid: paint, smooth;
  the propeller: varnish;
- tailplane: plywood under the wings' paint, smooth and flat, a little glossier than the linen; elevator: linen over
  steel tube, sagging between the ribs, with an open gap at the hinge;
- wings: linen that sags between the ribs, a tape over each rib, the ailerons' hinge and ends open; underneath the
  same, and the spars on which the cloth lies.

From the model: each piece's outline, the wings' edges at every station, the ailerons' hinge, and the ribs, which
stand at the cusps of the scalloped trailing edges (five of the upper wing's and ten of the lower's are there to
measure, 0.35 m apart; the rest go on at that pitch). By eye: the elevator's ribs and the rudder's cross tubes.
The model is drawn from both sides and its normals do not say which way a wing's texel looks: albatros.undersides
does, from where it lies in the wing's thickness.

Which texels are metal, leather and openings is read once from the plain skin (plywood.py's albd2_F_bare.png, under
ACES_SOURCES) into src/aces/aircraft/albatros-d1/albd2_f_structure.png, red, green and blue, and from that file after.

The liveries share the maps. Each one's material takes a `specularity` for its coat: varnish, or paint over the
same wood (LIVERIES). The script runs last in rebuild.sh; run again it changes nothing, as a stamp (relief.json) says
which diffuse maps are shaded. The maps are made for `roughness 1`; the fuselage's are written as albatros.py's
save_normals and save_specular say, for a sharp finish.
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
AIRCRAFT = 'albatros-d1'
DIRECTORY = os.path.join(ROOT, 'target', 'aces', 'models', 'aircraft', AIRCRAFT)
STRUCTURE = os.path.join(ROOT, 'src', 'aces', 'aircraft', AIRCRAFT, 'albd2_f_structure.png')
BARE = os.path.join(os.environ.get('ACES_SOURCES', os.path.expanduser('~/Coding/aces-sources')), AIRCRAFT, 'up',
                    'albd2_F_bare.png')
FILES = ['albatros-d1.obj', 'tail.obj', 'elevator.obj', 'rudder.obj', 'propeller-hub.obj', 'propeller.obj',
         'wheels.obj', 'wing-left.obj', 'wing-right.obj', 'aileron-left.obj', 'aileron-right.obj']
BODY, TAIL, ELEVATOR, RUDDER, HUB, PROPELLER, WHEELS, WING_L, WING_R, AIL_L, AIL_R = range(11)
SIZE = 2048

# The fuselage's materials, each one's diffuse map and its specularity: varnish's sharpest highlight is
# (1 + 3)^4 = 256, a painted coat's (1 + 2.4)^4 = 134. The maps are made for the first.
VARNISHED = 3.0
LIVERIES = {'albd2_f': VARNISHED, 'albd2_f-jasta4': VARNISHED, 'albd2_f-jasta7': VARNISHED,
            'albd2_f-jasta10': VARNISHED, 'albd2_f-jasta16': 2.4}
WINGS = 2.75                            # the wings' linen: (1 + 2.75)^4 = 198
WING_LIVERIES = ('albd2_w', 'albd2_w-jasta4', 'albd2_w-jasta7', 'albd2_w-jasta10', 'albd2_w-jasta16')

# The shell's joints as the paint has them, in the fuselage sheet's texels at 2048 (measured on the plain skin, where
# each is a dark line a texel wide): the rings, each all round the hull, and the joints along each side.
# Where the author ruled them in the sheet, in texels: the rings' columns, and each lengthwise joint's row. His lines
# are looked for there, and taken out.
WAS = dict(columns=(200.5, 524.5, 822.5, 1124.5, 1398.5, 1662.5, 1944.5), rows=(1002.4, 1397.4, 905.7, 1487.5))
# The same on the model: each ring's station along x, the middle of what its column holds; and each lengthwise joint
# as (first x, last x, where the arc is measured from, (x, arc) ...), the arc in metres round the section, negative
# on the left side. The upper pair run from the ring abaft the cockpit into the nose's metal; the lower pair from
# the ring at the cockpit to the nose's, past the louvres.
RINGS = (-2.663, -1.607, -0.634, 0.355, 1.295, 2.231, 3.228)
LONGS = (
    (-0.634, 2.231, 'keel', ((-0.63, 0.994), (-0.33, 1.053), (-0.02, 1.102), (0.28, 1.150), (1.58, 1.251),
                             (1.91, 1.251), (2.24, 1.237))),
    (-0.634, 2.231, 'keel', ((-0.64, -0.970), (-0.34, -1.033), (-0.03, -1.071), (0.27, -1.108), (0.58, -1.141),
                             (0.91, -1.164), (1.24, -1.187), (1.57, -1.195), (1.90, -1.194), (2.23, -1.179))),
    (1.295, 3.228, 'keel', ((1.31, 0.957), (1.52, 0.965), (1.74, 0.971), (1.95, 0.964), (2.17, 0.954), (2.38, 0.937),
                            (2.60, 0.887), (2.81, 0.838), (3.03, 0.775), (3.24, 0.705))),
    (1.295, 3.228, 'keel', ((1.29, -0.942), (1.51, -0.948), (1.72, -0.952), (1.94, -0.945), (2.15, -0.936),
                            (2.37, -0.921), (2.58, -0.872), (2.80, -0.823), (3.01, -0.761), (3.23, -0.692))),
)
JOINT_SHADE, PINS_SHADE = 0.30, 0.26    # how dark a joint and a pin are drawn in the colour
OVER_PAINT = 0.35                       # and how much of that a coat of paint hides
WOOD = ((0.68, 0.07), (0.31, 0.10))     # the varnished ply's colour: green to red, blue to red, each with its half width

# The structure, in the model's metres: x forward, y up, z along the span.
# The wings: ribs at the trailing edges' cusps, 0.355 m apart above and 0.351 m below, and on at that pitch where the
# model's edge is straight (the centre section, the ailerons); two spars in each wing.
# The sag between two ribs, before the fleet's exaggeration: deeper than the D.Va's 2.2 mm, as plain paint hides
# nothing and shows less than a printed pattern does.
DEPTH = 0.0036
UPPER = dict(root=2.165, spars=(0.24, 0.90), depth=DEPTH, riblets=0.0,
             ribs=(0.03, 0.385, 0.74, 1.10, 1.46, 1.80, 2.16, 2.515, 2.87, 3.225, 3.58, 3.935, 4.22))
LOWER = dict(root=99.0, spars=(0.24, 0.88), depth=DEPTH, riblets=0.0,
             ribs=(0.59, 0.94, 1.30, 1.64, 2.00, 2.34, 2.70, 3.04, 3.40, 3.74, 4.10))
LEVEL = 0.6                             # the upper wing is above this, the lower below
HINGE = (2.165, 1.295, 0.0)             # the ailerons' hinge: x at its inboard end, and its sweep a metre of span
TANK = (868, 405, 968, 602)             # in the wings' sheet, in texels: the dark plate under the centre section
# The tail, by eye: the elevator's ribs along the span, the rudder's cross tubes by height.
ELEVATOR_RIBS = (0.0, 0.26, 0.52, 0.78, 1.04)
RUDDER_RIBS = (0.46, 0.69, 0.92)


SEEN = {}                               # what body() laid out, for albatros_joints.py to check


def structure(hull):
    """What the paint has on the hull, each the picture's size: metal, leather and openings. Read from the file,
    which is made once from the plain skin."""
    if not os.path.exists(STRUCTURE):
        rgb = np.asarray(Image.open(BARE).convert('RGB').resize((SIZE, SIZE), Image.LANCZOS)).astype(np.int16)
        warm = rgb[..., 0] - rgb[..., 2]
        opening = rgb.sum(-1) < 60
        grey = (warm < 38) & ~opening                                # the grey-green against the varnished wood
        leather = (warm >= 38) & (warm < 85) & (rgb[..., 1] * 100 < rgb[..., 0] * 61)
        out = []
        for mask, least in ((grey, 150), (leather, 1500), (opening, 150)):
            mask = ndimage.binary_closing(ndimage.binary_opening(mask & hull, iterations=1), iterations=2)
            labels, count = ndimage.label(mask)
            sizes = ndimage.sum(mask, labels, range(1, count + 1))
            out.append(np.isin(labels, np.flatnonzero(sizes > least) + 1))       # the parts, not the specks
        os.makedirs(os.path.dirname(STRUCTURE), exist_ok=True)
        Image.fromarray((np.stack(out, -1) * 255).astype(np.uint8), 'RGB').save(STRUCTURE, optimize=True)
    s = np.asarray(Image.open(STRUCTURE).convert('RGB')) > 127
    return s[..., 0] & hull, s[..., 1] & hull, s[..., 2] & hull


def body(b, fl):
    """The fuselage sheet: the shell, its metal, the fins, the rudder, the spinner, the propeller and the wheels."""
    x, y, z = b.P[..., 0], b.P[..., 1], b.P[..., 2]
    zero = np.zeros(x.shape, np.float32)
    none = zero > 1
    rudder, spinner = b.inside & (b.part == RUDDER), b.inside & (b.part == HUB)
    propeller, wheels = b.inside & (b.part == PROPELLER), b.inside & (b.part == WHEELS)
    # the hull is the largest piece; the tail's other pieces are the fins and the skid, the body's are fittings
    frame = al.pieces(b.inside & np.isin(b.part, (BODY, TAIL)), b)
    hull = frame[0][0]
    fin, skid = none.copy(), none.copy()
    for m, lo, hi in frame[1:]:
        if (b.part[m] == TAIL).mean() > 0.5:
            if hi[1] < -0.15:
                skid |= m
            else:
                fin |= m                                             # the fin above, and the one below, at the skid
    fin &= b.part == TAIL
    fittings = b.inside & ~(hull | fin | skid | rudder | spinner | propeller | wheels)
    metal, leather, opening = structure(hull)
    lines = al.girth(b, hull)
    top, bottom = al.interp(lines[0], x), al.interp(lines[1], x)
    s = np.clip((y - (top + bottom) / 2) / np.maximum((top - bottom) / 2, 0.02), -1.0, 1.0)

    # --- the shell: its joints laid out on the model, a row of pins either side, and the metal over it
    ply = hull & ~(metal | leather | opening)
    joint, pins = al.laid(b, al.section(b, hull, lines), RINGS, LONGS)
    joint, pins = joint * ply, pins * ndimage.binary_erosion(ply, iterations=2)      # a joint runs up to a fitting
    h = -0.0006 * joint - 0.0005 * pins
    lap, studs, edges = al.overlay(b, metal | ~hull, x, y, pitch=0)
    near_hull = ndimage.binary_erosion(hull, iterations=6)
    edges = edges * near_hull
    h = h + np.where(near_hull, lap, lap.max() * metal)
    tone = al.panels(ply, joint) * ply
    SEEN.update(joint=joint, pins=pins, hull=hull, shell=ply)
    # the author's own lines, to take out of the colour: looked for about where he ruled them
    was_upright, was_level = none.copy(), none.copy()
    for c in WAS['columns']:
        was_upright[:, int(c) - 5:int(c) + 7] = True
    for r in WAS['rows']:
        was_level[int(r) - 4:int(r) + 6, :] = True
    was = (was_upright & ply, was_level & ply)
    drawn_dark = (1 - JOINT_SHADE * joint) * (1 - PINS_SHADE * np.clip(pins, 0, 1))
    ply = ply | fin | propeller

    # --- the rudder: cloth over steel tube, and its open hinge
    out = al.frame_cloth(b, y, x, RUDDER_RIBS, al.rim(rudder, b), 0.0012)
    h, tape, crest, hollow = (np.where(rudder, new, old) for new, old in zip(out, (h, zero, zero, zero)))
    tape = 0.45 * tape                                               # on plain paint a tape shows more than on a pattern
    gap = al.along_edge(rudder, fin, b) + al.along_edge(fin, rudder, b)
    h = h + al.open_hinge(gap)

    # --- paint: the spinner, the skid, the wheels' covers, the fittings; leather and the openings
    plain = spinner | skid | wheels | fittings | leather | opening
    h = np.where(plain & ~(leather | opening), 0.0, h)

    # hands and boots about the cockpit, which the leather rims; the belly's oil and dust
    cx, cy = x[leather].mean(), np.percentile(y[leather], 90)
    handled = np.where(hull, band(np.hypot(x - cx, y - cy), 0.12, 0.35), 0.0)
    grimy = np.where(hull, smoothstep(-0.45, -0.9, s) * smoothstep(-2.6, 0.5, x), 0.0)
    drawn = np.ones(x.shape, np.float32)
    K = dict(ply=ply, metal=metal, plain=plain, fabric=rudder, under=none,
             upright=hull | fin | rudder | skid, joint=joint, pins=np.clip(pins, 0, 1), studs=studs, edges=edges,
             tape=tape, hollow=hollow, crest=crest, gap=gap, handled=handled, grimy=grimy, tone=tone,
             drawn=drawn, joints_drawn=zero, pins_drawn=zero, tone_shade=0.07, joint_shade=JOINT_SHADE,
             pins_shade=PINS_SHADE)
    gloss, refl, shade = al.finish(b, fl, K, (1 + VARNISHED) ** 4)
    # a spinner is polished; a wheel's cover is doped cloth, leather is dull, an opening has no shine
    gloss = np.where(spinner, np.minimum(gloss * 1.6, (1 + VARNISHED) ** 4), gloss)
    gloss = np.where(wheels, gloss * 0.5, gloss)
    gloss = np.where(leather, 14.0, np.where(opening, 6.0, gloss))
    refl = np.where(opening, 0.02, refl)
    sharp = (ply | metal | plain) & (ndimage.gaussian_filter(gap, 2.0) < 0.02)
    return al.maps(b, h, gloss, refl, shade, VARNISHED, sharp=sharp), ab.pad(rudder, b.inside, reach=4), was, drawn_dark


def wings(b, fl):
    """The wings' sheet: the two wings and the ailerons, as albatros.flying draws them, and the tail."""
    x, y, z = b.P[..., 0], b.P[..., 1], b.P[..., 2]
    zero = np.zeros(x.shape, np.float32)
    plane, elevator = b.inside & (b.part == TAIL), b.inside & (b.part == ELEVATOR)
    tail = plane | elevator
    cloth = b.inside & ~tail
    under = (al.undersides(b, cloth & (y > LEVEL)) | al.undersides(b, cloth & (y <= LEVEL))
             | al.undersides(b, tail))
    plates = tail.copy()
    x0, y0, x1, y1 = TANK
    plates[y0:y1, x0:x1] = True
    (slope, refl, alpha, shade), padded, cloth = al.flying(b, fl, dict(
        upper=UPPER, lower=LOWER, level=LEVEL, hinge=HINGE, ailerons=(AIL_L, AIL_R), specularity=WINGS,
        plates=plates, tapes=0.3, hollows=1.5, under=under))

    # --- the tail: a board under the wings' paint, and the elevator's cloth over steel tube
    out = al.frame_cloth(b, np.abs(z), x, ELEVATOR_RIBS, al.rim(elevator & under, b) + al.rim(elevator & ~under, b),
                         0.0024)
    h, tape, crest, hollow = (np.where(elevator, new, 0.0) for new in out)
    gap = al.along_edge(elevator, plane, b) + al.along_edge(plane, elevator, b)
    h = h + al.open_hinge(gap)
    K = dict(ply=zero > 1, metal=zero > 1, plain=plane, fabric=elevator, under=elevator & under, upright=zero > 1,
             joint=zero, pins=zero, studs=zero, edges=zero, tape=tape, hollow=hollow, crest=crest, gap=gap,
             handled=zero, grimy=zero, tone=zero)
    gloss, refl_, shade_ = al.finish(b, fl, K, (1 + WINGS) ** 4)
    gloss = np.where(plane, gloss * 0.65, gloss)
    slope_, refl_, alpha_, shade_ = al.maps(b, h, gloss, refl_, shade_, WINGS)
    # each texel takes the maps of the part that lies nearest it in the picture
    near = ndimage.distance_transform_edt(~b.inside, return_indices=True)[1]
    of_tail = tail[near[0], near[1]]
    pick = lambda mine, theirs: np.where(of_tail if mine.ndim == 2 else of_tail[..., None], mine, theirs)
    slope = (pick(slope_[0], slope[0]), pick(slope_[1], slope[1]))
    cloth = cloth | elevator
    return (slope, pick(refl_, refl), pick(alpha_, alpha), pick(shade_, shade)), ab.pad(cloth, b.inside, reach=4)


MAT = """{
	diffusemap aircraft/albatros-d1/%s
	normalmap aircraft/albatros-d1/%s_norm
	specularmap aircraft/albatros-d1/%s_spec
	roughness 1
	specularity %g
}
"""


def main():
    directory = sys.argv[1] if len(sys.argv) > 1 else DIRECTORY
    fl = al.fields()
    stamp_path = os.path.join(directory, 'relief.json')
    stamp = json.load(open(stamp_path)) if os.path.exists(stamp_path) else {}

    b = ab.bake(directory, FILES, ('albd2_f', ), SIZE)
    ((sx, sy), refl, alpha, shade), cloth, was, drawn = body(b, fl)
    # a PNG, flat between the seams (albatros.save_normals); acsurfaces.py's JPEG, which a rebuild writes, goes
    al.save_normals(sx, sy, os.path.join(directory, 'albd2_f_norm.png'))
    if os.path.exists(os.path.join(directory, 'albd2_f_norm.jpg')):
        os.remove(os.path.join(directory, 'albd2_f_norm.jpg'))
    al.save_specular(refl, alpha, os.path.join(directory, 'albd2_f_spec.png'))
    for skin, specularity in LIVERIES.items():
        al.shaded(directory, stamp, skin, shade, before=al.relined(drawn, OVER_PAINT, WOOD, upright=was[0], level=was[1]))
        with open(os.path.join(directory, skin + '.mat'), 'w') as f:
            f.write(MAT % (skin, 'albd2_f', 'albd2_f', specularity))

    b = ab.bake(directory, FILES, ('albd2_w', ), SIZE)
    ((sx, sy), refl, alpha, shade), cloth = wings(b, fl)
    ab.save_normals(ab.encode_normals(sx, sy), os.path.join(directory, 'albd2_w_norm.jpg'))
    ab.save_specular(refl, alpha, os.path.join(directory, 'albd2_w_spec.png'))
    for skin in WING_LIVERIES:
        al.shaded(directory, stamp, skin, shade)
        with open(os.path.join(directory, skin + '.mat'), 'w') as f:
            f.write(MAT % (skin, 'albd2_w', 'albd2_w', WINGS))

    with open(stamp_path, 'w') as f:
        json.dump(stamp, f, indent=1, sort_keys=True)
        f.write('\n')


if __name__ == '__main__':
    main()
