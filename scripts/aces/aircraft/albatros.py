"""What an Albatros is built of, drawn as relief and shine: a shell of plywood panels pinned to formers and longerons,
varnished or painted; metal panels about the engine, in paint; flying surfaces of doped cloth over ribs, and control
surfaces of cloth over steel tube. On acskinbake.py, with the Sopwith Camel's tools for the cloth (its relief.py).

An aircraft's own relief.py says where its members are and which texels are which, and calls these; nothing here
names an aircraft or a place on one. Written for the D.Va (albatros-d5/relief.py); the D.III, the D.I and the C.III
are built the same way.

What the photographs show (photos/albatros-d5, looked at only: the replica ZK-TGY in the sun, the Australian War
Memorial's D.5390/17, the Smithsonian's D.7161/17):

- the shell is of thin plywood panels, each bent one way only, so the fuselage is a row of facets from former to
  former, with a faint kink at each; a row of small pins runs round every former and along every longeron, two rows
  where two panels meet, and the joint itself is a fine dark line;
- varnish fills the wood: the shine is sharp and bright, and shows the grain as streaks in it, and is duller where
  hands and boots go, along the joints and under the dust and oil of the belly;
- the metal panels lie over the wood's edge, held by a row of fasteners, in a paint that shines less than varnish.

The specular map's rgb is the reflectance, a dielectric's everywhere here (varnish, paint and dope are about 0.04);
its alpha is the gloss. A livery that paints the wood keeps the map and takes a lower `specularity` in its material,
which dulls all of it together: paint over smooth plywood is still a smooth coat.
"""
import importlib.util, os
import numpy as np
from PIL import Image
from scipy import ndimage

import acskinbake as ab
from acskinbake import band, smoothstep

HERE = os.path.dirname(os.path.abspath(__file__))
_spec = importlib.util.spec_from_file_location('camel_relief', os.path.join(HERE, 'sopwith-camel', 'relief.py'))
camel = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(camel)
Field, dots, digest, interp, nearest, CLOTH = camel.Field, camel.dots, camel.digest, camel.interp, camel.nearest, camel.CLOTH
cloth, wing, rim, slopes, unweave = camel.cloth, camel.wing, camel.rim, camel.slopes, camel.unweave

# The finishes, as Blinn exponents (relief-brief.md: varnished wood 150 to 600, clear dope 40 to 150).
VARNISH = 120.0                         # varnish on plywood, fresh
ENAMEL = 70.0                           # the grey-green paint on metal panels, struts and fittings
DOPE = 28.0                             # clear-doped or printed linen, above
DOPE_UNDER = 42.0                       # and underneath, out of the sun and the dust


def fields():
    """The noise that every sheet of one aircraft shares, in metres, so that it runs on from chart to chart."""
    return dict(panel=Field(31), streak=Field(33), cloud=Field(34), wear=Field(35), fine=Field(36, cell=0.002))


def no_caps(least=0.001, many=40):
    """For acskinbake.bake's `keep`: leaves out a face that is drawn far larger than its neighbours, under `least`
    metres a texel over more than `many` texels: an end cap that the source spread across the sheet."""
    def keep(p, t):
        e1, e2 = t[1] - t[0], t[2] - t[0]
        texels = abs(e1[0] * e2[1] - e1[1] * e2[0]) / 2
        area = np.linalg.norm(np.cross(p[1] - p[0], p[2] - p[0])) / 2
        return texels < many or area / texels > least * least
    return keep


def pieces(mask, b):
    """The picture's pieces of `mask`, largest first: (texels, bounds low, bounds high) of each, in metres."""
    labels, count = ndimage.label(mask)
    out = []
    for i in range(1, count + 1):
        m = labels == i
        if m.sum() < 30:
            continue
        P = b.P[m]
        out.append((m, P.min(0), P.max(0)))
    return sorted(out, key=lambda piece: -piece[0].sum())


