"""The Ansaldo SVA.5 as a built thing: the normal and specular maps of its skin, `texture` (the plywood fuselage, both
wings, the ailerons, the tail), drawn from where each texel lies on the aircraft, for the plain machine and for
`serenissima` alike; and the relief and the shine of the parts about it.

    python3 -I -B scripts/aces/aircraft/ansaldo-sva5/relief.py [directory]

It runs after acdetail.py in rebuild.sh, on acskinbake.py with the Albatros's tools (../albatros.py) and the Camel's
cloth, in bands of rows as the Breguet 14's does. What it draws, and from what:

- fuselage: varnished plywood, flat between its joints, one gloss a panel, the grain in the colour alone (a grain in
  the relief broke the deck's highlight into wool). A butt joint goes round at each station of RINGS, 0.688 m apart,
  with a row of tacks either side; a row of tacks at the frame midway between two joints; and a row along the lower
  longeron, as 11721 at Vigna di Valle has its rows (vigna-di-valle-flickr-2 and -4: looked at, nothing copied). It
  has a row along the upper longeron too, which is not drawn: the side's upper edge is not a line on this model,
  where the deck rolls over and the rear goes to a wedge, and a row that followed it wandered. Each station is one place along the aircraft, measured to from where a texel lies, so a joint meets itself
  at the spine. plywood.py rules its joints down columns of the sheet, and the two sides lie 111 texels out of step
  on it: its right side's joints stood 0.255 m behind the left's, and the two could not meet over the deck. The left
  side's are where the rings are; all of plywood.py's are taken out of the colour and the rings drawn anew, softer
  over the markings (albatros.relined), on both skins.
- the aluminium under the nose, which the skin paints grey: bare sheet, smooth, a bare metal's reflectance. Its upper
  edge is a straight line on the side (CHIN), measured from the paint: of its 44,000 texels the line and the grey
  differ on 1,300, a texel's width along the edge. From the place and not the colour, so that a second run, which
  sees the shaded colour, finds the same texels.
- wings, ailerons, tailplane and elevator: the model's trailing edges are scalloped, a cord from rib end to rib end,
  so the ribs are where the scallops have their points (measured on the model, the mean of the top's and the
  underside's, mirrored): 0.215 m apart on the wings, and twice that on the ailerons, whose ribs are every other one
  of the wing's. The old ridges stood each 0.30 m and met few of them. The cloth sags between the ribs, 0.0139 of the
  bay, with a tape over each, out to the cord in its hem; taut round the leading edge and the tips.
- the hinges are real (the SVA had ailerons on its upper wing, an elevator and a rudder) and open: each is drawn from
  the distance to the line where the moving part meets the fixed one in the picture, which runs along the sheet's
  rows and columns, with the cloth taut either side.
- fin and rudder: their ribs as lines, 0.2 m apart as acsurfaces had them, at a quarter of the wings' measure: the
  survivors' show lines, not ridges.

The parts about it: `cowl` and `louvre` are bare aluminium, flagged, and their derived specular maps reflect 0.2, as
a bare sheet should: left. `exhaust` is burnt steel, brown-black, not bare: its flag goes, and it reflects as a dull
coat does. The cowl's, the cockpit's and the airscrew's own relief is acrelief's, as before, where their maps are
flat.

Both skins are shaded once, lightly, and lose the painted weave on the cloth: a stamp (relief.json) says what is done,
and a second run changes nothing. The maps are made for `roughness 1`.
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
import acrelief

camel = al.camel
ROOT = os.path.normpath(os.path.join(HERE, '..', '..', '..', '..'))
DIRECTORY = os.path.join(ROOT, 'target', 'aces', 'models', 'aircraft', 'ansaldo-sva5')
FILES = ['ansaldo-sva5.obj', 'tail.obj', 'elevator.obj', 'rudder.obj', 'wing-left.obj', 'wing-right.obj',
         'aileron-left.obj', 'aileron-right.obj']
BODY, TAIL, ELEVATOR, RUDDER, WING_L, WING_R, AIL_L, AIL_R = range(8)
SKINS = ('texture', 'texture-serenissima')
SIZE = 4096                             # the skin's own: 3 mm a texel
TEXEL = 0.00295
SPECULARITY = 3.08                      # Jay's for this sheet: (1 + 3.08)^4 = 277
BANDS = (0, 1528, 2634, SIZE)           # the fuselage with the fin and the rudder; the upper wing; the lower wing and the tail

# The fuselage, in the model's metres: x forward, y up, z toward the left wing.
PITCH = 0.688                           # from joint to joint: plywood.py's 300 texels
RINGS = tuple(round(3.5871 - PITCH * k, 4) for k in range(11))
FRAMES = tuple(round(r - PITCH / 2, 4) for r in RINGS[:-1])
JOINT_SHADE, PINS_SHADE = 0.30, 0.28    # how dark a joint and a tack are drawn in the colour
OVER_PAINT = 0.35                       # and how much of that a coat of paint hides
WOOD = ((0.59, 0.08), (0.25, 0.10))     # the varnished ply's colour: green to red, blue to red, each with its half width
HIS = 300                               # plywood.py's joints: a column each this many texels, tacks 8 texels either side, 18 apart
CHIN = (2.19, -0.559, 0.2293)           # the aluminium under the nose: from x, below y rising this much a metre
COCKPIT = (1.35, 0.55)                  # the middle of the cockpit's rim, as seen from the side

# The cloth. Ribs in metres from the middle, mirrored; the last is the tip.
UPPER = (0.0, 0.145, 0.385, 0.635, 0.86, 1.07, 1.295, 1.505, 1.725, 1.935, 2.145, 2.39, 2.63, 2.86, 3.095, 3.32, 3.54,
         3.78, 4.015, 4.195, 4.375, 4.55)
AILERON = (2.145, 2.63, 3.095, 3.54, 4.015, 4.375, 4.55)
LOWER = (0.41, 0.625, 0.84, 1.065, 1.285, 1.50, 1.725, 1.94, 2.16, 2.37, 2.585, 2.805, 3.025, 3.25, 3.57, 3.71)
TAILPLANE = (0.0, 0.20, 0.41, 0.63, 0.845, 1.06, 1.29, 1.58)
FIN = tuple(0.1 + 0.2 * k for k in range(-3, 7))
SLOPE = 0.0139                          # a bay's sag over its width: the D.H.2's 3.6 mm in 0.2585 m
TAPE = 0.030
REACH = 32.0                            # the cloth is taut at an open hinge, and has its whole sag this many texels off
HINGE = 0.002                           # an open hinge's groove, as deep, 2 texels wide
LEVEL = 0.5                             # the upper wing is above this, the lower below
BEHIND = -2.0                           # the tail is behind this


def nearest(s, stations):
    """Each texel's distance to the nearest station, and the width of the bay that it lies in."""
    st = np.sort(stations)
    i = np.clip(np.searchsorted(st, s), 1, len(st) - 1)
    lo, hi = st[i - 1], st[i]
    return np.minimum(np.abs(s - lo), np.abs(hi - s)).astype(np.float32), (hi - lo).astype(np.float32)


