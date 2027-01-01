"""The Nieuport 17 as a built thing: the normal and specular maps of its two skins, `ali` (the wings, the ailerons,
the tailplane and the elevator) and `fuso` (the fuselage and the rudder), drawn from where each texel lies on the
aircraft. Its smaller sister's relief (../nieuport-11/relief.py) was the model for what is drawn.

    python3 -I -B scripts/aces/aircraft/nieuport-17/relief.py [directory]

acsurfaces.py gave the wings a low ridge a rib and the fuselage the source's faint map. This runs after it, last in
rebuild.sh, on acskinbake.py with the Albatros's tools (../albatros.py) and the Camel's cloth:

- wings and ailerons: cloth that sags between the ribs, each where the paint draws its line (surfaces/nieuport-17.py's
  N17_UPPER and N17_LOWER, which are not alike to left and right, as the paint is not). The sag goes with the width of
  the bay, so that every bay slopes alike. The narrow lower wing has a rib between each two of the paint's, as the
  Brussels original shows its ribs twice as close as the upper wing's, and one spar, under the V strut's foot; the
  upper has two. The cloth is taut at the edges and either side of each aileron's hinge, which is open; a tape with
  its stitches stands over each rib; underneath the cloth lies on the spars.
- tailplane and elevator: cloth on steel tube, three ribs a side. The source laid the elevator's front half over
  the tailplane's texels, at the same stations of the span: there the ribs, their tapes and the sag between them are
  drawn, which are true of both, and no edge and no hinge, which are true of one. The rudder is cloth on a frame
  of steel tube with no ribs, as the Nieuport 11's: flat, in its hem. (Cross ribs at its paint's lines, 0.8 mm deep,
  were tried: side on, it waved like a flag.)
- fuselage: sheet aluminium from the cowl back to the joint at x = 1.58 m, where the paint ends its panels, with its
  screws along the joint; cloth behind it, taut, with no frame showing (the Brussels original's sides are flat), and a
  taped seam at x = 0.93 m, which the paint draws too.
- texels that two places of the aircraft share (the lower wing's trailing edge outboard holds the wall of the upper
  wing's aileron bay; the fuselage's top edge holds a strip of the decking) take nothing but the plain skin. The
  upper wing's are slivers, within the hinge's gap and at the tip's end, and take the cloth beside them (`wings`).
- the ailerons' open hinges: straight lines fitted to where aileron and wing meet in the picture, and drawn from the
  distance to them, even and whole (`hinges`).

The shine: aluminium dope is paint, and no material here is flagged metal for it; its powder gives it a silvery
sheen, a reflectance three times a clear dope's, broad. The fuselage's sheet is satin aluminium, brighter and
sharper. One normal map and one specular map a skin serve every livery, as each is aluminium dope with markings.

The colour of every livery's two pictures is shaded once, lightly: a stamp (relief.json) says which are done, and a
second run changes nothing. When a rebuild paints a skin again, this shades it again. The maps are made for
`roughness 1`.
"""
import json, os, sys
import numpy as np
from scipy import ndimage

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path[:0] = [os.path.join(HERE, '..', '..'), os.path.join(HERE, '..')]
import acskinbake as ab
from acskinbake import band, smoothstep
import albatros as al

camel = al.camel
ROOT = os.path.normpath(os.path.join(HERE, '..', '..', '..', '..'))
DIRECTORY = os.path.join(ROOT, 'target', 'aces', 'models', 'aircraft', 'nieuport-17')
FILES = ['nieuport-17.obj', 'tail.obj', 'elevator.obj', 'rudder.obj', 'wing-left.obj', 'wing-right.obj',
         'aileron-left.obj', 'aileron-right.obj']
