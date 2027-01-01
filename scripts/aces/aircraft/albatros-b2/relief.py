"""The Albatros B.II as a built thing: the normal and specular maps of its plywood fuselage, its wings and its tail,
drawn from where each texel lies on the aircraft.

    python3 -I -B scripts/aces/aircraft/albatros-b2/relief.py [directory]

Its maps came from acsurfaces.py and acdetail.py: an even comb of ridges on the wings, 0.30 m apart, which lay across
the model's own ribs (its wings' upper sides are modelled with the cloth's sag, a rib each 0.4065 m), a fuselage with
no relief but the paint's scratches, and one gloss for varnish and linen. Here the structure is placed in metres on
the model (acskinbake.py), with the tools of aircraft/albatros.py, which says what an Albatros is built of, and of
aircraft/worn.py, which measures each cloth surface's rim on the model.

One sheet (texture) holds it all, under three materials: the wings and the centre section (texture), the fuselage's
sides and its deck aft of the cockpits (texture_fuselage), and the tail (texture_tail). The fuselage's underside is a
tile of its own (belly), a metre of the fuselage to its width.

- fuselage: varnished plywood, flat between its joints, one gloss a panel, the grain in the colour alone. A joint
  goes right round at each whole metre along x (RINGS), with a row of pins either side: one station, measured to from
  where a texel lies on the aircraft, so that it meets itself over the deck and across the sheet's seams, and on the
  underside, whose tile begins at each whole metre. Its author ruled the left side's joints there, within 2 cm; the
  right side's were 0.39 m out of step with them, so the two could not meet over the deck. All of his are taken out
  of the colour and the rings drawn anew, softer over the crosses (albatros.relined). Krakow's B.IIa has its sides'
  butt joints about as far apart (0.7 to 1 m, judged from "Albatros-B-IIa--B-1302-15---14175772239-.jpg"), each
  nailed either side, and a row of nails along each longeron; the Sk 1 at Malmen has the same rows on varnished ply.
  So: a joint and its pins where the deck meets each side, and a row of pins along the lower longeron;
- wings: linen that sags between the ribs, a tape over each rib, the ailerons' hinge and ends open; underneath the
  same, and the spars on which the cloth lies. The ribs are the model's own (RIBS: fitted to the wave of the upper
  sides, 0.394 m out and every 0.4065 m). The sag is the Albatros D.III's by the bay's width (DEPTH); where the
  model sags already, on the wings' upper sides behind the front spar, the map adds the rest alone (MODELLED);
- tailplane, fin, elevator and rudder: linen over steel tube, an open gap at each hinge. Their ribs are by eye.

The sheet's maps are 2048 a side, the most that the brief allows, under a diffuse of 4096: one normal map, a PNG, flat
between the fuselage's seams (albatros.save_normals) and as it is on the cloth; one specular map. The script runs
last in rebuild.sh; run again it changes nothing, as a stamp (relief.json) says which diffuse maps are shaded.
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
import worn

ROOT = os.path.join(HERE, '..', '..', '..', '..')
AIRCRAFT = 'albatros-b2'
DIRECTORY = os.path.join(ROOT, 'target', 'aces', 'models', 'aircraft', AIRCRAFT)
FILES = ['albatros-b2.obj', 'tail.obj', 'elevator.obj', 'rudder.obj', 'wing-left.obj', 'wing-right.obj',
         'aileron-left.obj', 'aileron-right.obj']
BODY, TAIL, ELEVATOR, RUDDER, WING_L, WING_R, AIL_L, AIL_R = range(8)
SIZE = 2048
SKIN = 'texture'
CLOTH, PLY = ('texture', 'texture_tail'), ('texture_fuselage', )

# Jay's specularity for this sheet (NOTES.md): the sharpest highlight a map can ask for is (1 + 3.25)^4 = 326.
SPECULARITY = 3.25

# The structure, in the model's metres: x forward, y up, z along the span.
RINGS = (2.0, 1.0, 0.0, -1.0, -2.0, -3.0)
JOINT_SHADE, PINS_SHADE = 0.34, 0.30    # how dark a joint and a pin are drawn in the colour
OVER_PAINT = 0.35                       # and how much of that a coat of paint hides
WOOD = ((0.64, 0.08), (0.33, 0.10))     # the varnished ply's colour: green to red, blue to red, each with its half width
COCKPIT = (0.68, 0.58)                  # the middle of the rear cockpit's rim, as seen from the side
# where the author ruled his joints, each side: they are taken out of the colour
HIS = {1: (1.995, 1.004, -0.982, -1.992, -2.968), -1: (1.609, 0.618, -0.37, -1.369, -2.364)}
# The wings: the model's ribs, and two spars in each wing. The D.III's sag is 3.6 mm in a bay of 0.38 m.
RIBS = tuple(round(0.394 + 0.4065 * k, 3) for k in range(15))
DEPTH = 0.0036 * 0.4065 / 0.38
MODELLED = 0.35                         # how much of the sag the map adds where the model has 13 mm of it already
SPAR = 2.05                             # ahead of this the wings' upper sides are modelled flat (taut.py)
ROOT_END = 0.52                         # the wings' inboard ends, where the centre section and the root strips begin
UPPER = dict(root=3.646, spars=(0.45, 1.05), riblets=0.0, ribs=(0.0, ) + RIBS)
LOWER = dict(root=99.0, spars=(0.45, 1.05), riblets=0.0, ribs=RIBS[:13])
LEVEL = 0.6                             # the upper wing is above this, the lower below
HINGE = (3.646, 1.48, 0.0)              # the ailerons' hinge: x at its inboard end, and its sweep a metre of span
# The tail, by eye: the tailplane's and the elevator's ribs along the span, the fin's posts along x, the rudder's
# cross tubes by height; the hinges, from the model.
TAIL_RIBS = (0.0, 0.40, 0.80, 1.20)
FIN_POSTS = (-2.75, -2.25)
RUDDER_RIBS = (0.22, 0.48, 0.74, 1.00)
TAIL_DEPTH, FIN_DEPTH = 0.0031, 0.0014
ELEVATOR_HINGE, RUDDER_HINGE = -3.088, -3.24

# The cloth's surfaces, for worn.py: each with the two axes of the plane that it is seen square on.
SURFACES = [('upper wing, top', (0, 2)), ('upper wing, bottom', (0, 2)), ('lower wing, top', (0, 2)),
            ('lower wing, bottom', (0, 2)), ('tailplane, top', (0, 2)), ('tailplane, bottom', (0, 2)),
            ('elevator, top', (0, 2)), ('elevator, bottom', (0, 2)), ('fin, left', (0, 1)), ('fin, right', (0, 1)),
            ('rudder, left', (0, 1)), ('rudder, right', (0, 1))]
WINGS, PLANE, ELEVATORS, FIN, RUDDERS = (0, 1, 2, 3), (4, 5), (6, 7), (8, 9), (10, 11)


def group(fi, p, n):
    """The cloth surface that a face belongs to (SURFACES), or -1: a fitting, a horn, the fin under the fuselage."""
    c = p.mean(0)
    n = n / max(np.linalg.norm(n), 1e-9)
    if fi in (WING_L, WING_R, AIL_L, AIL_R, BODY):
        if c[0] < 0.5 or (fi == BODY and -0.2 < c[1] < 1.2):
            return -1
        return (0 if c[1] > LEVEL else 2) + (n[1] < 0)
    if fi == TAIL:
        if c[1] < 0.1:
            return -1
        if abs(n[1]) > 0.5 and c[1] < 0.3:
            return 4 + (n[1] < 0)
        return 8 + (n[2] < 0) if abs(n[2]) > 0.5 else -1
    if fi == ELEVATOR:
        return 6 + (n[1] < 0) if abs(n[1]) > 0.5 else -1
    if fi == RUDDER:
        return 10 + (n[2] < 0) if abs(n[2]) > 0.5 else -1
    return -1


def along(b, mask, value, which, step=0.05):
    """A table of (x, value) along the fuselage: the `which` percentile of `value` on the texels `mask`, a step."""
    x, v = b.P[..., 0][mask], value[mask]
    rows = []
    for a in np.arange(x.min(), x.max(), step):
        m = (x >= a) & (x < a + step)
        if m.sum() >= 20:
            rows.append((a + step / 2, np.percentile(v[m], which)))
    t = np.array(rows)
    t[:, 1] = ndimage.uniform_filter1d(ndimage.median_filter(t[:, 1], 5, mode='nearest'), 3, mode='nearest')
    return t


SEEN = {}                               # what body() laid out, for albatros_joints.py to check


def body(b, fl):
    """The fuselage: its rings, the joint where the deck meets each side, their pins, and the lower longeron's."""
    x, y, z = b.P[..., 0], b.P[..., 1], b.P[..., 2]
    zero = np.zeros(x.shape, np.float32)
    none = zero > 1
    shell = b.inside
    lines = al.girth(b, shell)
    top, bottom = al.interp(lines[0], x), al.interp(lines[1], x)
    s = np.clip((y - (top + bottom) / 2) / np.maximum((top - bottom) / 2, 0.02), -1.0, 1.0)
    arcs = al.section(b, shell, lines)
    # a side is flat: the deck rolls over from its upper edge, and the underside meets its lower edge at a chamfer
    flat = shell & (np.abs(b.N[..., 2]) > 0.97)
    edge, out = al.interp(along(b, flat, y, 99), x), al.interp(along(b, flat, np.abs(z), 99), x)
    foot = y - al.interp(along(b, flat, y, 1), x)
    joint, pins = al.laid(b, arcs, RINGS, ())
    # the upper longeron: how far a texel lies from the side's upper edge, up the side or round the deck's roll
    above = y > edge
    across = np.where(above, np.hypot(y - edge, np.maximum(out - np.abs(z), 0.0)), y - edge)
    joint = np.maximum(joint, band(across, 0.0022, 0.004))
    pins = np.maximum(pins, al.dots(x, np.abs(across) - 0.013, 0.035, 0.0062, offset=0.011))
    pins = np.maximum(pins, al.dots(x, foot - 0.018, 0.035, 0.0062) * flat)
    inner = ndimage.binary_erosion(shell, iterations=2)
    joint, pins = joint * shell, pins * inner
    h = -0.0006 * joint - 0.0005 * pins
    SEEN.update(joint=joint, pins=pins, hull=shell, shell=shell)
    # a panel's tone is its place's, not its chart's: the deck's two halves are two charts of one board
    board = np.where(above, 0, np.where(z > 0, 1, 2))
    panel = (np.floor(x).astype(np.int64) + 8) * 3 + board
    tone = np.where(shell, ((panel * 7919 + 13) * 2654435761 % 1000) / 500.0 - 1.0, 0.0).astype(np.float32)

    handled = np.where(shell, band(np.hypot(x - COCKPIT[0], y - COCKPIT[1]), 0.12, 0.35), 0.0)
    grimy = np.where(shell, smoothstep(-0.45, -0.9, s) * smoothstep(-2.6, 0.5, x), 0.0)
    K = dict(ply=shell, metal=none, plain=none, fabric=none, under=none, upright=shell & (board > 0), joint=joint,
             pins=pins, studs=zero, edges=zero, tape=zero, hollow=zero, crest=zero, gap=zero, handled=handled,
             grimy=grimy, tone=tone, tone_shade=0.07, joint_shade=JOINT_SHADE, pins_shade=PINS_SHADE)
    gloss, refl, shade = al.finish(b, fl, K, (1 + SPECULARITY) ** 4)
    drawn = (1 - JOINT_SHADE * joint) * (1 - PINS_SHADE * np.clip(pins, 0, 1))
    # where the author's joints are: within 6 cm of his stations, on the side that each is on; each has a number
    his = np.zeros(x.shape, np.uint8)
    for side, stations in HIS.items():
        for station in stations:
            his[shell & (z * side > 0) & (np.abs(x - station) < 0.06)] = his.max() + 1
    return al.maps(b, h, gloss, refl, shade, SPECULARITY, sharp=shell), drawn, his


