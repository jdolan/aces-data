"""The SPAD S.XIII as a built thing: the normal and specular maps of its wings (`ali`), its tailplane (`stab`) and
its fuselage, fin, rudder and cowl (`fuso`, which the `nose` materials wear too), drawn from where each texel lies
on the aircraft.

    python3 -I -B scripts/aces/aircraft/spad-s13/relief.py [directory]

Its maps came from acsurfaces.py and acdetail.py, made for a roughness of 2.5: a crumpled weave all over the fuselage
and low ridges on the wings. Here the structure is placed in metres on the model (acskinbake.py), with the tools of
aircraft/albatros.py and of aircraft/worn.py, which keeps every wearer of a texel and measures each cloth surface's
rim on the model. What it is built of is read from the photographs in aces-sources/photos/spad-s13 (sources.md):

- the wings' ribs hardly stand: a thin tape a rib, two spars that show through, a scalloped trailing edge. The ribs
  are where the model's trailing edge has its cusps, measured (UPPER_RIBS, LOWER_RIBS: about 0.156 m apart), so that
  each ends in its cusp; the upper wing's innermost, where the edge is cut away, run on at the same pitch. The sag
  is the fleet's, the Albatros D.III's 3.6 mm in a bay of 0.38 m, by the bay's width (DEPTH: 1.5 mm), which the
  tools draw five times as deep. Only the upper wing has ailerons; their hinge and inboard ends are open;
- the tailplane and the elevator take the stations of the elevator's cusps (TAIL_RIBS), the rudder those of its own
  (RUDDER_RIBS); the fin is smooth, with a hem round its rim;
- the fuselage's cloth is taut. Its sides are flat from longeron to longeron, with a row of tacks under the upper
  one; above it the cloth lies on stringers, in flats (STRINGERS a side, FLAT deep at the widest: what a round of
  that size loses between two stringers, at life size, for it is a shape and no sag). The model's decking is round.
  The sheet is drawn from the side, so only the two flats next to the longeron have texels enough (DRAWN), and the
  cloth turns over a stringer broadly (ROUND): a crease along the fuselage came out in steps;
- the bay under the tailplane (behind STERN) is a painted panel, as the paint has it;
- the cowl (`nose`: ahead of SEAM) is sheet metal under gloss paint, in every scheme: none of it is bare. Its
  joints and rivets are the paint's own, read from the plain skin (albatros.painted; kept in cowl.png), and stand
  where it has them; the finish is sharp, so its slopes are gentle and its panels flat between them.

One dope, one value: `stab` takes the wings' specularity, 3.25, in place of 1.25, which held it under an exponent
of 26. The five `nose` materials take one specular map, nose_spec, and one specularity; they had three, and two of
them none that was theirs. The maps are 2048 a side, PNGs, right at `roughness 1`. Each scheme's colour takes the
hollows' shade once (relief.json is the stamp): a shade moves no hue. The script runs last in rebuild.sh.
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

ROOT = os.path.normpath(os.path.join(HERE, '..', '..', '..', '..'))
AIRCRAFT = 'spad-s13'
DIRECTORY = os.path.join(ROOT, 'target', 'aces', 'models', 'aircraft', AIRCRAFT)
FILES = ['spad-s13.obj', 'tail.obj', 'elevator.obj', 'rudder.obj', 'wing-left.obj', 'wing-right.obj',
         'aileron-left.obj', 'aileron-right.obj', 'wheels.obj']
BODY, TAIL, ELEVATOR, RUDDER, WING_L, WING_R, AIL_L, AIL_R, WHEELS = range(9)
SCHEMES = ('', '-fonck', '-guynemer', '-luke', '-rickenbacker')
SIZE = 2048
COWL = os.path.join(HERE, 'cowl.png')   # the cowl's joints (red) and rivets (green), as the unshaded skin has them

# Specularity: the sharpest highlight a map can ask for is (1 + s)^4. The wings' and the fuselage's are as they
# were; the tailplane's was 1.25; the cowl's is the plain scheme's, which Jay set, for all five.
SPECULARITY = dict(ali=3.25, stab=3.25, fuso=3.25, nose=2.79)

# --- the wings, in the model's metres: x forward, y up, z along the span
DEPTH = 0.0036 * 0.156 / 0.38           # the cloth's sag in a bay, in life
UPPER_RIBS = (0.0, 0.145, 0.30, 0.455, 0.61, 0.761, 0.925, 1.077, 1.215, 1.376, 1.548, 1.688, 1.858, 2.019,
              2.165, 2.315, 2.485, 2.635, 2.795, 2.955, 3.115, 3.255, 3.425, 3.565, 3.71)
LOWER_RIBS = (0.40, 0.561, 0.724, 0.877, 1.015, 1.176, 1.348, 1.488, 1.658, 1.819, 1.998, 2.15, 2.289, 2.468,
              2.601, 2.731, 2.889, 3.051, 3.23, 3.392, 3.55)
SPARS = (0.29, 0.71)                    # behind the leading edge: where the struts stand
UPPER = dict(root=2.024, spars=SPARS, riblets=0.0, ribs=UPPER_RIBS, depth=DEPTH)
LOWER = dict(root=99.0, spars=SPARS, riblets=0.0, ribs=LOWER_RIBS, depth=DEPTH)
LEVEL = 0.4                             # the upper wing is above this, the lower below
HINGE = (2.024, 1.181, 0.0)             # the ailerons' hinge: the span at its inboard end, x there, and no sweep
WING_SURFACES = [('upper wing, top', (0, 2)), ('upper wing, bottom', (0, 2)), ('lower wing, top', (0, 2)),
                 ('lower wing, bottom', (0, 2))]

# --- the tail
TAIL_RIBS = (0.17, 0.395, 0.595, 0.815, 0.99, 1.20)
RUDDER_RIBS = (0.388, 0.628, 0.848, 1.028)
TAIL_DEPTH = 0.0036 * 0.21 / 0.38
RUDDER_DEPTH = 0.0015                   # the museum's rudder shows its scallops and no rib
ELEVATOR_HINGE = -2.342
STAB_SURFACES = [('tailplane, top', (0, 2)), ('tailplane, bottom', (0, 2)), ('elevator, top', (0, 2)),
                 ('elevator, bottom', (0, 2))]
FUSO_SURFACES = [('rudder, left', (0, 1)), ('rudder, right', (0, 1)), ('fin, left', (0, 1)), ('fin, right', (0, 1)),
                 ('the rest', (0, 1))]
REST = 4

# --- the fuselage
SEAM = 1.5                              # ahead of this the `fuso` material's own faces are fittings, painted
FIN = (-1.25, 0.5)                      # the fin is behind this and above this, in two files
STERN = -1.63                           # behind this, under the tailplane: a painted panel
GEAR = -0.42                            # below this: the legs, the axle's fairing and the wheels' covers
STRINGERS = 5                           # the decking's flats a side, from the longeron to the middle
FLAT = 0.0040                           # how far a flat lies under the round, where the fuselage is 0.82 m wide
DRAWN = (1.7, 2.7)                      # the flats that the sheet can hold, counted from the longeron: they fade here
ROUND = 0.5                             # how round the cloth turns over a stringer, of half a flat's width
TACKS = 0.20                            # a tack under the upper longeron this often
GLOSS = 100.0                           # gloss paint on sheet metal: the museum's cowls mirror their lamps


def wing_group(fi, p, n):
    """The wing surface that a face belongs to (WING_SURFACES)."""
    return (0 if p.mean(0)[1] > LEVEL else 2) + int(n[1] < 0)


def stab_group(fi, p, n):
    """The tailplane's surface that a face belongs to (STAB_SURFACES). No face is left out for the way it looks."""
    return (0 if fi == TAIL else 2) + int(n[1] < 0)