def true_texels(b, ratios=(1.8, 3.2)):
    """How truly a texel can hold a dot or a line, 1 to 0: it fades where the sheet is drawn out, a texel several
    times longer one way than the other, as a decking is that was drawn from the side."""
    ratio = np.maximum(b.su, b.sv) / np.maximum(np.minimum(b.su, b.sv), 1e-6)
    true = 1.0 - smoothstep(ratios[0], ratios[1], ratio)
    return np.minimum(true, ndimage.gaussian_filter(np.where(b.inside, true, 1.0), 2))


def girth(b, mask, step=0.05, reach=0.5):
    """A hull's outline, measured on its texels: tables of (x, y) for its top and its bottom. A cockpit's cut-out
    is no part of the outline: the top never dips within `reach` metres."""
    x, y = b.P[..., 0][mask], b.P[..., 1][mask]
    top, bottom = [], []
    for a in np.arange(x.min(), x.max(), step):
        m = (x >= a) & (x < a + step)
        if m.sum() < 20:
            continue
        top.append((a + step / 2, np.percentile(y[m], 99.8)))
        bottom.append((a + step / 2, np.percentile(y[m], 0.2)))
    top, bottom = np.array(top), np.array(bottom)
    n = max(int(reach / step) | 1, 3)
    top[:, 1] = ndimage.uniform_filter1d(ndimage.maximum_filter1d(top[:, 1], n), n, mode='nearest')
    bottom[:, 1] = ndimage.uniform_filter1d(bottom[:, 1], 3, mode='nearest')
    return top, bottom


def shell(b, x, y, fl, S, lines):
    """A shell of plywood panels on formers and longerons: its height, and what the finish needs to know.

    `S` holds its measures: `frames`, the formers' stations along x; `longerons`, each as the sine of its angle about
    the section's middle, from -1 at the keel to 1 at the spine; `pins`, the pins' pitch. `lines` is `girth`'s tables.

    A panel runs from one former to the next but one, and from one longeron to the next; the panels of two rows break
    joint, as bricks do. Returns the height in metres and a dict: `joint` (1 on a joint's line), `pins`, `hollow`
    (how far inside the curve, 0 to 1), `s` (the height about the section, -1 to 1), `tone` (each panel's own, -1
    to 1)."""
    top, bottom = interp(lines[0], x), interp(lines[1], x)
    mid, half = (top + bottom) / 2, np.maximum((top - bottom) / 2, 0.02)
    s = np.clip((y - mid) / half, -1.0, 1.0)
    true = true_texels(b)
    frames = np.sort(np.asarray(S['frames'], np.float32))
    i = np.clip(np.searchsorted(frames, x), 1, len(frames) - 1)
    lo, hi = frames[i - 1], frames[i]
    at = np.where(x - lo < hi - x, i - 1, i)                         # the nearest former
    d = np.minimum(np.abs(x - lo), np.abs(hi - x))
    bay = np.maximum(hi - lo, 0.1)
    within = (x > frames[0]) & (x < frames[-1])
    # each panel is bent one way only: straight from former to former, inside the curve, with a kink at the former
    t = d / (bay / 2)
    t = np.sqrt(t * t + 0.10 ** 2) - 0.10
    hollow = np.where(within, 1 - (1 - np.clip(t, 0, 1)) ** 2, 0.0)
    # the panel itself has no height: its facet from former to former slopes by about a degree, which an 8-bit
    # normal map draws as steps, and a sharp highlight shows each (save_normals). `hollow` is for the finish.
    h = np.zeros_like(x)

    longerons = np.sort(np.asarray(S['longerons'], np.float32))
    row = np.searchsorted(longerons, s)                              # which row of panels, from the keel up
    pitch = S.get('pins', 0.035)
    joint, pins = np.zeros_like(x), np.zeros_like(x)
    # round each former: a joint where this row's panels end, and two rows of pins there; one row elsewhere
    ends = ((at + row) % 2 == 0)
    off = x - frames[at]
    joint = np.maximum(joint, band(off, 0.0022, 0.004) * ends)
    pins = np.maximum(pins, dots(y, np.abs(off) - 0.013, pitch, 0.0062) * ends)
    pins = np.maximum(pins, dots(y, off, pitch, 0.0062) * ~ends)
    # along each longeron: a joint, and a row of pins either side of it
    for k, l in enumerate(longerons):
        across = y - (mid + half * l)
        joint = np.maximum(joint, band(across, 0.0022, 0.004))
        pins = np.maximum(pins, dots(x, np.abs(across) - 0.013, pitch, 0.0062, offset=0.011 * k))
    joint, pins = joint * true * within, pins * true * within
    h = h - 0.0006 * joint - 0.0005 * pins
    # each panel is a sheet of its own, a little darker or paler than its neighbours: -1 to 1
    sheet = (np.searchsorted(frames, x) + row) // 2
    tone = ((sheet * 7919 + row * 104729 + 13) * 2654435761 % 1000) / 500.0 - 1.0
    return h, dict(joint=joint, pins=pins, hollow=hollow, s=s, true=true, tone=tone.astype(np.float32))