def cloth(w, fl):
    """The wings, as albatros.flying draws them, and the tail."""
    b = w.bake
    x, y, z = b.P[..., 0], b.P[..., 1], b.P[..., 2]
    zero = np.zeros(x.shape, np.float32)
    none = zero > 1
    of = lambda surfaces: b.inside & np.isin(w.surface, surfaces)
    wings, plane, elevator, fin, rudder = of(WINGS), of(PLANE), of(ELEVATORS), of(FIN), of(RUDDERS)
    tail = plane | elevator | fin | rudder
    under = b.inside & np.isin(w.surface, (1, 3, 5, 7))
    # the model's own sag: the wings' upper sides behind the front spar, and not the ailerons or the centre section,
    # which are flat. It comes in over the first bay out from the centre section, so that the cloth's height does not
    # step where the wing's chart meets the centre section's, in the middle of a bay
    modelled = np.where(wings & ~under & ~np.isin(b.part, (AIL_L, AIL_R)),
                        smoothstep(ROOT_END, RIBS[1], np.abs(z)) * (1 - smoothstep(SPAR - 0.1, SPAR + 0.1, x)), 0.0)
    depth = DEPTH * (1 - (1 - MODELLED) * modelled)
    (slope, refl, alpha, shade), padded, cloth_ = al.flying(b, fl, dict(
        upper=dict(UPPER, depth=depth), lower=dict(LOWER, depth=depth), level=LEVEL, hinge=HINGE,
        ailerons=(AIL_L, AIL_R), specularity=SPECULARITY, plates=~wings, tapes=0.3, hollows=1.5, under=under,
        rim=w.rim))

    # --- the tail: linen over steel tube, and the open hinges
    h, tape, crest, hollow = zero.copy(), zero.copy(), zero.copy(), zero.copy()
    for mask, span, run, stations, deep in ((plane, np.abs(z), x, TAIL_RIBS, TAIL_DEPTH),
                                            (elevator, np.abs(z), x, TAIL_RIBS, TAIL_DEPTH),
                                            (fin, x, y, FIN_POSTS, FIN_DEPTH), (rudder, y, x, RUDDER_RIBS, FIN_DEPTH)):
        out = al.frame_cloth(b, span, run, stations, w.rim, deep)
        h, tape, crest, hollow = (np.where(mask, new, old) for new, old in zip(out, (h, tape, crest, hollow)))
    tape = 0.45 * tape                                               # on plain paint a tape shows more than on a pattern
    gap = np.maximum(band(x - ELEVATOR_HINGE, 0.004, 0.004) * (plane | elevator),
                     band(x - RUDDER_HINGE, 0.004, 0.004) * (fin | rudder))
    h = h + al.open_hinge(gap)
    rest = b.inside & ~tail                                          # here: horns and fittings, painted smooth
    K = dict(ply=none, metal=none, plain=rest, fabric=tail, under=(plane | elevator) & under, upright=fin | rudder,
             joint=zero, pins=zero, studs=zero, edges=zero, tape=tape, hollow=hollow, crest=crest, gap=gap,
             handled=zero, grimy=zero, tone=zero)
    gloss, refl_, shade_ = al.finish(b, fl, K, (1 + SPECULARITY) ** 4)
    shade_ = shade_ * (1 - 0.12 * 1.5 * np.clip(hollow, 0, 1) * tail)           # as the wings' bays (`hollows`)
    slope_, refl_, alpha_, shade_ = al.maps(b, np.where(tail, h, 0.0), gloss, refl_, shade_, SPECULARITY)
    # each texel takes the maps of the part that lies nearest it in the picture
    near = ndimage.distance_transform_edt(~b.inside, return_indices=True)[1]
    of_tail = (b.mat == 1)[near[0], near[1]]
    pick = lambda mine, theirs: np.where(of_tail, mine, theirs)
    return (pick(slope_[0], slope[0]), pick(slope_[1], slope[1])), pick(refl_, refl), pick(alpha_, alpha), \
        pick(shade_, shade)


