"""The Bristol Scout's cloth as cloth: the normal and specular maps of its wings, its tail and its rudder, drawn from
where each texel lies on the aircraft, and the frames just showing through its fuselage's linen.

    python3 -I -B scripts/aces/aircraft/bristol-scout/relief.py [directory]
    python3 -I -B scripts/aces/aircraft/bristol-scout/relief.py --check

The wings' ribs were thin ridges made for a roughness of 2 (RIBS * 0.5, after photographs in which the ribs show as a
shadow through the linen more than as ridges); the fleet's measure since is the Pfalz D.III's, 2.2 mm of sag in a bay
of 0.28 m, scaled here to each surface's own bay, as a narrow bay hangs less (aces-sources/plans/relief-brief.md).

- wings (`bristol2`): the upper's ribs 0.237 m apart from 0.13 m, the lower's 0.2395 m from 0.524 m: where the old
  map had them, which agrees with 1264 seen from above (photos/bristol-scout/1264-f.jpg: thirteen or fourteen to a
  half). The cloth sags 1.9 mm, is taut at the edges and the tips, and the ailerons' hinge is open.
- tailplane and elevator (`bristol2`): ribs 0.40 m apart, as the old map had them; 2.75 mm.
- rudder (`bristol1`): ribs 0.20 m apart by the height, as the old map had them; 1.6 mm.
- fuselage (`bristol1`): linen, taut, over a braced box. The frames just show: half a millimetre of sag between
  uprights on the sides and underneath, where the paint is linen. No drawing was at hand: the uprights are 0.42 m
  apart, by eye. The decking is left as it was.
- everything else on the two sheets keeps the old maps' relief, its slopes doubled for `roughness 1`, and the old
  gloss, the same exponent.

A texel's place on the model says what it is, and each surface's outline, drawn from its texels' places, says how far
its rim is (halberstadt-d3/relief.py's way). The liveries share the maps. The wings' and the rudder's colour takes the
hollows' shade once, every livery's, and no pale tape; a shade moves no hue. relief.json is the stamp of what is
done: a second run changes nothing.

`--check` changes nothing: it says, for every chart of every flying surface, how many of its texels face the other
way from the rest.
"""
import copy, hashlib, json, os, sys
import numpy as np
from PIL import Image
from scipy import ndimage

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path[:0] = [os.path.join(HERE, '..', '..'), os.path.join(HERE, '..')]
import acskinbake as ab
from acskinbake import smoothstep
import albatros as al

ROOT = os.path.normpath(os.path.join(HERE, '..', '..', '..', '..'))
DIRECTORY = os.path.join(ROOT, 'target', 'aces', 'models', 'aircraft', 'bristol-scout')
FILES = ['bristol-scout.obj', 'tail.obj', 'elevator.obj', 'rudder.obj', 'wing-left.obj', 'wing-right.obj',
         'aileron-left.obj', 'aileron-right.obj']
BODY, TAIL, ELEVATOR, RUDDER, WING_L, WING_R, AIL_L, AIL_R = range(8)
SIZE = 2048

MEASURE = (0.0022, 0.2785)              # the Pfalz D.III's: the sag, and the bay it is for
UPPER = tuple(0.13 + 0.237 * k for k in range(16))      # the upper wing's ribs, by the span
LOWER = tuple(0.524 + 0.2395 * k for k in range(14))    # the lower wing's
PLANE = (0.0, 0.39, 0.80, 1.19, 1.59)                   # the tailplane's and the elevator's
RUDDER_RIBS = (0.0, 0.20, 0.40, 0.60, 0.80, 1.0)        # the rudder's, by the height
FRAMES = tuple(-2.82 + 0.42 * k for k in range(8))      # the fuselage's uprights, to x = 0.12
FRAME_SAG = 0.0005
TAUT = 0.08                             # the cloth reaches its sag this far from a rim
WINGS = 2.75                            # bristol2's specularity: (1 + 2.75)^4 = 198
WAS = 3.25                              # the specularity that the old bristol2_spec was made for
WINGS_LIVERIES = ('bristol2', 'bristol2-1264', 'bristol2-khaki')
HULL_LIVERIES = ('bristol1', 'bristol1-1264', 'bristol1-hawker', 'bristol1-khaki')


