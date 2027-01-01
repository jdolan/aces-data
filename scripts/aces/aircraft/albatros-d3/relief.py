"""The Albatros D.III as a built thing: the normal and specular maps of its plywood shell, its tail and its wings,
drawn from where each texel lies on the aircraft.

    python3 -I -B scripts/aces/aircraft/albatros-d3/relief.py [directory]

Its maps were next to flat: the fuselage's held a few faint seams, its gloss was one value for varnish, paint and
linen alike, and the wings' ridges were an even comb 0.34 m apart. Here the structure is placed in metres on the
model (acskinbake.py), with the tools of aircraft/albatros.py, which says what an Albatros is built of.

The shell's joints are laid out on the model, as the D.Va's are, and not read from the sheet (albatros.section,
albatros.laid): a ring is one station along the fuselage and goes right round it, a lengthwise joint is an arc
from the keel at each station, and each is measured to from where a texel lies on the aircraft. So a joint meets
itself across the sheet's seams, on the deck and the belly; it is as wide where a chart is drawn out; and it runs
through every cross, number and stripe, which the author's own lines stopped at. Their places are the author's,
measured once from the plain skin as whole lines (RINGS, LONGS): the paint has each panel in a tone of its own, and
a joint must lie on the tones' edge. The author drew the two sides with one picture, which the sheet holds up to
3 cm higher on the right side than on the left: each side's joints follow its own paint. A joint ends at a ring, a
fitting or the ply's end, never in open ply. The author's lines and pins are taken out of the colour (they are
faint, broken, and up to 4 cm off on the deck), and each joint and pin is drawn there anew, softer over paint than
over varnished wood (soften). Each panel that the joints close has a tone of its own, in the gloss and the colour.

- fuselage, fin and the fin under the tail: varnished plywood, flat between its joints, one gloss a panel;
- the nose's panels, the hatches and the fittings, in grey-green: paint on metal, a lap at their edge;
- tailplane: plywood under the wings' paint, smooth and flat, a little glossier than the linen;
- elevator and rudder: linen over steel tube, sagging between the ribs, with an open gap at each hinge;
- spinner and tailskid: paint, smooth;
- wings: linen that sags between the ribs, a tape over each rib, the ailerons' hinge and ends open; underneath the
  same, and the spars on which the cloth lies; the radiator in the centre section, flat.

From the model: each piece's outline, the wings' edges at every station, the ailerons' hinge. The model's wings have
straight edges and no rib in them: the ribs are the D.Va's, whose wings are the D.III's (its stations, measured at
its scalloped trailing edges, for this model's span). By eye: the elevator's ribs and the rudder's cross tubes.

Which texels are joints, pins and metal is read once from the plain skin (paint.py's bare.png, under ACES_SOURCES)
into src/aces/aircraft/albatros-d3/fuse_structure.png, red, green and blue, and from that file after.

The liveries share the maps. Each one's material takes a `specularity` for its coat: varnish, or paint over the
same wood (LIVERIES). The script runs last in rebuild.sh; run again it changes nothing, as a stamp (relief.json) says
which diffuse maps are shaded. The maps are made for `roughness 1`; the fuselage's are written as albatros.py's
save_normals and save_specular say, for a sharp finish.
"""
import json, os, sys
import cv2
import numpy as np
from PIL import Image
from scipy import ndimage

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path[:0] = [os.path.join(HERE, '..', '..'), os.path.join(HERE, '..')]
import acskinbake as ab
from acskinbake import band, smoothstep
import albatros as al

ROOT = os.path.join(HERE, '..', '..', '..', '..')
AIRCRAFT = 'albatros-d3'
DIRECTORY = os.path.join(ROOT, 'target', 'aces', 'models', 'aircraft', AIRCRAFT)
STRUCTURE = os.path.join(ROOT, 'src', 'aces', 'aircraft', AIRCRAFT, 'fuse_structure.png')
BARE = os.path.join(os.environ.get('ACES_SOURCES', os.path.expanduser('~/Coding/aces-sources')), AIRCRAFT, 'clean', 'bare.png')
FILES = ['albatros-d3.obj', 'tail.obj', 'elevator.obj', 'rudder.obj', 'propeller-hub.obj', 'wing-left.obj',
         'wing-right.obj', 'aileron-left.obj', 'aileron-right.obj']
