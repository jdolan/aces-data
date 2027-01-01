#!/usr/bin/env python3
"""The Fokker D.VII's cloth as a built thing, and a finish for each paint: the normal and specular maps of its wings,
tail and fuselage, and the light shading of their colour that goes with them.

    ~/Coding/quetoo/src/tools/.venv/bin/python3 -I -B scripts/aces/aircraft/fokker-d7/relief.py [directory]

The aircraft's maps are its author's, hand-made, and good: the nose's panels with their louvres, hinges and
fasteners, the fittings, the struts, the wheels, the airscrew, the engine, the guns and the cockpit are kept as they
are. What they lacked is drawn here, from where each texel lies on the model (acskinbake.py), with the Camel's tools
(aircraft/sopwith-camel/relief.py):

- the wings' cloth sags between the ribs. The author's normal map has each rib as a raised bar, 5.5 cm wide, on a
  flat wing, which the material's roughness of 8 made the most of; the bars stay, at three times their drawn height,
  and the cloth now hangs between them, five times as deep as life (CLOTH), as the other aircraft's does. The ribs'
  stations are the author's bars', measured in his map (ribs.py's way: the mean slope by span), 0.27 to 0.33 m
  apart, and not the same on the two sides; the scallops of the model's trailing edge agree with them (0.30 m);
- the plywood that covers a D.VII's leading edge back to the front spar, its rear edge cut in teeth, a point on
  each rib, which shows through the cloth as a step;
- the tailplane's and the elevators' cloth between their ribs, the fin's and the rudder's over their steel tube:
  flat, hemmed round the rim, the rudder's four cross tubes under a tape each;
- the fuselage's cloth is taut and smooth, with no relief but a third of the author's own seams and patches: no frame
  shows through it (Jay, 1 January 2027, of the Camel).

The finish: the specular maps' rgb is the reflectance (dope and paint 0.04), their alpha the gloss. Printed lozenge
cloth is a dyed linen under clear dope, and duller than a coat of paint: where a livery paints over the lozenge (the
red of Udet's, Goering's white, the Dutch green, the blue fuselages), it shines as oil paint does, and so each
livery that is painted so wears a specular map of its own. Where the paint lies is measured once, as what differs
from the liveries in lozenge, and kept in src/aces/aircraft/fokker-d7/paint/, so that a second run reads the same.
Tapes and rubbed crests shine, hollows are dull; a fuselage's flat side is duller than the rest, or it mirrors the
sun all at once.

The model came in a black and white check (the livery mimmi), with a serial and a cross on its fin and Mimmi. across
its upper wing, and every other livery was painted over it by scripts/aces/liveries/fokker-d7.py, which kept the light
and dark of what it covered: each showed the model's scheme through its paint, in its colour and in its gloss. Here
it is taken out of the colour, in every livery but mimmi:
- where a livery has a plain coat (`painted_over`; the rudder's white in every livery), the coat is its paint's own
  colour, each paint by itself, with the cloth's fine weave (`clean`): the squares, the serial, the thin dark
  lines where the model drew its frame, and Mimmi. go, and a cross or a letter stays, being a paint of its own.
  The coat is no one even colour for that (Jay sent the Albatros D.III back for looking like plastic): it keeps
  the wear that the shipped sheet had, taken from the model's white squares alone, where a coat has nothing of the
  squares, at scales under a fifth of a square, and carried along the fuselage over the black ones (`across`);
  it gains soft brushwork lengthwise, soot and oil behind the engine and along the belly, dust low down and toward
  the tail, and a very faint shade where the frame's tubes and the author's seams lie (hull's `life`). Measured
  in a box of each side with no marking, between 3 and 24 texels and 3 and 60, its contrast is no less than the
  shipped sheet's within the white squares;
- the edge between two paints is soft over a texel and a half, and the fuselage's straight crosses are drawn anew
  as two bars (`crosses`): the painter's were stepped, and had the model's black showing as a diamond in their
  middle. What a livery drew in black and grey on its paint is named (DRAWN: Hantelmann's skulls) and stays;
- where it is lozenge, or brushed in streaks that are meant to show (STREAKED: Gabriel's fuselage), the squares'
  light and dark are divided out, each paint against its own median (`unchecked`);
- the thin lines of a livery's paint that lie on its lozenge, where the painter took the lozenge's navy for the
  struts', take the lozenge's colour (`overspray`).
A fault of this script's first day is why each paint is measured by itself: a white fin among red sides was brought
toward the red. Compare every livery's new colour with the shipped one by numbers when this is changed.

What is kept, and from where: the author's normal maps, src/aces/aircraft/fokker-d7/<skin>_norm.jpg, at the
roughness that Jay set for each material (hull 2, wings 8: both are in the maps now, at roughness 1), and the
specular maps as they shipped before this script, src/aces/aircraft/fokker-d7/shipped/, for all that is no cloth.
The normal maps are PNGs with every value odd, and the specular maps' values are even, for the game's BC7 (the
Albatros's save_normals in aircraft/albatros.py says why): that, and its flattening of slopes under a degree, moves no
texel of the normal maps by more than two steps, and 97% of the hull's by one at most.

The diffuse maps are changed once: a stamp (relief.json) says which are done, and a second run changes nothing.
"""
import importlib.util, json, os, sys
import numpy as np
from PIL import Image
from scipy import ndimage
from scipy.cluster.vq import kmeans2

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, '..', '..'))
import acskinbake as ab
from acskinbake import band, smoothstep

_spec = importlib.util.spec_from_file_location('camel_relief', os.path.join(HERE, '..', 'sopwith-camel', 'relief.py'))
camel = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(camel)
Field, digest, nearest, CLOTH = camel.Field, camel.digest, camel.nearest, camel.CLOTH
_spec = importlib.util.spec_from_file_location('albatros', os.path.join(HERE, '..', 'albatros.py'))
albatros = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(albatros)

ROOT = os.path.normpath(os.path.join(HERE, '..', '..', '..', '..'))
DIRECTORY = os.path.join(ROOT, 'target', 'aces', 'models', 'aircraft', 'fokker-d7')
SOURCES = os.path.join(ROOT, 'src', 'aces', 'aircraft', 'fokker-d7')
SIZE = 2048
FILES = ['fokker-d7.obj', 'tail.obj', 'wing-left.obj', 'wing-right.obj', 'aileron-left.obj', 'aileron-right.obj',
         'elevator.obj', 'rudder.obj']
