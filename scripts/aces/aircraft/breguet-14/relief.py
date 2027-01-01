"""The Breguet 14 as a built thing: the normal and specular maps of its skin, `texture` (both wings, the ailerons, the
tailplane and the elevator, the fin and the rudder, and the fuselage's sides and decking behind the engine), drawn
from where each texel lies on the aircraft; and the shine of the painted parts about it.

    python3 -I -B scripts/aces/aircraft/breguet-14/relief.py [directory]

acsurfaces.py gave the wings a low ridge a rib, 0.345 m apart, held under 16 degrees, and the fuselage nothing. This
runs after it, last in rebuild.sh, on acskinbake.py with the Albatros's tools (../albatros.py) and the Camel's cloth,
as the Nieuport 17's does (../nieuport-17/relief.py), whose hinges these are:

- wings and ailerons: cloth that sags between the ribs, 0.345 m apart from the middle, which is the spacing that the
  source drew and near what Le Bourget's no. 2016 shows under its lower wing (bourget-3.jpg: some nineteen bays from
  the root to the tip). The paint has no line a rib, so one comb serves above and below; the old map's combs were
  laid on each piece by itself, and the ribs above stood up to 17 cm from those underneath. The sag is the fleet's,
  0.0139 of the bay, 4.8 mm. Taut at the edges, round the tips and either side of each aileron's hinge, which is
  open; a tape with its stitches over each rib. No spar shows underneath on the original, and none is drawn.
- tailplane and elevator: the same cloth, ribs 0.345 m apart from the middle; the hinge open, along the tailplane's
  rear and round the inner end of each of the elevator's horns.
- fin and rudder: flat, in their hem, as the original's are in every photograph; the hinge open.
- fuselage: cloth, taut and flat. (Behind the gunner's ring the original's decking shows its stringers as facets,
  bourget-5.jpg. They were tried, four bays a side at half the wings' measure: the decking's texels are drawn out
  along the fuselage, seen edge on from the side as the sheet has them, and the facets came out as scales.)
- the sheet's few other pieces (a box at the lower wing's root, the fittings' squares of colour) are paint: plain.

No two places of the aircraft share a texel of this sheet but on those few pieces (acskinbake.layers says so: 2 in
1000 of its texels), so nothing here is left out for that.

The hinges are drawn from the distance to their lines, smooth and whole: the ailerons' lines are fitted to where
aileron and wing meet in the picture (`hinges`), the tail's are the model's own (`tail_lines`).

The painted parts: `cowl` is sheet metal painted dark green, as no. 2016 wears it now: no `surface "metal"`, and a
satin enamel's shine in place of a dull one. `belly` and `deck` are the fuselage's cloth underneath and ahead of the
pilot: the dope's shine, as the sides have. `exhaust` is burnt black steel, not bare metal: its flag goes, which
made it mirror the sky in pale grey.

The colour of the skin loses the source's painted weave and is shaded once, lightly: a stamp (relief.json) says what
is done, and a second run changes nothing. When a rebuild paints the skin again, this shades it again. The maps are
made for `roughness 1`.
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
DIRECTORY = os.path.join(ROOT, 'target', 'aces', 'models', 'aircraft', 'breguet-14')
FILES = ['breguet-14.obj', 'tail.obj', 'elevator.obj', 'rudder.obj', 'wing-left.obj', 'wing-right.obj',
         'aileron-left.obj', 'aileron-right.obj']
BODY, TAIL, ELEVATOR, RUDDER, WING_L, WING_R, AIL_L, AIL_R = range(8)
SIZE = 4096                             # the skin's own: 5 mm a texel
TEXEL = 0.005
SPECULARITY = 2.75                      # (1 + 2.75)^4 = 198

# The structure, in the model's metres: x forward, y up, z toward the left wing.
PITCH = 0.345                           # from rib to rib, on every flying surface
RIBS = PITCH * np.arange(-21, 22)
SLOPE = 0.0139                          # a bay's sag over its width: the D.H.2's 3.6 mm in 0.2585 m
LEVEL = 0.5                             # the upper wing is above this, the lower below
UPPER_TIP, LOWER_TIP, TAIL_TIP = 7.16, 6.90, 2.19
TAPE = 0.034
REACH = 32.0                            # the cloth is taut at an open hinge, and has its whole sag this many texels off
HINGE = 0.002                           # an open hinge's groove, as deep, 2 texels wide
ELEVATOR_FRONT = -3.31                  # the tailplane's rear and the elevator's front
HORN_FRONT = -3.02                      # the front of the elevator's horns, outboard of the tailplane


def nearest(s, stations):
    """Each texel's distance to the nearest station, and the width of the bay that it lies in."""
    st = np.sort(stations)
    i = np.clip(np.searchsorted(st, s), 1, len(st) - 1)
    lo, hi = st[i - 1], st[i]
    return np.minimum(np.abs(s - lo), np.abs(hi - s)).astype(np.float32), (hi - lo).astype(np.float32)