def depth(ribs):
    """The sag for a surface's bays: the measure's, by the bay's width, and no more than a quarter over it."""
    bay = float(np.median(np.diff(ribs)))
    return MEASURE[0] * min(bay / MEASURE[1], 1.25)


def digest(path):
    with open(path, 'rb') as f:
        return hashlib.sha1(f.read()).hexdigest()


def only(b, mask):
    c = copy.copy(b)
    c.inside = b.inside & mask
    return c


def outline(u, v, cell=0.004):
    """Each point's distance in metres to the rim of the outline that the points (u, v) fill, seen square on."""
    lo_u, lo_v = u.min() - 0.1, v.min() - 0.1
    iu, iv = ((u - lo_u) / cell).astype(int), ((v - lo_v) / cell).astype(int)
    grid = np.zeros((iu.max() + 26, iv.max() + 26), bool)
    grid[iu, iv] = True
    grid = ndimage.binary_closing(grid, iterations=3)                 # a texel is up to 8 mm: no holes between them
    grid = ndimage.binary_fill_holes(grid)
    return ndimage.distance_transform_edt(grid)[iu, iv] * cell


def cloth(b, mask, along, ribs, rim, depth):
    """Cloth over ribs on the texels `mask`: the place `along` the surface says which rib is nearest, `rim` how far the
    surface's rim is. Returns the height, the tape, the crest and the hollow, the picture's size."""
    d, bay = al.nearest(along, ribs)
    return al.cloth(d, bay, b.P[..., 0], smoothstep(0.0, TAUT, rim) * mask, depth, tape=0.03)


def finish(b, fl, mask, under, parts, specularity):
    """The maps of the cloth on `mask`: `parts` are (height, tape, crest, hollow)."""
    h, tape, crest, hollow = parts
    zero = np.zeros(mask.shape, np.float32)
    K = dict(ply=zero > 1, metal=zero > 1, plain=zero > 1, fabric=mask, under=mask & under, upright=zero > 1,
             joint=zero, pins=zero, studs=zero, edges=zero, tape=0.3 * tape, hollow=hollow, crest=0.3 * crest, gap=zero,
             handled=zero, grimy=zero, tone=zero)
    c = only(b, mask)
    gloss, refl, shade = al.finish(c, fl, K, (1 + specularity) ** 4)
    (sx, sy), refl, alpha, shade = al.maps(c, h, gloss, refl, shade, specularity)
    # no pale tape; and a plain cloth takes half as much again of the hollows' shade, as the Pfalz's plain wings do:
    # a plain wing shows its form where a pattern hides it
    return sx, sy, refl, alpha, np.minimum(shade, 1.0) * (1 - 0.06 * np.clip(hollow, 0, 1) * mask)


def rim_of(mask, u, v):
    rim = np.zeros(mask.shape, np.float32)
    if mask.any():
        rim[mask] = outline(u[mask], v[mask])
    return rim


def doubled(path):
    """An old normal map's slopes, twice over: it was made for a roughness of 2."""
    old = np.asarray(Image.open(path).convert('RGB')).astype(np.float32) / 127.5 - 1.0
    nz = np.maximum(old[..., 2], 0.2)
    return np.clip(-old[..., 0] / nz * 2.0, -1.2, 1.2), np.clip(-old[..., 1] / nz * 2.0, -1.2, 1.2)