BODY, TAIL, ELEVATOR, RUDDER, WING_L, WING_R, AIL_L, AIL_R = range(8)
SIZE = 2048
LIVERIES = ('french', 'baracca', 'italian', 'nungesser', 'rfc', 'rfc2')      # french is the default's
ALI_SPECULARITY = 2.75                  # (1 + 2.75)^4 = 198
FUSO_SPECULARITY = 3.0                  # 256, for the sheet
SILVER = 0.13                           # aluminium dope's reflectance, where a clear dope's is 0.04
SHEET = 0.22                            # the fuselage's sheet aluminium, satin, under its oxide
SHEET_GLOSS = 90.0

# The structure, in the model's metres: x forward, y up, z toward the left wing.
UPPER_RIBS = np.array([-3.75, -3.42, -3.07, -2.75, -2.45, -2.15, -1.80, -1.38, -1.02, -0.68, -0.38, -0.01, 0.20, 0.46,
                       0.71, 0.96, 1.25, 1.51, 1.84, 2.12, 2.45, 2.76, 3.07, 3.35, 3.63, 3.89])
LOWER_PAINTED = np.array([-3.47, -3.16, -2.88, -2.55, -2.27, -1.98, -1.65, -1.27, -0.87, -0.46, 0.48, 0.87, 1.26,
                          1.66, 2.00, 2.31, 2.58, 2.88, 3.15, 3.40, 3.64])
LEVEL = 0.4                             # the upper wing is above this, the lower below
SLOPE = 0.0139                          # a bay's sag over its width: the D.H.2's 3.6 mm in 0.2585 m
UPPER = dict(root=2.54, spars=(0.10, 0.72), tip=4.08)
LOWER = dict(root=9.0, spars=(0.30, ))
STUB = 0.47                             # the lower wing's root rib: inboard of it the piece lies under the fuselage
TAIL_RIBS = np.array([-0.99, -0.66, -0.33, 0.33, 0.66, 0.99])
TAPE = 0.034
PANEL = 1.58                            # the sheet ends here, and the cloth begins
SEAM = 0.93                             # the cloth's taped seam
REACH = 32.0                            # the cloth is taut at an open hinge, and has its whole sag this many texels off
HINGE = 0.002                           # an open hinge's groove, as deep, 2 texels of 4 mm wide
APART = 0.03                            # two faces on one texel are of two places when this far apart


def between(stations, widest=0.6):
    """The stations with one more midway between each two that are no more than `widest` apart."""
    s = np.sort(stations)
    gaps = np.diff(s)
    return np.sort(np.concatenate([s, (s[:-1] + gaps / 2)[gaps <= widest]]))


LOWER_RIBS = between(LOWER_PAINTED)


def nearest(s, stations):
    """Each texel's distance to the nearest station, and the width of the bay that it lies in (past the last
    station, the last bay's)."""
    st = np.sort(stations)
    i = np.clip(np.searchsorted(st, s), 1, len(st) - 1)
    lo, hi = st[i - 1], st[i]
    return np.minimum(np.abs(s - lo), np.abs(hi - s)).astype(np.float32), (hi - lo).astype(np.float32)


def twins(directory, material, b, same):
    """The texels that two places of the aircraft share: those of every face that lies `APART` from what the bake
    kept at the face's middle. Nothing true of one place alone may be drawn on them. `same` turns a place into what
    must differ for two places to count as two: a wing's top and its underside share texels here and there, as the
    rudder's two sides do, and a rib, a tape and the cloth's sag between them are true of both."""
    H, W = b.inside.shape

    def other(p, t):
        c = np.round(t.mean(0)).astype(int)
        if not (0 <= c[0] < W and 0 <= c[1] < H) or not b.inside[c[1], c[0]]:
            return False
        return np.linalg.norm(same(p.mean(0)) - same(b.P[c[1], c[0]])) > APART

    return ndimage.binary_dilation(ab.bake(directory, FILES, (material, ), SIZE, keep=other).inside, iterations=3)