def overlay(b, panel, x, y, lap=0.0012, pitch=0.11):
    """Metal panels that lie over a shell's wood: the step at their edge, and the fasteners that hold it, a row
    2 cm inside the edge (none with a `pitch` of 0, where the paint has its own). `panel` is their texels. Returns
    the height, the fasteners and the edge's line."""
    size = np.where(b.inside, np.minimum(b.su, b.sv), 0.004)
    size = ndimage.gaussian_filter(size, 3)
    inside = ndimage.distance_transform_edt(panel) * size
    outside = ndimage.distance_transform_edt(~panel) * size
    signed = inside - outside
    h = lap * smoothstep(-0.006, 0.006, signed)
    # which way the edge runs: its fasteners are counted along the fuselage, or up it
    gy, gx = np.gradient(ndimage.gaussian_filter(signed, 4))
    along = np.where(np.abs(gy) * b.su > np.abs(gx) * b.sv, x, y)
    studs = dots(along, inside - 0.022, pitch, 0.0075) * panel if pitch else np.zeros_like(x)
    h = h + 0.0009 * studs
    return h, studs, band(signed, 0.003, 0.004)


def frame_cloth(b, span, along, stations, edge, depth, tape=0.03):
    """A control surface of cloth over a steel tube frame: ribs at `stations` along `span`, the cloth taut at the
    rim, `edge` metres from it. Returns height, tape, crest, hollow."""
    d, bay = nearest(span, stations)
    amount = smoothstep(0.0, 0.07, edge)
    h, tapes, crest, hollow = cloth(d, bay, along, amount, depth, tape=tape)
    # the cloth is sewn round the rim's tube, under a tape
    hem = band(edge - 0.022, 0.011, 0.006)
    return h + 0.0006 * hem, np.maximum(tapes, 0.7 * hem), crest, hollow


