"""The Siemens-Schuckert D.IV as a built thing: the normal and specular maps of its plywood hull, its wings and its
tail, drawn from where each texel lies on the aircraft.

    python3 -I -B scripts/aces/aircraft/siemens-schuckert-d4/relief.py [directory]
    python3 -I -B scripts/aces/aircraft/siemens-schuckert-d4/relief.py --check [picture.png]

finishes.py paints the skins, and gave them maps from acrelief.py: the wings' a low ridge at each tape under one
gloss, flat from above; the hull's a rippled sheet with rows of pins as large as bolts along two seams a side, which
no photograph shows. This runs after it, last in rebuild.sh, on acskinbake.py with the Albatros's tools
(../albatros.py) and the Camel's cloth:

- wings and ailerons: printed linen over ribs 0.16 m apart, which are the model's bays and the paint's pale blue
  tapes (finishes.py's RIBS). The cloth sags between them, is taut at the leading edge, the trailing edge, the tips
  and either side of each aileron's hinge, which is open; a tape 22 mm wide stands over each rib, as it is painted,
  with its stitches. Underneath the cloth lies on two spars besides. The model draws each surface from both sides
  on the same texels: which side a texel is seen from is told by the wing's thickness (albatros.faced);
- tailplane and elevators: the same, ribs 0.22 m apart, as painted; the hinge open;
- rudder: one smooth sheet of white cloth in a hem (omaka-01.jpg, swanson-n1094g.jpg: no rib shows on either);
- hull, fin, ventral fin and fairings: plywood under stain and gloss varnish. The photographs (omaka-01.jpg,
  d4-8922254438.jpg, period-nara-side.jpg, looked at only) show a smooth shell with no pin and no seam along it:
  what shows is a fine joint round the hull where two sheets meet. So the joints are rings alone, each a station
  along the hull (RINGS, where finishes.py paints them, 0.55 m apart) that goes right round it and so has no end;
  the two seams along each side and their pins are gone, from the relief and from the colour. Between two rings a
  sheet is dead flat and has one gloss, and the grain is in the colour: a sharp finish shows every step of a
  normal map (albatros.save_normals says how);
- wheel covers: printed linen, flat.

The colour is shaded once, lightly: a stamp (relief.json) says which maps are done, and a second run changes
nothing. When finishes.py paints a skin again, this shades it again. The maps are made for `roughness 1`.

`--check` changes nothing: it lists the ends of the hull's joints that end in open plywood (none may); with a
picture's name it draws the joints.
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

camel = al.camel
ROOT = os.path.normpath(os.path.join(HERE, '..', '..', '..', '..'))
DIRECTORY = os.path.join(ROOT, 'target', 'aces', 'models', 'aircraft', 'siemens-schuckert-d4')
FILES = ['siemens-schuckert-d4.obj', 'tail.obj', 'elevator.obj', 'rudder.obj', 'wing-left.obj', 'wing-right.obj',
         'aileron-left.obj', 'aileron-right.obj', 'aileron-left-wing2.obj', 'aileron-right-wing2.obj', 'wheels.obj']
BODY, TAIL, ELEVATOR, RUDDER, WING_L, WING_R, AIL_L, AIL_R, AIL_L2, AIL_R2, WHEELS = range(11)
WINGS_SIZE, HULL_SIZE = (4096, 2048), (2048, 1024)
VARNISHED = 3.0                         # the hull's specularity: (1 + 3)^4 = 256
LINEN = 2.75                            # the wings': (1 + 2.75)^4 = 198

# The structure, in the model's metres: x forward, y up, z along the span.
RIBS = 0.16 * np.arange(0, 28)          # the wings' ribs: the model's bays and the paint's tapes
TAIL_RIBS = 0.22 * np.arange(0, 6)      # the tailplane's and the elevators'
TAPE = 0.022                            # a tape's width, as painted
UPPER = dict(hinge=1.277, root=2.68, spars=(0.16, 0.62), depth=0.0013)
LOWER = dict(hinge=1.017, root=2.68, spars=(0.16, 0.62), depth=0.0013)
LEVEL = 0.5                             # the upper wing is above this, the lower below
TAIL_DEPTH = 0.0016
COLUMN = 3424                           # the wings' charts end left of this column; the tail's stand right of it
RUDDER_ROW = 1650                       # and the fin's and the rudder's chart below this row
# The hull's joints: a ring at each station, where finishes.py's paint has them.
RINGS = -2.07 + 0.55 * np.arange(0, 8)
SEAMS = (150, 354)                      # the rows of the two seams that finishes.py paints along the hull: taken out
COCKPIT = (0.82, 0.62)                  # the middle of its rim, as seen from the side


def linen(b, x, span, W, ribs, aileron, edge):
    """A wing's linen and its ailerons', above or below (the Camel's `wing`, with this aircraft's narrow tape and no
    riblets): height, tape, crest, hollow, and where its spars lie."""
    chord = W['lead'] - W['trail']
    c = (W['lead'] - x) / chord                                      # 0 at the leading edge, 1 at the trailing
    d, bay = camel.nearest(span, ribs)
    outboard = span > W['root'] - 0.004
    amount = smoothstep(0.0, 0.10, c) * smoothstep(1.0, 0.93, c) * smoothstep(0.0, 0.07, edge)
    amount = amount * np.where(outboard, smoothstep(W['hinge'], W['hinge'] + 0.09, x), 1.0)
    # an aileron is a frame of its own: taut at its spar, behind the hinge, and at its trailing tube; its horn,
    # ahead of the hinge at the tip, is flat
    ca = (W['hinge'] - x) / np.maximum(W['hinge'] - W['trail'], 0.05)
    amount = np.where(aileron, smoothstep(0.0, 0.22, ca) * smoothstep(1.0, 0.85, ca) * smoothstep(0.0, 0.05, edge), amount)
    h, tape, crest, hollow = camel.cloth(d, bay, x, amount, W['depth'], tape=TAPE)
    strip = band(c - 0.03, 0.012, 0.006) * ~aileron                  # the tape round the leading edge
    h = h + 0.0005 * strip
    tape = np.maximum(tape, 0.7 * strip)
    spars = np.zeros_like(x)
    for back in W['spars']:
        spars = np.maximum(spars, band(x - (W['lead'] - back), 0.016, 0.02))
    return h, tape, crest, hollow, spars * ~aileron


def wings(directory, fl, stamp):
    """The wings' sheet: both wings above and below, and beside them the tailplane and elevators, the fin and the
    rudder."""
    b = ab.bake(directory, FILES, ('wings', ), WINGS_SIZE)
    x, y, z = b.P[..., 0], b.P[..., 1], b.P[..., 2]
    span = np.abs(z)
    zero = np.zeros(x.shape, np.float32)
    none = zero > 1
    cols, rows = np.meshgrid(np.arange(x.shape[1]), np.arange(x.shape[0]))
    flying = b.inside & (cols < COLUMN)
    level = b.inside & (cols >= COLUMN) & (rows < RUDDER_ROW)       # the tailplane and the elevators
    upright = b.inside & (cols >= COLUMN) & (rows >= RUDDER_ROW)    # the fin and the rudder
    upper = flying & (y > LEVEL)
    under = none.copy()
    for mask in (upper, flying & ~upper, level):
        al.faced(b, mask)
        under |= al.undersides(b, mask)
    aileron = flying & np.isin(b.part, (AIL_L, AIL_R, AIL_L2, AIL_R2))
    plane, elevator = level & (b.part == TAIL), level & (b.part == ELEVATOR)
    fin, rudder = upright & (b.part == TAIL), upright & (b.part == RUDDER)

    h, tape, crest, hollow, spars, gap = (zero.copy() for _ in range(6))
    lead_of = zero.copy()
    for mask, W in ((upper, UPPER), (flying & ~upper, LOWER)):
        lead, trail = al.edges_of(mask, span, x)
        edge = np.minimum(al.rim(mask & under, b) + 9.0 * ~(mask & under), al.rim(mask & ~under, b) + 9.0 * ~(mask & ~under))
        out = linen(b, x, span, dict(W, lead=lead, trail=trail), RIBS, aileron, edge)
        h, tape, crest, hollow, spars = (np.where(mask, new, old) for new, old in zip(out, (h, tape, crest, hollow, spars)))
        lead_of = np.where(mask, lead, lead_of)
    gap = al.along_edge(aileron, flying & ~aileron, b) + al.along_edge(flying & ~aileron, aileron, b)
    spars = spars * under                                            # underneath the cloth lies on the spars
    h = h + 0.0010 * spars

    # the tailplane and the elevators: each a frame of its own, taut at its rim and at the hinge
    for mask in (plane, elevator):
        d, bay = camel.nearest(span, TAIL_RIBS)
        amount = smoothstep(0.0, 0.07, al.rim(mask, b))
        out = camel.cloth(d, bay, x, amount, TAIL_DEPTH, tape=TAPE)
        h, tape, crest, hollow = (np.where(mask, new, old) for new, old in zip(out, (h, tape, crest, hollow)))
    gap = gap + al.along_edge(elevator, plane, b) + al.along_edge(plane, elevator, b)
    # the rudder: one smooth sheet in its hem; the fin: plywood, flat
    hem = band(al.rim(rudder, b) - 0.022, 0.011, 0.006) * rudder
    h = np.where(rudder, 0.0006 * hem, h)
    tape = np.where(rudder, 0.7 * hem, tape)
    gap = np.clip(gap + al.along_edge(rudder, fin, b) + al.along_edge(fin, rudder, b), 0, 1)
    h = np.where(fin, 0.0, h) + al.open_hinge(gap)

    cloth = flying | plane | elevator | rudder
    lower = flying & ~upper
    # the lower wing's roots are stepped on; underneath, the roots take what the engine and the wheels throw
    handled = np.where(lower & ~under, (1 - smoothstep(0.6, 1.1, span)) * smoothstep(0.15, 0.4, lead_of - x), 0.0)
    grimy = np.where(lower & under, 0.6 * (1 - smoothstep(0.5, 1.5, span)), 0.0)
    K = dict(ply=fin, metal=none, plain=none, fabric=cloth, under=under & cloth, upright=upright, joint=zero, pins=zero,
             studs=zero, edges=zero, tape=tape, hollow=hollow, crest=crest, gap=gap, handled=handled, grimy=grimy,
             tone=zero)
    gloss, refl, shade = al.finish(b, fl, K, (1 + LINEN) ** 4)
    # the tapes are painted already, pale blue: they take no more of the shade
    shade = shade / (1 + 0.08 * tape * cloth)
    shade = shade * np.where(under & cloth, 1 - 0.06 * spars, 1.0)
    (sx, sy), refl, alpha, shade = al.maps(b, h, gloss, refl, shade, LINEN, sharp=fin)
    ab.save_normals(ab.encode_normals(sx, sy), os.path.join(directory, 'wings_norm.jpg'))
    ab.save_specular(refl, alpha, os.path.join(directory, 'wings_spec.png'))
    al.shaded(directory, stamp, 'wings', shade, ab.pad(cloth, b.inside, reach=4))
    write_mat(directory, 'wings', LINEN)


def hull_joints(b):
    """The hull's sheet: its shell, and the rings laid out on it, 0 to 1."""
    pieces = al.pieces(b.inside & (b.part != WHEELS), b)
    shell = pieces[0][0]
    d = np.min(np.abs(b.P[..., 0][..., None] - RINGS), -1)
    return shell, band(d, 0.0022, 0.004) * shell, d


