"""The Caudron G.3 and G.4 as built things: the normal and specular maps of each one's skin, `texture` (both wings,
the pieces that the game moves as ailerons and elevator, the tailplane, the fins and the rudders, and the nacelle's
sides), drawn from where each texel lies on the aircraft; and the shine of the parts about it.

    python3 -I -B scripts/aces/aircraft/caudron-g3/relief.py [caudron-g3|caudron-g4]

acsurfaces.py gave every flying surface a ridge each 0.3 m (0.25 on the tail, 0.2 on the fins), which met none of the
points of the model's scalloped trailing edges. This runs after it, last in rebuild.sh, on acskinbake.py with the
Albatros's tools (../albatros.py) and the Camel's cloth, in bands of rows as the Breguet 14's does
(../breguet-14/relief.py).

This wing is not like the others, and the survivors say how it is (Hendon's G.3 no. 3066, Le Bourget's G.4 C1720;
looked at, nothing copied):

- the ribs are where the model's trailing edge has its points: the cloth's edge is a cord from rib end to rib end,
  and it draws in between them. The stations are measured on the model (the rearmost point of each scallop, the mean
  of the top's and the underside's, mirrored), so they are uneven, 0.3 to 0.5 m, and one comb serves above and below.
- above, the cloth lies over the ribs and sags between them, 0.0139 of the bay as on the rest of the fleet, with a
  tape over each; it is taut round the leading edge and the tips, and **not** at the trailing edge, which is no
  spar: the sag runs out to the cord, in its hem.
- underneath, each rib stands below the cloth as a batten, a strip of wood 18 mm wide: at its whole height behind the
  rear spar, where the wing is one surface, and low ahead of it. The two spars are lines across the ribs. Through
  the clear-doped linen the ribs and spars are darker, a little: the colour is shaded by one number in its three
  channels, so its hue stays.
- **no hinge**: both survivors warp. Neither shows a line across the upper wing where the model's ailerons begin, nor
  across the tail where its elevator does: the rear of each, behind the spar, bends. (Late G.3s had ailerons; the
  ones in the photographs, and every G.4 in them, have none.) The cloth and its ribs run across the model's joints
  without a mark.
- fins and rudders: flat in their hem, with the ribs that Hendon's shows, 0.33 m apart, at a third of the wings'
  measure; the rudder's hinge is real, and open.
- the nacelle's sides: cloth, taut and flat, as both survivors have them.

The parts about it: `cover`, the nacelle's plain linen, takes the skin's dope for its shine. The G.3's `cowl` is bare
aluminium sheet (no. 3066's nose panels, grey and unpainted beside the cream cloth): `surface "metal"`, and a bare
sheet's reflectance. The G.4's `cowl` is the two engines' cowls, which C1720 wears in cream paint: no flag, and a
satin enamel's shine. Both `bulkhead` are the shared pine, whole: its specular map too.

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
import rewood

camel = al.camel
ROOT = os.path.normpath(os.path.join(HERE, '..', '..', '..', '..'))
SIZE = 4096
SPECULARITY = 3.25                      # as the skins had: (1 + 3.25)^4 = 326
SLOPE = 0.0139                          # a bay's sag over its width: the D.H.2's 3.6 mm in 0.2585 m
TAPE = 0.034
SPAR = 0.45                             # the rear spar, of the chord from the leading edge: behind it, one surface
FRONT_SPAR = 0.09
BATTEN = 0.008                          # a rib under the cloth: 18 mm wide, this high behind the rear spar
LOW = 0.35                              # and this much of it ahead of the spar
FIN_PITCH = 0.33                        # the fins' and rudders' ribs (Hendon), at a third of the wings' measure
REACH = 32.0                            # the cloth is taut at an open hinge, and has its whole sag this many texels off
HINGE = 0.002                           # an open hinge's groove, as deep, 2 texels wide
LEVEL = 0.5                             # the upper wing is above this, the lower below
TAIL = -2.0                             # the tail is behind this

# Each aircraft: its parts' files, the ribs of each surface (metres from the middle, mirrored; the last is the tip),
# a texel's size, and the sheet's bands of rows, cut along the gutters between its pieces.
AIRCRAFT = {
    'caudron-g3': dict(
        rudders=('rudder.obj', 'rudder-2.obj'),
        upper=(0.0, 0.31, 0.62, 0.915, 1.17, 1.435, 1.735, 2.05, 2.38, 2.735, 3.09, 3.445, 3.815, 4.18, 4.515, 4.86,
               5.19, 5.53, 5.86, 6.165, 6.55),
        lower=(0.0, 0.39, 0.775, 1.19, 1.485, 1.865, 2.28, 2.675, 3.04, 3.445, 3.93),
        tail=(0.0, 0.30, 0.63, 0.945, 1.27, 1.60, 1.89, 2.29),
        fin_foot=-0.17, texel=0.0031, bands=(0, 1030, 2040, 2512, SIZE),
        cockpits=((1.25, 0.80), (0.55, 0.80)), bare_cowl=True),
    'caudron-g4': dict(
        rudders=('rudder.obj', 'rudder-2.obj', 'rudder-3.obj', 'rudder-4.obj'),
        upper=(0.0, 0.20, 0.49, 0.80, 1.185, 1.525, 1.865, 2.25, 2.655, 3.06, 3.55, 4.02, 4.45, 4.97, 5.43, 5.82,
               6.355, 6.755, 7.17, 7.62, 8.01, 8.35, 8.51),
        lower=(0.0, 0.33, 0.66, 0.975, 1.41, 1.825, 2.31, 2.79, 3.27, 3.76, 4.215, 4.76, 5.77),
        tail=(0.0, 0.28, 0.62, 0.925, 1.24, 1.57, 1.85, 2.24),
        fin_foot=-0.02, texel=0.0040, bands=(0, 916, 2000, 2660, SIZE),
        cockpits=((2.45, 0.70), (1.45, 0.70)), bare_cowl=False),
}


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


MAT = """{
	diffusemap aircraft/%s/%s
	normalmap aircraft/%s/%s_norm
	specularmap aircraft/%s/%s_spec
	roughness 1
	specularity %g
}
"""


def skin(name, directory, A, files, fl, stamp):
    whole = ab.bake(directory, files, ('texture', ), SIZE)
    done = [rows(rows_of(whole, r0, r1), A, files, fl) for r0, r1 in zip(A['bands'], A['bands'][1:])]
    sx, sy, refl, alpha, shade, cloth = (np.concatenate(a) for a in zip(*done))
    del whole, done
    ab.save_normals(ab.encode_normals(sx, sy), os.path.join(directory, 'texture_norm.jpg'))
    ab.save_specular(refl, alpha, os.path.join(directory, 'texture_spec.png'))
    al.shaded(directory, stamp, 'texture', shade, cloth=cloth)
    with open(os.path.join(directory, 'texture.mat'), 'w') as f:
        f.write(MAT % (name, 'texture', name, 'texture', name, 'texture', SPECULARITY))


def rows(b, A, files, fl):
    """The slopes, the reflectance, the gloss's alpha, the colour's shade and the cloth's texels of one band."""
    x, y, z = b.P[..., 0], b.P[..., 1], b.P[..., 2]
    texel = A['texel']
    zero = np.zeros(x.shape, np.float32)
    none = zero > 1
    rudder = np.isin(b.part, [files.index(f) for f in A['rudders']])
    # the sheet's pieces, by where each lies and which way it faces: each wing's top and its underside, the tail's
    # two, the fins' and the rudders' sides, the nacelle's two sides, and the scraps
    upper, lower, level, upright, hull, under, scraps = (none.copy() for _ in range(7))
    labels, count = ndimage.label(b.inside)
    for i, box in enumerate(ndimage.find_objects(labels), 1):
        m = np.zeros_like(none)
        m[box] = labels[box] == i
        if int(m.sum()) < 40000:
            scraps |= m
            continue
        n = np.abs(b.N[m].mean(0))
        behind = np.median(x[m]) < TAIL
        if n[1] > 0.7:
            (level if behind else upper if np.median(y[m]) > LEVEL else lower)[m] = True
            if b.N[..., 1][m].mean() < 0:
                under |= m
        elif n[2] > 0.5:
            (upright if behind else hull)[m] = True
        else:
            scraps |= m
    plain = scraps
    print('texture: upper wing %d, lower wing %d, tail %d, fins and rudders %d, nacelle %d, plain %d texels'
          % (upper.sum(), lower.sum(), level.sum(), upright.sum(), hull.sum(), plain.sum()))

    # the flying surfaces' cloth: the wings and the tail are made alike
    h, tape, crest, hollow, wood, lines, lead_of = (zero.copy() for _ in range(7))
    for mask, stations in ((upper, A['upper']), (lower, A['lower']), (level, A['tail'])):
        if not mask.any():
            continue
        tip = stations[-1]
        edge = camel.rim(mask, b)
        lead, trail = al.edges_of(mask, np.abs(z), x)
        chord = np.maximum(lead - trail, 0.2)
        c = (lead - x) / chord                                       # 0 at the leading edge, 1 at the trailing
        d, bay = nearest(z, mirrored(stations))
        # taut where it wraps the leading edge and round the tip; the trailing edge is a cord, and holds nothing flat
        amount = smoothstep(0.0, 0.08, c) * smoothstep(tip - 0.03, tip - 0.18, np.abs(z))
        amount = amount * np.maximum(smoothstep(0.0, 0.05, edge), smoothstep(0.80, 0.90, c))
        out = camel.cloth(d, bay, x, amount, SLOPE * bay, tape=TAPE)
        hem = band(edge - 0.010, 0.006, 0.004) * smoothstep(0.80, 0.92, c)
        height = out[0] + 0.0008 * hem
        # underneath: the ribs are battens below the cloth, whole behind the rear spar, and the spars cross them
        below = mask & under
        strip = band(d, 0.009, 0.004) * smoothstep(0.02, 0.06, c) * smoothstep(tip - 0.03, tip - 0.12, np.abs(z))
        rear = LOW + (1 - LOW) * smoothstep(SPAR - 0.02, SPAR + 0.02, c)
        spars = np.maximum(band(c - SPAR, 0.022 / chord, 0.012 / chord), band(c - FRONT_SPAR, 0.022 / chord, 0.012 / chord))
        height = np.where(below, out[0] - camel.CLOTH * 0.10 * SLOPE * bay * np.exp(-(d / 0.018) ** 2) * amount
                          + BATTEN * strip * rear + 0.0015 * spars * (1 - strip) + 0.0008 * hem, height)
        taped = np.where(below, 0.0, out[1])
        h, tape, crest, hollow = (np.where(mask, new, old) for new, old in
                                  zip((height, np.maximum(taped, 0.6 * hem), out[2], out[3]), (h, tape, crest, hollow)))
        wood = np.where(below, strip * rear, wood)
        lines = np.where(below, np.maximum(strip, 0.6 * spars), lines)
        lead_of = np.where(mask, lead, lead_of)

    # the fins and the rudders: nearly flat, in their hem, which stops at the hinge; the rudder's hinge is open
    far = np.full(x.shape, 1e9, np.float32)
    taut = np.ones(x.shape, np.float32)
    if (upright & rudder).any():
        front = float(x[upright & rudder].max())
        far = np.where(upright, np.abs(x - front) / texel, far).astype(np.float32)
        taut = smoothstep(1.5, REACH, far)
        rim = camel.rim(upright, b)
        d, bay = nearest(y, A['fin_foot'] + FIN_PITCH * np.arange(-1, 7))
        amount = smoothstep(0.0, 0.07, rim) * taut
        out = camel.cloth(d, bay, x, amount, SLOPE * bay / 3, tape=TAPE)
        hem = band(rim - 0.018, 0.009, 0.005) * smoothstep(0.03, 0.08, np.abs(x - front))
        h = np.where(upright, out[0] * smoothstep(1.5, 6.0, far) + 0.0006 * hem, h)
        tape = np.where(upright, np.maximum(out[1], 0.7 * hem), tape)
        crest, hollow = np.where(upright, out[2], crest), np.where(upright, out[3], hollow)

    # the nacelle's sides and the scraps: taut and flat
    h, tape, crest, hollow = (np.where(plain | hull, 0.0, a) for a in (h, tape, crest, hollow))
    gap = np.clip(1.7 - far, 0, 1) * upright
    flying = upper | lower | level
    cloth = (flying | upright | hull) & ~plain

    # the lower wing's roots take boots above, and underneath the engine's oil and what the wheels throw; hands at
    # the cockpits' rims; oil and dust low on the nacelle
    handled = np.where(lower & ~under, (1 - smoothstep(0.6, 1.1, np.abs(z))) * smoothstep(0.1, 0.3, lead_of - x), 0.0)
    for cx, cy in A['cockpits']:
        handled = np.where(hull, np.maximum(handled, band(np.hypot(x - cx, y - cy), 0.22, 0.25)), handled)
    grimy = np.where(lower & under, 0.6 * (1 - smoothstep(0.6, 1.8, np.abs(z))), 0.0)
    grimy = np.where(hull, 0.5 * smoothstep(0.0, -0.35, y), grimy)
    K = dict(ply=none, metal=none, plain=plain, fabric=cloth, under=under, upright=hull | upright, joint=zero,
             pins=zero, studs=zero, edges=zero, tape=np.maximum(tape, wood), hollow=hollow, crest=crest, gap=gap,
             handled=handled, grimy=grimy, tone=zero)
    gloss, refl, shade = al.finish(b, fl, K, (1 + SPECULARITY) ** 4)
    # a batten's wood, and a spar and a rib seen through the linen: darker, by one number, so the hue stays. The
    # tape's paler line, which `finish` gave the battens with their shine, goes first
    shade = np.where(wood > 0, shade / (1 + 0.06 * wood), shade) * (1 - 0.10 * lines) * (1 - 0.10 * wood)
    (sx, sy), refl, alpha, shade = al.maps(b, h, gloss, refl, shade, SPECULARITY, sharp=plain)
    # the hinges' grooves, from the distance to their lines, smooth
    gy, gx = np.gradient(-HINGE * np.exp(-(far / 2.0) ** 2))
    sx, sy = sx + np.where(upright, gx / texel, 0.0), sy + np.where(upright, gy / texel, 0.0)
    return tuple(a.astype(np.float32) for a in (sx, sy, refl, alpha, shade)) + (cloth, )