def belly(directory, size=512):
    """The underside's tile, a metre of the fuselage to its width and a metre across to its height: varnished ply as
    smooth.py paints it, with the ring that every whole metre has at the tile's edge, and its pins."""
    rng = np.random.default_rng(1914)
    grain = np.repeat(rng.normal(0, 1, (size, 1)), size, 1)          # lines along u, which is along the fuselage
    grain = ndimage.uniform_filter1d(grain, 5, axis=0, mode='wrap')
    u, v = np.meshgrid((np.arange(size) + 0.5) / size, (np.arange(size) + 0.5) / size)
    off = np.minimum(u, 1 - u)                                       # metres from the ring
    joint = band(off, 0.0022, 0.004)
    pins = al.dots(v, off - 0.013, 1.0 / 28, 0.0062)
    h = -0.0006 * joint - 0.0005 * pins
    texel = 1.0 / size
    sx = np.clip((np.roll(h, -1, 1) - np.roll(h, 1, 1)) / (2 * texel), -al.GENTLE, al.GENTLE)
    sy = np.clip((np.roll(h, -1, 0) - np.roll(h, 1, 0)) / (2 * texel), -al.GENTLE, al.GENTLE)
    al.save_normals(sx, sy, os.path.join(directory, 'belly_norm.png'))
    if os.path.exists(os.path.join(directory, 'belly_norm.jpg')):
        os.remove(os.path.join(directory, 'belly_norm.jpg'))
    # under the fuselage a film of oil and dust lies on the varnish: duller, and the joint duller still
    gloss = 0.6 * al.VARNISH * (1 - 0.5 * joint)
    al.save_specular(np.full(h.shape, 0.034, np.float32), ab.gloss_alpha(gloss, SPECULARITY),
                     os.path.join(directory, 'belly_spec.png'))
    rgb = np.array((150.0, 97.0, 50.0)) * 0.92 * ((1 + 0.025 * grain) * (1 - JOINT_SHADE * joint)
                                                  * (1 - PINS_SHADE * pins))[..., None]
    Image.fromarray(np.clip(rgb, 0, 255).astype(np.uint8)).save(os.path.join(directory, 'belly.jpg'), quality=95,
                                                                subsampling=0)
    with open(os.path.join(directory, 'belly.mat'), 'w') as f:
        f.write(MAT % ('belly', 'belly', 'belly', SPECULARITY))