def finish(b, fl, K, limit):
    """The gloss (an exponent), the reflectance and the shade of the colour, from what each texel is. `K` holds masks
    and amounts, all the picture's size: `ply` (varnished or painted plywood), `metal` (painted panels), `plain`
    (painted struts and fittings), `fabric` and `under` (cloth, and its underside), and `joint`, `pins`, `studs`,
    `edges`, `tape`, `hollow`, `crest`, `gap`, `handled`, `grimy`, and `tone`, each panel's own. `limit` is the sharpest exponent the material's
    specularity can show. `flat`, if given, is how far a flat side's shine is taken down (`flats`)."""
    x, y, z = b.P[..., 0], b.P[..., 1], b.P[..., 2]
    a = np.where(K['upright'], y, z)                                 # across the airflow
    streak = fl['streak'](x, a, 0.05, stretch=6.0)
    grain = fl['streak'](x, y, 0.016, stretch=10.0, octaves=2)
    cloud = fl['cloud'](x, a, 0.45)
    fine = fl['fine'](x, a, 0.012, octaves=2)
    wear = fl['wear'](x, a, 0.12)
    ply, metal, plain, fabric, under = K['ply'], K['metal'], K['plain'], K['fabric'], K['under']
    tape, hollow = K['tape'], np.clip(K['hollow'], 0, 1)
    gloss = np.full(x.shape, ENAMEL, np.float32)
    refl = np.full(x.shape, 0.040, np.float32)

    # Varnish: sharp, and uneven as a brushed coat is; the grain shows in it as streaks; dull at each pin's head and
    # along the joints, where the coat has cracked and the dust lies
    # (one gloss a panel, and no cloud, grain or fine noise in it: see save_normals and save_specular)
    varnish = VARNISH * np.exp(0.22 * K['tone'])
    varnish = varnish * (1 - 0.50 * K['joint'])                      # a pin is in the relief and the colour alone
    gloss = np.where(ply, varnish, gloss)
    # Paint on metal, and on struts: a satin coat, brushed along the part
    enamel = ENAMEL * np.exp(0.30 * cloud + 0.15 * streak + 0.08 * fine)
    enamel = enamel * (1 + 0.5 * K['studs']) * (1 - 0.6 * K['edges'])
    gloss = np.where(metal | plain, enamel, gloss)
    # Doped cloth: tapes and rubbed crests shine, the hollows are dull with dust
    dope = np.where(under, DOPE_UNDER, DOPE) * np.exp(0.40 * cloud + 0.15 * streak + 0.12 * fine)
    dope = dope * (1 + 0.8 * tape) * np.exp(0.5 - 1.1 * hollow)
    gloss = np.where(fabric, dope, gloss)

    # hands and boots: scuffed in strokes, and rubbed dull
    scuffs = smoothstep(0.42, 0.7, fl['fine'](x * 0.35 + a * 0.12, a - x * 0.05, 0.006, stretch=5.0, octaves=2)) \
        * smoothstep(-0.1, 0.5, wear)
    handled = K['handled'] * np.clip(0.55 + 0.9 * wear + 0.4 * fine, 0.0, 1.0)
    scuffs = scuffs * (0.25 + 0.75 * handled)
    # on plywood the scuffs are in the colour alone, and the hands' dullness is broad: fine noise in a sharp
    # finish's gloss speckles its highlight
    gloss = gloss * np.where(ply, 1 - 0.6 * K['handled'] * np.clip(0.55 + 0.9 * wear, 0.0, 1.0),
                             (1 - 0.5 * scuffs) * (1 - 0.6 * handled))
    # the belly and what the wheels throw at: a film of oil and dust, duller and a little darker
    grimy = K['grimy'] * np.clip(0.6 + 0.8 * cloud + 0.5 * fl['streak'](y, x, 0.05, stretch=5.0), 0, 1)
    gloss = gloss * (1 - 0.6 * grimy)
    refl = refl * (1 - 0.25 * grimy)

    # a joint dulls the gloss and leaves the reflectance be: the game compresses the four channels of a block of
    # texels together, and where the colour and the alpha each go their own way, the alpha of the flat beside a
    # joint comes out a step off, and the highlight shows the block
    dark = np.clip(K['gap'], 0, 1)
    refl = refl * (1 - 0.6 * dark)
    gloss = gloss * (1 - 0.8 * np.clip(K['gap'], 0, 1))
    gloss = np.clip(gloss, 4.0, limit)

    # the shade that the colour takes, lightly: joints and pins, the panels' edge, the gaps; on cloth a paler tape,
    # a darker hollow and the crests rubbed thin
    # (`drawn`, if given, is where the paint has its joints, pins, tone and grain already: they are not shaded again)
    # (and `pins_drawn` the same for the pins alone, where a paint has its joints and no pin)
    own = 1.0 - np.clip(K.get('drawn', 0.0), 0, 1)
    own_pins = 1.0 - np.clip(K.get('pins_drawn', K.get('drawn', 0.0)), 0, 1)
    shade = (1 - 0.7 * np.clip(K['gap'], 0, 1)) * (1 - 0.24 * K['joint'] * own) * (1 - 0.20 * K['pins'] * own_pins)
    shade = shade * (1 - 0.25 * K['edges'] * own) * (1 + 0.10 * K['studs'])
    # a panel's own tone, and the grain that the relief has, in the wood's colour too
    shade = shade * np.where(ply, (1 + 0.04 * K['tone'] * own) * (1 + 0.05 * grain * own), 1.0)
    tops = fabric & ~under
    shade = shade * (1 + 0.08 * tape * fabric - 0.12 * hollow * fabric + 0.06 * scuffs)
    rubbed = K['crest'] * tops * np.clip(0.45 + 1.1 * fl['wear'](x, a, 0.05, stretch=4.0), 0.0, 1.0)
    shade = shade * (1 + 0.18 * rubbed) * (1 - 0.06 * handled) * (1 - 0.08 * grimy)
    return gloss, refl, shade