def mirrored(stations):
    return np.unique(np.concatenate((-np.asarray(stations), np.asarray(stations))))


def rows_of(b, r0, r1):
    """A bake's rows from r0 to r1, as a bake: a whole sheet at once takes 11 GB."""
    part = ab.Bake()
    for name, value in vars(b).items():
        setattr(part, name, value[r0:r1] if isinstance(value, np.ndarray) and value.shape[:1] == b.inside.shape[:1] else value)
    return part


def seam(moving, fixed):
    """An open hinge: how far each texel lies from the line where a moving part meets the fixed one in the picture, in
    texels, and how much of its sag the cloth beside it has."""
    line = moving & ndimage.binary_dilation(fixed, iterations=2)
    if line.sum() < 40:
        return np.full(moving.shape, 1e9, np.float32), np.ones(moving.shape, np.float32)
    far = ndimage.distance_transform_edt(~line).astype(np.float32)
    return far, smoothstep(1.5, REACH, far)


def along(x, value, mask, which, step=0.05):
    """A table of (x, value) along the fuselage: the `which` percentile of `value` on the texels `mask`, a step."""
    xs, v = x[mask], value[mask]
    table = []
    for a in np.arange(xs.min(), xs.max(), step):
        m = (xs >= a) & (xs < a + step)
        if m.sum() >= 20:
            table.append((a + step / 2, np.percentile(v[m], which)))
    t = np.array(table)
    t[:, 1] = ndimage.uniform_filter1d(ndimage.median_filter(t[:, 1], 9, mode="nearest"), 9, mode="nearest")
    return t