def flying(b):
    """bristol2's surfaces: name, texels, ribs."""
    x, y = b.P[..., 0], b.P[..., 1]
    level = b.inside & (np.abs(b.N[..., 1]) > 0.5)
    ailerons = level & np.isin(b.part, (AIL_L, AIL_R))
    wings = level & np.isin(b.part, (BODY, WING_L, WING_R)) & (x > 0.4)
    return [('upper wing', wings & (y > 0.85), UPPER), ('lower wing', wings & (y < -0.15), LOWER),
            ('ailerons', ailerons, UPPER), ('tailplane', level & (b.part == TAIL), PLANE),
            ('elevator', level & (b.part == ELEVATOR), PLANE)]


def wings_sheet(directory, fl, stamp):
    norm, spec = os.path.join(directory, 'bristol2_norm.jpg'), os.path.join(directory, 'bristol2_spec.png')
    if stamp.get('bristol2_norm') == digest(norm) and stamp.get('bristol2_spec') == digest(spec):
        print('bristol2: as it was made, by the stamp')
        return
    b = ab.bake(directory, FILES, ('bristol2', ), SIZE)
    span = np.abs(b.P[..., 2])
    zero = np.zeros(b.inside.shape, np.float32)
    parts, cloth_mask = [zero, zero, zero, zero], b.inside & False
    for name, mask, ribs in flying(b):
        rim = rim_of(mask, b.P[..., 2], b.P[..., 0])
        mine = cloth(b, mask, span, ribs, rim, depth(ribs))
        parts = [np.where(mask, m, p) for m, p in zip(mine, parts)]
        cloth_mask = cloth_mask | mask
        print('bristol2: %-10s %7d texels, %.2f mm of sag' % (name, mask.sum(), depth(ribs) * 1000))
    sx, sy, refl, alpha, shade = finish(b, fl, cloth_mask, b.N[..., 1] < 0, parts, WINGS)
    ox, oy = doubled(norm)
    sx, sy = np.where(cloth_mask, sx, ox), np.where(cloth_mask, sy, oy)
    rgba = np.asarray(Image.open(spec).convert('RGBA')).astype(np.float32) / 255.0
    exponent = np.minimum((1.0 + WAS * rgba[..., 3]) ** 4, (1 + WINGS) ** 4)
    alpha = np.where(cloth_mask, alpha, ab.gloss_alpha(exponent, WINGS))
    linear = np.where(rgba[..., :3] <= 0.04045, rgba[..., :3] / 12.92, ((rgba[..., :3] + 0.055) / 1.055) ** 2.4)
    refl3 = np.where(cloth_mask[..., None], refl[..., None], linear)
    ab.save_normals(ab.encode_normals(sx, sy), norm)
    ab.save_specular(refl3.astype(np.float32), alpha.astype(np.float32), spec)
    stamp['bristol2_norm'], stamp['bristol2_spec'] = digest(norm), digest(spec)
    shade = np.where(cloth_mask, shade, 1.0)
    for name in WINGS_LIVERIES:
        al.shaded(directory, stamp, name, shade)
        own = os.path.join(directory, name + '_spec.png')
        if name != 'bristol2' and os.path.exists(own):
            os.remove(own)
        with open(os.path.join(directory, name + '.mat'), 'w') as f:
            f.write(MAT % (name, WINGS))


