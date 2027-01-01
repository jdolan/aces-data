"""The Fokker D.VIII as a built thing: the normal and specular maps of its plywood wing, its cloth fuselage and its
tail, drawn from where each texel lies on the aircraft.

    python3 -I -B scripts/aces/aircraft/fokker-d8/relief.py [directory]
    python3 -I -B scripts/aces/aircraft/fokker-d8/relief.py --check [picture.png]

Its wing was one sheet of acrelief.py's plywood, joints every 0.55 m of the picture and ripples and grain in the
normal map, under a gloss full of streaks: in the sun it shone in white flakes. Its fuselage was flat, and its tail
had ribs that ran aslant, as the charts lie in the picture.

- wing and ailerons: plywood under paint. The joints are laid out on the model (JOINTS, NOSE, SPAR): a joint across
  the wing is one station along the span and goes right round it, over the top, the leading edge and underneath, so
  it meets itself wherever two charts part; a joint along the wing lies a set way behind the leading edge, above and
  below. Each ends at another joint or at the ply's edge. Between its joints a panel is dead flat, and has one gloss;
  the grain is a faint streak in the gloss alone. No ribs, no pins: the wing was a plywood box (NOTES.md). The normal
  map is a PNG (albatros.save_normals says why). The joints are drawn in the colour too, as a faint line, once.
- fuselage: printed cloth over welded steel tube, taut. The tubes that the cloth lies on show as the faintest
  lines, the lacing runs along the belly, and the sides are smooth.
- tail: cloth over steel tube. The tailplane's and the elevator's ribs run along the fuselage, the rudder's cross
  tubes across it, each by its place on the model; the fin is flat in its hem.

The liveries share the normal maps. Each tail has a specular map of its own: what is painted over the printed cloth,
the white and the black, is glossier than the cloth. The colour is shaded once: a stamp (relief.json) says which maps
are done, and a second run changes nothing. The maps are made for `roughness 1`.

`--check` changes nothing: it lists the ends of the wing's joints that end in open ply (none may), and measures how
far apart the two halves of each joint are where two charts meet; with a picture's name it draws the joints.
"""
import importlib.util, json, os, sys
import numpy as np
from PIL import Image
from scipy import ndimage
from scipy.spatial import cKDTree

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path[:0] = [os.path.join(HERE, '..', '..'), os.path.join(HERE, '..')]
import acskinbake as ab
from acskinbake import band, smoothstep
import albatros as al