BODY, TAIL, ELEVATOR, RUDDER, HUB, WING_L, WING_R, AIL_L, AIL_R = range(9)
SIZE = 2048

# The fuselage's materials, each one's diffuse map and its specularity: varnish's sharpest highlight is
# (1 + 3)^4 = 256, a painted coat's (1 + 2.4)^4 = 134. The maps are made for the first.
VARNISHED = 3.0
LIVERIES = {'fuse': ('fuse-factory-2', VARNISHED), 'fuse-factory': ('fuse-factory', VARNISHED),
            'fuse-jasta5': ('fuse-jasta5', VARNISHED), 'fuse-krefft': ('fuse-krefft', VARNISHED),
            'fuse-voss': ('fuse-voss', VARNISHED), 'fuse-richthofen': ('fuse-richthofen', 2.5),
            'fuse-candy-cane': ('fuse-candy-cane', 2.4)}
# A livery whose paint is matt has a specular map of its own, the shared one with this much of its reflectance: the
# highlight stays as narrow and is half as bright. Richthofen's red went pink under the varnish's stripe (Jay).
MATT = {'fuse-richthofen': 0.5}
WINGS = 2.75                            # the wings' linen: (1 + 2.75)^4 = 198
WING_LIVERIES = {'wings1': 'wings1-factory-2', 'wings1-factory': 'wings1-factory', 'wings1-jasta5': 'wings1-jasta5',
                 'wings1-krefft': 'wings1-krefft', 'wings1-voss': 'wings1-voss', 'wings1-richthofen': 'wings1-richthofen'}