MAT = """{
	diffusemap aircraft/ansaldo-sva5/%s
	normalmap aircraft/ansaldo-sva5/texture_norm
	specularmap aircraft/ansaldo-sva5/texture_spec
	roughness 1
	specularity %g
}
"""


def skin(directory, fl, stamp):
    whole = ab.bake(directory, FILES, ('texture', ), SIZE)
    done = [rows(rows_of(whole, r0, r1), fl) for r0, r1 in zip(BANDS, BANDS[1:])]
    sx, sy, refl, alpha, shade, drawn, cloth, ply = (np.concatenate(a) for a in zip(*done))
    del whole, done
    ab.save_normals(ab.encode_normals(sx, sy), os.path.join(directory, 'texture_norm.jpg'))
    ab.save_specular(refl, alpha, os.path.join(directory, 'texture_spec.png'))

    def before(img):
        # plywood.py's joints and tacks, down the sheet's columns, wherever the skin shows its wood
        r, g, bl = (np.maximum(img[..., k].astype(np.float32), 1.0) for k in range(3))
        wooden = (np.abs(g / r - WOOD[0][0]) < WOOD[0][1] + 0.05) & (np.abs(bl / r - WOOD[1][0]) < WOOD[1][1] + 0.06)
        at = np.arange(img.shape[1])[None] % HIS
        line = (at <= 3) | (at >= HIS - 2)
        tacks = ((at >= 6) & (at <= 11)) | ((at >= HIS - 12) & (at <= HIS - 7))
        beside = (np.arange(img.shape[0])[:, None] + 2) % 18 <= 5
        old = ply & wooden & (line | (tacks & beside))
        return al.relined(drawn, OVER_PAINT, WOOD, old=old)(img)
    for name in SKINS:
        al.shaded(directory, stamp, name, shade, cloth=cloth, before=before)
        with open(os.path.join(directory, name + '.mat'), 'w') as f:
            f.write(MAT % (name, SPECULARITY))