def hinges(aileron, wing):
    """The open hinge round each aileron, 0 to 1, and how far each texel lies from it, in texels, and how much of its sag the
    cloth beside it has: two straight lines
    a piece, the aileron's front and its inner end, fitted through the texels where the aileron meets the wing in the
    picture, and drawn from the distance to them. Read texel by texel, the line was a staircase, and broke wherever a
    texel of it was shared."""
    rows, cols = np.indices(aileron.shape).astype(np.float32)
    far = np.full(aileron.shape, 1e9, np.float32)
    taut = np.ones(aileron.shape, np.float32)
    labels, count = ndimage.label(aileron)
    for i in range(1, count + 1):
        m = labels == i
        if m.sum() < 2000:
            continue
        lines = []
        for axis, u, v in ((0, cols, rows), (1, rows, cols)):        # the front runs along the rows, the end down them
            for step in (1, -1):
                # the wing lies a texel off at the front; at the end up to six, across a gutter, so the line is
                # drawn within the aileron's last texels there
                beside = np.any([np.roll(wing, n * step, axis) for n in range(1, 7 if axis else 2)], 0)
                at = m & ~np.roll(m, step, axis) & beside
                if at.sum() < 40:
                    continue
                # the front's line lies between the two; the end's half a texel within the aileron. A shared sliver
                # on the aileron is a hole in it, whose rim is no hinge: the fit begins at the middle of them all
                # and keeps what lies along one line
                off = (0.5 if axis else -0.5) * step
                k = np.array((0.0, np.median(v[at]) + off))
                for within in (12, 4, 2):
                    keep = np.abs(np.polyval(k, u[at]) - v[at] - off) < within
                    k = np.polyfit(u[at][keep], v[at][keep] + off, 1)
                keep = np.abs(np.polyval(k, u[at]) - v[at] - off) < 2
                if keep.sum() < 40:
                    continue
                lines.append((u, v, k, u[at][keep].min(), u[at][keep].max()))
        for u, v, k, lo, hi in lines:
            # an end that comes near the other line stops on it: the two meet in a corner, and neither runs past it
            for u2, v2, k2, lo2, hi2 in lines:
                if u2 is not u:
                    for end in (lo, hi):
                        corner = (k2[0] * np.polyval(k, end) + k2[1])
                        if abs(corner - end) < 8:
                            lo, hi = (corner, hi) if end == lo else (lo, corner)
            t = np.clip(u, lo, hi)
            off = np.hypot(u - t, (v - np.polyval(k, t)) / np.hypot(1, k[0]))
            far = np.minimum(far, off)
            taut = taut * smoothstep(1.5, REACH, off)                # each line's own: no crease where two meet
    return np.clip(1.7 - far, 0, 1), far, taut


def linen(x, s, ribs, W, lead, trail, aileron, edge, far, taut):
    """A wing's linen and its ailerons', above or below: height, tape, crest, hollow, and where its spars lie. `s` is
    the place along the span, signed; `lead` and `trail` the wing's edges at each
    texel's station, as the wing is swept; `far` how many texels off the aileron's open hinge a texel lies, and `taut`
    how much of its sag it has for that: the wing is taut there by that measure, as its own rear edge stands 6 cm ahead of the aileron's front on this model, and by
    the place in the model the cloth stepped down at the line."""
    chord = np.maximum(lead - trail, 0.2)
    c = (lead - x) / chord                                           # 0 at the leading edge, 1 at the trailing
    d, bay = nearest(s, ribs)
    outboard = np.abs(s) > W['root'] - 0.004
    # round a curved tip the chord changes from texel to texel, and a measure by the chord came out in stripes: there
    # the distance to the piece's edge alone says where the cloth is taut
    whole = smoothstep(W['tip'] - 0.10, W['tip'] - 0.30, np.abs(s)) if 'tip' in W else 1.0
    amount = (1 - whole * (1 - smoothstep(0.0, 0.10, c) * smoothstep(1.0, 0.93, c))) * smoothstep(0.0, 0.07, edge)
    # an aileron is a frame of its own: taut at its spar, behind the hinge, and at its trailing edge. Its front on the
    # model is a nose 7 cm ahead of the line that shows, under the wing: `far` is the measure of the line
    amount = np.where(aileron, smoothstep(0.0, 0.10, edge), amount) * taut
    if 'tip' in W:
        # and the sag stops short of the tip's curve, whose texels are drawn out round it: it smeared there
        amount = amount * smoothstep(W['tip'] - 0.03, W['tip'] - 0.15, np.abs(s))
    h, tape, crest, hollow = camel.cloth(d, bay, x, amount, SLOPE * bay, tape=TAPE)
    h = h * smoothstep(1.5, 6.0, far)                                # the tapes end at the line too
    strip = band(c - 0.03, 0.012, 0.006) * ~aileron                  # the tape round the leading edge
    h = h + 0.0005 * strip
    tape = np.maximum(tape, 0.7 * strip)
    spars = np.zeros_like(x)
    for back in W['spars']:
        spars = np.maximum(spars, band((c - back) * chord, 0.016, 0.02))
    return h, tape, crest, hollow, spars * ~aileron