# The structure, in the model's metres: x forward, y up, z along the span.
# The shell's rings, each a station that its joint goes right round: the author's, but the last, which is the D.Va's.
RINGS = (3.18, 2.905, 2.55, 2.33, 2.085, 1.83, 1.417, 0.955, 0.652, 0.14, -0.376, -1.03, -1.44, -1.83, -2.45)
# Its lengthwise joints: (first x, last x, where the arc is measured from, (x, arc) ...), the arc in metres round the
# section, negative on the left side; -9 is the stern. Measured on the plain skin's lines, each side's its own.
STERN = -9.0
LONGS = (
    # along the spine, aft of the cockpit
    (STERN, 0.652, 'spine', ((-3.1, -0.032), (0.7, -0.032))),
    # along the keel, under the nose
    (2.33, 3.18, 'keel', ((2.3, 0.014), (3.2, 0.014))),
    # the upper joint, from the nose to the step abaft the cockpit, and from there to the stern
    (-1.03, 2.905, 'keel', ((-1.03, -0.765), (-0.75, -0.814), (-0.50, -0.863), (-0.25, -0.923), (0.00, -0.987),
                            (0.25, -1.049), (0.50, -1.106), (0.75, -1.159), (1.00, -1.200), (1.25, -1.239),
                            (1.50, -1.246), (1.75, -1.245), (2.00, -1.233), (2.25, -1.205), (2.50, -1.104),
                            (2.75, -1.012), (2.905, -0.967))),
    (-1.03, 2.905, 'keel', ((-1.03, 0.800), (-0.75, 0.845), (-0.50, 0.903), (-0.25, 0.967), (0.00, 1.026),
                            (0.25, 1.084), (0.50, 1.139), (0.75, 1.192), (1.00, 1.234), (1.25, 1.271), (1.50, 1.279),
                            (1.75, 1.268), (2.00, 1.245), (2.25, 1.211), (2.50, 1.120), (2.75, 1.039), (2.905, 0.997))),
    (STERN, -1.03, 'keel', ((-3.08, 0.0), (-2.96, -0.043), (-2.75, -0.097), (-2.50, -0.188), (-2.25, -0.285),
                            (-2.00, -0.382), (-1.75, -0.477), (-1.50, -0.568), (-1.25, -0.659), (-1.03, -0.727))),
    (STERN, -1.03, 'keel', ((-3.08, 0.0), (-2.96, 0.050), (-2.67, 0.155), (-2.50, 0.214), (-2.25, 0.305),
                            (-2.00, 0.396), (-1.75, 0.485), (-1.50, 0.572), (-1.25, 0.657), (-1.03, 0.724))),
    # the middle joint: along the nose, and between two rings abaft the cockpit
    (1.417, 3.18, 'keel', ((1.417, -0.927), (1.50, -0.923), (1.75, -0.910), (2.00, -0.892), (2.25, -0.868),
                           (2.50, -0.803), (2.75, -0.743), (3.00, -0.690), (3.18, -0.600))),
    (1.417, 3.18, 'keel', ((1.417, 0.928), (1.50, 0.926), (1.75, 0.922), (2.00, 0.915), (2.25, 0.900), (2.50, 0.825),
                           (2.75, 0.752), (3.00, 0.687), (3.18, 0.610))),
    (-1.44, -0.376, 'keel', ((-1.44, -0.406), (-1.25, -0.456), (-1.00, -0.512), (-0.75, -0.570), (-0.50, -0.623),
                             (-0.376, -0.650))),
    (-1.44, -0.376, 'keel', ((-1.44, 0.433), (-1.25, 0.485), (-1.00, 0.535), (-0.75, 0.582), (-0.50, 0.624),
                             (-0.376, 0.645))),
    # the nose's lower joint
    (1.417, 3.18, 'keel', ((1.417, -0.727), (1.50, -0.723), (1.75, -0.709), (2.00, -0.694), (2.25, -0.674),
                           (2.50, -0.603), (2.65, -0.562), (2.86, -0.550), (3.00, -0.535), (3.18, -0.483))),
    (1.417, 3.18, 'keel', ((1.417, 0.750), (1.50, 0.748), (1.75, 0.742), (2.00, 0.725), (2.25, 0.703), (2.50, 0.630),
                           (2.66, 0.587), (2.87, 0.572), (3.00, 0.551), (3.18, 0.490))),
    # the lowest joint, from the stern to the lower wing's fairing
    (STERN, 1.417, 'keel', ((-3.02, 0.0), (-2.53, -0.074), (-2.25, -0.116), (-2.00, -0.153), (-1.75, -0.189),
                            (-1.50, -0.226), (-1.25, -0.260), (-1.03, -0.276), (-0.69, -0.307), (-0.50, -0.331),
                            (-0.25, -0.356), (0.00, -0.376), (0.25, -0.398), (0.50, -0.425), (0.75, -0.453),
                            (1.00, -0.466), (1.25, -0.473), (1.417, -0.478))),
    (STERN, 1.417, 'keel', ((-3.02, 0.0), (-2.52, 0.109), (-2.25, 0.151), (-2.00, 0.189), (-1.75, 0.227),
                            (-1.50, 0.264), (-1.25, 0.298), (-1.03, 0.308), (-0.69, 0.323), (-0.50, 0.344),
                            (-0.25, 0.369), (0.00, 0.389), (0.25, 0.408), (0.50, 0.429), (0.75, 0.453), (1.00, 0.476),
                            (1.18, 0.491), (1.417, 0.500))),
)
JOINT_SHADE, PINS_SHADE = 0.36, 0.32    # how dark a joint and a pin are drawn in the colour: this paint is darker
OVER_PAINT = 0.35                       # than the D.Va's; and how much of that a coat of paint hides
COCKPIT = (1.0, 0.72)                   # the middle of its rim, as seen from the side
# The sag between two ribs, before the fleet's exaggeration: deeper than the D.Va's 2.2 mm, as plain paint hides
# nothing and shows less than a printed pattern does.
DEPTH = 0.0036
# The wings: the D.Va's ribs, for a half span of 4.51 m above (its 4.47) and 4.30 below.
UPPER = dict(root=2.37, spars=(0.22, 0.84), depth=DEPTH, riblets=0.0,
             ribs=(0.0, 0.40, 0.772, 1.061, 1.327, 1.607, 1.867, 2.156, 2.426, 2.717, 3.050, 3.403, 3.766, 4.029, 4.25))