def rows(b, fl):
    """The slopes, the reflectance, the gloss's alpha, the colour's shade, what the joints and tacks darken, and the
    cloth's and the plywood's texels of one band."""
    x, y, z = b.P[..., 0], b.P[..., 1], b.P[..., 2]
    zero = np.zeros(x.shape, np.float32)
    none = zero > 1
    # the sheet's pieces, by where each lies and which way it faces
    upper, lower, level, upright, hull, under, scraps = (none.copy() for _ in range(7))
    labels, count = ndimage.label(b.inside)
    for i, box in enumerate(ndimage.find_objects(labels), 1):
        m = np.zeros_like(none)
        m[box] = labels[box] == i
        if int(m.sum()) < 40000:
            scraps |= m
            continue
        n = np.abs(b.N[m].mean(0))
        if n[1] > 0.7:
            (level if np.median(x[m]) < BEHIND else upper if np.median(y[m]) > LEVEL else lower)[m] = True
            if b.N[..., 1][m].mean() < 0:
                under |= m
        elif n[2] > 0.5:
            (hull if (b.part[m] == BODY).any() else upright)[m] = True
        else:
            scraps |= m
    plain = scraps
    print('texture: upper wing %d, lower wing %d, tail %d, fin and rudder %d, fuselage %d, plain %d texels'
          % (upper.sum(), lower.sum(), level.sum(), upright.sum(), hull.sum(), plain.sum()))

    # ---- the fuselage
    joint, pins, tone, bare = zero.copy(), zero.copy(), zero.copy(), none
    ply = hull
    if hull.any():
        # the aluminium under the nose: below a straight line on the side, where the skin paints it grey
        bare = hull & (x > CHIN[0]) & (y < CHIN[1] + CHIN[2] * (x - CHIN[0]))
        ply = hull & ~bare
        off, _ = nearest(x, RINGS)
        joint = band(off, 0.0022, 0.004)
        # a side is flat; the deck rolls over from its upper edge. Tacks are drawn on the flat alone: the deck's
        # texels are seen edge on from the side, and a dot on them is a dash across the deck
        flat = ply & (np.abs(b.N[..., 2]) > 0.9)
        pins = al.dots(y, off - 0.013, 0.035, 0.0062, offset=0.011)
        pins = np.maximum(pins, al.dots(y, nearest(x, FRAMES)[0], 0.035, 0.0062))
        foot = y - al.interp(along(x, y, flat, 1), x)
        pins = np.maximum(pins, al.dots(x, foot - 0.018, 0.035, 0.0062))
        joint, pins = joint * ply, pins * ndimage.binary_erosion(flat, iterations=3)
        # a panel's tone is its place's: the sheet between two rings, on one side
        panel = (np.floor((RINGS[0] - x) / PITCH).astype(np.int64) + 4) * 2 + (z > 0)
        tone = np.where(ply, ((panel * 7919 + 13) * 2654435761 % 1000) / 500.0 - 1.0, 0.0).astype(np.float32)

    # ---- the hinges: where each moving part meets the fixed one in the picture
    aileron = upper & np.isin(b.part, (AIL_L, AIL_R))
    elevator = level & (b.part == ELEVATOR)
    rudder = upright & (b.part == RUDDER)
    far, taut = seam(aileron, upper & ~aileron)
    for moving, fixed in ((elevator, level & ~elevator), (rudder, upright & ~rudder)):
        f, t = seam(moving, fixed)
        far, taut = np.minimum(far, f), taut * t
    hinged = upper | level | upright

    # ---- the wings' and the tail's cloth
    h, tape, crest, hollow, lead_of = (zero.copy() for _ in range(5))
    for mask, stations in ((upper, UPPER), (lower, LOWER), (level, TAILPLANE)):
        if not mask.any():
            continue
        tip, root = stations[-1], stations[0]
        edge = camel.rim(mask, b)
        lead, trail = al.edges_of(mask, np.abs(z), x)
        chord = np.maximum(lead - trail, 0.2)
        c = (lead - x) / chord                                       # 0 at the leading edge, 1 at the trailing
        d, bay = nearest(z, mirrored(stations))
        if mask is upper:                                            # an aileron has every other rib
            da, baya = nearest(z, mirrored(AILERON))
            d, bay = np.where(aileron, da, d), np.where(aileron, baya, bay)
        # taut where it wraps the leading edge, at the root and round the tip; the trailing edge is a cord
        amount = smoothstep(0.0, 0.08, c) * smoothstep(tip - 0.03, tip - 0.18, np.abs(z)) * taut
        amount = amount * np.maximum(smoothstep(0.0, 0.05, edge), smoothstep(0.80, 0.90, c))
        if root > 0:
            amount = amount * smoothstep(root, root + 0.10, np.abs(z))
        out = camel.cloth(d, bay, x, amount, SLOPE * bay, tape=TAPE)
        hem = band(edge - 0.010, 0.006, 0.004) * smoothstep(0.80, 0.92, c) * smoothstep(3.0, 8.0, far)
        h, tape, crest, hollow = (np.where(mask, new, old) for new, old in
                                  zip((out[0] * smoothstep(1.5, 6.0, far) + 0.0008 * hem, np.maximum(out[1], 0.6 * hem),
                                       out[2], out[3]), (h, tape, crest, hollow)))
        lead_of = np.where(mask, lead, lead_of)

    # ---- the fin and the rudder: their ribs as lines, in their hem
    if upright.any():
        rim = camel.rim(upright, b)
        d, bay = nearest(y, FIN)
        amount = smoothstep(0.0, 0.07, rim) * taut
        out = camel.cloth(d, bay, x, amount, SLOPE * bay / 4, tape=TAPE)
        hem = band(rim - 0.018, 0.009, 0.005) * smoothstep(3.0, 8.0, far)
        h = np.where(upright, out[0] * smoothstep(1.5, 6.0, far) + 0.0006 * hem, h)
        tape = np.where(upright, np.maximum(0.6 * out[1], 0.7 * hem), tape)
        crest, hollow = np.where(upright, out[2], crest), np.where(upright, out[3], hollow)

    h = np.where(hull, -0.0006 * joint - 0.0005 * pins, h)
    h, tape, crest, hollow = (np.where(plain | bare, 0.0, a) for a in (h, tape, crest, hollow))
    gap = np.clip(1.7 - far, 0, 1) * hinged
    flying = upper | lower | level
    cloth = (flying | upright) & ~plain

    # boots on the lower wing's roots, and underneath what the wheels throw; hands at the cockpit; oil low on the nose
    handled = np.where(lower & ~under, (1 - smoothstep(0.7, 1.1, np.abs(z))) * smoothstep(0.1, 0.3, lead_of - x), 0.0)
    handled = np.where(hull, band(np.hypot(x - COCKPIT[0], y - COCKPIT[1]), 0.15, 0.30), handled)
    grimy = np.where(lower & under, 0.5 * (1 - smoothstep(0.6, 1.6, np.abs(z))), 0.0)
    grimy = np.where(hull, 0.5 * smoothstep(-0.25, -0.5, y) * smoothstep(-1.0, 2.0, x), grimy)
    K = dict(ply=ply, metal=none, plain=plain | bare, fabric=cloth, under=under, upright=hull | upright, joint=joint,
             pins=pins, studs=zero, edges=zero, tape=tape, hollow=hollow, crest=crest, gap=gap, handled=handled,
             grimy=grimy, tone=tone, tone_shade=0.05, joint_shade=JOINT_SHADE, pins_shade=PINS_SHADE)
    gloss, refl, shade = al.finish(b, fl, K, (1 + SPECULARITY) ** 4)
    # bare aluminium sheet: a bare metal's reflectance and a sheet's shine, in a material that is not flagged
    refl = np.where(bare, 0.2, refl)
    gloss = np.where(bare, 60.0, gloss)
    (sx, sy), refl, alpha, shade = al.maps(b, h, gloss, refl, shade, SPECULARITY, sharp=plain | hull)
    # the hinges' grooves, from the distance to their lines, smooth
    gy, gx = np.gradient(-HINGE * np.exp(-(far / 2.0) ** 2))
    sx, sy = sx + np.where(hinged, gx / TEXEL, 0.0), sy + np.where(hinged, gy / TEXEL, 0.0)
    drawn = np.where(ply, (1 - JOINT_SHADE * joint) * (1 - PINS_SHADE * np.clip(pins, 0, 1)), 1.0)
    return tuple(a.astype(np.float32) for a in (sx, sy, refl, alpha, shade, drawn)) + (cloth, ply)