def fuso_group(fi, p, n):
    """The surface of the fuselage's sheet that a face belongs to (FUSO_SURFACES)."""
    if fi == RUDDER:
        return 0 + int(n[2] < 0)
    c = p.mean(0)
    if fi in (BODY, TAIL) and c[0] < FIN[0] and c[1] > FIN[1] and abs(c[2]) < 0.06 and abs(n[2]) > abs(n[1]):
        return 2 + int(n[2] < 0)
    return REST


def report(w, surfaces, ways, ribs):
    """What worn.py finds of a sheet's charts that lie on one another."""
    L = w.layers
    print('wearers a texel: %s; past the fourth: %d'
          % ({int(k): int((L.count == k).sum()) for k in np.unique(L.count)}, L.lost))
    worn.report(w, surfaces, ways, ribs)


MAT = """{
	diffusemap aircraft/spad-s13/%s
	normalmap aircraft/spad-s13/%s_norm
	specularmap aircraft/spad-s13/%s_spec
	roughness 1
	specularity %g
}
"""


def save(directory, name, slopes, refl, alpha, sharp=None):
    """A sheet's normal map, a PNG in place of acsurfaces.py's JPEG, its specular map, and each scheme's material."""
    sx, sy = slopes
    al.save_normals(sx, sy, os.path.join(directory, name + '_norm.png'),
                    sharp=np.zeros(sx.shape, bool) if sharp is None else sharp)
    if os.path.exists(os.path.join(directory, name + '_norm.jpg')):
        os.remove(os.path.join(directory, name + '_norm.jpg'))
    al.save_specular(refl, alpha, os.path.join(directory, name + '_spec.png'))
    for scheme in SCHEMES if name != 'stab' else ('', ):
        with open(os.path.join(directory, name + scheme + '.mat'), 'w') as f:
            f.write(MAT % (name + scheme, name, name, SPECULARITY[name]))