BODY, TAIL, WING_L, WING_R, AIL_L, AIL_R, ELEVATOR, RUDDER = range(8)
LIVERIES = ['beaulieu', 'dutch251', 'gabriel', 'goring', 'hantelmann', 'jasta12', 'mimmi', 'udet']
CHECKED = 'mimmi'                       # the livery that is the model's own check, which stays
# The liveries whose cloth on a sheet is lozenge, as the default's is: the wings of Hantelmann's, whose undersides are
# in the upper surfaces' lozenge, where the default's are in the lower surfaces'.
LOZENGE_LIVERIES = {'hull': (), 'wings': ('hantelmann', )}
# The liveries whose coat on a sheet is brushed in streaks, which are meant to show, and the streaks' colours:
# Gabriel's fuselage, in olive over a paler green.
STREAKED = {'hull': {'gabriel': ((0.24, 0.28, 0.19), (0.37, 0.31, 0.21))}, 'wings': {}}
# Where a livery has a thing drawn in black and grey on its paint, as texels (x0, y0, x1, y1): Hantelmann's skulls,
# whose eyes, nose and teeth no coat may take for a ghost of the checks.
DRAWN = {'hull': {'hantelmann': ((20, 960, 300, 1240), (350, 1150, 640, 1430))}, 'wings': {}}
# The roughness that each material had: the author's maps are kept at it where they are kept whole.
WAS = {'hull': 2.0, 'wings': 8.0}
# and how much of the author's map stays on the cloth: the ribs' bars on the wings, and on the fuselage a hint of
# its seams, which are drawn where the frame's tubes lie and read as a metal skin's joints at their full depth
KEPT = {'hull': 0.3, 'wings': 3.0}
# One specularity a sheet: the hull's as it was, for the metal and the paint that are kept; the wings' was 1.25,
# whose sharpest highlight, an exponent of 26, is less than a coat of paint's.
SPECULARITY = {'hull': 3.25, 'wings': 2.75}
WINGS_WAS = 1.25

# The structure, in the model's metres: x forward, y up, z along the span, the left wing's positive.
# The ribs' stations, from the author's normal map, on the left and on the right.
UPPER = dict(lead=2.475, trail=0.906, depth=0.0065,
             left=(0.15, 0.453, 0.773, 1.083, 1.353, 1.653, 1.963, 2.26, 2.548, 2.828, 3.118, 3.393, 3.678, 3.903, 4.11,
                   4.29),
             right=(0.153, 0.453, 0.73, 1.038, 1.338, 1.643, 1.953, 2.253, 2.538, 2.793, 3.06, 3.298, 3.553, 3.818,
                    4.108, 4.338))
LOWER = dict(lead=1.883, trail=0.64, depth=0.0065,
             left=(0.388, 0.718, 1.018, 1.295, 1.588, 1.908, 2.198, 2.49, 2.768, 3.063, 3.338),
             right=(0.388, 0.718, 1.015, 1.293, 1.588, 1.908, 2.198, 2.488, 2.768, 3.06, 3.338))
LEVEL = 0.6                             # the upper wing is above this, the lower below
AILERON = dict(hinge=1.43, trail=0.88)
PLY, TOOTH = 0.11, 0.07                 # the plywood's reach from the leading edge, of the chord, and its teeth's
PLANE = dict(ribs=(0.0, 0.228, 0.482, 0.766, 1.01), depth=0.005)       # the tailplane and the elevators
VANE = dict(hinge=-2.834, post=0.0, ribs=(0.22, 0.47, 0.72, 0.97), depth=0.0022)    # the rudder's post and cross tubes
FIN = 0.56                              # the fin stands above this
COCKPIT = (0.62, 0.55)                  # the cockpit's rim, along the fuselage and in height


def slopes_of(path):
    """An authored normal map's slopes: along the columns and down the rows."""
    n = np.asarray(Image.open(path).convert('RGB')).astype(np.float32) / 127.5 - 1.0
    nz = np.maximum(n[..., 2], 0.2)
    return -n[..., 0] / nz, -n[..., 1] / nz


def pieces(mask, least=2000):
    """The pieces of `mask` in the picture that are no smaller than `least` texels."""
    lab, n = ndimage.label(mask)
    size = np.bincount(lab.ravel())
    keep = size >= least
    keep[0] = False
    return keep[lab]


# --- the cloth -------------------------------------------------------------------------------------------------------

def wing(b, x, z, W, aileron, edge):
    """A D.VII's wing, above or below: plywood back to the front spar, toothed, and linen over the ribs behind it.
    Height, tape, crest, hollow and plywood."""
    span = np.abs(z)
    dl, bl = nearest(span, W['left'])
    dr, br = nearest(span, W['right'])
    d, bay = np.where(z > 0, dl, dr), np.where(z > 0, bl, br)
    c = (W['lead'] - x) / (W['lead'] - W['trail'])                  # 0 at the leading edge, 1 at the trailing
    t = np.clip(d / (bay / 2), 0, 1)
    tooth = PLY + TOOTH * (1 - t)                                    # the plywood's rear edge: a point on each rib
    ply = smoothstep(tooth + 0.012, tooth - 0.012, c) * ~aileron
    # the cloth hangs behind the plywood, as far as the wire in the trailing edge, which it draws in between the ribs
    amount = smoothstep(tooth, tooth + 0.14, c) * smoothstep(0.0, 0.05, edge)
    # the plywood is thin, and dished a little between its nose ribs
    amount = np.maximum(amount, 0.3 * smoothstep(0.03, 0.10, c) * smoothstep(0.0, 0.05, edge))
    # an aileron is linen over a steel tube frame: taut at its own leading tube and round its rim
    ca = (AILERON['hinge'] - x) / (AILERON['hinge'] - AILERON['trail'])
    amount = np.where(aileron, smoothstep(0.0, 0.25, ca) * smoothstep(0.0, 0.05, edge), amount)
    # (the author's map has the rib's bar and its tape: no second tape is raised here)
    h, tape, crest, hollow = camel.cloth(d, bay, x, amount, W['depth'], tape=0.055, thick=0.0)
    h = h + 0.0025 * ply
    return h, tape, crest, hollow, ply


def tailplane(b, x, z, T, edge):
    """A tailplane or an elevator of linen over steel tube: ribs along the fuselage, the cloth taut at the rim."""
    d, bay = nearest(np.abs(z), T['ribs'])
    amount = smoothstep(0.0, 0.09, edge)
    h, tape, crest, hollow = camel.cloth(d, bay, x, amount, T['depth'], tape=0.05, thick=0.0)
    return h, tape, crest, hollow


# --- the finish ------------------------------------------------------------------------------------------------------

LOZENGE, LOZENGE_UNDER, PAINT = 22.0, 30.0, 58.0       # the gloss, an exponent: dyed linen under clear dope, and oil paint