LOWER = dict(root=99.0, spars=(0.30, ), depth=DEPTH, riblets=0.0,
             ribs=(0.30, 0.635, 0.966, 1.303, 1.64, 1.99, 2.33, 2.666, 3.032, 3.337, 3.662, 3.96, 4.2))
LEVEL = 0.5                             # the upper wing is above this, the lower below
HINGE = (2.37, 1.262, 0.0642)           # the ailerons' hinge: x at its inboard end, and its sweep a metre of span
RADIATOR = ((1068, 14, 1172, 196), (1060, 418, 1164, 600))      # in the wings' sheet, above and below, in texels
# The tail, by eye: the elevator's ribs along the span, the rudder's cross tubes by height.
ELEVATOR_RIBS = (0.0, 0.26, 0.52, 0.78, 1.04)
RUDDER_RIBS = (0.46, 0.69, 0.92)


SEEN = {}                               # what body() laid out, for albatros_joints.py to check


def structure(b, hull):
    """The joints, the pins and the metal that the paint has, each the picture's size: read from the file, which is
    made once from the plain skin."""
    if not os.path.exists(STRUCTURE):
        img = np.asarray(Image.open(BARE).convert('RGB').resize((SIZE, SIZE), Image.LANCZOS))
        joint, pins = al.painted(img, b.inside)
        # the grey-green against the varnished wood
        rgb = img.astype(np.int16)
        grey = hull & (rgb[..., 0] - rgb[..., 2] < 38)
        grey = ndimage.binary_closing(ndimage.binary_opening(grey, iterations=1), iterations=2)
        labels, count = ndimage.label(grey)
        sizes = ndimage.sum(grey, labels, range(1, count + 1))
        grey = np.isin(labels, np.flatnonzero(sizes > 150) + 1)       # the panels and fittings, not the specks
        out = np.stack([joint * 255, pins * 255, grey * 255.0], -1)
        os.makedirs(os.path.dirname(STRUCTURE), exist_ok=True)
        Image.fromarray(np.round(out).astype(np.uint8), 'RGB').save(STRUCTURE, optimize=True)
    s = np.asarray(Image.open(STRUCTURE).convert('RGB')).astype(np.float32) / 255
    return s[..., 0], s[..., 1], s[..., 2] > 0.5


