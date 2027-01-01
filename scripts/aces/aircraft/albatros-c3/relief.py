"""The Albatros C.III as a built thing: the normal and specular maps of its plywood fuselage, its tail and its wings,
drawn from where each texel lies on the aircraft, and its engine's gloss.

    python3 -I -B scripts/aces/aircraft/albatros-c3/relief.py [directory]

Its maps came from acdetail.py: the fuselage's relief was the paint's own dots and scratches, its gloss one value for
varnish, paint and metal alike, and the wings' ridges an even comb, 0.34 m apart, that matched neither the trailing
edges' cusps nor the paint's ribs. Here the structure is placed in metres on the model (acskinbake.py), with the tools
of aircraft/albatros.py, which says what an Albatros is built of.

The fuselage is a box of four boards, each a chart of the sheet: two sides, the deck and the belly. Its author drew
the joints, as lines ruled in the sheet. The rings are laid out on the model, as the other Albatroses' are
(albatros.section, albatros.laid): a ring is one station along x, measured to from where a texel lies on the aircraft,
so that it meets itself across the four corners, and runs through every cross, field and band. Their places are the
author's, measured once (RINGS). His own rings are taken out of the colour, and each
is drawn there anew, dark on varnished wood and softer over paint (albatros.relined), with a row of pins either side.
What else he drew stays his, in the colour, and takes its relief and its gloss from where the paint has it
(albatros.painted), each line made whole (albatros.joined) and its loose ends run on to the joint or the fitting
ahead (albatros.run_on): the nose's panels, the hatches' frames under the belly, the rail along each side. A line
of his that still ends in open ply is left to the paint, with no relief (albatros.closed). Each panel
that the joints close has a tone of its own, in the gloss and a little in the colour. The metal and the openings are
read from the paint, by their colour.

- fuselage: varnished plywood, flat between its joints, one gloss a panel;
- the nose, the deck about the engine, the hatches and the fittings, in grey-green: paint on metal, a lap at their
  edge; the tank over the centre section, the nose's plate and the other small parts of the sheet: paint, smooth;
- wings: linen that sags between the ribs, a tape over each rib, the ailerons' hinge and ends open; underneath the
  same, and the spars on which the cloth lies. The sag is the D.III's (DEPTH);
- tailplane, fin, elevator and rudder: linen over steel tube, as the paint has them, with an open gap at each hinge.

From the model: each piece's outline, the wings' edges at every station, the ailerons' hinge, and the ribs, which
stand at the cusps of the scalloped trailing edges (nine of the upper wing's and fifteen of the lower's are there to
measure, 0.38 m apart; the rest go on at that pitch). The paint's ribs are at those cusps too, with a fainter line
between each two, which stays paint. By eye: the tail's ribs.

The engine has a sheet of its own (mercedes160), of black enamelled cylinders, bare aluminium, copper and brass, which
acdetail.py classed as one bare metal: every texel reflected as steel does, under a material that is no metal, and the
black enamel shone grey. Its specular map is made here from the colour of each texel: bare metal reflects as metal,
copper and brass in their own colour, enamel and rubber as a dielectric, glossy or dull. Its relief is left as it was.

Which texels are metal, and where the author's lines and pins are, is read once from the skin as it was before this
script first shaded it, into src/aces/aircraft/albatros-c3/albatros_ciii_f_structure.png (red: lines, green: pins,
blue: metal), and from that file after.

The livery shares the maps. The script runs last in rebuild.sh; run again it changes nothing, as a stamp
(relief.json) says which diffuse maps are shaded. The maps are made for `roughness 1`; the fuselage's are written as
albatros.py's save_normals and save_specular say, for a sharp finish.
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
AIRCRAFT = 'albatros-c3'
DIRECTORY = os.path.join(ROOT, 'target', 'aces', 'models', 'aircraft', AIRCRAFT)
STRUCTURE = os.path.join(ROOT, 'src', 'aces', 'aircraft', AIRCRAFT, 'albatros_ciii_f_structure.png')
FILES = ['albatros-c3.obj', 'tail.obj', 'elevator.obj', 'rudder.obj', 'wing-left.obj', 'wing-right.obj',
         'aileron-left.obj', 'aileron-right.obj', 'observer-post.obj']
BODY, TAIL, ELEVATOR, RUDDER, WING_L, WING_R, AIL_L, AIL_R, POST = range(9)
SIZE = 2048

# The materials, each with its diffuse map. Varnish's sharpest highlight is (1 + 3)^4 = 256, the linen's
# (1 + 2.75)^4 = 198, as the D.III's.
VARNISHED = 3.0
WINGS = 2.75
LIVERIES = ('albatros_ciii_f', 'albatros_ciii_f-c1359')
WING_LIVERIES = ('albatros_ciii_w', 'albatros_ciii_w-c1359')

# The structure, in the model's metres: x forward, y up, z along the span.
# The fuselage's rings, each a station along x that its joint goes right round, where its author ruled them. He drew
# the last of them and the fourth across the deck and the belly alone; the deck rolls over into the sides with no
# corner, where a ring that stopped would stop in open ply, so these go right round as the others do.
RINGS = (2.426, 1.352, 0.28, -0.562, -1.55, -2.524)
JOINT_SHADE, PINS_SHADE = 0.34, 0.30    # how dark a joint and a pin are drawn in the colour
OVER_PAINT = 0.35                       # and how much of that a coat of paint hides
WOOD = ((0.75, 0.08), (0.45, 0.12))     # the varnished ply's colour: green to red, blue to red, each with its half width
COCKPITS = ((1.85, 0.62), (0.80, 0.62)) # the middle of each rim, as seen from the side
# The wings: ribs at the trailing edges' cusps, and on at that pitch where the model's edge is straight (the centre
# section, the ailerons); two spars in each wing. The sag between two ribs is the D.III's.
DEPTH = 0.0036
UPPER = dict(root=3.62, spars=(0.25, 1.00), depth=DEPTH, riblets=0.0,
             ribs=(0.03, 0.30, 0.58, 0.98, 1.34, 1.72, 2.12, 2.50, 2.87, 3.26, 3.63, 4.01, 4.39, 4.77, 5.15, 5.53,
                   5.90))
LOWER = dict(root=99.0, spars=(0.25, 1.00), depth=DEPTH, riblets=0.0,
             ribs=(0.58, 0.85, 1.21, 1.59, 2.02, 2.35, 2.72, 3.14, 3.48, 3.79, 4.13, 4.51, 4.91, 5.31, 5.67))
LEVEL = 0.6                             # the upper wing is above this, the lower below
HINGE = (3.62, 1.483, 0.0)              # the ailerons' hinge: x at its inboard end, and its sweep a metre of span
# The tail, by eye: the tailplane's and the elevator's ribs along the span, the fin's posts along x, the rudder's
# cross tubes by height.
TAIL_RIBS = (0.0, 0.31, 0.62, 0.93)
FIN_POSTS = (-3.45, -2.95, -2.45, -1.95)
RUDDER_RIBS = (0.20, 0.45, 0.70, 0.92)


SEEN = {}                               # what body() laid out, for albatros_joints.py to check


def structure(b, hull, deck, directory):
    """The joints, the pins and the metal that the paint has, each the picture's size: read from the file, which is
    made once from the skin as it was before it was shaded."""
    if not os.path.exists(STRUCTURE):
        stamp = os.path.join(directory, 'relief.json')
        if os.path.exists(stamp) and LIVERIES[0] in json.load(open(stamp)):
            sys.exit('%s is gone, and the skin is shaded: bring back either' % STRUCTURE)
        img = np.asarray(Image.open(os.path.join(directory, LIVERIES[0] + '.jpg')).convert('RGB'))
        rgb = img.astype(np.int16)
        light = rgb.sum(-1)
        # a marking is no structure: a cross, its field, a chevron and the oil's stains are broad, and not of the
        # wood's or the metal's colour; the author's lines are thin
        r, g, bl = (np.maximum(rgb[..., k], 1).astype(np.float32) for k in range(3))
        wooden = (np.abs(g / r - WOOD[0][0]) < 0.12) & (np.abs(bl / r - WOOD[1][0]) < 0.17) & (light > 250)
        greyish = (rgb[..., 0] - rgb[..., 2] < 38) & (light > 240) & (light < 560)
        marking = ndimage.binary_dilation(ndimage.binary_opening(hull & ~wooden & ~greyish, iterations=3), iterations=7)
        joint, pins = al.painted(img, hull)
        joint, pins = joint * ~marking, pins * ~marking
        # the grey-green against the varnished wood, and the engine's bay, which is black
        # all of the deck ahead of the first ring is the engine's cowl, its black bay and its oil with it
        grey = hull & (greyish | (deck & (b.P[..., 0] > RINGS[0] + 0.004)))
        grey = ndimage.binary_closing(ndimage.binary_opening(grey, iterations=1), iterations=2)
        labels, count = ndimage.label(grey)
        sizes = ndimage.sum(grey, labels, range(1, count + 1))
        grey = np.isin(labels, np.flatnonzero(sizes > 150) + 1)       # the panels and fittings, not the specks
        out = np.stack([joint * 255, pins * 255, grey * 255.0], -1)
        os.makedirs(os.path.dirname(STRUCTURE), exist_ok=True)
        Image.fromarray(np.round(out).astype(np.uint8), 'RGB').save(STRUCTURE, optimize=True)
    s = np.asarray(Image.open(STRUCTURE).convert('RGB')).astype(np.float32) / 255
    return s[..., 0], s[..., 1], s[..., 2] > 0.5


def body(b, fl, directory=DIRECTORY):
    """The fuselage sheet: the four boards, their metal, and the small painted parts."""
    x, y, z = b.P[..., 0], b.P[..., 1], b.P[..., 2]
    zero = np.zeros(x.shape, np.float32)
    none = zero > 1
    # the hull's boards are the long pieces: the sides stand upright, the deck and the belly lie across
    hull, across = none.copy(), none.copy()
    for m, lo, hi in al.pieces(b.inside & np.isin(b.part, (BODY, TAIL)), b):
        if hi[0] - lo[0] > 1.5 and m.sum() > 30000:
            hull |= m
            if hi[2] - lo[2] > 0.45:
                across |= m
    painted, heads, metal = structure(b, hull, across & (y > 0.1), directory)
    metal = metal & hull
    lines = al.girth(b, hull)
    top, bottom = al.interp(lines[0], x), al.interp(lines[1], x)
    s = np.clip((y - (top + bottom) / 2) / np.maximum((top - bottom) / 2, 0.02), -1.0, 1.0)

    # --- the shell: its rings laid out on the model, a row of pins either side, and the metal over it
    shell = hull & ~metal
    inner = ndimage.binary_erosion(shell, iterations=2)
    arcs = al.section(b, hull, lines)
    joint, pins = al.laid(b, arcs, RINGS, ())
    joint, pins = joint * shell, pins * inner
    # what else the author drew stays his: each line made whole, and its loose ends run on to what lies ahead; a
    # line that still ends in open ply is left to the paint. His rings are where the new ones are, within a few
    # texels, and go
    ringed = none.copy()
    for station in RINGS:
        ringed |= np.abs(x - station) < 0.035
    upright = ndimage.binary_dilation(ndimage.binary_opening(painted > 0.25, structure=np.ones((11, 1), bool)),
                                      iterations=2)
    his_rings = ringed & upright & shell
    own, rest = al.joined(painted * ~his_rings, shell, reach=16, far=60, meet=0)     # two hatches in a row are two
    own = al.closed(al.run_on(own * shell, joint, shell), joint, shell, hull & ~shell)
    dowels = al.domes(heads * inner * ~ringed) * inner
    h = -0.0006 * joint - 0.0006 * own - 0.0005 * (pins + dowels)
    lap, studs, edges = al.overlay(b, metal | ~hull, x, y, pitch=0)
    near_hull = ndimage.binary_erosion(hull, iterations=6)
    edges = edges * near_hull
    h = h + np.where(near_hull, lap, lap.max() * metal)
    every = np.maximum(joint, own)
    tone = al.panels(shell, every) * shell
    SEEN.update(joint=every, pins=pins, hull=hull, shell=shell)

    # --- paint: the tank, the nose's plate, the gunner's post and the other small parts
    plain = b.inside & ~hull
    h = np.where(plain, 0.0, h)

    # hands and boots about the cockpits; the belly's oil and dust
    handled = zero.copy()
    for cx, cy in COCKPITS:
        handled = np.maximum(handled, np.where(hull, band(np.hypot(x - cx, y - cy), 0.12, 0.35), 0.0))
    grimy = np.where(hull, smoothstep(-0.45, -0.9, s) * smoothstep(-2.6, 0.5, x), 0.0)
    K = dict(ply=shell, metal=metal, plain=plain, fabric=none, under=none, upright=hull & ~across,
             joint=every, pins=np.clip(pins + dowels, 0, 1), studs=studs, edges=edges, tape=zero, hollow=zero,
             crest=zero, gap=zero, handled=handled, grimy=grimy, tone=tone, drawn=b.inside.astype(np.float32),
             joints_drawn=(own > joint).astype(np.float32), pins_drawn=(dowels > pins).astype(np.float32),
             tone_shade=0.07, joint_shade=JOINT_SHADE, pins_shade=PINS_SHADE)
    gloss, refl, shade = al.finish(b, fl, K, (1 + VARNISHED) ** 4)
    # what the colour needs besides: where the author's rings and their pins are, to take out, and how dark the new
    # ones are
    old = shell & ringed & ndimage.binary_dilation(his_rings | (heads > 0.25), iterations=1)
    drawn = (1 - JOINT_SHADE * joint) * (1 - PINS_SHADE * np.clip(pins, 0, 1))
    return al.maps(b, h, gloss, refl, shade, VARNISHED, sharp=shell | metal | plain), old, drawn


def wings(b, fl):
    """The wings' sheet: the two wings and the ailerons, as albatros.flying draws them, and the tail."""
    x, y, z = b.P[..., 0], b.P[..., 1], b.P[..., 2]
    zero = np.zeros(x.shape, np.float32)
    none = zero > 1
    of_tail = np.isin(b.part, (TAIL, ELEVATOR, RUDDER))
    tail = b.inside & of_tail
    plane, fin = none.copy(), none.copy()
    for m, lo, hi in al.pieces(b.inside & (b.part == TAIL), b):
        if hi[2] - lo[2] > 0.5:
            plane |= m
        else:
            fin |= m
    elevator, rudder = b.inside & (b.part == ELEVATOR), b.inside & (b.part == RUDDER)
    # the body's pieces here: the centre section's cloth, and two small strips of paint
    plates = none.copy()
    for m, lo, hi in al.pieces(b.inside & (b.part == BODY), b):
        if hi[0] - lo[0] < 0.5 or hi[1] < LEVEL:
            plates |= m
    cloth = b.inside & ~tail & ~plates
    under = (al.undersides(b, cloth & (y > LEVEL)) | al.undersides(b, cloth & (y <= LEVEL))
             | al.undersides(b, plane | elevator))
    (slope, refl, alpha, shade), padded, cloth = al.flying(b, fl, dict(
        upper=UPPER, lower=LOWER, level=LEVEL, hinge=HINGE, ailerons=(AIL_L, AIL_R), specularity=WINGS,
        plates=plates | tail, tapes=0.3, hollows=1.5, under=under))

    # --- the tail: linen over steel tube, and the open hinges
    h, tape, crest, hollow = zero.copy(), zero.copy(), zero.copy(), zero.copy()
    level = plane | elevator
    for mask, span, along, stations, depth in ((plane, np.abs(z), x, TAIL_RIBS, 0.0024),
                                               (elevator, np.abs(z), x, TAIL_RIBS, 0.0024),
                                               (fin, x, y, FIN_POSTS, 0.0014), (rudder, y, x, RUDDER_RIBS, 0.0014)):
        rim = np.minimum(al.rim(mask & under, b) + 9.0 * ~(mask & under), al.rim(mask & ~under, b) + 9.0 * ~(mask & ~under))
        out = al.frame_cloth(b, span, along, stations, rim, depth)
        h, tape, crest, hollow = (np.where(mask, new, old) for new, old in zip(out, (h, tape, crest, hollow)))
    tape = 0.45 * tape                                               # on plain paint a tape shows more than on a pattern
    gap = np.maximum(al.along_edge(elevator, plane, b) + al.along_edge(plane, elevator, b),
                     al.along_edge(rudder, fin, b) + al.along_edge(fin, rudder, b))
    h = h + al.open_hinge(gap)
    K = dict(ply=none, metal=none, plain=none, fabric=tail, under=level & under, upright=fin | rudder,
             joint=zero, pins=zero, studs=zero, edges=zero, tape=tape, hollow=hollow, crest=crest, gap=gap,
             handled=zero, grimy=zero, tone=zero)
    gloss, refl_, shade_ = al.finish(b, fl, K, (1 + WINGS) ** 4)
    shade_ = shade_ * (1 - 0.12 * 1.5 * np.clip(hollow, 0, 1) * tail)           # as the wings' bays (`hollows`)
    slope_, refl_, alpha_, shade_ = al.maps(b, h, gloss, refl_, shade_, WINGS)
    # each texel takes the maps of the part that lies nearest it in the picture
    near = ndimage.distance_transform_edt(~b.inside, return_indices=True)[1]
    of_tail = tail[near[0], near[1]]
    pick = lambda mine, theirs: np.where(of_tail if mine.ndim == 2 else of_tail[..., None], mine, theirs)
    slope = (pick(slope_[0], slope[0]), pick(slope_[1], slope[1]))
    return slope, pick(refl_, refl), pick(alpha_, alpha), pick(shade_, shade)