def hull_sheet(directory, fl, stamp):
    norm = os.path.join(directory, 'bristol1_norm.jpg')
    if stamp.get('bristol1_norm') == digest(norm):
        print('bristol1: as it was made, by the stamp')
        return
    b = ab.bake(directory, FILES, ('bristol1', ), SIZE)
    x, y, z = b.P[..., 0], b.P[..., 1], b.P[..., 2]
    rudder = b.inside & (b.part == RUDDER) & (np.abs(b.N[..., 2]) > 0.5)
    rim = rim_of(rudder, x, y)
    parts = cloth(b, rudder, y, RUDDER_RIBS, rim, depth(RUDDER_RIBS))
    sx, sy, refl, alpha, shade = finish(b, fl, rudder, b.inside & False, parts, 3.25)
    # the fuselage's linen, by its colour in the plain livery: taut over the uprights, on the sides and underneath
    img = np.asarray(Image.open(os.path.join(directory, 'bristol1.jpg')).convert('RGB')).astype(np.float32)
    linen = ndimage.binary_opening((img[..., 0] - img[..., 2] > 18) & (img.mean(-1) > 150), iterations=2)
    hull = b.inside & np.isin(b.part, (BODY, TAIL)) & linen & (x < FRAMES[-1])
    sides, under = hull & (np.abs(b.N[..., 2]) > 0.7), hull & (b.N[..., 1] < -0.7)
    frames = np.zeros(x.shape, np.float32)
    for mask, rim in ((sides & (z > 0), rim_of(sides & (z > 0), x, y)), (sides & (z <= 0), rim_of(sides & (z <= 0), x, y)),
                      (under, rim_of(under, x, z))):
        d, bay = al.nearest(x, FRAMES)
        t = np.clip(d / (bay / 2), 0, 1)
        frames = np.where(mask, -FRAME_SAG * (1 - (1 - t) ** 2) * smoothstep(0.0, 0.06, rim), frames)
    c = only(b, sides | under)
    fx, fy = al.slopes(frames, c)
    ox, oy = doubled(norm)
    keep = sides | under
    sx = np.where(rudder, sx, ox + np.where(keep, fx, 0.0))
    sy = np.where(rudder, sy, oy + np.where(keep, fy, 0.0))
    ab.save_normals(ab.encode_normals(sx, sy), norm)
    stamp['bristol1_norm'] = digest(norm)
    shade = np.where(rudder, shade, 1.0)
    for name in HULL_LIVERIES:
        al.shaded(directory, stamp, name, shade)
        path = os.path.join(directory, name + '.mat')
        text = open(path).read()
        assert 'roughness 2' in text or 'roughness 1' in text, path
        with open(path, 'w') as f:
            f.write(text.replace('roughness 2', 'roughness 1'))
    print('bristol1: rudder %d texels, %.2f mm; linen over frames: sides %d, underneath %d'
          % (rudder.sum(), depth(RUDDER_RIBS) * 1000, sides.sum(), under.sum()))


def check(directory):
    """Every flying surface's charts: the texels that face the other way from their chart's most."""
    for sheet, axis in (('bristol2', 1), ('bristol1', 2)):
        b = ab.bake(directory, FILES, (sheet, ), SIZE)
        if sheet == 'bristol2':
            surfaces = [(name, mask) for name, mask, ribs in flying(b)]
        else:
            surfaces = [('rudder', b.inside & (b.part == RUDDER) & (np.abs(b.N[..., 2]) > 0.5))]
        for name, mask in surfaces:
            lab, n = ndimage.label(mask)
            for i in range(1, n + 1):
                piece = lab == i
                if piece.sum() < 2000:
                    continue
                up = (b.N[..., axis][piece] > 0).sum()
                odd = min(up, piece.sum() - up)
                print('%s %-10s chart of %7d texels faces %s: %d the other way (%.2f%%)'
                      % (sheet, name, piece.sum(), ('up' if axis == 1 else 'left') if up * 2 > piece.sum() else ('down' if axis == 1 else 'right'),
                         odd, 100.0 * odd / piece.sum()))


MAT = """{
	diffusemap aircraft/bristol-scout/%s
	normalmap aircraft/bristol-scout/bristol2_norm
	specularmap aircraft/bristol-scout/bristol2_spec
	roughness 1
	specularity %g
}
"""


def main():
    args = [a for a in sys.argv[1:] if not a.startswith('--')]
    directory = args[0] if args else DIRECTORY
    if '--check' in sys.argv:
        return check(directory)
    fl = al.fields()
    path = os.path.join(directory, 'relief.json')
    stamp = json.load(open(path)) if os.path.exists(path) else {}
    wings_sheet(directory, fl, stamp)
    hull_sheet(directory, fl, stamp)
    with open(path, 'w') as f:
        json.dump(stamp, f, indent=1, sort_keys=True)
        f.write('\n')


if __name__ == '__main__':
    main()