def silvered(refl, gloss, dope, sheet=None):
    """Aluminium dope's sheen, and the sheet's: the reflectance keeps what the finish made of it (the gaps, the
    grime), scaled."""
    refl = np.where(dope, refl * (SILVER / 0.04), refl)
    if sheet is not None:
        refl = np.where(sheet, refl * (SHEET / 0.04), refl)
        gloss = np.where(sheet, gloss * (SHEET_GLOSS / al.ENAMEL), gloss)
    return refl, gloss


def write(directory, stamp, sheet, shade, specularity):
    for livery in LIVERIES:
        name = '%s-%s' % (sheet, livery)
        al.shaded(directory, stamp, name, shade)
        with open(os.path.join(directory, (sheet if livery == 'french' else name) + '.mat'), 'w') as f:
            f.write(MAT % (name, sheet, sheet, specularity))


def wings(directory, fl, stamp):
    b = ab.bake(directory, FILES, ('ali', ), SIZE)
    shared = twins(directory, 'ali', b, lambda p: p[[0, 2]])         # in plan
    x, y, z = b.P[..., 0], b.P[..., 1], b.P[..., 2]
    zero = np.zeros(x.shape, np.float32)
    none = zero > 1
    # the sheet's pieces: each wing's top and its underside, the tail's two, and the wood of the wells. A piece is
    # one wing's, above or below, whole: what its middle says holds for all of it
    upper, lower, level, under, scraps = (none.copy() for _ in range(5))
    labels, count = ndimage.label(b.inside)
    for i in range(1, count + 1):
        m = labels == i
        parts = set(np.unique(b.part[m]).tolist())
        if parts & {WING_L, WING_R} and m.sum() > 100000:
            (upper if np.median(y[m]) > LEVEL else lower)[m] = True
        elif ELEVATOR in parts and m.sum() > 50000:
            level |= m
        else:
            scraps |= m
            continue
        if b.N[..., 1][m].mean() < 0:
            under |= m
    flying = upper | lower
    # a lower wing's piece holds a strip of the upper wing besides
    plain = scraps | (shared & ~level & ~upper) | (lower & (y > LEVEL))
    aileron = upper & np.isin(b.part, (AIL_L, AIL_R))
    edge = al.rim(flying & ~plain, b)

    h, tape, crest, hollow, spars = (zero.copy() for _ in range(5))
    lead_of = zero.copy()
    gap, far, taut = hinges(aileron, upper & ~aileron)
    for mask, ribs, W in ((upper, UPPER_RIBS, UPPER), (lower, LOWER_RIBS, LOWER)):
        good = mask & ~plain & ~shared
        lead, trail = al.edges_of(good, np.abs(z), x)
        out = linen(x, z, ribs, W, lead, trail, aileron, edge, *((far, taut) if mask is upper else (zero + 1e9, zero + 1)))
        h, tape, crest, hollow, spars = (np.where(mask, new, old) for new, old in zip(out, (h, tape, crest, hollow, spars)))
        lead_of = np.where(mask, lead, lead_of)
    plain |= lower & (np.abs(z) < STUB)
    # the upper wing's shared texels are slivers: the faces within the hinge's gap, along its line, and the tip's end.
    # Left flat they stood as steps in the cloth, and broke the hinge's line; they take the cloth beside them, which
    # is as true of them as anything, and the gap is true of all the faces within it
    mend = upper & shared
    for part in (aileron, ~aileron):
        near = ndimage.distance_transform_edt(mend | ~upper | ~part, return_distances=False, return_indices=True)
        fill = mend & part
        h, tape, crest, hollow, spars = (np.where(fill, a[near[0], near[1]], a) for a in (h, tape, crest, hollow, spars))
        # and the place and the size of the texel beside them, by which `slopes` knows its neighbours
        b.P, b.su, b.sv = (np.where(fill if a.ndim == 2 else fill[..., None], a[near[0], near[1]], a) for a in (b.P, b.su, b.sv))
    h = np.where(mend, ndimage.gaussian_filter(h, 3), h)            # the nearest texel's, from every side: no seams
    spars = spars * under                                            # underneath the cloth lies on the spars
    h = h + 0.0010 * spars

    # the tailplane and the elevator: taut at the rim, where the texels are the elevator's alone; where the tailplane
    # shares them, the ribs and the sag alone, with no edge; plain where the fuselage's end lies on it
    d, bay = nearest(z, TAIL_RIBS)
    amount = np.where(shared, 1.0, smoothstep(0.0, 0.07, al.rim(level, b))) * smoothstep(0.10, 0.18, np.abs(z))
    amount = ndimage.gaussian_filter(amount.astype(np.float32), 3)
    out = camel.cloth(d, bay, x, amount, SLOPE * bay, tape=TAPE)
    h, tape, crest, hollow = (np.where(level, new, old) for new, old in zip(out, (h, tape, crest, hollow)))
    gap = gap * upper * ~plain
    h, tape, crest, hollow = (np.where(plain, 0.0, a) for a in (h, tape, crest, hollow))

    cloth = (flying | level) & ~plain
    # the lower wing's roots are stepped on; underneath, they take the engine's oil and what the wheels throw
    handled = np.where(lower & ~under, (1 - smoothstep(0.6, 1.0, np.abs(z))) * smoothstep(0.1, 0.3, lead_of - x), 0.0)
    grimy = np.where(lower & under, 0.6 * (1 - smoothstep(0.5, 1.5, np.abs(z))), 0.0)
    K = dict(ply=none, metal=none, plain=plain, fabric=cloth, under=under, upright=none, joint=zero, pins=zero,
             studs=zero, edges=zero, tape=tape, hollow=hollow, crest=crest, gap=gap, handled=handled, grimy=grimy, tone=zero)
    gloss, refl, shade = al.finish(b, fl, K, (1 + ALI_SPECULARITY) ** 4)
    refl, gloss = silvered(refl, gloss, cloth)
    # the paint has a rib's line already: its tape takes no more of the shade; underneath a spar shows through
    shade = shade / (1 + 0.08 * tape * cloth)
    shade = shade * np.where(under, 1 - 0.05 * spars, 1.0)
    (sx, sy), refl, alpha, shade = al.maps(b, h, gloss, refl, shade, ALI_SPECULARITY, sharp=plain)
    # the hinge's groove, from the distance to its line, smooth: as a height it stepped, for `slopes` takes no
    # difference across the line, where the wing's rear and the aileron's front lie 6 cm apart on the model
    gy, gx = np.gradient(-HINGE * np.exp(-(far / 2.0) ** 2))
    groove = upper & ~plain
    sx, sy = sx + np.where(groove, gx / 0.004, 0.0), sy + np.where(groove, gy / 0.004, 0.0)
    ab.save_normals(ab.encode_normals(sx, sy), os.path.join(directory, 'ali_norm.jpg'))
    ab.save_specular(refl, alpha, os.path.join(directory, 'ali_spec.png'))
    write(directory, stamp, 'ali', shade, ALI_SPECULARITY)