ENGINE = 3.25                           # the engine's specularity, as Jay saved it; its roughness stays 3
ENGINE_FILES = ('albatros-c3.obj', )


def engine(directory):
    """The engine sheet's specular map, texel by texel, from the colour that each has: pale grey is bare aluminium
    and steel, which reflect as metal; the warm browns are copper and brass, tarnished, which reflect in their own
    colour; black is stove enamel, a glossy dielectric, and the dark greys between are oiled, dull paint. Returns
    nothing; prints the bare metal's share of the faces that wear the sheet, of their area on the model, and of the
    texels they use."""
    img = np.asarray(Image.open(os.path.join(directory, 'mercedes160.jpg')).convert('RGB')).astype(np.float32)
    soft = ndimage.gaussian_filter(img, (1.5, 1.5, 0))               # a texel's class is its neighbourhood's
    lum = soft @ np.array((0.2126, 0.7152, 0.0722), np.float32)
    r, g = np.maximum(soft[..., 0], 1.0), np.maximum(soft[..., 1], 1.0)
    warm = smoothstep(1.15, 1.35, r / g) * smoothstep(25.0, 45.0, lum)
    bright = smoothstep(75.0, 125.0, lum) * (1 - warm)
    bare = np.maximum(bright, warm)
    tint = soft / np.maximum(lum[..., None], 1.0)
    # a dielectric under it all: enamel where it is black, duller as it greys with oil and dust
    refl = np.full(lum.shape + (3, ), 0.04, np.float32)
    gloss = 90.0 * np.exp(-1.6 * smoothstep(30.0, 75.0, lum))
    # aluminium and steel, cast and turned: 0.55, a little of its own colour, brighter where it is rubbed
    metal = 0.55 * (0.75 + 0.25 * tint) * np.clip(lum / 150.0, 0.7, 1.1)[..., None]
    refl = refl + (metal - refl) * bright[..., None]
    gloss = gloss + (45.0 * np.clip(lum / 150.0, 0.6, 1.2) - gloss) * bright
    # copper and brass: their colour is what they reflect
    copper = np.array((0.60, 0.36, 0.25), np.float32) * np.clip(lum / 45.0, 0.6, 1.4)[..., None]
    refl = refl + (copper - refl) * warm[..., None]
    gloss = gloss + (30.0 - gloss) * warm
    gloss = np.clip(gloss, 4.0, (1 + ENGINE) ** 4)
    al.save_specular(refl, ab.gloss_alpha(gloss, ENGINE), os.path.join(directory, 'mercedes160_spec.png'))
    # the bare metal's share
    faces = area = texels = 0
    share = [0, 0.0, 0]
    for name in ENGINE_FILES:
        P, T, N, M = ab.read_obj(os.path.join(directory, name))
        k = M == 'mercedes160'
        P, T = P[k], T[k]
        t = T - np.floor(T.min(1, keepdims=True) + 1e-6)
        c = t.mean(1)
        on = bare[np.clip(((1 - c[:, 1]) * SIZE).astype(int), 0, SIZE - 1), np.clip((c[:, 0] * SIZE).astype(int), 0, SIZE - 1)] > 0.5
        a = np.linalg.norm(np.cross(P[:, 1] - P[:, 0], P[:, 2] - P[:, 0]), axis=1) / 2
        e1, e2 = t[:, 1] - t[:, 0], t[:, 2] - t[:, 0]
        px = np.abs(e1[:, 0] * e2[:, 1] - e1[:, 1] * e2[:, 0]) / 2 * SIZE * SIZE
        faces, area, texels = faces + len(P), area + a.sum(), texels + px.sum()
        share = [share[0] + int(on.sum()), share[1] + a[on].sum(), share[2] + px[on].sum()]
    print('engine: bare metal is %d of %d faces (%.0f%%), %.2f of %.2f m2 (%.0f%%), %.0f%% of the texels drawn'
          % (share[0], faces, 100 * share[0] / faces, share[1], area, 100 * share[1] / area, 100 * share[2] / texels))