def shaded(directory, stamp, name, shade):
    """Each scheme's colour takes the shade, once."""
    for scheme in SCHEMES if name != 'stab' else ('', ):
        side = Image.open(os.path.join(directory, name + scheme + '.jpg')).size
        al.shaded(directory, stamp, name + scheme, cv2.resize(shade.astype(np.float32), side,
                                                              interpolation=cv2.INTER_LINEAR))


def wings(directory, fl, stamp):
    """The wings' sheet, as albatros.flying draws a wing."""
    w = worn.wear(directory, FILES, ('ali', ), SIZE, wing_group, WING_SURFACES)
    span = lambda P: np.abs(P[..., 2])
    report(w, WING_SURFACES, [span] * 4, [UPPER_RIBS] * 2 + [LOWER_RIBS] * 2)
    b = w.bake
    cloth = b.inside & (w.surface >= 0)
    under = b.inside & np.isin(w.surface, (1, 3))
    (slopes, refl, alpha, shade), padded, cloth = al.flying(b, fl, dict(
        upper=UPPER, lower=LOWER, level=LEVEL, hinge=HINGE, ailerons=(AIL_L, AIL_R), specularity=SPECULARITY['ali'],
        plates=~cloth, tapes=0.6, hollows=0.5, under=under, rim=w.rim))
    save(directory, 'ali', slopes, refl, alpha)
    shaded(directory, stamp, 'ali', shade)


def tailplane(directory, fl, stamp):
    """The tailplane's sheet: doped cloth over its ribs, and the elevator's open hinge."""
    w = worn.wear(directory, FILES, ('stab', ), SIZE, stab_group, STAB_SURFACES)
    z_of = lambda P: np.abs(P[..., 2])
    report(w, STAB_SURFACES, [z_of] * 4, [TAIL_RIBS] * 4)
    b = w.bake
    x, z = b.P[..., 0], b.P[..., 2]
    zero = np.zeros(x.shape, np.float32)
    none = zero > 1
    cloth = b.inside & (w.surface >= 0)
    under = b.inside & np.isin(w.surface, (1, 3))
    h, tape, crest, hollow = al.frame_cloth(b, np.abs(z), x, TAIL_RIBS, w.rim, TAIL_DEPTH)
    tape, crest = 0.6 * tape, 0.6 * crest
    gap = band(x - ELEVATOR_HINGE, 0.004, 0.004) * cloth
    h = h + al.open_hinge(gap)
    K = dict(ply=none, metal=none, plain=b.inside & ~cloth, fabric=cloth, under=under, upright=none, joint=zero,
             pins=zero, studs=zero, edges=zero, tape=tape, hollow=hollow, crest=crest, gap=gap, handled=zero,
             grimy=zero, tone=zero)
    gloss, refl, shade = al.finish(b, fl, K, (1 + SPECULARITY['stab']) ** 4)
    slopes, refl, alpha, shade = al.maps(b, np.where(cloth, h, 0.0), gloss, refl, shade, SPECULARITY['stab'])
    save(directory, 'stab', slopes, refl, alpha)
    shaded(directory, stamp, 'stab', shade)


def along(x, value, mask, which, step=0.05):
    """A table of (x, value) along the fuselage: the `which` percentile of `value` on the texels `mask`, a step."""
    xs, v = x[mask], value[mask]
    rows = []
    for a in np.arange(xs.min(), xs.max(), step):
        m = (xs >= a) & (xs < a + step)
        if m.sum() >= 20:
            rows.append((a + step / 2, np.percentile(v[m], which)))
    t = np.array(rows)
    t[:, 1] = ndimage.uniform_filter1d(ndimage.median_filter(t[:, 1], 5, mode='nearest'), 3, mode='nearest')
    return t