def hull(directory, fl, stamp):
    b = ab.bake(directory, FILES, ('fuso', ), SIZE)
    shared = twins(directory, 'fuso', b, lambda p: np.array((p[0], p[1])))       # from the side
    x, y, z = b.P[..., 0], b.P[..., 1], b.P[..., 2]
    zero = np.zeros(x.shape, np.float32)
    none = zero > 1
    # the sheet's pieces: the two sides (each with half the decking), the belly, the rudder's two sides; and the
    # gun, the bulkhead and the ends, which are painted parts and take no relief
    skin, rudder, parts_ = none.copy(), none.copy(), none.copy()
    labels, count = ndimage.label(b.inside)
    for i in range(1, count + 1):
        m = labels == i
        if set(np.unique(b.part[m]).tolist()) == {RUDDER}:
            rudder |= m
        elif m.sum() > 200000:
            skin |= m
        else:
            parts_ |= m
    plain = parts_ | shared
    sheet = skin & (x > PANEL) & ~plain
    cloth = ((skin & ~sheet) | rudder) & ~plain
    # whether a texel of the skin is of a side or of the decking and the belly, by how the place changes over the
    # picture (this model's normals do not say: it is drawn from both sides)
    gu, gv = np.gradient(b.P, axis=1), np.gradient(b.P, axis=0)
    n = np.cross(gu, gv)
    side = np.abs(n[..., 2]) > np.abs(n[..., 1])
    along = np.where(side, y, z)

    # the sheet stands a little proud of the cloth at its joint, with a row of screws; the cloth has a taped seam
    lap = 0.0008 * smoothstep(-0.004, 0.004, x - PANEL)
    edges = band(x - PANEL, 0.003, 0.004) * skin
    studs = camel.dots(along, x - PANEL - 0.016, 0.06, 0.0045) * sheet
    seam = band(x - SEAM, 0.015, 0.006) * cloth * skin
    h = np.where(skin, lap + 0.0005 * studs + 0.0004 * seam, 0.0)
    tape = seam
    # the rudder: flat, in its hem
    hem = band(al.rim(rudder & ~plain, b) - 0.022, 0.011, 0.006) * rudder
    h = np.where(rudder, 0.0006 * hem, h)
    tape = np.where(rudder, 0.7 * hem, tape)
    h, tape, studs, edges = (np.where(plain, 0.0, a) for a in (h, tape, studs, edges))

    # hands at the cockpit; the rotary's oil along the belly and low on the sides, most behind the cowl
    handled = np.where(skin, band(np.hypot(x - 1.25, y - 0.6), 0.2, 0.3), 0.0)
    grimy = np.where(skin, smoothstep(0.1, -0.3, y) * smoothstep(-1.5, 1.5, x) * 0.7, 0.0)
    K = dict(ply=none, metal=sheet, plain=plain, fabric=cloth, under=none, upright=skin | rudder, joint=zero, pins=zero,
             studs=studs, edges=edges, tape=tape, hollow=zero, crest=zero, gap=zero, handled=handled, grimy=grimy,
             tone=zero)
    gloss, refl, shade = al.finish(b, fl, K, (1 + FUSO_SPECULARITY) ** 4)
    refl, gloss = silvered(refl, gloss, cloth, sheet)
    (sx, sy), refl, alpha, shade = al.maps(b, h, gloss, refl, shade, FUSO_SPECULARITY, sharp=sheet | plain)
    ab.save_normals(ab.encode_normals(sx, sy), os.path.join(directory, 'fuso_norm.jpg'))
    ab.save_specular(refl, alpha, os.path.join(directory, 'fuso_spec.png'))
    write(directory, stamp, 'fuso', shade, FUSO_SPECULARITY)


MAT = """{
	diffusemap aircraft/nieuport-17/%s
	normalmap aircraft/nieuport-17/%s_norm
	specularmap aircraft/nieuport-17/%s_spec
	roughness 1
	specularity %g
}
"""


def main():
    directory = sys.argv[1] if len(sys.argv) > 1 else DIRECTORY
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