def body(b, fl):
    """The fuselage sheet: the shell, its metal, the fins and the tailplane, the elevator and rudder, the spinner."""
    x, y, z = b.P[..., 0], b.P[..., 1], b.P[..., 2]
    zero = np.zeros(x.shape, np.float32)
    none = zero > 1
    elevator, rudder = b.inside & (b.part == ELEVATOR), b.inside & (b.part == RUDDER)
    spinner = b.inside & (b.part == HUB)
    hull, plane, fin, skid = none.copy(), none.copy(), none.copy(), none.copy()
    for m, lo, hi in al.pieces(b.inside & np.isin(b.part, (BODY, TAIL)), b):
        if hi[1] - lo[1] < 0.06 and hi[2] - lo[2] > 1.5:
            plane |= m
        elif hi[2] - lo[2] < 0.08:
            if hi[1] < -0.15:
                skid |= m
            else:
                fin |= m                                             # the fin above, and the one below, at the skid
        else:
            hull |= m
    painted, heads, metal = structure(b, hull)
    metal = metal & hull
    lines = al.girth(b, hull)
    top, bottom = al.interp(lines[0], x), al.interp(lines[1], x)
    s = np.clip((y - (top + bottom) / 2) / np.maximum((top - bottom) / 2, 0.02), -1.0, 1.0)

    # --- the shell, laid out on the model, and the metal that lies on it
    # Left to the paint the joints hardly showed, and stopped at every cross: the side was one empty sheet. Each is
    # a whole line here, in the relief, the gloss and, as the D.Va's, the colour; a pin is one round dome.
    shell = hull & ~metal
    joint, pins = al.laid(b, al.section(b, hull, lines), RINGS, LONGS)
    joint, pins = joint * shell, pins * ndimage.binary_erosion(shell, iterations=2)
    # the fins and the tailplane are flat boards: theirs stay the author's, joined across their gaps
    flat = fin | plane
    own, rest = al.joined(painted * flat, flat)
    rest = np.maximum(own, rest)
    dowels = al.domes(heads * flat) * flat
    h = -0.0006 * joint - 0.0006 * own - 0.0004 * (rest - own) - 0.0005 * (pins + dowels)
    lap, studs, edges = al.overlay(b, metal | ~hull, x, y, pitch=0)
    near_hull = ndimage.binary_erosion(hull, iterations=6)
    edges = edges * near_hull
    h = h + np.where(near_hull, lap, lap.max() * metal)
    ply = (hull & ~metal) | fin
    tone = al.panels(ply, np.maximum(joint, own))
    SEEN.update(joint=joint, pins=pins, hull=hull, shell=shell)

    # --- the elevator and the rudder: cloth over steel tube, and the open hinges
    tape, crest, hollow = zero.copy(), zero.copy(), zero.copy()
    out = al.frame_cloth(b, np.abs(z), x, ELEVATOR_RIBS, al.rim(elevator, b), 0.0024)
    h, tape, crest, hollow = (np.where(elevator, new, old) for new, old in zip(out, (h, tape, crest, hollow)))
    out = al.frame_cloth(b, y, x, RUDDER_RIBS, al.rim(rudder, b), 0.0012)
    h, tape, crest, hollow = (np.where(rudder, new, old) for new, old in zip(out, (h, tape, crest, hollow)))
    gap = np.maximum(al.along_edge(elevator, plane, b) + al.along_edge(plane, elevator, b),
                     al.along_edge(rudder, fin, b) + al.along_edge(fin, rudder, b))
    h = h + al.open_hinge(gap)

    # --- paint: the tailplane's, over plywood; the spinner, the skid
    plain = spinner | skid | plane
    h = np.where(spinner | skid, 0.0, h)

    # hands and boots about the cockpit; the belly's oil and dust
    cx, cy = COCKPIT
    handled = np.where(hull, band(np.hypot(x - cx, y - cy), 0.12, 0.35), 0.0)
    grimy = np.where(hull, smoothstep(-0.45, -0.9, s) * smoothstep(-2.6, 0.5, x), 0.0)
    K = dict(ply=ply, metal=metal, plain=plain, fabric=elevator | rudder, under=(elevator & (b.N[..., 1] < 0)),
             upright=hull | fin | rudder | skid, joint=np.maximum(joint, rest), pins=np.clip(pins + dowels, 0, 1),
             studs=studs, edges=edges, tape=tape, hollow=hollow, crest=crest, gap=gap, handled=handled, grimy=grimy,
             tone=tone, drawn=(hull | flat | spinner | skid).astype(np.float32),
             joints_drawn=(flat & (rest > own)).astype(np.float32), pins_drawn=zero, tone_shade=0.07,
             joint_shade=JOINT_SHADE, pins_shade=PINS_SHADE)
    gloss, refl, shade = al.finish(b, fl, K, (1 + VARNISHED) ** 4)
    # a spinner is polished; the tailplane's paint is the wings', on a smooth board
    gloss = np.where(spinner, np.minimum(gloss * 1.6, (1 + VARNISHED) ** 4), gloss)
    gloss = np.where(plane, gloss * 0.65, gloss)
    # what the colour needs besides: where the author's lines and pins are, to take out, and how dark the new ones are
    old = shell & ndimage.binary_dilation((painted > 0.25) | (heads > 0.25), iterations=1)
    drawn = (1 - JOINT_SHADE * joint) * (1 - PINS_SHADE * np.clip(pins, 0, 1))
    return (al.maps(b, h, gloss, refl, shade, VARNISHED, sharp=(ply | metal | plain) & (ndimage.gaussian_filter(gap, 2.0) < 0.02)),
            ab.pad(elevator | rudder, b.inside, reach=4), old, drawn)