def _module(name, path):
    spec = importlib.util.spec_from_file_location(name, path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


camel = _module('camel_relief', os.path.join(HERE, '..', 'sopwith-camel', 'relief.py'))
d7 = _module('d7_relief', os.path.join(HERE, '..', 'fokker-d7', 'relief.py'))
Field, nearest = camel.Field, camel.nearest

ROOT = os.path.normpath(os.path.join(HERE, '..', '..', '..', '..'))
DIRECTORY = os.path.join(ROOT, 'target', 'aces', 'models', 'aircraft', 'fokker-d8')
FILES = ['fokker-d8.obj', 'tail.obj', 'elevator.obj', 'rudder.obj', 'wing-left.obj', 'wing-right.obj',
         'aileron-left.obj', 'aileron-right.obj']
BODY, TAIL, ELEVATOR, RUDDER, WING_L, WING_R, AIL_L, AIL_R = range(8)
SIZE = 2048

# The structure, in the model's metres: x forward, y up, z along the span.
# The wing's joints across it, each a station either side of the middle: the centre section's end, the aileron's two
# ends, and sheets of 0.5 to 0.6 m between. Those along it: the nose's sheet ends NOSE behind the leading edge, above
# and below, as far out as the last station, and the rear sheets meet on the line of the ailerons' hinge, inboard of them.
JOINTS = (0.46, 1.07, 1.69, 2.30, 2.82, 3.35, 3.87)
NOSE = 0.20
SPAR = (1.41, 2.30)                     # x of the rear joint, and how far out it runs
GROOVE, LAND = 0.0005, 0.0003           # a joint's groove, and the doped strip that stands over it
STEEPEST = 0.08                         # the steepest slope under the wing's paint: 4.6 degrees
JOINT_SHADE = 0.16                      # how dark a joint is drawn in the colour
PLY, PLY_UNDER = 150.0, 170.0           # the wing's gloss, an exponent: paint over varnished plywood
SPECULARITY = dict(wings=3.0, fabric=2.75, tail=2.75)

# The tail, by eye: the ribs of the tailplane and the elevator along the span, the rudder's cross tubes by height.
# (At 8 mm the cloth's dip beside the hinge read as a dark stain and a glint in each bay; 5 mm is the D.VII's.)
PLANE = dict(ribs=(0.0, 0.26, 0.52, 0.78, 1.04), depth=0.005)
ELEVATORS = dict(ribs=(0.0, 0.26, 0.52, 0.78, 1.04, 1.30), depth=0.005)
VANE = dict(hinge=-2.28, post=0.0, ribs=(0.38, 0.64, 0.90, 1.12), depth=0.0022)
# The fuselage's frames, where an upright and a cross tube stand, by eye; and where the lacing is.
FRAMES = (0.80, 0.36, -0.08, -0.52, -0.96, -1.40, -1.84)
LACED = (-2.30, 0.95)
COCKPIT = (0.25, 0.72)
TAILS = ('tail', 'tail-jasta6')


# --- the wing --------------------------------------------------------------------------------------------------------

def wing_joints(b):
    """The wing's sheet: its plywood, and the joints laid out on it, 0 to 1, with each texel's distance from the
    nearest joint's middle, in metres."""
    x, z = b.P[..., 0], b.P[..., 2]
    span = np.abs(z)
    skin = b.inside & np.isin(b.part, (BODY, WING_L, WING_R))
    ailerons = b.inside & np.isin(b.part, (AIL_L, AIL_R))
    # the leading edge at each station, measured on the texels
    step = 0.02
    i = np.clip((span / step).astype(int), 0, int(4.2 / step))
    lead = np.full(int(4.2 / step) + 1, -np.inf)
    np.maximum.at(lead, i[skin], x[skin])
    lead = ndimage.uniform_filter1d(np.where(np.isfinite(lead), lead, np.nanmax(lead[np.isfinite(lead)])), 5)
    back = lead[i] - x                                               # how far behind the leading edge
    across = np.min(np.abs(span[..., None] - np.asarray(JOINTS)), -1)
    # the nose's joint is on the top and the bottom, not on the leading edge's own strip, which `back` cannot place
    flat = np.abs(b.N[..., 1]) > 0.5
    nose = np.where(flat & (span < JOINTS[-1]), np.abs(back - NOSE), 9.0)      # the tip is one piece
    rear = np.where(flat & (span < SPAR[1]), np.abs(x - SPAR[0]), 9.0)
    d = np.where(skin, np.minimum(across, np.minimum(nose, rear)), 9.0)
    return skin, ailerons, d


def wings(directory, fields, stamp):
    b = ab.bake(directory, FILES, ('wings', ), SIZE)
    x, y, z = b.P[..., 0], b.P[..., 1], b.P[..., 2]
    skin, ailerons, d = wing_joints(b)
    ply = skin | ailerons
    al.faced(b, ply & (np.abs(b.N[..., 1]) > 0.5))
    under = ply & (b.N[..., 1] < -0.3)
    joint = band(d, 0.003, 0.004) * skin
    # a groove, and the doped linen strip over it, which stands a little proud and is 4 cm wide
    h = LAND * band(d, 0.018, 0.008) * skin - GROOVE * joint
    sx, sy = camel.slopes(h, b, limit=STEEPEST)
    al.save_normals(sx, sy, os.path.join(directory, 'wings_norm.png'))
    if os.path.exists(os.path.join(directory, 'wings_norm.jpg')):
        os.remove(os.path.join(directory, 'wings_norm.jpg'))

    # the gloss: one value a panel, the grain as a faint streak along the chord, handling at the leading edge
    tone = al.panels(ply, joint, least=2000)
    cloud = fields['cloud'](x, z, 0.5)
    grain = fields['streak'](z, x, 0.02, stretch=10.0)
    strip = band(d, 0.018, 0.008) * skin
    gloss = np.where(under, PLY_UNDER, PLY) * np.exp(0.10 * tone + 0.16 * cloud + 0.05 * grain)
    # a joint's strip is doped cloth, duller than the paint on the wood; its groove holds the dirt
    gloss = gloss * (1 - 0.18 * strip) * (1 - 0.3 * joint)
    gloss = np.clip(gloss, 20.0, (1 + SPECULARITY['wings']) ** 4)
    refl = np.full(x.shape, 0.04, np.float32) * (1 - 0.25 * joint)
    alpha = ab.pad(np.where(b.inside, ab.gloss_alpha(gloss, SPECULARITY['wings']), 0.7), b.inside)
    refl = ab.pad(np.where(b.inside, refl, 0.04), b.inside)
    al.save_specular(refl, alpha, os.path.join(directory, 'wings_spec.png'))
    shade = ab.pad(np.where(b.inside, 1 - JOINT_SHADE * joint, 1.0), b.inside, reach=3)
    al.shaded(directory, stamp, 'wings', shade)
    write_mat(directory, 'wings', 'wings', 'wings', SPECULARITY['wings'])
    return b, skin, joint


def check(directory, picture=None):
    """The wing's joints: their loose ends, and the gap between a joint's halves where two charts part."""
    from skimage.morphology import skeletonize
    b = ab.bake(directory, FILES, ('wings', ), SIZE)
    skin, ailerons, d = wing_joints(b)
    lines = (d < 0.005) & skin
    thin = skeletonize(lines)
    neighbours = ndimage.convolve(thin.astype(np.uint8), np.ones((3, 3), np.uint8), mode='constant') - 1
    ends = np.argwhere(thin & (neighbours <= 1))
    to_edge = ndimage.distance_transform_edt(skin)
    loose = [(r, c) for r, c in ends if to_edge[r, c] > 6]
    print('the wing: %d ends of joints, %d at the ply\'s edge, %d LOOSE' % (len(ends), len(ends) - len(loose), len(loose)))
    for r, c in loose:
        print('   column %d row %d: x %.3f y %.3f z %.3f' % (c, r, *b.P[r, c]))
    # each joint across the wing, at the rim of each chart that it crosses: the station that its texels hold there
    labels, count = ndimage.label(skin)
    span = np.abs(b.P[..., 2])
    rim = skin & (to_edge <= 4)
    widest = 0.0
    for station in JOINTS:
        for side in (-1, 1):
            at = rim & (np.abs(span - station) < 0.006) & (np.sign(b.P[..., 2]) == side)
            held = [np.average(span[at & (labels == k)], weights=0.0061 - np.abs(span - station)[at & (labels == k)])
                    for k in range(1, count + 1) if (at & (labels == k)).sum() >= 3]
            if len(held) > 1:
                widest = max(widest, (max(held) - min(held)) * 1000)
                # and that the halves do lie together on the model: each chart's rim texels, to the next chart's
                pts = [b.P[at & (labels == k)] for k in range(1, count + 1) if (at & (labels == k)).sum() >= 3]
                near = min(cKDTree(pts[0]).query(p)[0].min() for p in pts[1:])
                print('   station %+.2f: %d charts, their stations within %.1f mm, the nearest halves %.0f mm apart'
                      % (side * station, len(held), (max(held) - min(held)) * 1000, near * 1000))
    print('the widest gap between a joint\'s halves across a seam: %.1f mm' % widest)
    if picture:
        img = np.zeros(skin.shape + (3, ), np.uint8)
        img[b.inside] = 50
        img[skin] = 90
        img[lines] = 255
        out = Image.fromarray(img)
        from PIL import ImageDraw
        draw = ImageDraw.Draw(out)
        for r, c in loose:
            draw.ellipse((c - 9, r - 9, c + 9, r + 9), outline=(255, 0, 0), width=2)
        out.save(picture)


# --- the cloth -------------------------------------------------------------------------------------------------------

def painted_of(directory, name, cloth):
    """Where a livery's paint lies over the printed cloth, 0 to 1: its white and its black."""
    img = d7.load(os.path.join(directory, name + '.jpg'))
    lum = img @ np.array((0.2126, 0.7152, 0.0722), np.float32)
    grey = (img.max(2) - img.min(2)) < 0.10
    paint = cloth & grey & ((lum > 0.55) | (lum < 0.16))
    paint = ndimage.binary_opening(ndimage.binary_closing(paint, iterations=2), iterations=3)
    return ndimage.gaussian_filter(paint.astype(np.float32), 1.5)


def cloth_maps(directory, name, b, h, K, fields, liveries):
    """Writes a cloth sheet's normal map, and a specular map and a material for each livery."""
    sx, sy = camel.slopes(h, b)
    ab.save_normals(ab.encode_normals(sx, sy), os.path.join(directory, name + '_norm.jpg'))
    for livery in liveries:
        painted = painted_of(directory, livery, K['cloth']) if len(liveries) > 1 else np.zeros(h.shape, np.float32)
        gloss, refl = d7.finish(b, fields, K, painted, SPECULARITY[name])
        alpha = ab.pad(np.where(b.inside, ab.gloss_alpha(gloss, SPECULARITY[name]), 0.4), b.inside)
        refl = ab.pad(np.where(b.inside, refl, 0.04), b.inside)
        ab.save_specular(refl, alpha, os.path.join(directory, livery + '_spec.png'))
        write_mat(directory, livery, name, livery, SPECULARITY[name])


def tail(directory, fields):
    b = ab.bake(directory, FILES, ('tail', ), SIZE)
    x, y, z = b.P[..., 0], b.P[..., 1], b.P[..., 2]
    zero = np.zeros(x.shape, np.float32)
    level = np.abs(b.N[..., 1]) > 0.7
    upright = np.abs(b.N[..., 2]) > 0.7
    plane = d7.pieces(b.inside & (b.part == TAIL) & level, 20000)
    elevator = d7.pieces(b.inside & (b.part == ELEVATOR) & level, 20000)
    rudder = d7.pieces(b.inside & (b.part == RUDDER) & upright, 20000)
    fin = d7.pieces(b.inside & (b.part == TAIL) & upright, 5000)
    h, tape, crest, hollow = (zero.copy() for _ in range(4))
    for mask, T in ((plane, PLANE), (elevator, ELEVATORS)):
        # (a fitting's foot is a hole in the chart, and no edge of the cloth: the cloth was drawn taut round each)
        edge = camel.rim(ndimage.binary_fill_holes(mask), b)
        out = d7.tailplane(b, x, z, T, edge)
        h, tape, crest, hollow = (np.where(mask, new, old) for new, old in zip(out, (h, tape, crest, hollow)))
        # the cloth is sewn round the rim's tube, under a tape
        hem = band(edge - 0.022, 0.011, 0.006) * mask
        h, tape = h + 0.0006 * hem, np.maximum(tape, 0.7 * hem)
    for mask, draw in ((rudder, camel.rudder), (fin, camel.fin)):
        out = draw(b, x, y, VANE, camel.rim(mask, b))
        h, tape, _, crest, hollow = (np.where(mask, new, old) for new, old in zip(out, (h, tape, zero, crest, hollow)))
    cloth = plane | elevator | rudder | fin
    K = dict(cloth=cloth, flying=cloth, under=cloth & level & (b.N[..., 1] < 0), side=zero > 1, upright=rudder | fin,
             tape=tape, crest=crest, hollow=hollow, ply=zero, walked=zero, sanded=zero)
    cloth_maps(directory, 'tail', b, h, K, fields, TAILS)


def fuselage(directory, fields):
    b = ab.bake(directory, FILES, ('fabric', ), SIZE)
    x, y, z = b.P[..., 0], b.P[..., 1], b.P[..., 2]
    zero = np.zeros(x.shape, np.float32)
    cloth = d7.pieces(b.inside, 20000)
    side = cloth & (np.abs(b.N[..., 2]) > 0.7)
    belly = cloth & (b.N[..., 1] < -0.7) & (y < 0.3)
    deck = cloth & (b.N[..., 1] > 0.7)
    edge = camel.rim(cloth, b)
    # where the cloth lies on a tube of the frame: the faintest ridge, that fades toward each longeron's hem
    d = np.min(np.abs(x[..., None] - np.asarray(FRAMES)), -1)
    tube = band(d, 0.008, 0.012) * smoothstep(0.02, 0.07, edge) * (side | belly | deck) * (x < FRAMES[0] + 0.05)
    h = 0.00035 * tube
    # the lacing along the belly's middle: the cloth's two edges drawn together, a cord through eyelets
    laced = belly * band(z, 0.006, 0.006) * smoothstep(LACED[0], LACED[0] + 0.1, x) * smoothstep(LACED[1], LACED[1] - 0.1, x)
    eyes = camel.dots(x, np.abs(z) - 0.016, 0.03, 0.005) * belly * (x > LACED[0]) * (x < LACED[1])
    h = h + 0.0012 * laced + 0.0005 * eyes
    tape = np.maximum(0.5 * tube, laced)
    cx, cy = COCKPIT
    walked = np.where(cloth & ~belly, band(np.hypot(x - cx, y - cy), 0.12, 0.25), 0.0)
    low, high = np.percentile(y[side], (2, 98))
    t = np.clip((y - low) / (high - low), 0, 1)
    run = fields['streak'](x, np.where(side, y, z), 0.06, stretch=9.0)
    aft = smoothstep(-2.4, 1.6, x)
    soot = np.where(belly, (0.25 + 0.6 * aft) * (0.65 + 0.5 * run), 0.0) \
        + np.where(side, smoothstep(0.4, 1.7, x) * (1 - t) ** 1.5 * 0.7 * (0.6 + 0.6 * run), 0.0)
    dust = np.where(side, (1 - t) ** 2 * 0.6, 0.0) + np.where(cloth, (1 - aft) ** 2 * 0.4, 0.0)
    K = dict(cloth=cloth, flying=zero > 1, under=zero > 1, side=side, upright=side, tape=tape, crest=zero,
             hollow=zero, ply=zero, walked=walked, sanded=zero, soot=0.6 * np.clip(soot, 0, 1), dust=np.clip(dust, 0, 1))
    cloth_maps(directory, 'fabric', b, h, K, fields, ('fabric', ))


MAT = """{
	diffusemap aircraft/fokker-d8/%s
	normalmap aircraft/fokker-d8/%s_norm
	specularmap aircraft/fokker-d8/%s_spec
	roughness 1
	specularity %g
}
"""


def write_mat(directory, material, normal, specular, specularity):
    with open(os.path.join(directory, material + '.mat'), 'w') as f:
        f.write(MAT % (material, normal, specular, specularity))


def main():
    args = [a for a in sys.argv[1:] if not a.startswith('--')]
    if '--check' in sys.argv:
        return check(DIRECTORY, args[0] if args else None)
    directory = args[0] if args else DIRECTORY
    fields = dict(streak=Field(31), cloud=Field(32), wear=Field(33), fine=Field(34, cell=0.002))
    stamp_path = os.path.join(directory, 'relief.json')
    stamp = json.load(open(stamp_path)) if os.path.exists(stamp_path) else {}
    wings(directory, fields, stamp)
    tail(directory, fields)
    fuselage(directory, fields)
    with open(stamp_path, 'w') as f:
        json.dump(stamp, f, indent=1, sort_keys=True)
        f.write('\n')


if __name__ == '__main__':
    main()