def hull(directory, fl, stamp):
    """The hull's sheet: the shell unrolled about its length, both sides on the same texels; the wheel covers; and a
    patch of plain plywood that the fins and the fairings wear."""
    b = ab.bake(directory, FILES, ('hull', ), HULL_SIZE)
    x, y, z = b.P[..., 0], b.P[..., 1], b.P[..., 2]
    zero = np.zeros(x.shape, np.float32)
    none = zero > 1
    shell, joint, d = hull_joints(b)
    covers = b.inside & (b.part == WHEELS)
    ply = b.inside & ~covers
    h = -0.0006 * joint
    # each sheet, from ring to ring, has a tone of its own
    sheet = np.searchsorted(RINGS, x)
    tone = np.where(shell, ((sheet * 7919 + 13) * 2654435761 % 1000) / 500.0 - 1.0, 0.0).astype(np.float32)
    lines = al.girth(b, shell)
    top, bottom = al.interp(lines[0], x), al.interp(lines[1], x)
    s = np.clip((y - (top + bottom) / 2) / np.maximum((top - bottom) / 2, 0.02), -1.0, 1.0)
    cx, cy = COCKPIT
    handled = np.where(shell, band(np.hypot(x - cx, y - cy), 0.12, 0.35), 0.0)
    grimy = np.where(shell, smoothstep(-0.45, -0.9, s) * smoothstep(-2.2, 0.5, x), 0.0)
    K = dict(ply=ply, metal=none, plain=none, fabric=covers, under=none, upright=b.inside, joint=joint, pins=zero,
             studs=zero, edges=zero, tape=zero, hollow=zero, crest=zero, gap=zero, handled=handled, grimy=grimy,
             tone=tone, joints_drawn=np.ones_like(zero))            # finishes.py paints the rings, and the grain
    K['drawn'] = K['joints_drawn']
    gloss, refl, shade = al.finish(b, fl, K, (1 + VARNISHED) ** 4)
    (sx, sy), refl, alpha, shade = al.maps(b, h, gloss, refl, shade, VARNISHED, sharp=ply)
    ab.save_normals(ab.encode_normals(sx, sy), os.path.join(directory, 'hull_norm.jpg'))
    ab.save_specular(refl, alpha, os.path.join(directory, 'hull_spec.png'))

    def unseamed(img):
        """The paint without the two seams along each side: filled from the wood beside them."""
        import cv2
        old = np.zeros(shell.shape, bool)
        for row in SEAMS:
            old[row - 2:row + 3] = True
        return cv2.inpaint(img, (old & ndimage.binary_dilation(shell, iterations=6)).astype(np.uint8), 3, cv2.INPAINT_TELEA)
    al.shaded(directory, stamp, 'hull', shade, ab.pad(covers, b.inside, reach=4), before=unseamed)
    write_mat(directory, 'hull', VARNISHED)