def hinges(aileron, wing):
    """The open hinge round each aileron: how far each texel lies from it, in texels, and how much of its sag the
    cloth beside it has. Two straight lines a piece, the aileron's front and its inner end, fitted through the texels
    where the aileron meets the wing in the picture, and drawn from the distance to them (the Nieuport 17's: read
    texel by texel, a line is a staircase)."""
    rows, cols = np.indices(aileron.shape).astype(np.float32)
    far = np.full(aileron.shape, 1e9, np.float32)
    taut = np.ones(aileron.shape, np.float32)
    labels, count = ndimage.label(aileron)
    for i in range(1, count + 1):
        m = labels == i
        if m.sum() < 8000:
            continue
        box = ndimage.find_objects(m.astype(np.uint8))[0]
        r0, r1 = max(box[0].start - 80, 0), box[0].stop + 80
        c0, c1 = max(box[1].start - 80, 0), box[1].stop + 80
        mm, ww = m[r0:r1, c0:c1], wing[r0:r1, c0:c1]
        rr, cc = rows[r0:r1, c0:c1], cols[r0:r1, c0:c1]
        lines = []
        for axis, u, v in ((0, cc, rr), (1, rr, cc)):                # the front runs along the rows, the end down them
            for step in (1, -1):
                beside = np.any([np.roll(ww, n * step, axis) for n in range(1, 7 if axis else 3)], 0)
                at = mm & ~np.roll(mm, step, axis) & beside
                if at.sum() < 80:
                    continue
                # the front's line lies between the two; the end's half a texel within the aileron. The fit begins at
                # the middle of them all and keeps what lies along one line
                off = (0.5 if axis else -0.5) * step
                k = np.array((0.0, np.median(v[at]) + off))
                for within in (12, 4, 2):
                    keep = np.abs(np.polyval(k, u[at]) - v[at] - off) < within
                    k = np.polyfit(u[at][keep], v[at][keep] + off, 1)
                keep = np.abs(np.polyval(k, u[at]) - v[at] - off) < 2
                if keep.sum() < 80:
                    continue
                lines.append((axis, k, u[at][keep].min(), u[at][keep].max()))
        for axis, k, lo, hi in lines:
            u, v = (cols, rows) if axis == 0 else (rows, cols)
            # an end that comes near the other line stops on it: the two meet in a corner, and neither runs past it
            for axis2, k2, lo2, hi2 in lines:
                if axis2 != axis:
                    for end in (lo, hi):
                        corner = k2[0] * np.polyval(k, end) + k2[1]
                        if abs(corner - end) < 12:
                            lo, hi = (corner, hi) if end == lo else (lo, corner)
            t = np.clip(u, lo, hi)
            off = np.hypot(u - t, (v - np.polyval(k, t)) / np.hypot(1, k[0]))
            far = np.minimum(far, off)
            taut = taut * smoothstep(1.5, REACH, off)                # each line's own: no crease where two meet
    return far, taut