def finish(b, fields, K, painted, specularity):
    """The cloth's gloss (an exponent) and reflectance, for a livery whose paint lies where `painted` is 1."""
    x, y, z = b.P[..., 0], b.P[..., 1], b.P[..., 2]
    a = np.where(K['upright'], y, z)                                 # across the airflow
    streak = fields['streak'](x, a, 0.05, stretch=6.0)
    cloud = fields['cloud'](x, a, 0.45)
    fine = fields['fine'](x, a, 0.012, octaves=2)
    wear = fields['wear'](x, a, 0.12)
    tape, hollow = K['tape'], np.clip(K['hollow'], 0, 1)
    base = np.where(K['under'], LOZENGE_UNDER, LOZENGE)
    base = base * (1 - painted) + PAINT * painted
    gloss = base * np.exp(0.40 * cloud + 0.15 * streak + 0.12 * fine)
    refl = np.full(x.shape, 0.040, np.float32)
    # tapes and crests are rubbed smooth, and the cloth is dull where it hangs, with the dust: 1.65 to 0.55
    gloss = gloss * np.where(K['flying'], np.exp(0.4 * np.maximum(0.7 * tape, K['crest']) - 0.6 * hollow), 1.0)
    # a flat side mirrors the sun to the eye all at once: its dope is taken duller, or its markings turn to milk
    gloss = gloss * np.where(K['side'], 0.6, 1.0)
    refl = refl * np.where(K['side'], 0.55, 1.0)
    # boots on the lower wing's roots, hands about the cockpit, and grit on the leading edges
    scuffs = smoothstep(0.42, 0.7, fields['fine'](x * 0.35 + a * 0.12, a - x * 0.05, 0.006, stretch=5.0, octaves=2)) \
        * smoothstep(-0.1, 0.5, wear)
    walked = K['walked'] * np.clip(0.55 + 0.9 * wear + 0.4 * fine, 0.0, 1.0)
    scuffs = scuffs * (0.35 + 0.65 * walked)
    gloss = gloss * (1 - 0.5 * scuffs) * (1 - 0.65 * walked) * (1 - 0.4 * K['sanded'] * (0.6 + 0.4 * fine))
    refl = refl * (1 - 0.3 * walked)
    # oil and soot shine a little, and dust is dull
    gloss = gloss * (1 + 0.3 * np.clip(K.get('soot', 0.0), 0, 1)) * (1 - 0.35 * np.clip(K.get('dust', 0.0), 0, 1))
    # the plywood under the cloth is the smoothest of the wing
    gloss = gloss * (1 + 0.25 * K['ply'])
    gloss = np.clip(gloss, 4.0, (1 + specularity) ** 4)
    return gloss, refl


def shade_of(b, fields, K):
    """The shade that the colour takes, lightly: a darker hollow, a rubbed crest, the boots' dirt."""
    x, y, z = b.P[..., 0], b.P[..., 1], b.P[..., 2]
    a = np.where(K['upright'], y, z)
    wear = fields['wear'](x, a, 0.12)
    tops = K['flying'] & ~K['under']
    shade = 1 - 0.09 * np.clip(K['hollow'], 0, 1) * tops + 0.05 * K['crest'] * tops
    shade = shade * (1 - 0.08 * K['walked'] * np.clip(0.55 + 0.9 * wear, 0, 1))
    # the plywood's toothed edge shows as a faint line
    return shade * (1 - 0.04 * K['teeth'])


# --- the paint -------------------------------------------------------------------------------------------------------

def quantized(v, n):
    return np.clip((v * n).astype(np.int32), 0, n - 1)


def checks(source, region):
    """What the model's own paint is like at and about each texel of `region`, as a number: the brightness of the
    source there, and within 2, 4 and 10 texels of there. Two texels of one number lie alike in their squares: both
    in the middle of a black one, say, or both just inside a white one's edge."""
    lum = source @ np.array((0.2126, 0.7152, 0.0722), np.float32)
    key = quantized(lum, 6)
    for reach, steps in ((4.0, 20), (10.0, 20), (2.0, 8)):
        key = key * steps + quantized(ndimage.gaussian_filter(lum, reach), steps)
    return np.where(region, key, -1), 6 * 20 * 20 * 8


def unchecked(img, key, count, paint, least=120, most=(0.72, 1.5)):
    """A livery's colour without the checks that show through it, where its cloth is no plain coat (`clean` has
    those) but lozenge, or brushed in streaks. The liveries' painter and the wear laid over them both took their
    light and dark from the checked source, each in a way of its own; so what the checks left is measured in the
    livery itself: the median brightness of all the texels of one paint (`paint`, from `classes`) that lie alike in
    their squares (`key`), against the median of that paint, which each is then brought to. Each paint is measured
    by itself: a white fin among red sides is not brought to the red. A marking is a few of any such set, and stays
    as it is painted."""
    lum = img @ np.array((0.2126, 0.7152, 0.0722), np.float32)
    gain = np.ones(lum.shape, np.float32)
    for p in np.unique(paint[paint >= 0]):
        there = (key >= 0) & (paint == p)
        if there.sum() < 20 * least:
            continue
        k = key[there]
        order = np.argsort(k, kind='stable')
        v = lum[there][order]
        edges = np.searchsorted(k[order], np.arange(count + 1))
        sizes = np.diff(edges)
        target = float(np.median(v))
        g = np.ones(count, np.float32)
        for i in np.nonzero(sizes >= least)[0]:
            g[i] = target / max(float(np.median(v[edges[i]:edges[i + 1]])), 1e-3)
        gain[there] = np.clip(g, most[0], most[1])[k]
    return np.clip(img * gain[..., None], 0, 1)


def alike(a, b, apart):
    """Whether colours `a` and `b` are one paint: within `apart` in every channel, or one hue and no less than 0.3
    of the other's light, which is the paint over a black check, or under its dirt. Black and white are one hue
    too, and are not alike by it: nor is anything as dark as black, whose hue is noise."""
    near = np.abs(a - b).max(-1) < apart
    la, lb = a.sum(-1), b.sum(-1)
    ua, ub = a / np.maximum(np.linalg.norm(a, axis=-1, keepdims=True), 1e-3), b / np.maximum(np.linalg.norm(b, axis=-1, keepdims=True), 1e-3)
    hue = np.linalg.norm(ua - ub, axis=-1) < 0.15
    ratio = np.minimum(la, lb) / np.maximum(np.maximum(la, lb), 1e-3)
    return near | (hue & (ratio > 0.3) & (np.minimum(la, lb) > 0.25))