def linear(rgb):
    return np.where(rgb <= 0.04045, rgb / 12.92, ((rgb + 0.055) / 1.055) ** 2.4)


def regloss(directory, stamp, name, exponent, specularity, reflectance=None):
    """A part's specular map keeps what its painter made of it and takes a finish's gloss, and a reflectance if one
    is given: once, by the stamp. `specularity` is what its material has, or is given."""
    path = os.path.join(directory, name + '_spec.png')
    if stamp.get(name + '_spec') == al.digest(path):
        return
    was = float(open(os.path.join(directory, name + '.mat')).read().split('specularity')[1].split()[0])
    rgba = np.asarray(Image.open(path).convert('RGBA')).astype(np.float32) / 255.0
    old = (1.0 + was * rgba[..., 3]) ** 4
    new = np.clip(old * exponent / float(np.median(old)), 4.0, (1 + specularity) ** 4)
    rgb = linear(rgba[..., :3])
    if reflectance:
        rgb = rgb * reflectance / float(np.median(rgb))
    ab.save_specular(rgb.astype(np.float32), ab.gloss_alpha(new, specularity).astype(np.float32), path)
    stamp[name + '_spec'] = al.digest(path)
    print('%s: its gloss %.1f to %.1f' % (name, float(np.median(old)), exponent))