def linear(rgb):
    return np.where(rgb <= 0.04045, rgb / 12.92, ((rgb + 0.055) / 1.055) ** 2.4)


def parts(directory, stamp):
    """The parts about the skin."""
    # the exhaust is burnt steel, not bare: no flag, and a dull coat's reflectance in place of a metal's
    path = os.path.join(directory, 'exhaust.mat')
    text = open(path).read()
    if 'surface "metal"' in text:
        with open(path, 'w') as f:
            f.write(''.join(line for line in text.splitlines(True) if 'surface "metal"' not in line))
        print('exhaust: burnt steel, no longer flagged metal')
    path = os.path.join(directory, 'exhaust_spec.png')
    if stamp.get('exhaust_spec') != al.digest(path):
        rgba = np.asarray(Image.open(path).convert('RGBA')).astype(np.float32) / 255.0
        rgb = linear(rgba[..., :3])
        middle = float(np.median(rgb))
        ab.save_specular((rgb * 0.04 / middle).astype(np.float32), rgba[..., 3], path)
        stamp['exhaust_spec'] = al.digest(path)
        print('exhaust: its reflectance %.3f to 0.040' % middle)
    # the cowl's sheet, the cockpit and the airscrew: what acrelief gives them, where their maps are flat
    picture = lambda name: np.asarray(Image.open(os.path.join(directory, name + '.jpg')).convert('RGB'), float)
    cowl = picture('cowl')
    done = [acrelief.compose(os.path.join(directory, 'cowl_norm.jpg'),
                             acrelief.sheet_metal(cowl.shape[:2], 1024, seam=0.25), np.ones(cowl.shape[:2], bool))]
    for name in ('interior', 'propeller'):
        sheet = picture(name)
        height = acrelief.figure(sheet) + acrelief.paint(sheet.shape[:2], 600) * 0.5
        done.append(acrelief.compose(os.path.join(directory, name + '_norm.jpg'), height, sheet.mean(-1) > 8))
    print('%d maps given relief' % sum(done) if any(done) else 'the parts have their relief')


def main():
    directory = sys.argv[1] if len(sys.argv) > 1 else DIRECTORY
    fl = al.fields()
    stamp_path = os.path.join(directory, 'relief.json')
    stamp = json.load(open(stamp_path)) if os.path.exists(stamp_path) else {}
    skin(directory, fl, stamp)
    parts(directory, stamp)
    with open(stamp_path, 'w') as f:
        json.dump(stamp, f, indent=1, sort_keys=True)
        f.write('\n')


if __name__ == '__main__':
    main()