GENTLE = 0.03                           # the steepest slope under a sharp finish: 1.7 degrees, 4 steps of 8 bits


def maps(b, h, gloss, refl, shade, specularity, limit=1.2, sharp=None):
    """The picture's slopes, its specular map's reflectance and alpha, and the shade, each carried past its pieces.
    `sharp` is the texels under a sharp finish, varnish or paint on a hard surface: their slopes stop at GENTLE. The
    game compresses a normal map in blocks of 4 by 4 texels (BC7), each to a few values between its two ends; in a
    block that holds a steep pin, the flat texels beside it land a step or two off, and the highlight shows the
    block. A pin or a joint that slopes little leaves the flat beside it flat, and still reads, with its shade."""
    sx, sy = slopes(h, b, limit=limit)
    if sharp is not None:
        sx, sy = np.where(sharp, np.clip(sx, -GENTLE, GENTLE), sx), np.where(sharp, np.clip(sy, -GENTLE, GENTLE), sy)
    alpha = ab.gloss_alpha(gloss, specularity)
    refl = ab.pad(np.where(b.inside, refl, 0.04), b.inside)
    alpha = ab.pad(np.where(b.inside, alpha, 0.4), b.inside)
    shade = ab.pad(np.where(b.inside, shade, 1.0), b.inside, reach=3)
    return (sx, sy), refl, alpha, shade


FLAT = 0.012                            # a slope of 0.7 degrees: under 1.5 times this a slope is lessened


def save_normals(sx, sy, path):
    """Writes a normal map for a sharp finish, as a PNG, flat wherever the surface is nearly so.

    The lesson of the D.Va's varnish, whose highlight came out in squares and speckle. Two things made them.

    One step of an 8-bit normal map is 0.45 degrees, and under varnish one step shows: at exponent 120 it changes the
    highlight's flank by a sixth. A panel's own slopes between its seams are less than a step, so each texel falls to
    one side of it or the other: as the JPEG's squares, and as speckle when the slopes are dithered. So slopes under
    a degree go smoothly to none, and a panel is one value from seam to seam: the shell's curve is the model's, in its
    own normals. The file is a PNG, which keeps flat flat.

    And the game compresses a material's maps to BC7, in blocks of 4 by 4 texels, with bc7enc's mode 6 alone: each
    block is 16 steps between two ends, and each end holds 7 bits a channel and one last bit for all four channels
    together. A texel whose four values are not all odd, or all even, cannot be kept: (128, 128, 255) and the alpha's
    255 came back as 127 or 129, as the block's other texels decided, and the highlight showed every block that held
    a pin. So every value here is odd, as the alpha is: flat is (127, 127, 255). `maps` keeps the slopes of a sharp
    finish few steps wide for the same reason, and `save_specular` writes even values.

    What gives the wood its life is then the gloss, one value a panel, and the grain, which is in the colour. With
    r_textureCompression 0 none of the squares show: try that first when a highlight is blocky."""
    m = np.hypot(sx, sy)
    k = smoothstep(0.5 * FLAT, 1.5 * FLAT, m)
    n = np.stack([-sx * k, -sy * k, np.ones_like(sx)], -1)
    n /= np.linalg.norm(n, axis=-1, keepdims=True)
    odd = 2 * np.round((n * 127.5 + 127.5 - 1) / 2) + 1
    Image.fromarray(np.clip(odd, 1, 255).astype(np.uint8), 'RGB').save(path, optimize=True)