def rewrite(path, changes):
    """A material's lines, with the values of `changes` in place of its own; None takes a line out."""
    lines = [l for l in open(path).read().splitlines() if l.strip() not in ('{', '}')]
    for key, value in changes.items():
        lines = [l for l in lines if l.split()[:1] != [key]]
        if value is not None:
            lines.append('\t%s %s' % (key, value))
    with open(path, 'w') as f:
        f.write('{\n' + '\n'.join(lines) + '\n}\n')


def parts(name, directory, A, stamp):
    """The parts about the skin."""
    # the nacelle's plain linen: the skin's dope
    regloss(directory, stamp, 'cover', al.DOPE, SPECULARITY)
    cowl = os.path.join(directory, 'cowl.mat')
    if A['bare_cowl']:
        # bare aluminium sheet: the sky in it, and a bare sheet's reflectance in place of a paint's
        was = float(open(cowl).read().split('specularity')[1].split()[0])
        regloss(directory, stamp, 'cowl', 90.0, was, reflectance=0.2)
        rewrite(cowl, {'surface': '"metal"'})
    else:
        # cream paint on the engines' cowls: a satin enamel
        regloss(directory, stamp, 'cowl', al.ENAMEL, 2.0)
        rewrite(cowl, {'specularity': '2', 'surface': None})
    # the bulkhead is the shared pine, whole
    rewood.alias('aircraft/%s/bulkhead' % name, 'pine')


def main():
    name = sys.argv[1] if len(sys.argv) > 1 else 'caudron-g3'
    A = AIRCRAFT[name]
    directory = os.path.join(ROOT, 'target', 'aces', 'models', 'aircraft', name)
    files = [name + '.obj', 'tail.obj', 'elevator.obj', 'wing-left.obj', 'wing-right.obj', 'aileron-left.obj',
             'aileron-right.obj'] + list(A['rudders'])
    fl = al.fields()
    stamp_path = os.path.join(directory, 'relief.json')
    stamp = json.load(open(stamp_path)) if os.path.exists(stamp_path) else {}
    skin(name, directory, A, files, fl, stamp)
    parts(name, directory, A, stamp)
    with open(stamp_path, 'w') as f:
        json.dump(stamp, f, indent=1, sort_keys=True)
        f.write('\n')


if __name__ == '__main__':
    main()