def check(directory, picture=None):
    """The hull's joints: their loose ends. A ring goes right round the hull, so each of its ends must lie at the
    shell's edge in the sheet, where its other half takes over, or at the cockpit's rim."""
    from skimage.morphology import skeletonize
    b = ab.bake(directory, FILES, ('hull', ), HULL_SIZE)
    shell, joint, d = hull_joints(b)
    lines = (d < 0.005) & shell
    thin = skeletonize(lines)
    neighbours = ndimage.convolve(thin.astype(np.uint8), np.ones((3, 3), np.uint8), mode='constant') - 1
    ends = np.argwhere(thin & (neighbours <= 1))
    to_edge = ndimage.distance_transform_edt(shell)
    loose = [(r, c) for r, c in ends if to_edge[r, c] > 6]
    print('the hull: %d rings, %d ends of joints, %d at the shell\'s edge, %d LOOSE'
          % (len(RINGS), len(ends), len(ends) - len(loose), len(loose)))
    for r, c in loose:
        print('   column %d row %d: x %.3f y %.3f z %.3f' % (c, r, *b.P[r, c]))
    # each end, and how far its place is from the middle plane or an opening's rim
    for r, c in ends:
        print('   ring %+.2f ends at y %+.3f z %+.3f' % (b.P[r, c, 0], b.P[r, c, 1], b.P[r, c, 2]))
    if picture:
        img = np.zeros(shell.shape + (3, ), np.uint8)
        img[b.inside] = 50
        img[shell] = 90
        img[lines] = 255
        Image.fromarray(img).save(picture)


MAT = """{
	diffusemap aircraft/siemens-schuckert-d4/%s
	normalmap aircraft/siemens-schuckert-d4/%s_norm
	specularmap aircraft/siemens-schuckert-d4/%s_spec
	roughness 1
	specularity %g
}
"""


def write_mat(directory, name, specularity):
    with open(os.path.join(directory, name + '.mat'), 'w') as f:
        f.write(MAT % (name, name, name, specularity))


def main():
    args = [a for a in sys.argv[1:] if not a.startswith('--')]
    if '--check' in sys.argv:
        return check(DIRECTORY, args[0] if args else None)
    directory = args[0] if args else DIRECTORY
    fl = al.fields()
    stamp_path = os.path.join(directory, 'relief.json')
    stamp = json.load(open(stamp_path)) if os.path.exists(stamp_path) else {}
    wings(directory, fl, stamp)
    hull(directory, fl, stamp)
    with open(stamp_path, 'w') as f:
        json.dump(stamp, f, indent=1, sort_keys=True)
        f.write('\n')


if __name__ == '__main__':
    main()