def save_specular(refl, alpha, path):
    """Writes a specular map for a sharp finish: as acskinbake's, with every value even, so that the game's BC7 keeps
    a texel's reflectance and its gloss together (save_normals). One step of the gloss is a hundredth of the
    exponent, and of the reflectance a thirtieth of the highlight: a block that is a step off shows as a square."""
    if refl.ndim == 2:
        refl = np.repeat(refl[..., None], 3, -1)
    a = np.concatenate([ab.reflectance(refl), alpha[..., None]], -1)
    Image.fromarray(np.clip(2 * np.round(a * 255 / 2), 0, 254).astype(np.uint8), 'RGBA').save(path, optimize=True)


def painted(img, mask):
    """The joints and the pins that a skin's paint has, where its author drew the panels: returns (joint, pins), each
    0 to 1. A joint is a dark line at least 16 texels long, a pin a dark dot; both are found by the picture's second
    derivatives at one texel's scale, a line where it bends one way and a dot where it bends both. `img` is the plain
    skin, with no marking on it; `mask` the texels to look at. A skin whose author drew its structure is read, and
    not drawn over: the relief lies where the paint says, and the paint is left as it is (`drawn` in `finish`)."""
    lum = np.asarray(img, np.float32) @ np.array((0.2126, 0.7152, 0.0722), np.float32)
    xx = ndimage.gaussian_filter(lum, 1.0, order=(0, 2))
    yy = ndimage.gaussian_filter(lum, 1.0, order=(2, 0))
    xy = ndimage.gaussian_filter(lum, 1.0, order=(1, 1))
    mean, spread = (xx + yy) / 2, np.sqrt(((xx - yy) / 2) ** 2 + xy ** 2)
    most, least = mean + spread, mean - spread
    inner = ndimage.binary_erosion(mask, iterations=3)
    line = np.clip((most - 2.5 * np.maximum(least, 0) - np.maximum(-least, 0)) / 9.0, 0, 1) * inner
    pins = np.clip((least - 2.0) / 6.0, 0, 1) * inner
    labels, count = ndimage.label(line > 0.35, structure=np.ones((3, 3)))
    long = np.zeros(count + 1, bool)
    for i, box in enumerate(ndimage.find_objects(labels)):
        long[i + 1] = max(box[0].stop - box[0].start, box[1].stop - box[1].start) >= 16
    line = line * ndimage.binary_dilation(long[labels], iterations=1)
    return line.astype(np.float32), pins.astype(np.float32)


def panels(ply, joint, least=400):
    """Each panel's own tone, -1 to 1, for panels that the paint's joints bound: a piece of `ply` that the joints
    cut off, of `least` texels or more. Where the joints do not close, neighbours are one panel."""
    labels, count = ndimage.label(ply & ~ndimage.binary_dilation(joint > 0.3, iterations=1))
    sizes = ndimage.sum(ply, labels, range(1, count + 1))
    tone = ((np.arange(count + 1) * 7919 + 13) * 2654435761 % 1000) / 500.0 - 1.0
    tone[0] = 0.0
    tone[1:][sizes < least] = 0.0
    # the joint's own texels take their neighbour's
    near = ndimage.distance_transform_edt(labels == 0, return_indices=True)[1]
    return np.where(ply, tone[labels[near[0], near[1]]], 0.0).astype(np.float32)


def along_edge(mask, other, b):
    """1 on the texels of `mask` that lie within 5 mm of `other` in the picture: an open hinge between two parts."""
    size = np.where(b.inside, np.minimum(b.su, b.sv), 0.004)
    return band(ndimage.distance_transform_edt(~other) * size, 0.004, 0.004) * mask


def open_hinge(gap, depth=0.003, soft=1.5):
    """The height of an open hinge, from `along_edge`'s line: a shallow groove with soft walls, some texels wide. A
    wall a texel wide, a centimetre deep, is as steep as a normal map can say, and where the hinge runs aslant in the
    picture it came out as a staircase of texels, and of the game's blocks of four (save_normals): the Albatros
    D.III's rudder showed it on a red tail. The dark of the gap is in the colour and the gloss, which `finish` gives
    it."""
    return -depth * ndimage.gaussian_filter(np.clip(gap, 0, 1).astype(np.float32), soft)