def tail_lines(x, z, level, upright, tailplane, rudder_front):
    """The tail's hinges, from the model's own lines, in texels off and the cloth's tautness beside them: the
    elevator's, along the tailplane's rear and round the inner end of each horn, and the rudder's, down the fin's."""
    far = np.full(x.shape, 1e9, np.float32)
    taut = np.ones(x.shape, np.float32)
    span = np.abs(z)
    # the tailplane's end, where its rear stops and the horn begins: the widest of its band
    band_ = tailplane & (x > ELEVATOR_FRONT + 0.02) & (x < ELEVATOR_FRONT + 0.2)
    end = float(np.percentile(span[band_], 99.9)) if band_.any() else 0.0
    lines = ((np.hypot(x - ELEVATOR_FRONT, np.maximum(span - end, 0.0)), level),
             (np.hypot(span - end, x - np.clip(x, ELEVATOR_FRONT, HORN_FRONT)), level),
             (np.abs(x - rudder_front), upright))
    for off, where in lines:
        off = np.where(where, off / TEXEL, 1e9)
        far = np.minimum(far, off)
        taut = taut * smoothstep(1.5, REACH, off)
    return far, taut, end


MAT = """{
	diffusemap aircraft/breguet-14/%s
	normalmap aircraft/breguet-14/%s_norm
	specularmap aircraft/breguet-14/%s_spec
	roughness 1
	specularity %g
}
"""


BANDS = (0, 1710, 2633, SIZE)           # the sheet in three, cut along the gutters between its pieces: the fuselage
                                        # with the fin and the rudder; the upper wing; the lower wing and the tail


def rows_of(b, r0, r1):
    """A bake's rows from r0 to r1, as a bake: the whole sheet at once took 11 GB."""
    part = ab.Bake()
    for name, value in vars(b).items():
        setattr(part, name, value[r0:r1] if isinstance(value, np.ndarray) and value.shape[:1] == b.inside.shape[:1] else value)
    return part


def skin(directory, fl, stamp):
    whole = ab.bake(directory, FILES, ('texture', ), SIZE)
    done = [rows(rows_of(whole, r0, r1), fl) for r0, r1 in zip(BANDS, BANDS[1:])]
    sx, sy, refl, alpha, shade, cloth = (np.concatenate(a) for a in zip(*done))
    del whole, done
    ab.save_normals(ab.encode_normals(sx, sy), os.path.join(directory, 'texture_norm.jpg'))
    ab.save_specular(refl, alpha, os.path.join(directory, 'texture_spec.png'))
    al.shaded(directory, stamp, 'texture', shade, cloth=cloth)
    with open(os.path.join(directory, 'texture.mat'), 'w') as f:
        f.write(MAT % ('texture', 'texture', 'texture', SPECULARITY))