def fuselage(directory, fl, stamp):
    """The fuselage's sheet: taut cloth on the box and its decking, the rudder's and the fin's, a painted panel at
    the stern, painted legs, and the cowl's sheet metal under gloss paint, which the `nose` materials wear."""
    w = worn.wear(directory, FILES, ('fuso', ), SIZE, fuso_group, FUSO_SURFACES)
    x_of, y_of = (lambda P: P[..., 0]), (lambda P: P[..., 1])
    report(w, FUSO_SURFACES, [y_of] * 2 + [x_of] * 3, [RUDDER_RIBS] * 2 + [(0.0, )] * 3)
    b = w.bake
    # the cowl's faces, on the texels that no face of the fuselage's own wears
    c = ab.bake(directory, FILES, ('nose', ), SIZE)
    nose = c.inside & ~(w.layers.count > 0)
    for name in ('P', 'N', 'su', 'sv', 'part', 'mat'):
        mine, its = getattr(b, name), getattr(c, name)
        setattr(b, name, np.where(nose[..., None] if mine.ndim == 3 else nose, its, mine))
    b.inside = b.inside | nose
    surface = np.where(nose, -1, w.surface)
    x, y, z = b.P[..., 0], b.P[..., 1], b.P[..., 2]
    zero = np.zeros(x.shape, np.float32)
    none = zero > 1
    size = np.where(b.inside, np.minimum(b.su, b.sv), 0.0)
    rudder, fin = b.inside & np.isin(surface, (0, 1)), b.inside & np.isin(surface, (2, 3))
    rest = b.inside & (surface == REST)
    gear = rest & ((y < GEAR) | (x > SEAM))
    stern = rest & ~gear & (x < STERN)
    body = rest & ~gear & ~stern

    # --- the box: its width, its longerons' heights and its top, along its length
    whole = rest & ~gear
    wide_t = along(x, np.abs(z), whole, 99)
    wide = al.interp(wide_t, x)
    # (the decking's round leaves the side's plane slowly: its foot is where the fuselage is no longer at its widest)
    flat = whole & (np.abs(z) > wide - 0.02)
    upper = al.interp(along(x, y, whole & (np.abs(z) > wide - 0.004), 98), x)
    lower = al.interp(along(x, y, flat, 2), x)
    # the decking is drawn from the side, and its crown is a few texels high: the headrest's fairing, a piece of
    # its own above that, and any cap, are parted from the sides' charts there, and take no flats
    true = al.true_texels(b, ratios=(1.35, 2.0))
    charts, count = ndimage.label(body & (true > 0))
    large = np.isin(charts, 1 + np.nonzero(ndimage.sum(body, charts, range(1, count + 1)) > 50000)[0])
    deck = body & large & (y > upper)
    # the decking's crown, as the round that its flanks are part of would have it: the fairing does not count
    out = np.abs(z) / np.maximum(wide, 0.02)
    flank = deck & (out > 0.35) & (out < 0.9)
    crown = upper + (y - upper) / np.sqrt(1 - np.minimum(out, 0.95) ** 2)
    top = al.interp(along(x, crown, flank, 50), x)
    belly = body & ~deck & (y < lower + 0.03) & (np.abs(z) < wide - 0.02)
    side = body & ~deck & ~belly
    edge = ndimage.distance_transform_edt(body) * size              # from the cloth's edge in the picture
    held = smoothstep(0.0, 0.03, edge) * true
    # the decking: the cloth lies flat from stringer to stringer
    turn = np.arctan2((y - upper) / np.maximum(top - upper, 0.02), np.abs(z) / np.maximum(wide, 0.02))
    t = np.clip(turn / (np.pi / 2), 0.0, 1.0) * STRINGERS
    u = 2 * np.minimum(t - np.floor(t), np.ceil(t) - t)             # 0 on a stringer, 1 midway to the next
    # the cloth turns over a stringer, not an edge, and broadly: a crease a texel wide, along the fuselage, comes out
    # in steps where it crosses from one row of texels to the next
    u = (np.sqrt(u * u + ROUND ** 2) - ROUND) / (np.sqrt(1 + ROUND ** 2) - ROUND)
    # the sheet is drawn from the side, and the decking's texels grow long towards its crown: the flats fade out
    # over the third one, before the texels are too long to hold them
    hollow = (1 - (1 - np.clip(u, 0, 1)) ** 2) * held * deck * (1 - smoothstep(DRAWN[0], DRAWN[1], t))
    h = -FLAT * (wide / 0.41) * hollow
    # (no line of gloss along a stringer: the decking's texels are long, and a thin line there comes out in steps)
    # the sides: flat, and tacked under the upper longeron
    tacks = al.dots(x, y - (upper - 0.012), TACKS, 0.007) * side * held
    h = h - 0.0006 * tacks

    # --- the rudder and the fin
    rh, tape, crest, sag = al.frame_cloth(b, y, x, RUDDER_RIBS, w.rim, RUDDER_DEPTH)
    hem = band(w.rim - 0.022, 0.011, 0.006)
    h = np.where(rudder, rh, np.where(fin, 0.0006 * hem, h))
    tape = np.where(rudder, 0.35 * tape, np.where(fin, 0.4 * hem, 0.0))
    crest = 0.35 * np.where(rudder, crest, 0.0)
    hollow = np.where(rudder, sag, 0.25 * hollow)

    # --- the cowl: the paint's own joints and rivets
    # (read from the skin as rebuild.sh leaves it, before this has shaded it, and kept in COWL beside this script:
    # a skin that was shaded and saved again reads a little differently, and a second run must change nothing)
    skin = os.path.join(directory, 'fuso.jpg')
    if stamp.get('fuso') != al.digest(skin) or not os.path.exists(COWL):
        plain = np.asarray(Image.open(skin).convert('RGB').resize((SIZE, SIZE)))
        joint, pins = al.painted(plain, nose)
        joint = joint * (x < 2.70)                                   # the ring's paint is streaked, and reads as joints
        read = np.stack([np.clip(joint, 0, 1) * nose, np.clip(pins, 0, 1) * nose, zero], -1)
        Image.fromarray(np.round(read * 255).astype(np.uint8), 'RGB').save(COWL, optimize=True)
    read = np.asarray(Image.open(COWL), np.float32) / 255
    joint, pins = read[..., 0] * nose, read[..., 1] * nose
    h = h - 0.0006 * joint - 0.0005 * pins

    # --- the finish
    cloth = body | rudder | fin
    grimy = np.where(belly, 0.7 * smoothstep(-1.6, 1.5, x), 0.0)
    K = dict(ply=none, metal=stern | nose, plain=gear, fabric=cloth, under=belly, upright=side | deck | rudder | fin,
             joint=joint, pins=pins, studs=zero, edges=zero, tape=tape, hollow=hollow, crest=crest, gap=zero,
             handled=zero, grimy=grimy, tone=zero, drawn=nose.astype(np.float32))
    limit = (1 + SPECULARITY['nose']) ** 4
    gloss, refl, shade = al.finish(b, fl, K, limit)
    # gloss paint: one coat, uneven only broadly, dull in its joints; no fine noise, which a sharp highlight shows
    coat = GLOSS * np.exp(0.25 * fl['cloud'](x, 0.4 * np.arctan2(y - 0.1, z), 0.45)) * (1 - 0.5 * joint)
    gloss = np.where(nose, np.clip(coat, 4.0, limit), gloss)
    shade = np.where(tacks > 0, shade * (1 - 0.10 * tacks), shade)
    (sx, sy), refl, alpha, shade = al.maps(b, h, gloss, refl, shade, SPECULARITY['fuso'])
    sharp = ab.pad(nose, b.inside, reach=4) > 0.5
    slopes = [np.where(sharp, np.clip(a, -al.GENTLE, al.GENTLE), a) for a in (sx, sy)]
    save(directory, 'fuso', slopes, refl, alpha, sharp=sharp)
    shaded(directory, stamp, 'fuso', shade)
    # the cowl's own specular map: the same finish, under its own specularity
    its = ab.pad(np.where(b.inside, ab.gloss_alpha(gloss, SPECULARITY['nose']), 0.4), b.inside)
    al.save_specular(refl, its, os.path.join(directory, 'nose_spec.png'))
    for scheme in SCHEMES:
        with open(os.path.join(directory, 'nose' + scheme + '.mat'), 'w') as f:
            f.write(MAT % ('fuso' + scheme, 'fuso', 'nose', SPECULARITY['nose']))
        old = os.path.join(directory, 'nose' + scheme + '_spec.png')
        if scheme and os.path.exists(old):
            os.remove(old)                                           # two schemes had one of their own
    print('fuselage: %d texels of cloth (%d on the decking), %d of the stern panel, %d of legs and fittings, '
          '%d of the cowl; %d of a joint and %d of a rivet there'
          % (cloth.sum(), deck.sum(), stern.sum(), gear.sum(), nose.sum(), (joint > 0.5).sum(), (pins > 0.5).sum()))


def main():
    directory = sys.argv[1] if len(sys.argv) > 1 else DIRECTORY
    fl = al.fields()
    path = os.path.join(directory, 'relief.json')
    stamp = json.load(open(path)) if os.path.exists(path) else {}
    wings(directory, fl, stamp)
    tailplane(directory, fl, stamp)
    fuselage(directory, fl, stamp)
    with open(path, 'w') as f:
        json.dump(stamp, f, indent=1, sort_keys=True)
        f.write('\n')


if __name__ == '__main__':
    main()