def ruled(b, columns=(), rows=(), pitch=0.035):
    """Joints that run straight in the picture, along its columns and its rows, and the pins either side of them:
    returns (joint, pins), each 0 to 1. `columns` holds (column, first row, last row) for each joint that runs down
    the picture, `rows` (row, first column, last column) for each that runs across it, in texels, which need not be
    whole.

    For a shell whose author drew its joints as straight lines in the sheet, faint or broken: the lines are measured
    on the paint once, and written in the recipe. A joint read texel by texel from such a paint (`painted`) is broken
    and ragged where the paint is, and its relief with it, as the Albatros D.III's shoulder shows; a ruled one lies
    on the painted line from end to end."""
    H, W = b.inside.shape
    gy, gx = np.mgrid[0:H, 0:W].astype(np.float32)
    su = ndimage.gaussian_filter(np.where(b.inside, b.su, 0.003), 3)
    sv = ndimage.gaussian_filter(np.where(b.inside, b.sv, 0.003), 3)
    down, across_ = np.cumsum(sv, 0), np.cumsum(su, 1)               # metres down a column, and along a row
    joint, pins = np.zeros((H, W), np.float32), np.zeros((H, W), np.float32)
    for lines, at, lo, size, along in ((columns, gx, gy, su, down), (rows, gy, gx, sv, across_)):
        for k, (place, first, last) in enumerate(lines):
            d = (at - place) * size
            on = (lo >= first) & (lo <= last) & (np.abs(d) < 0.03)
            joint = np.maximum(joint, band(d, 0.0022, 0.004) * on)
            pins = np.maximum(pins, dots(along, np.abs(d) - 0.013, pitch, 0.0062, offset=0.011 * k) * on)
    true = true_texels(b)
    return joint * true * b.inside, pins * true * b.inside


def undersides(b, mask, cell=0.03):
    """The texels of `mask` that look down, for wings and tails whose normals do not say (a model drawn from both
    sides, whose inner faces share the outer's texels): those that lie under the middle of the part's thickness at
    their place in plan."""
    x, y, z = b.P[..., 0][mask], b.P[..., 1][mask], b.P[..., 2][mask]
    i, j = ((x - x.min()) / cell).astype(int), ((z - z.min()) / cell).astype(int)
    top, bottom = np.full((i.max() + 1, j.max() + 1), -np.inf), np.full((i.max() + 1, j.max() + 1), np.inf)
    np.maximum.at(top, (i, j), y)
    np.minimum.at(bottom, (i, j), y)
    out = np.zeros(b.inside.shape, bool)
    out[mask] = y < (top[i, j] + bottom[i, j]) / 2
    # a texel at an edge, where the part has no thickness, goes with its neighbours
    return ndimage.median_filter(out, 9) & mask


def pinned(along, ribs, edge, true, pitch=0.04):
    """Plywood on a flat frame: a row of pins along each rib (`ribs`: each texel's distance from the nearest, or
    None), and one round its edge."""
    pins = dots(along, edge - 0.025, pitch, 0.0062)
    if ribs is not None:
        pins = np.maximum(pins, dots(along, ribs, pitch, 0.0062))
    return pins * true * smoothstep(0.0, 0.02, edge)


def edges_of(mask, span, x, step=0.02):
    """A wing's leading and trailing edge at each texel's station along the span, measured on its texels."""
    n = int(np.ceil(span[mask].max() / step)) + 2
    k = np.clip((span / step).astype(int), 0, n - 1)
    lead, trail = np.full(n, -np.inf), np.full(n, np.inf)
    np.maximum.at(lead, k[mask], x[mask])
    np.minimum.at(trail, k[mask], x[mask])
    have = np.isfinite(lead)
    idx = ndimage.distance_transform_edt(~have, return_indices=True)[1][0]
    lead, trail = lead[idx], trail[idx]
    return ndimage.median_filter(lead, 3)[k], ndimage.median_filter(trail, 3)[k]