def rows(b, fl):
    """The slopes, the reflectance, the gloss's alpha, the colour's shade and the cloth's texels of one band."""
    x, y, z = b.P[..., 0], b.P[..., 1], b.P[..., 2]
    zero = np.zeros(x.shape, np.float32)
    none = zero > 1
    # the sheet's pieces: each wing's top and its underside, the tail's two, the fuselage's two sides with the fin
    # (and on one the rudder), the rudder's other side, and the scraps
    upper, lower, level, upright, hull, under, scraps = (none.copy() for _ in range(7))
    labels, count = ndimage.label(b.inside)
    for i, box in enumerate(ndimage.find_objects(labels), 1):
        m = np.zeros_like(none)
        m[box] = labels[box] == i
        parts = set(np.unique(b.part[box][labels[box] == i]).tolist())
        size = int(m.sum())
        if parts & {WING_L, WING_R} and size > 200000:
            (upper if np.median(y[m]) > LEVEL else lower)[m] = True
            if b.N[..., 1][m].mean() < 0:
                under |= m
        elif ELEVATOR in parts and size > 100000:
            level |= m
            if b.N[..., 1][m].mean() < 0:
                under |= m
        elif size > 100000:
            upright |= m & np.isin(b.part, (TAIL, RUDDER))
            hull |= m & (b.part == BODY)
        else:
            scraps |= m
    plain = scraps
    flying = upper | lower
    aileron = upper & np.isin(b.part, (AIL_L, AIL_R))
    print('texture: upper wing %d, lower wing %d, tail %d, fin and rudder %d, fuselage %d, plain %d texels'
          % (upper.sum(), lower.sum(), level.sum(), upright.sum(), hull.sum(), plain.sum()))

    # the hinges: the ailerons' from the picture, the tail's from the model
    far, taut = hinges(aileron, upper & ~aileron)
    rudder_front = float(x[upright & (b.part == RUDDER)].max()) if upright.any() else 0.0
    near = ndimage.distance_transform_edt(~b.inside, return_distances=False, return_indices=True)
    far_t, taut_t, end = tail_lines(x[near[0], near[1]], z[near[0], near[1]], ndimage.binary_dilation(level, iterations=8),
                                    ndimage.binary_dilation(upright, iterations=8), level & (b.part == TAIL),
                                    rudder_front)
    far, taut = np.minimum(far, far_t), taut * taut_t

    # the wings' cloth
    h, tape, crest, hollow = (zero.copy() for _ in range(4))
    edge = al.rim(flying, b)
    lead_of = zero.copy()
    for mask, tip in ((upper, UPPER_TIP), (lower, LOWER_TIP)):
        if not mask.any():
            continue
        lead, trail = al.edges_of(mask, np.abs(z), x)
        chord = np.maximum(lead - trail, 0.2)
        c = (lead - x) / chord                                       # 0 at the leading edge, 1 at the trailing
        d, bay = nearest(z, RIBS)
        # round a tip the chord changes from texel to texel: there the distance to the piece's edge alone says where
        # the cloth is taut, and the sag stops short of the tip's curve
        whole = smoothstep(tip - 0.15, tip - 0.45, np.abs(z))
        amount = (1 - whole * (1 - smoothstep(0.0, 0.10, c) * smoothstep(1.0, 0.94, c))) * smoothstep(0.0, 0.08, edge)
        amount = np.where(aileron, smoothstep(0.0, 0.10, edge), amount) * taut
        amount = amount * smoothstep(tip - 0.04, tip - 0.20, np.abs(z))
        out = camel.cloth(d, bay, x, amount, SLOPE * bay, tape=TAPE)
        strip = band(c - 0.03, 0.012, 0.006) * ~aileron * whole      # the tape round the leading edge
        out = (out[0] * smoothstep(1.5, 6.0, far) + 0.0005 * strip, np.maximum(out[1], 0.7 * strip), out[2], out[3])
        h, tape, crest, hollow = (np.where(mask, new, old) for new, old in zip(out, (h, tape, crest, hollow)))
        lead_of = np.where(mask, lead, lead_of)

    # the tailplane and the elevator
    d, bay = nearest(z, RIBS)
    amount = smoothstep(0.0, 0.07, al.rim(level, b)) * taut * smoothstep(TAIL_TIP - 0.04, TAIL_TIP - 0.18, np.abs(z))
    out = camel.cloth(d, bay, x, amount, SLOPE * bay, tape=TAPE)
    out = (out[0] * smoothstep(1.5, 6.0, far), ) + out[1:]
    h, tape, crest, hollow = (np.where(level, new, old) for new, old in zip(out, (h, tape, crest, hollow)))

    # the fin and the rudder: flat, in their hem, which stops at the hinge
    hem = band(al.rim(upright, b) - 0.022, 0.011, 0.006) * upright * smoothstep(0.03, 0.08, np.abs(x - rudder_front))
    h = np.where(upright, 0.0006 * hem, h)
    tape = np.where(upright, 0.7 * hem, tape)

    # the fuselage: taut and flat, all of it
    h, tape, crest, hollow = (np.where(plain, 0.0, a) for a in (h, tape, crest, hollow))
    gap = np.clip(1.7 - far, 0, 1) * (upper | level | upright)
    cloth = (flying | level | upright | hull) & ~plain

    # the lower wing's roots are stepped on; underneath, they take the engine's oil and what the wheels throw. Hands
    # at the two cockpits; oil and dust low on the fuselage's sides
    handled = np.where(lower & ~under, (1 - smoothstep(0.7, 1.2, np.abs(z))) * smoothstep(0.1, 0.3, lead_of - x), 0.0)
    handled = np.where(hull, np.maximum(band(np.hypot(x - 0.95, y - 0.75), 0.25, 0.3),
                                        band(np.hypot(x + 0.40, y - 0.75), 0.30, 0.3)), handled)
    grimy = np.where(lower & under, 0.6 * (1 - smoothstep(0.6, 1.8, np.abs(z))), 0.0)
    grimy = np.where(hull, 0.6 * smoothstep(0.0, -0.35, y) * smoothstep(-2.5, 1.5, x), grimy)
    K = dict(ply=none, metal=none, plain=plain, fabric=cloth, under=under, upright=hull | upright, joint=zero,
             pins=zero, studs=zero, edges=zero, tape=tape, hollow=hollow, crest=crest, gap=gap, handled=handled,
             grimy=grimy, tone=zero)
    gloss, refl, shade = al.finish(b, fl, K, (1 + SPECULARITY) ** 4)
    (sx, sy), refl, alpha, shade = al.maps(b, h, gloss, refl, shade, SPECULARITY, sharp=plain)
    # the hinges' grooves, from the distance to their lines, smooth: as a height it stepped, for `slopes` takes no
    # difference across a line where the two parts lie apart on the model
    gy, gx = np.gradient(-HINGE * np.exp(-(far / 2.0) ** 2))
    groove = (upper | level | upright) & ~plain
    sx, sy = sx + np.where(groove, gx / TEXEL, 0.0), sy + np.where(groove, gy / TEXEL, 0.0)
    return tuple(a.astype(np.float32) for a in (sx, sy, refl, alpha, shade)) + (cloth, )