def soften(old, drawn):
    """What is done to a skin before it is shaded (call it after body): the author's joints and pins are taken out of
    the shell, filled from the wood or the paint beside them, and over paint the new ones are drawn at two thirds of their strength: a coat of paint
    fills a joint, and a dark line through a white cross is too loud. The shade that follows darkens by `drawn`;
    this lightens by as much of it as the paint hides."""
    shell = SEEN['shell']

    def before(img):
        img = cv2.inpaint(img, old.astype(np.uint8), 3, cv2.INPAINT_TELEA)
        # the rings that are too faint for the structure's file to hold: thin upright lines a little darker than
        # what is 3 texels to either side, 15 texels long or more (the wood's grain runs the other way)
        grey = ndimage.uniform_filter1d(img.astype(np.float32).mean(-1), 9, axis=0)
        dip = np.minimum(np.roll(grey, 3, 1), np.roll(grey, -3, 1)) - grey
        faint = ndimage.binary_opening((dip > 3) & (dip < 30) & shell, structure=np.ones((15, 1), bool))
        faint = ndimage.binary_dilation(faint, structure=np.ones((1, 3), bool)) & shell
        img = cv2.inpaint(img, faint.astype(np.uint8), 3, cv2.INPAINT_TELEA)
        r, g, bl = (np.maximum(img[..., k].astype(np.float32), 1.0) for k in range(3))
        wood = band(g / r - 0.66, 0.07, 0.05) * band(bl / r - 0.32, 0.10, 0.06)      # varnished ply's colour
        paint = np.clip(ndimage.gaussian_filter(1.0 - wood, 1.5), 0.0, 1.0)
        return img.astype(np.float32) * (drawn ** (-OVER_PAINT * paint))[..., None]
    return before


MAT = """{
	diffusemap aircraft/albatros-d3/%s
	normalmap aircraft/albatros-d3/%s_norm
	specularmap aircraft/albatros-d3/%s_spec
	roughness 1
	specularity %g
}
"""


def main():
    directory = sys.argv[1] if len(sys.argv) > 1 else DIRECTORY
    fl = al.fields()
    stamp_path = os.path.join(directory, 'relief.json')
    stamp = json.load(open(stamp_path)) if os.path.exists(stamp_path) else {}

    b = ab.bake(directory, FILES, ('fuse', ), SIZE)
    ((sx, sy), refl, alpha, shade), cloth, old, drawn = body(b, fl)
    # a PNG, flat between the seams (albatros.save_normals); acsurfaces.py's JPEG, which a rebuild writes, goes
    al.save_normals(sx, sy, os.path.join(directory, 'fuse_norm.png'))
    if os.path.exists(os.path.join(directory, 'fuse_norm.jpg')):
        os.remove(os.path.join(directory, 'fuse_norm.jpg'))
    al.save_specular(refl, alpha, os.path.join(directory, 'fuse_spec.png'))
    for material, (skin, specularity) in LIVERIES.items():
        al.shaded(directory, stamp, skin, shade, before=soften(old, drawn))
        if skin in MATT:
            al.save_specular(refl * MATT[skin], alpha, os.path.join(directory, skin + '_spec.png'))
        with open(os.path.join(directory, material + '.mat'), 'w') as f:
            f.write(MAT % (skin, 'fuse', skin if skin in MATT else 'fuse', specularity))

    b = ab.bake(directory, FILES, ('wings1', ), SIZE)
    plates = np.zeros((SIZE, SIZE), bool)
    for x0, y0, x1, y1 in RADIATOR:
        plates[y0:y1, x0:x1] = True
    ((sx, sy), refl, alpha, shade), padded, cloth = al.flying(b, fl, dict(
        upper=UPPER, lower=LOWER, level=LEVEL, hinge=HINGE, ailerons=(AIL_L, AIL_R), specularity=WINGS, plates=plates, tapes=0.3, hollows=1.5))
    ab.save_normals(ab.encode_normals(sx, sy), os.path.join(directory, 'wings1_norm.jpg'))
    ab.save_specular(refl, alpha, os.path.join(directory, 'wings1_spec.png'))
    for material, skin in WING_LIVERIES.items():
        al.shaded(directory, stamp, skin, shade)
        with open(os.path.join(directory, material + '.mat'), 'w') as f:
            f.write(MAT % (skin, 'wings1', 'wings1', WINGS))

    with open(stamp_path, 'w') as f:
        json.dump(stamp, f, indent=1, sort_keys=True)
        f.write('\n')


if __name__ == '__main__':
    main()