def flying(b, fl, W):
    """A wing sheet: the upper and the lower wing's linen, above and below, and the ailerons'. `W` holds `upper` and
    `lower`, each wing's measures (the Camel's `wing`: root, spars, depth, riblets, ribs); `level`, the height that
    parts them; `hinge`, the ailerons' (the span at its inboard end, x there, and its sweep a metre of span);
    `ailerons`, their parts' numbers; `specularity`, the material's; `tapes`, how much the tapes show; `plates`, if any, texels of the sheet that
    are no cloth, and painted smooth; and `under`, if given, the texels that look down (`undersides`), for a model
    whose normals do not say. Returns `maps`' pictures, the cloth's texels carried past its edge, and the
    cloth's texels."""
    x, y, z = b.P[..., 0], b.P[..., 1], b.P[..., 2]
    zero = np.zeros(x.shape, np.float32)
    plates = (zero > 1) if W.get('plates') is None else W['plates'] & b.inside
    cloth_ = b.inside & ~plates
    under = cloth_ & (b.N[..., 1] < -0.5 if W.get('under') is None else W['under'])
    upper = y > W['level']
    span = np.abs(z)
    aileron = np.isin(b.part, W['ailerons'])
    h, tape, gap, crest, hollow, spars = (zero.copy() for _ in range(6))
    lead_of = zero.copy()
    z0, x0, sweep = W['hinge']
    for mask, M in ((cloth_ & upper, W['upper']), (cloth_ & ~upper, W['lower'])):
        if not mask.any():
            continue
        lead, trail = edges_of(mask, span, x)
        hinge = x0 + sweep * (span - z0)
        M = dict(M, lead=lead, trail=trail, hinge=hinge)
        edge = np.minimum(rim(mask & under, b) + 9.0 * ~(mask & under), rim(mask & ~under, b) + 9.0 * ~(mask & ~under))
        out = wing(b, x, z, M, aileron, edge)
        h, tape, gap, crest, hollow, spars = (np.where(mask, new, old) for new, old in zip(out, (h, tape, gap, crest, hollow, spars)))
        lead_of = np.where(mask, lead, lead_of)
    # underneath the cloth lies on the spars, and they show
    spars = spars * under
    # on plain paint a tape's sheen and shade show more than on a printed pattern: `tapes` says how much of them
    tape = tape * W.get('tapes', 1.0)
    h = h + 0.0010 * spars - 0.012 * np.clip(gap, 0, 1)
    h = np.where(plates, 0.0, h)
    lower = cloth_ & ~upper
    # the lower wing's roots are stepped on; underneath, the roots take what the engine and the wheels throw
    handled = np.where(lower & ~under, (1 - smoothstep(0.6, 1.1, span)) * smoothstep(0.15, 0.4, lead_of - x), 0.0)
    grimy = np.where(lower & under, 0.6 * (1 - smoothstep(0.5, 1.5, span)), 0.0)
    K = dict(ply=zero > 1, metal=zero > 1, plain=plates, fabric=cloth_, under=under, upright=zero > 1, joint=zero,
             pins=zero, studs=zero, edges=zero, tape=tape, hollow=hollow, crest=crest, gap=gap, handled=handled,
             grimy=grimy, tone=zero)
    gloss, refl, shade = finish(b, fl, K, (1 + W['specularity']) ** 4)
    # clear-doped cloth lets the light through: what lies on it from within shows as a darker line
    shade = shade * np.where(under, 1 - 0.06 * tape - 0.06 * spars, 1.0)
    return maps(b, h, gloss, refl, shade, W['specularity']), ab.pad(cloth_, b.inside, reach=4), cloth_


def shaded(directory, stamp, name, shade, cloth=None, before=None):
    """Shades a diffuse map, once: the stamp says which are done. `cloth` loses the painted weave; `before` is
    applied to the picture first."""
    path = os.path.join(directory, name + '.jpg')
    if stamp.get(name) == digest(path):
        return
    img = np.asarray(Image.open(path).convert('RGB'))
    if before is not None:
        img = before(img)
    if cloth is not None:
        img = np.where(cloth[..., None], unweave(img), img)
    img = np.clip(img.astype(np.float32) * shade[..., None], 0, 255).astype(np.uint8)
    Image.fromarray(img).save(path, quality=95, subsampling=0)
    stamp[name] = digest(path)