def paints(directory, stamp):
    """The painted parts' shine: each specular map keeps what its painter made of it, the rivets and the joints, and
    takes the finish's gloss; the reflectance stays a paint's. Once, by the stamp."""
    for name, exponent, specularity in (('cowl', al.ENAMEL, 2.0), ('deck', al.DOPE, SPECULARITY),
                                        ('belly', al.DOPE_UNDER, SPECULARITY)):
        path = os.path.join(directory, name + '_spec.png')
        mat = os.path.join(directory, name + '.mat')
        if stamp.get(name + '_spec') != al.digest(path):
            was = float(open(mat).read().split('specularity')[1].split()[0])
            rgba = np.asarray(Image.open(path).convert('RGBA')).astype(np.float32) / 255.0
            old = (1.0 + was * rgba[..., 3]) ** 4
            new = np.clip(old * exponent / float(np.median(old)), 4.0, (1 + specularity) ** 4)
            linear = np.where(rgba[..., :3] <= 0.04045, rgba[..., :3] / 12.92, ((rgba[..., :3] + 0.055) / 1.055) ** 2.4)
            ab.save_specular(linear.astype(np.float32), ab.gloss_alpha(new, specularity).astype(np.float32), path)
            stamp[name + '_spec'] = al.digest(path)
            print('%s: its gloss %.1f to %.1f' % (name, float(np.median(old)), exponent))
        with open(mat, 'w') as f:
            f.write(MAT % (name, name, name, specularity))
    # the exhaust is burnt black, not bare: no flag, and a dull coat's reflectance in place of steel's
    path = os.path.join(directory, 'exhaust.mat')
    text = open(path).read()
    if 'surface "metal"' in text:
        with open(path, 'w') as f:
            f.write(''.join(line for line in text.splitlines(True) if 'surface "metal"' not in line))
        print('exhaust: burnt steel, no longer flagged metal')
    path = os.path.join(directory, 'exhaust_spec.png')
    if stamp.get('exhaust_spec') != al.digest(path):
        rgba = np.asarray(Image.open(path).convert('RGBA')).astype(np.float32) / 255.0
        linear = np.where(rgba[..., :3] <= 0.04045, rgba[..., :3] / 12.92, ((rgba[..., :3] + 0.055) / 1.055) ** 2.4)
        middle = float(np.median(linear))
        ab.save_specular((linear * 0.04 / middle).astype(np.float32), rgba[..., 3], path)
        stamp['exhaust_spec'] = al.digest(path)
        print('exhaust: its reflectance %.3f to 0.040' % middle)


def main():
    directory = sys.argv[1] if len(sys.argv) > 1 else DIRECTORY
    fl = al.fields()
    stamp_path = os.path.join(directory, 'relief.json')
    stamp = json.load(open(stamp_path)) if os.path.exists(stamp_path) else {}
    skin(directory, fl, stamp)
    paints(directory, stamp)
    with open(stamp_path, 'w') as f:
        json.dump(stamp, f, indent=1, sort_keys=True)
        f.write('\n')


if __name__ == '__main__':
    main()