def report(w):
    """What worn.py finds of the sheet's charts that lie on one another."""
    x_of, z_of, y_of = (lambda P: P[..., 0]), (lambda P: np.abs(P[..., 2])), (lambda P: P[..., 1])
    ways = [z_of] * 8 + [x_of, x_of, y_of, y_of]
    ribs = [UPPER['ribs']] * 2 + [LOWER['ribs']] * 2 + [TAIL_RIBS] * 4 + [FIN_POSTS] * 2 + [RUDDER_RIBS] * 2
    L = w.layers
    print('wearers a texel: %s; past the fourth: %d' % ({int(k): int((L.count == k).sum()) for k in np.unique(L.count)}, L.lost))
    worn.report(w, SURFACES, ways, ribs)


MAT = """{
	diffusemap aircraft/albatros-b2/%s
	normalmap aircraft/albatros-b2/%s_norm
	specularmap aircraft/albatros-b2/%s_spec
	roughness 1
	specularity %g
}
"""


def main():
    directory = sys.argv[1] if len(sys.argv) > 1 else DIRECTORY
    fl = al.fields()
    stamp_path = os.path.join(directory, 'relief.json')
    stamp = json.load(open(stamp_path)) if os.path.exists(stamp_path) else {}

    w = worn.wear(directory, FILES, CLOTH, SIZE, group, SURFACES)
    report(w)
    (cx, cy), crefl, calpha, cshade = cloth(w, fl)
    b = ab.bake(directory, FILES, PLY, SIZE)
    ((hx, hy), hrefl, halpha, hshade), drawn, his = body(b, fl)
    # each texel takes the maps of the material that lies nearest it in the picture
    near = ndimage.distance_transform_edt(~(b.inside | w.bake.inside), return_indices=True)[1]
    ply = b.inside[near[0], near[1]]
    pick = lambda mine, theirs: np.where(ply, mine, theirs)
    al.save_normals(pick(hx, cx), pick(hy, cy), os.path.join(directory, SKIN + '_norm.png'), sharp=ply)
    if os.path.exists(os.path.join(directory, SKIN + '_norm.jpg')):
        os.remove(os.path.join(directory, SKIN + '_norm.jpg'))       # acsurfaces.py's, which a rebuild writes
    al.save_specular(pick(hrefl, crefl), pick(halpha, calpha), os.path.join(directory, SKIN + '_spec.png'))

    # the diffuse is twice the maps' size
    side = Image.open(os.path.join(directory, SKIN + '.jpg')).size
    big = lambda a: cv2.resize(a.astype(np.float32), side, interpolation=cv2.INTER_LINEAR)
    shade = big(pick(hshade, cshade))
    redrawn = big(np.where(b.inside, drawn, 1.0))

    def before(img):
        # the author's joints and pins, found in the paint near where he ruled them
        # (a cross is no joint: only where the skin is of the wood's colour, and not at a marking's edge)
        line, dot = al.painted(img, big(b.inside) > 0.99)
        r, g, bl = (np.maximum(img[..., k].astype(np.float32), 1.0) for k in range(3))
        wooden = (np.abs(g / r - WOOD[0][0]) < WOOD[0][1] + 0.05) & (np.abs(bl / r - WOOD[1][0]) < WOOD[1][1] + 0.06)
        marking = ndimage.binary_dilation(ndimage.binary_opening(~wooden, iterations=3), iterations=8)
        which = cv2.resize(his, side, interpolation=cv2.INTER_NEAREST)
        old = ndimage.binary_dilation((dot > 0.25) & (which > 0), iterations=2)
        # he ruled each joint down a column of the sheet: where the paint has it faintly, the whole of it goes
        columns = np.arange(side[0])[None]
        for k in range(1, int(which.max()) + 1):
            found = ((line > 0.25) & (which == k)).sum(0)
            if found.max() > 20:
                old |= (which == k) & (np.abs(columns - found.argmax()) <= 4)
        old &= ~marking
        return al.relined(redrawn, OVER_PAINT, WOOD, old=old)(img)
    al.shaded(directory, stamp, SKIN, shade, before=before)
    for name in ('texture', 'texture_fuselage', 'texture_tail'):
        with open(os.path.join(directory, name + '.mat'), 'w') as f:
            f.write(MAT % (SKIN, SKIN, SKIN, SPECULARITY))

    belly(directory)

    with open(stamp_path, 'w') as f:
        json.dump(stamp, f, indent=1, sort_keys=True)
        f.write('\n')


if __name__ == '__main__':
    main()