def classes(soft, plain, count=8, apart=0.25):
    """The paints of a livery's plain cloth: each texel of `plain` gets the number of its paint, and -1 elsewhere.
    The colours are gathered into `count` heaps, and a heap that is `alike` a larger one is the same paint, lighter
    or darker as the model's own scheme shows through it; a cross or a letter is a paint of its own."""
    data = soft[plain]
    centres, _ = kmeans2(data[::max(1, len(data) // 60000)].astype(np.float64), count, minit='++', seed=7)
    near = np.zeros(len(data), np.int32)
    for i in range(0, len(data), 1 << 20):
        chunk = data[i:i + (1 << 20)]
        near[i:i + len(chunk)] = np.abs(chunk[:, None] - centres[None].astype(np.float32)).sum(2).argmin(1)
    size = np.bincount(near, minlength=count)
    head = np.arange(count)
    heads = []
    for i in np.argsort(-size, kind='stable'):
        for j in heads:
            if alike(centres[i], centres[j], apart):
                head[i] = j
                break
        else:
            heads.append(i)
    out = np.full(plain.shape, -1, np.int32)
    out[plain] = head[near]
    return out


def means(paint, kinds, soft, lines, reach):
    """Each paint's colour about every texel (its own mean within `reach`), and how much of it lies there."""
    out = {}
    for k in kinds:
        m = paint == k
        if lines is not None:
            m = m & ~lines
        w = spread(m.astype(np.float32), reach)
        mean = np.stack([spread(np.where(m, soft[..., c], 0.0).astype(np.float32), reach) for c in range(3)], -1) \
            / np.maximum(w, 1e-6)[..., None]
        out[k] = (mean, w)
    return out


SS = 4                                  # a cross is drawn at four times the size, and brought down


def crosses(paint, kinds, soft, share):
    """The straight crosses among the paints, drawn anew by their shape: a black paint's piece that is two bars
    across one another, with the white edge about it if it has one. The liveries' painter drew them texel by texel
    from the model's places, and their edges came out stepped and wavy; here each bar is a rectangle, its edges
    where most of the old bar's were, drawn at SS times the size. `share` (each paint's share of every texel) is
    set there, and where is returned. A cross that a seam cuts, or that is no plain cross, is left as it is."""
    tone = {k: float(soft[paint == k].mean()) for k in kinds}
    # (black: a navy or a dark green is no cross's paint)
    most = {k: float(soft[paint == k].mean(0).max()) for k in kinds}
    size = paint.shape[0]
    drawn = np.zeros(paint.shape, bool)
    # a small hole in the paints, where a livery's black is the model's own, may be a cross's middle
    lab, n = ndimage.label(paint < 0)
    holes = (np.bincount(lab.ravel()) < 6000)[lab] & (lab > 0)
    for kb in kinds:
        if most[kb] > 0.18:
            continue
        # (closed first: a thin line of the model's across an arm does not part it)
        lab, n = ndimage.label(ndimage.binary_closing((paint == kb) | holes, iterations=3))
        for i, sl in enumerate(ndimage.find_objects(lab), 1):
            h, w = sl[0].stop - sl[0].start, sl[1].stop - sl[1].start
            if min(h, w) < 40 or not 0.75 < h / w < 1.33:
                continue
            m = lab[sl] == i
            if not 0.25 < m.mean() < 0.55:
                continue
            cols, rows = m.sum(0), m.sum(1)
            xs, ys = np.nonzero(cols >= 0.6 * cols.max())[0], np.nonzero(rows >= 0.6 * rows.max())[0]
            x0, x1, y0, y1 = xs.min(), xs.max() + 1, ys.min(), ys.max() + 1
            ideal = np.zeros(m.shape, bool)
            ideal[:, x0:x1] = True
            ideal[y0:y1, :] = True
            if (ideal & m).sum() / float((ideal | m).sum()) < 0.88:
                continue
            # its edge: the paint just about it, if that is a light band and no ground
            Y0, X0 = sl[0].start, sl[1].start
            pad = 40
            wy0, wx0, wy1, wx1 = max(Y0 - pad, 0), max(X0 - pad, 0), min(Y0 + h + pad, size), min(X0 + w + pad, size)
            win = paint[wy0:wy1, wx0:wx1]
            mine = np.zeros(win.shape, bool)
            mine[Y0 - wy0:Y0 - wy0 + h, X0 - wx0:X0 - wx0 + w] = m
            ring = win[ndimage.binary_dilation(mine, iterations=4) & ~mine]
            ring = ring[(ring >= 0) & (ring != kb)]
            if not len(ring):
                continue
            kw = int(np.bincount(ring).argmax())
            border, kg = 0.0, kw
            edge_lab, _ = ndimage.label(win == kw)
            touching = np.unique(edge_lab[ndimage.binary_dilation(mine, iterations=2) & (win == kw)])
            band = np.isin(edge_lab, touching[touching > 0])
            by, bx = np.nonzero(band)
            if len(by) and tone[kw] > 0.55:
                grow = ((Y0 - wy0) - by.min() + (by.max() + 1) - (Y0 - wy0 + h) + (X0 - wx0) - bx.min()
                        + (bx.max() + 1) - (X0 - wx0 + w)) / 4.0
                if 1.0 < grow < 0.6 * min(x1 - x0, y1 - y0):
                    border = grow
                    outer = win[ndimage.binary_dilation(band | mine, iterations=3) & ~(band | mine)]
                    outer = outer[(outer >= 0) & (outer != kb) & (outer != kw)]
                    if not len(outer):
                        continue
                    kg = int(np.bincount(outer).argmax())
            # drawn: the black's two bars, and the white's, `border` wider all round
            g = int(np.ceil(border)) + 3
            ay0, ax0, ay1, ax1 = max(Y0 - g, 0), max(X0 - g, 0), min(Y0 + h + g, size), min(X0 + w + g, size)
            H, W = (ay1 - ay0) * SS, (ax1 - ax0) * SS

            def bars(by):
                out = np.zeros((H, W), np.float32)
                oy, ox = (Y0 - ay0), (X0 - ax0)
                out[max(int(round((oy - by) * SS)), 0):int(round((oy + h + by) * SS)),
                    max(int(round((ox + x0 - by) * SS)), 0):int(round((ox + x1 + by) * SS))] = 1
                out[max(int(round((oy + y0 - by) * SS)), 0):int(round((oy + y1 + by) * SS)),
                    max(int(round((ox - by) * SS)), 0):int(round((ox + w + by) * SS))] = 1
                return out.reshape(H // SS, SS, W // SS, SS).mean((1, 3))
            black = bars(0.0)
            white = bars(border) if border else black
            here = (slice(ay0, ay1), slice(ax0, ax1))
            ours = np.isin(paint[here], (kb, kw, kg)) | (white > 0.5)
            for k in kinds:
                v = share[k][here]
                to = black if k == kb else 0.0
                if border and k == kw:
                    to = to + (white - black)
                if k == kg:
                    to = to + (1 - white)
                share[k][here] = np.where(ours, to, v)
            drawn[here] |= ours
            print('  a cross drawn anew at %d, %d' % (X0 + w // 2, Y0 + h // 2))
    return drawn


WEAR = 2.0                              # how much of a coat's own wear and dirt it keeps, of what the sheet had


def across(d, good, reach=140):
    """`d` where it is `good`, and elsewhere what lies up and down the sheet from it, which is along the fuselage:
    each such texel is the good cloth above it and below, mirrored at that cloth's edge, so that a streak runs on,
    and the two are mixed by how near they are. A texel with no good cloth within `reach` has nothing."""
    size = good.shape[0]
    rows, cols = np.arange(size)[:, None], np.broadcast_to(np.arange(size)[None, :], good.shape)
    up = np.maximum.accumulate(np.where(good, rows, -10 ** 6), axis=0)
    down = np.minimum.accumulate(np.where(good, rows, 10 ** 6)[::-1], axis=0)[::-1]
    out = d.copy()
    total = np.zeros(good.shape, np.float32)
    mix = np.zeros_like(d)
    for edge, other in ((up, down), (down, up)):
        far = np.abs(rows - edge)
        ok = far <= reach
        at = np.clip(edge, 0, size - 1)
        mirrored = np.clip(2 * edge - rows, 0, size - 1)
        whole = ok & good[mirrored, cols]
        at = np.where(whole, mirrored, at)
        # (the edge's own texel, drawn out, only where no mirrored cloth is to be had)
        w = np.where(ok, np.where(whole, 1.0, 1e-3) / np.maximum(far, 1), 0.0).astype(np.float32)
        mix += w[..., None] * d[at, cols]
        total += w
    mix /= np.maximum(total, 1e-6)[..., None]
    return np.where(good[..., None], out, mix)


def clean(img, plain, lines, life, sound=None, cell=None, even=None, keep=None, reach=90.0, ghost=(0.2, 0.3)):
    """A livery's plain paint as its own colour again, with the cloth's fine weave and the wear that is the coat's:
    where a livery paints a plain coat over the model's own scheme (its checks, its serial, the fin's cross, Mimmi.
    across the wing), that scheme shows through as a ghost, lighter and darker.

    Each paint's colour (`classes`) is its own mean within `reach` texels, which is wider than a check; a texel
    within ghost[0] of it, or `alike` it, is that paint and takes it, and one past ghost[1] is something drawn on
    the coat and stays. `lines` are the thin dark lines of the model's own paint, where the frame lies: they are
    the paint beside them. The edge between two paints is made smooth, as a brush or a stencil leaves it (the
    painter's edges were stepped), and the straight crosses are drawn anew (`crosses`).

    What the coat had beside the ghost stays: its light and dark, and its stains' colour, at the scales between a
    thread and a fifth of a check. The squares are parted from it by folding: `cell` numbers the texels by where they lie
    in their square (and in a black one or a white), and what all the texels of one paint and one number share is
    the square's, and is taken away; what is left is the coat's. A small piece of a paint (a letter, a cross) keeps none. Only
    the `sound` cloth is trusted for it, the model's white squares within their edges, where a coat over them has
    no more of the square than that; over the black squares and the edges the wear is what lies beside (`across`),
    as it is where the cloth is `even`, the rudder, and differs from its colour by more than a stain does: the
    model's cross, painted out. `keep` is what a livery drew, which stays as it is. `life` is the light and dark that the coat gains
    (its brushwork, and the shade of what lies under it), and life['soot'] and life['dust'] are where it is stained
    dark or pale. Returns the colour, and how much of each texel is such a coat."""
    soft = np.stack([ndimage.median_filter(img[..., c], 5) for c in range(3)], -1)
    paint = classes(soft, plain)
    if lines is not None:
        at = lines & plain
        i = ndimage.distance_transform_edt(at | ~plain, return_distances=False, return_indices=True)
        paint = np.where(at, paint[i[0], i[1]], paint)
    kinds = [int(k) for k in np.unique(paint[paint >= 0])]
    # a texel that is a paint's colour, darker, where that paint lies all about it, is that paint: the darkest of a
    # blue over the black checks is nearer to a cross's black, and is no cross
    for again in range(1):
        best = np.zeros(plain.shape, np.float32)
        to = paint.copy()
        for k, (mean, w) in means(paint, kinds, soft, lines, reach).items():
            mine = plain & (w > best) & (w > 0.05) & alike(soft, mean, 0.0)
            to, best = np.where(mine, k, to), np.where(mine, w, best)
        paint = to
    del best, to
    # the edges between the paints, smooth: each paint's larger pieces are blurred, and a texel is the paint that
    # has most of it; the small things (a stencil's letters, a rivet) stay where they are
    large = np.zeros(plain.shape, bool)
    for k in kinds:
        lab, n = ndimage.label(paint == k)
        large |= (np.bincount(lab.ravel()) >= 300)[lab] & (lab > 0)
    most, smooth = np.zeros(plain.shape, np.float32), paint.copy()
    for k in kinds:
        v = ndimage.gaussian_filter(((paint == k) & large).astype(np.float32), 1.5)
        smooth, most = np.where(v > most, k, smooth), np.maximum(v, most)
    paint = np.where(large & plain, smooth, paint)
    del most, smooth
    # (and each is soft over a texel and a half, so that no curve shows its texels)
    hard = {k: ndimage.gaussian_filter(((paint == k) & large).astype(np.float32), 1.5) ** 4 for k in kinds}
    whole = np.maximum(sum(hard.values()), 1e-9)
    among = ndimage.gaussian_filter((large & (paint >= 0)).astype(np.float32), 0.6)
    share = {k: among * hard[k] / whole + ndimage.gaussian_filter(((paint == k) & ~large).astype(np.float32), 0.6)
             for k in kinds}
    del hard, whole, among
    drawn = crosses(paint, kinds, soft, share)
    total = np.maximum(sum(share.values()), 1e-6)
    flat, own = np.zeros_like(img), np.zeros_like(img)
    for k, (mean, w) in means(paint, kinds, soft, lines, reach).items():
        flat += (share[k] / total)[..., None] * mean
        own = np.where((paint == k)[..., None], mean, own)
    edge = np.zeros(plain.shape, bool)
    for k in kinds:
        edge |= (share[k] / total > 0.03) & (share[k] / total < 0.97)
    edge = ndimage.binary_dilation(edge, iterations=2) & plain
    del share, total
    amount = plain * np.maximum(1 - smoothstep(ghost[0], ghost[1], np.abs(soft - flat).max(2)), alike(soft, flat, 0.0))
    amount = np.where(edge | drawn, 1.0, amount)
    if keep is not None:
        amount = np.where(keep, 0.0, amount)
    if lines is not None:
        amount = np.where(lines & plain, 1.0, amount)
    # the coat's own wear: what it differs by from its colour, between a thread's scale and a fifth of a check's, where
    # the cloth is `sound`; elsewhere, and at the paints' edges, it is what lies beside, lengthwise
    good = plain & (amount > 0.9) & ~edge & ~drawn
    if lines is not None:
        good &= ~ndimage.binary_dilation(lines, iterations=8)
    if sound is not None:
        good &= sound
    if even is not None:
        # (where the model had a marking that every livery paints out, what is left of it is no wear)
        off = np.abs(ndimage.gaussian_filter(np.where(plain[..., None], img - own, 0.0), (3, 3, 0))).max(2) > 0.05
        good &= ~(ndimage.binary_dilation(off, iterations=4) & even)
    d = np.where(good[..., None], img - own, 0.0).astype(np.float32)
    bare = np.zeros(plain.shape, bool)
    for k in kinds:
        lab, n = ndimage.label(paint == k)
        bare |= (np.bincount(lab.ravel()) < 40000)[lab] & (lab > 0)
        at = good & (paint == k) & ~bare
        if not at.any():
            continue
        if cell is not None:
            number, count = cell
            folded = at & (number >= 0)
            n = np.maximum(np.bincount(number[folded], minlength=count), 1)
            for c in range(3):
                shared = np.bincount(number[folded], weights=d[..., c][folded], minlength=count) / n
                d[..., c][folded] -= shared[number[folded]].astype(np.float32)
    good &= ~bare
    # (up to a fifth of a square: wider, and a square filled from its neighbours shows as a square. What is wider
    # is taken away before the wear is carried across, so that a step in the paint, which one colour smooths, is
    # not carried with it)
    g = good.astype(np.float32)
    far = np.maximum(spread(g, 16.0), 1e-3)
    for c in range(3):
        d[..., c] = np.where(good, d[..., c] - spread(d[..., c] * g, 16.0) / far, 0.0)
    d = across(d, good)
    within = (plain & ~bare).astype(np.float32)
    near = np.maximum(ndimage.gaussian_filter(within, 1.2), 1e-3)
    wear = np.stack([ndimage.gaussian_filter(d[..., c] * within, 1.2) / near for c in range(3)], -1)
    # (no more than a stain's: what is stronger is the model's print, or a square's corner)
    wear = 0.065 * np.tanh(wear / 0.065) * within[..., None]
    plain = plain | drawn
    amount = ndimage.gaussian_filter(amount.astype(np.float32), 0.7) * plain
    # the weave is what is fine and everywhere: at a ghost's edge the fine is the ghost's own line, and is left out
    lum = ndimage.gaussian_filter(img.mean(2), 1.5)
    step = ndimage.maximum_filter(np.hypot(ndimage.sobel(lum, 0), ndimage.sobel(lum, 1)) / 8, 5)
    fine = np.clip(img - ndimage.gaussian_filter(img, (1.2, 1.2, 0)), -0.03, 0.03) * (1 - smoothstep(0.008, 0.02, step))[..., None]
    if lines is not None:
        fine = np.where(ndimage.binary_dilation(lines, iterations=2)[..., None], 0.0, fine)
    coat = flat + WEAR * wear
    # stains: soot and oil darken and warm it, dust pales it
    for name, to, most in (('soot', (0.10, 0.085, 0.07), 0.5), ('dust', (0.66, 0.62, 0.54), 0.16)):
        if name in life:
            k = (most * np.clip(life[name], 0, 1))[..., None]
            coat = coat * (1 - k) + np.array(to, np.float32) * k
    # the brushwork shows most on a light coat
    light = coat.mean(2)
    coat = coat * (1 + life['brush'] * (0.5 + light) + life.get('shade', 0.0))[..., None]
    coat = np.clip(coat + fine, 0, 1)
    return img + (coat - img) * amount[..., None], amount


def spread(v, reach, by=4):
    """A wide blur, made at a quarter of the size: `v`'s mean within about `reach` texels."""
    n = v.shape[0] // by
    small = ndimage.gaussian_filter(v.reshape(n, by, n, by).mean((1, 3)), reach / by)
    return ndimage.zoom(small, by, order=1, mode='nearest', grid_mode=True)


def painted_over(img, others, cloth):
    """Where a livery's paint covers the lozenge: where it differs from every one of `others`, which are in lozenge."""
    m = cloth.copy()
    for other in others:
        m &= np.abs(ndimage.uniform_filter(img, (5, 5, 1)) - ndimage.uniform_filter(other, (5, 5, 1))).max(2) > 0.09
    m = (ndimage.uniform_filter(m.astype(np.float32), 25) > 0.4) & cloth
    # a dark paint over a black check is as dark as the lozenge there was: such gaps in a coat are the coat
    size = m.shape[0]
    wide = np.pad(m, 24)
    wide = ndimage.binary_erosion(ndimage.binary_dilation(wide, iterations=24), iterations=24)
    return wide[24:24 + size, 24:24 + size] & cloth


def overspray(img, others, where):
    """A livery's lozenge without the thin lines of its paint: the model's own lozenge has thin navy lines at some
    polygons' edges, which the liveries' painter took for the navy of the struts and repainted red, orange or blue.
    On `where`, which is the cloth that the livery leaves in lozenge, a thin thing that differs from every one of
    `others`, the liveries in lozenge, takes the colour of the lozenge beside it."""
    m, faint = where.copy(), where.copy()
    for other in others:
        d = np.abs(img - other).max(2)
        m &= ndimage.uniform_filter(d, 3) > 0.15
        faint &= d > 0.06
    thin = m & ~ndimage.binary_opening(m, np.ones((9, 9), bool))
    # and the line's pale edge with it
    thin = (thin | (ndimage.binary_dilation(thin, iterations=4) & faint)) & where
    thin = ndimage.binary_dilation(thin, iterations=1) & where
    i = ndimage.distance_transform_edt(~(where & ~thin), return_distances=False, return_indices=True)
    return np.where(thin[..., None], img[i[0], i[1]], img)


def load(path):
    return np.asarray(Image.open(path).convert('RGB')).astype(np.float32) / 255


MAT = """{
	diffusemap aircraft/fokker-d7/%s
	normalmap aircraft/fokker-d7/%s_norm
	specularmap aircraft/fokker-d7/%s_spec
	roughness 1
	specularity %g
}
"""


def sheet(directory, name, b, cloth, checked, h, K, fields, stamp, was=1.0, coat=None, lines=None, life=None, foot=None):
    """Writes a sheet's normal map, and each livery's colour, specular map and material. `checked` is the cloth that
    the model paints in checks, `coat` the cloth that is a plain coat in the liveries in lozenge too (the rudder's
    white), `lines` the thin dark lines of the model's own paint, `life` what a plain coat gains (`clean`), and `foot` the
    cloth where a black check that a livery left is no cross's black."""
    zero = np.zeros(h.shape, np.float32)
    specularity = SPECULARITY[name]
    coat = np.zeros(cloth.shape, bool) if coat is None else coat

    # the normal map: the author's, at the roughness it had, and on the cloth what is drawn here over a part of it
    ax, ay = slopes_of(os.path.join(SOURCES, name + '_norm.jpg'))
    sx, sy = camel.slopes(np.where(cloth, h, 0.0), b)
    soft = ndimage.gaussian_filter(cloth.astype(np.float32), 1.5)
    keep = WAS[name] + (KEPT[name] - WAS[name]) * soft
    sx, sy = np.clip(sx + keep * ax, -1.5, 1.5), np.clip(sy + keep * ay, -1.5, 1.5)
    # as a PNG, flat where it is nearly so and every value odd (the Albatros's save_normals says why)
    albatros.save_normals(sx, sy, os.path.join(directory, name + '_norm.png'))
    if os.path.exists(os.path.join(directory, name + '_norm.jpg')):
        os.remove(os.path.join(directory, name + '_norm.jpg'))

    old = np.asarray(Image.open(os.path.join(SOURCES, 'shipped', name + '_spec.png')).convert('RGBA')).astype(np.float32) / 255
    old_alpha = np.clip(old[..., 3] * was / specularity, 0, 1)
    shade = shade_of(b, fields, K)
    carried = ab.pad(cloth, b.inside, reach=4)
    key, count = checks(load(os.path.join(SOURCES, name + '.jpg')), checked)
    dark = ndimage.uniform_filter(load(os.path.join(SOURCES, name + '.jpg')), (3, 3, 1))
    x, y, z = b.P[..., 0], b.P[..., 1], b.P[..., 2]
    across = np.where(K['upright'], y, z)
    # a coat's brushwork: soft and uneven, along the airflow, a few hundredths
    life = dict(life or {})
    life['brush'] = 0.05 * fields['streak'](x, across, 0.03, stretch=10.0) + 0.022 * fields['cloud'](x, across, 0.45) \
        + 0.02 * fields['wear'](x, across, 0.10, stretch=3.0)
    source = load(os.path.join(SOURCES, name + '.jpg'))
    # the cloth whose wear under a coat is the coat's: the model's white squares, within their edges
    sound = None
    if checked.any():
        lum = ndimage.gaussian_filter(source.mean(2), 2.0)
        gx, gy = np.abs(ndimage.sobel(lum, 1)) / 8, np.abs(ndimage.sobel(lum, 0)) / 8
        rims = ndimage.binary_dilation(np.hypot(gx, gy) > 0.012, iterations=6)
        sound = ~checked | ((lum > 0.45) & ~rims)
        # where a texel lies in its square: how far from the nearest upright edge and the nearest level one, two
        # texels to a step, and whether the square is black
        far_x = ndimage.distance_transform_edt(~((gx > 0.012) & (gx > 2 * gy)))
        far_y = ndimage.distance_transform_edt(~((gy > 0.012) & (gy > 2 * gx)))
        steps = 26
        cell = (np.where(checked, (np.minimum(far_x / 2, steps - 1).astype(np.int64) * steps
                                   + np.minimum(far_y / 2, steps - 1).astype(np.int64)) * 2 + (lum < 0.4), -1),
                steps * steps * 2)
    else:
        cell = None

    paint_dir = os.path.join(SOURCES, 'paint')
    os.makedirs(paint_dir, exist_ok=True)
    skins = [name] + [name + '-' + l for l in LIVERIES if os.path.exists(os.path.join(directory, '%s-%s.jpg' % (name, l)))]
    plain = [name] + [name + '-' + l for l in LOZENGE_LIVERIES[name]]
    todo = [skin for skin in skins if stamp.get(skin) != digest(os.path.join(directory, skin + '.jpg'))]
    # where each livery's paint lies: where it differs from the liveries of this sheet that are in lozenge
    raw = {skin: load(os.path.join(directory, skin + '.jpg')) for skin in set(todo) | (set(plain) if todo else set())}
    holes = {}
    for skin in todo:
        m = coat.copy()
        if skin not in plain:
            m |= painted_over(raw[skin], [raw[o] for o in plain], cloth)
            # a small hole in the paint, where a livery's black lies on the model's own, is painted as well, and
            # shines as paint; its colour is the livery's as it is (a skull's eyes), and is not made a coat's
            lab, n = ndimage.label(~m)
            holes[skin] = (np.bincount(lab.ravel()) < 6000)[lab] & cloth & ~m
            m |= holes[skin]
        Image.fromarray(m).convert('1').save(os.path.join(paint_dir, skin + '.png'), optimize=True)
    # the colour, once: the model's own scheme out from under each livery's paint, and the shade in
    for skin in todo:
        path = os.path.join(directory, skin + '.jpg')
        img = raw[skin]
        livery = skin[len(name) + 1:]
        if livery != CHECKED:
            m = np.asarray(Image.open(os.path.join(paint_dir, skin + '.png')).convert('L')) > 127
            if skin in holes:
                m = m & ~holes[skin]
            if skin not in plain:
                img = overspray(img, [raw[o] for o in plain], cloth & ~ndimage.binary_dilation(m, iterations=4))
            if livery in STREAKED[name]:
                # a coat brushed in streaks is no plain coat: its streaks are meant to show
                near = np.zeros(m.shape, bool)
                smooth = ndimage.uniform_filter(img, (9, 9, 1))
                for colour in STREAKED[name][livery]:
                    near |= np.abs(smooth - np.array(colour, np.float32)).max(2) < 0.13
                near = ndimage.binary_opening(ndimage.binary_closing(near, iterations=8), iterations=6)
                m = (m & ~ndimage.binary_dilation(near, iterations=3)) | coat
            # a black check that the livery's painter left as the model has it (the fin's foot) is the cloth beside it
            left = (foot if foot is not None else np.zeros(checked.shape, bool)) & (dark.mean(2) < 0.3) & (np.abs(ndimage.uniform_filter(img, (3, 3, 1)) - dark).max(2) < 0.08)
            left = ndimage.binary_dilation(ndimage.binary_opening(left, iterations=2), iterations=3) & checked
            if left.any():
                i = ndimage.distance_transform_edt(left | ~cloth, return_distances=False, return_indices=True)
                img = np.where(left[..., None], img[i[0], i[1]], img)
            # the checks out of each paint first, which leaves a coat's own dirt, and then the coats made clean
            if checked.any():
                paint = classes(np.stack([ndimage.median_filter(img[..., c], 5) for c in range(3)], -1), checked)
                img = unchecked(unchecked(img, key, count, paint), key, count, paint)
            if m.any():
                # what the livery drew in black and grey, where the table says it drew
                keep = None
                for x0, y0, x1, y1 in DRAWN[name].get(livery, ()):
                    keep = np.zeros(m.shape, bool) if keep is None else keep
                    at = raw[skin][y0:y1, x0:x1]
                    # (grey within the drawing: at its rim, grey is the shade of a check under it)
                    grey = (at.max(2) - at.min(2) < 0.08) & (at.mean(2) < 0.6) \
                        & ~ndimage.binary_dilation(at.max(2) - at.min(2) > 0.15, iterations=12)
                    lab, n = ndimage.label(grey, np.ones((3, 3)))
                    grey = (np.bincount(lab.ravel()) >= 120)[lab] & grey
                    keep[y0:y1, x0:x1] = ndimage.binary_dilation(grey | (at.max(2) < 0.12), iterations=1)
                img, _ = clean(img, m, lines if lines is None else (lines | (left & m)), life, sound, cell, coat, keep)
        out = img * ab.pad(np.where(b.inside, shade, 1.0), b.inside, reach=3)[..., None]
        Image.fromarray(np.clip(np.round(out * 255), 0, 255).astype(np.uint8)).save(path, quality=95, subsampling=0)
        stamp[skin] = digest(path)

    for skin in skins:
        painted = zero
        mask = os.path.join(paint_dir, skin + '.png')
        if os.path.exists(mask):
            painted = ndimage.gaussian_filter(np.asarray(Image.open(mask).convert('L')).astype(np.float32) / 255, 1.5)
        spec = skin if skin == name or painted.mean() > 0.002 else name
        if spec == skin:
            gloss, refl = finish(b, fields, K, painted, specularity)
            alpha = ab.gloss_alpha(gloss, specularity)
            refl = ab.pad(np.where(cloth, refl, 0.04), cloth, reach=4)
            alpha = ab.pad(np.where(cloth, alpha, 0.4), cloth, reach=4)
            rgb = np.where(carried[..., None], ab.reflectance(refl)[..., None], old[..., :3])
            a = np.concatenate([rgb, np.where(carried, alpha, old_alpha)[..., None]], -1)
            # every value even (the Albatros's save_specular says why)
            Image.fromarray(np.clip(2 * np.round(a * 255 / 2), 0, 254).astype(np.uint8), 'RGBA').save(
                os.path.join(directory, skin + '_spec.png'), optimize=True)
        else:
            stale = os.path.join(directory, skin + '_spec.png')
            if os.path.exists(stale):
                os.remove(stale)
        with open(os.path.join(directory, skin + '.mat'), 'w') as f:
            f.write(MAT % (skin, name, spec, specularity))


def wings(directory, fields, stamp):
    """The wings' sheet: both wings above and below, the ailerons, the tailplane and the elevators."""
    b = ab.bake(directory, FILES, ('wings', ), SIZE)
    x, y, z = b.P[..., 0], b.P[..., 1], b.P[..., 2]
    zero = np.zeros(x.shape, np.float32)
    cloth = pieces(b.inside)                                         # the small pieces are fittings
    tail = cloth & ((b.part == TAIL) | (b.part == ELEVATOR))
    flying = cloth & ~tail
    upper = y > LEVEL
    aileron = (b.part == AIL_L) | (b.part == AIL_R)
    h, tape, crest, hollow, ply = (zero.copy() for _ in range(5))
    for mask, W in ((flying & upper, UPPER), (flying & ~upper, LOWER)):
        out = wing(b, x, z, W, aileron, camel.rim(mask, b))
        h, tape, crest, hollow, ply = (np.where(mask, new, old) for new, old in zip(out, (h, tape, crest, hollow, ply)))
    for mask in (tail & (b.part == TAIL), tail & (b.part == ELEVATOR)):
        out = tailplane(b, x, z, PLANE, camel.rim(mask, b))
        h, tape, crest, hollow = (np.where(mask, new, old) for new, old in zip(out, (h, tape, crest, hollow)))
    under = cloth & (b.N[..., 1] < 0)
    span = np.abs(z)
    lead = np.where(upper, UPPER['lead'], LOWER['lead'])
    walked = np.where(flying & ~upper & ~under, (1 - smoothstep(0.5, 0.95, span)) * smoothstep(0.25, 0.5, lead - x), 0.0)
    sanded = np.where(flying, 1 - smoothstep(0.0, 0.12, lead - x), 0.0)
    teeth = np.where(flying, band(ply - 0.5, 0.25, 0.2), 0.0)
    K = dict(flying=cloth, under=under, side=zero > 1, upright=zero > 1, tape=tape, crest=crest, hollow=hollow, ply=ply,
             walked=walked, sanded=sanded, teeth=teeth)
    sheet(directory, 'wings', b, cloth, tail, h, K, fields, stamp, was=WINGS_WAS)


def hull(directory, fields, stamp):
    """The hull's sheet: the fuselage's cloth, the fin and the rudder; the metal nose and the fittings stay."""
    b = ab.bake(directory, FILES, ('hull', ), SIZE)
    x, y, z = b.P[..., 0], b.P[..., 1], b.P[..., 2]
    zero = np.zeros(x.shape, np.float32)
    # the fuselage's cloth is what the model paints in checks, black or white, and the rudder's what it paints white
    source = load(os.path.join(SOURCES, 'hull.jpg'))
    lum = source @ np.array((0.2126, 0.7152, 0.0722), np.float32)
    grey = (source.max(2) - source.min(2)) < 0.12
    checked = b.inside & (b.part != RUDDER) & grey & ((lum < 0.30) | (lum > 0.55))
    checked = ndimage.binary_opening(ndimage.binary_closing(checked, iterations=5), iterations=6)
    body = pieces(checked & b.inside, 20000)
    rud = pieces(b.inside & (b.part == RUDDER), 20000)
    # the fin is the tail's upright face, whole: the model paints a serial and a cross on it, which are no checks
    vane = pieces(b.inside & (b.part == TAIL) & (np.abs(b.N[..., 2]) > 0.9) & (np.abs(z) < 0.03) & (y > FIN - 0.08), 2000)
    body = body | vane
    cloth = body | rud
    side = body & ~vane                                              # its sides, its belly and its decking
    h, tape, crest, hollow = (zero.copy() for _ in range(4))
    for mask, draw in ((rud, camel.rudder), (vane, camel.fin)):
        out = draw(b, x, y, VANE, camel.rim(mask, b))
        h, tape, _, crest, hollow = (np.where(mask, new, old) for new, old in zip(out, (h, tape, zero, crest, hollow)))
    cx, cy = COCKPIT
    walked = np.where(body & ~vane & (b.N[..., 1] > -0.5), band(np.hypot(x - cx, y - cy), 0.12, 0.25), 0.0)
    K = dict(flying=rud | vane, under=zero > 1, side=side, upright=rud | vane | (side & (np.abs(b.N[..., 2]) > 0.7)), tape=tape, crest=crest,
             hollow=hollow, ply=zero, walked=walked, sanded=zero, teeth=zero)
    # the thin dark lines that the model's paint has where its frame lies, and its small print
    near = ndimage.median_filter(lum, 15)
    lines = ndimage.binary_dilation(body & (lum < near - 0.10) & ((lum > 0.30) | (near < 0.30)), iterations=1)
    # what a plain coat gains on the fuselage. Where it is stained: oil and soot behind the engine, low on the sides,
    # and all along the belly, thinning toward the tail; dust low down and toward the tail
    fus = body & ~vane
    low, high = np.percentile(y[fus], (2, 98))
    t = np.clip((y - low) / (high - low), 0, 1)                      # 0 at the belly, 1 at the decking
    belly, flank = smoothstep(-0.45, -0.8, b.N[..., 1]), smoothstep(0.5, 0.8, np.abs(b.N[..., 2]))
    run = fields['streak'](x, np.where(np.abs(b.N[..., 2]) > 0.7, y, z), 0.06, stretch=9.0)
    blot = fields['cloud'](x * 0.6, np.where(np.abs(b.N[..., 2]) > 0.7, y, z), 0.35)
    aft = smoothstep(-2.8, 1.6, x)                                   # 0 at the tail, 1 behind the engine
    soot = belly * (0.25 + 0.6 * aft) * (0.65 + 0.5 * run + 0.3 * blot) \
        + flank * smoothstep(0.4, 1.7, x) * (1 - t) ** 1.5 * 0.7 * (0.6 + 0.6 * run + 0.3 * blot)
    soot = np.where(fus, np.clip(soot, 0, 1), 0.0)
    dust = np.where(fus, np.clip((flank * (1 - t) ** 2 * 0.7 + (1 - aft) ** 2 * 0.6) * (0.7 + 0.5 * blot), 0, 1), 0.0)
    # its shade: very faint where the frame's tubes lie under it (the model's own lines), and where the author's
    # normal map has a seam, the lacing or a panel
    ax, ay = slopes_of(os.path.join(SOURCES, 'hull_norm.jpg'))
    seam = np.clip(ndimage.gaussian_filter(np.hypot(ax, ay), 2.0) / 0.12, 0, 1)
    tubes = ndimage.gaussian_filter((lines & fus).astype(np.float32), 4.0)
    tubes = np.clip(tubes / 0.25, 0, 1)
    shade = np.where(fus, -0.025 * tubes - 0.035 * seam, 0.0)
    K['soot'], K['dust'] = 0.6 * soot, dust
    sheet(directory, 'hull', b, cloth, body, h, K, fields, stamp, was=SPECULARITY['hull'], coat=rud, lines=lines,
          life=dict(soot=soot, dust=dust, shade=shade), foot=vane)


def main():
    directory = sys.argv[1] if len(sys.argv) > 1 else DIRECTORY
    fields = dict(streak=Field(23), cloud=Field(24), wear=Field(25), fine=Field(26, cell=0.002))
    stamp_path = os.path.join(directory, 'relief.json')
    stamp = json.load(open(stamp_path)) if os.path.exists(stamp_path) else {}
    wings(directory, fields, stamp)
    hull(directory, fields, stamp)
    with open(stamp_path, 'w') as f:
        json.dump(stamp, f, indent=1, sort_keys=True)
        f.write('\n')


if __name__ == '__main__':
    main()