MAT = """{
	diffusemap aircraft/albatros-c3/%s
	normalmap aircraft/albatros-c3/%s_norm
	specularmap aircraft/albatros-c3/%s_spec
	roughness 1
	specularity %g
}
"""


def main():
    directory = sys.argv[1] if len(sys.argv) > 1 else DIRECTORY
    fl = al.fields()
    stamp_path = os.path.join(directory, 'relief.json')
    stamp = json.load(open(stamp_path)) if os.path.exists(stamp_path) else {}

    b = ab.bake(directory, FILES, (LIVERIES[0], ), SIZE)
    ((sx, sy), refl, alpha, shade), old, drawn = body(b, fl, directory)
    # a PNG, flat between the seams (albatros.save_normals); acsurfaces.py's JPEG, which a rebuild writes, goes
    al.save_normals(sx, sy, os.path.join(directory, LIVERIES[0] + '_norm.png'))
    if os.path.exists(os.path.join(directory, LIVERIES[0] + '_norm.jpg')):
        os.remove(os.path.join(directory, LIVERIES[0] + '_norm.jpg'))
    al.save_specular(refl, alpha, os.path.join(directory, LIVERIES[0] + '_spec.png'))
    for skin in LIVERIES:
        al.shaded(directory, stamp, skin, shade, before=al.relined(drawn, OVER_PAINT, WOOD, old=old))
        with open(os.path.join(directory, skin + '.mat'), 'w') as f:
            f.write(MAT % (skin, LIVERIES[0], LIVERIES[0], VARNISHED))

    b = ab.bake(directory, FILES, (WING_LIVERIES[0], ), SIZE)
    (sx, sy), refl, alpha, shade = wings(b, fl)
    ab.save_normals(ab.encode_normals(sx, sy), os.path.join(directory, WING_LIVERIES[0] + '_norm.jpg'))
    ab.save_specular(refl, alpha, os.path.join(directory, WING_LIVERIES[0] + '_spec.png'))
    for skin in WING_LIVERIES:
        al.shaded(directory, stamp, skin, shade)
        with open(os.path.join(directory, skin + '.mat'), 'w') as f:
            f.write(MAT % (skin, WING_LIVERIES[0], WING_LIVERIES[0], WINGS))

    engine(directory)

    with open(stamp_path, 'w') as f:
        json.dump(stamp, f, indent=1, sort_keys=True)
        f.write('\n')


if __name__ == '__main__':
    main()
