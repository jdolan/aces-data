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
import importlib.util, json, os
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


def section(b, hull, lines, step=0.02, bins=72):
    """Each texel's place round the hull's section, measured on the model and not on the sheet: its arc in metres
    from the spine (`spine`) and from the keel (`keel`), each negative on the side where z is. Two texels at one
    place on the model have one arc, whatever chart each is in, so a line laid out by it meets itself across the
    sheet's seams, and is as wide in metres where a chart is drawn out. Across an opening the section runs straight,
    so below a cockpit the arc from the keel is the true one."""
    x, y, z = b.P[..., 0], b.P[..., 1], np.abs(b.P[..., 2])
    xs = np.arange(x[hull].min(), x[hull].max() + step, step, dtype=np.float64)
    top, bottom = interp(lines[0], xs), interp(lines[1], xs)
    mid = (top + bottom) / 2
    i = np.clip(((x[hull] - xs[0]) / step + 0.5).astype(int), 0, len(xs) - 1)
    theta = np.arctan2(z[hull], y[hull] - mid[i])                    # 0 at the spine, pi at the keel
    j = np.clip((theta / np.pi * bins).astype(int), 0, bins - 1)
    count = np.zeros((len(xs), bins))
    Y, Z = np.zeros_like(count), np.zeros_like(count)
    np.add.at(count, (i, j), 1)
    np.add.at(Y, (i, j), y[hull])
    np.add.at(Z, (i, j), z[hull])
    nodes = (np.arange(bins) + 0.5) * np.pi / bins
    table = np.zeros((len(xs), bins + 2))
    for k in range(len(xs)):
        have = count[k] > 3
        # the outline through the middle of each slice of the section; across an opening it runs straight
        # (it starts and ends on the middle plane, level with the nearest slice: `lines` may lie off the surface)
        at = np.concatenate([[0.0], nodes[have], [np.pi]])
        ys, zs = Y[k][have] / count[k][have], Z[k][have] / count[k][have]
        ys = np.concatenate([ys[:1], ys, ys[-1:]]) if have.any() else np.array([top[k], bottom[k]])
        zs = np.concatenate([[0.0], zs, [0.0]]) if have.any() else np.zeros(2)
        full = np.concatenate([[0.0], nodes, [np.pi]])
        ys, zs = np.interp(full, at, ys), np.interp(full, at, zs)
        table[k] = np.concatenate([[0.0], np.cumsum(np.hypot(np.diff(ys), np.diff(zs)))])
    table = ndimage.uniform_filter1d(table, 5, axis=0, mode='nearest')
    T = dict(xs=xs, mid=mid, table=table, bins=bins, step=step)
    spine = arc_of(T, b.P[..., 0], b.P[..., 1], b.P[..., 2])
    keel = np.interp(b.P[..., 0], xs, table[:, -1]).astype(np.float32) - spine
    side = np.where(b.P[..., 2] < 0, -1.0, 1.0).astype(np.float32)
    return dict(spine=spine * side, keel=keel * side)


def arc_of(T, x, y, z):
    """The arc from the spine of a place on the model, from `section`'s table."""
    fx = np.clip((x - T['xs'][0]) / T['step'], 0, len(T['xs']) - 1)
    theta = np.arctan2(np.abs(z), y - np.interp(x, T['xs'], T['mid']))
    half = np.pi / T['bins']
    f = theta / half + 0.5                                           # the table's first and last steps are half ones
    f = np.where(f < 1, theta / (half / 2), f)
    f = np.where(f > T['bins'], T['bins'] + (theta - (np.pi - half / 2)) / (half / 2), f)
    return ndimage.map_coordinates(T['table'], [fx, f], order=1, mode='nearest').astype(np.float32)


def laid(b, arcs, rings, longs, pitch=0.035):
    """Joints laid out on the model: `rings`, each a station along x that the joint goes right round, and `longs`,
    lengthwise joints, each (first x, last x, 'spine' or 'keel', a table of (x, arc from there)): the arc is
    negative on the side where z is. A row of pins stands either side of each. Every one is drawn through whatever
    is painted over it, and ends at a station only: give a ring's own station for a joint's end. Returns the joints
    and the pins."""
    x = b.P[..., 0]
    joint, pins = np.zeros(x.shape, np.float32), np.zeros(x.shape, np.float32)
    for station in rings:
        off = x - station
        joint = np.maximum(joint, band(off, 0.0022, 0.004))
        pins = np.maximum(pins, dots(arcs['keel'], np.abs(off) - 0.013, pitch, 0.0062))
    for k, (first, last, origin, line) in enumerate(longs):
        across = arcs[origin] - interp(line, x)
        within = (x >= first) & (x <= last)
        joint = np.maximum(joint, band(across, 0.0022, 0.004) * within)
        pins = np.maximum(pins, dots(x, np.abs(across) - 0.013, pitch, 0.0062, offset=0.011 * k) * within)
    return joint * b.inside, pins * b.inside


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
    # (`drawn`, if given, is where the paint has its joints, pins, tone and grain already: they are not shaded again.
    # `joints_drawn` says the same for the joints and the panels' tone alone, and `pins_drawn` for the pins, where a
    # paint has some of these and not others, or has them too faintly to read)
    own = 1.0 - np.clip(K.get('drawn', 0.0), 0, 1)
    own_joints = 1.0 - np.clip(K.get('joints_drawn', K.get('drawn', 0.0)), 0, 1)
    own_pins = 1.0 - np.clip(K.get('pins_drawn', K.get('drawn', 0.0)), 0, 1)
    shade = (1 - 0.7 * np.clip(K['gap'], 0, 1)) * (1 - K.get('joint_shade', 0.24) * K['joint'] * own_joints) \
        * (1 - K.get('pins_shade', 0.20) * K['pins'] * own_pins)
    shade = shade * (1 - 0.25 * K['edges'] * own) * (1 + 0.10 * K['studs'])
    # a panel's own tone, and the grain that the relief has, in the wood's colour too
    # (`tone_shade` is how far a panel's colour goes with its tone, where a paint's panels are all of one colour;
    # `joint_shade` and `pins_shade` how dark a joint and a pin are drawn, for a paint darker than the D.Va's)
    shade = shade * np.where(ply, (1 + K.get('tone_shade', 0.04) * K['tone'] * own_joints) * (1 + 0.05 * grain * own), 1.0)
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


def save_normals(sx, sy, path, sharp=None):
    """Writes a normal map for a sharp finish, as a PNG, flat wherever the surface is nearly so. `sharp`, if given,
    is the texels under such a finish, on a sheet that holds cloth too (the Albatros B.II's one sheet): the others
    keep their faint slopes, which a dull finish does not show as steps.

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
    if sharp is not None:
        k = np.where(sharp, k, 1.0)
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


def joined(joint, mask, reach=28, far=220, least=48, meet=60, edge=0):
    """The joints of `painted`, made whole: returns (lines, rest), each 0 to 1. `lines` holds every joint that runs
    along the picture's rows or down its columns, drawn again as one smooth line; `rest` what else `painted` found,
    the outlines of hatches and fittings, as it was.

    A paint's joints are faint in places and broken in others, and read texel by texel they are ragged, and their
    relief with them. Here the pieces of one joint are gathered (those that lie in one line within `reach` texels of
    each other, and then those whose lines run on into each other across a gap of up to `far`), a smooth curve is laid
    through them all (a straight line, down the columns), and the joint is drawn along it from end to end, across
    the gaps. A joint of `least` texels or more counts. An end that stops within `meet` texels of another joint runs
    on to it, so that the panels close; with `edge`, an end that finds none runs on to the piece's own edge, if that
    is within `edge` texels, and the ends are looked at twice, so that one may run on to another's new length."""
    found = (joint > 0.35) & mask
    H, W = found.shape
    curves = []                                                      # (axis, places along, places across)
    for axis in (1, 0):                                              # along the rows, then down the columns
        f = found if axis == 1 else found.T
        runs = ndimage.binary_opening(f, structure=np.ones((1, 9), bool))
        groups, count = ndimage.label(ndimage.binary_dilation(runs, structure=np.ones((5, 2 * reach + 1), bool)))
        groups = groups * runs
        pieces = []
        for g, box in enumerate(ndimage.find_objects(groups), 1):
            if box is None:
                continue
            rr, cc = np.nonzero(groups[box] == g)
            rr, cc = rr + box[0].start, cc + box[1].start
            cols = np.unique(cc)
            if len(cols) < 12:
                continue
            # one place a column: the middle of the line there, where it is one line
            lo = ndimage.minimum(rr, cc, cols)
            hi = ndimage.maximum(rr, cc, cols)
            one = hi - lo <= 5
            if one.sum() < 12:
                continue
            pieces.append([cols[one].astype(np.float64), ((lo + hi) / 2.0)[one]])
        # pieces that run on into each other across a wider gap are one joint
        pieces.sort(key=lambda piece: piece[0][0])
        merged = True
        while merged:
            merged = False
            for i in range(len(pieces)):
                for j in range(len(pieces)):
                    if i == j or pieces[j][0][0] <= pieces[i][0][-1]:
                        continue
                    gap = pieces[j][0][0] - pieces[i][0][-1]
                    if gap > far:
                        continue
                    a, b = pieces[i], pieces[j]
                    n = min(len(a[0]), 60)
                    ka = np.polyfit(a[0][-n:], a[1][-n:], 1)
                    n = min(len(b[0]), 60)
                    kb = np.polyfit(b[0][:n], b[1][:n], 1)
                    mid = (a[0][-1] + b[0][0]) / 2
                    if axis == 0:                                    # down the columns: one straight line
                        same = gap < far / 2 and abs(np.median(a[1]) - np.median(b[1])) < 2.0
                    else:
                        same = abs(np.polyval(ka, mid) - np.polyval(kb, mid)) < 2.5 + 0.02 * gap and abs(ka[0] - kb[0]) < 0.08
                    if same:
                        pieces[i] = [np.concatenate([a[0], b[0]]), np.concatenate([a[1], b[1]])]
                        del pieces[j]
                        merged = True
                        break
                if merged:
                    break
        for cols, rows in pieces:
            if cols[-1] - cols[0] < least:
                continue
            t = (cols - cols[0]) / max(cols[-1] - cols[0], 1.0)
            if axis == 0:
                k = [np.median(rows)]                                # a ring stands upright in the sheet
            else:
                k = np.polyfit(t, rows, min(5, 1 + int((cols[-1] - cols[0]) // 150)))
            along = np.arange(cols[0], cols[-1] + 1)
            curves.append((axis, along, np.polyval(k, (along - cols[0]) / max(cols[-1] - cols[0], 1.0))))
    # draw them, then let each end run on to a joint that it stops short of
    def draw(canvas, axis, along, across):
        r, c = (across, along) if axis == 1 else (along, across)
        for dr in (0, 1):
            for dc in (0, 1):
                rr, cc = np.floor(r).astype(int) + dr, np.floor(c).astype(int) + dc
                w = (1 - np.abs(r - rr)) * (1 - np.abs(c - cc))
                ok = (rr >= 0) & (rr < H) & (cc >= 0) & (cc < W)
                np.maximum.at(canvas, (rr[ok], cc[ok]), w[ok])
    each = []
    for axis, along, across in curves:
        canvas = np.zeros((H, W), np.float32)
        draw(canvas, axis, along, across)
        each.append(canvas)
    total = np.max(each, 0) if each else np.zeros((H, W), np.float32)
    lines = total.copy()
    for again in range(2 if edge else 1):
        for (axis, along, across), own in zip(curves, each):
            if edge:
                others = (lines > 0.5) & ~ndimage.binary_dilation(own > 0.5, iterations=2)
            else:
                others = (np.max([e for e in each if e is not own], 0) if len(each) > 1 else np.zeros((H, W))) > 0.5
            for end in (0, -1):
                n = min(len(along), 30)
                k = np.polyfit(along[:n] if end == 0 else along[-n:], across[:n] if end == 0 else across[-n:], 1)
                step = -1 if end == 0 else 1
                ext = along[end] + step * np.arange(1, max(meet, edge) + 1)
                at = np.polyval(k, ext)
                r, c = (at, ext) if axis == 1 else (ext, at)
                ri, ci = np.round(r).astype(int), np.round(c).astype(int)
                ok = (ri >= 1) & (ri < H - 1) & (ci >= 1) & (ci < W - 1)
                hit = np.zeros(len(ext), bool)
                for dr in (-1, 0, 1):
                    for dc in (-1, 0, 1):
                        hit[ok] |= others[ri[ok] + dr, ci[ok] + dc]
                hit[meet:] = False
                if hit.any():
                    n = int(np.argmax(hit)) + 1
                    if mask[ri[:n][ok[:n]], ci[:n][ok[:n]]].all():
                        draw(lines, axis, ext[:n], at[:n])
                        continue
                if edge and ok.all():
                    out = ~mask[ri, ci]
                    if out.any():                                    # on to the piece's edge
                        n = int(np.argmax(out))
                        draw(lines, axis, ext[:n], at[:n])
    # a line as wide as `shell` draws a joint: two texels, and soft for a texel and a half beyond
    lines = band(ndimage.distance_transform_edt(lines < 0.5), 0.8, 1.5) * mask
    rest = joint * ~ndimage.binary_dilation(lines > 0.2, iterations=3)
    return lines.astype(np.float32), rest.astype(np.float32)


def run_on(lines, others, mask, reach=60, corner=12):
    """An author's lines (`joined`), each loose end run on to what lies ahead of it: another of the lines, one of
    `others` (joints laid out on the model, 0 to 1), or the end of `mask`, the ply, where a fitting or the board's
    edge is. An end that finds none of these within `reach` texels stays where it is;
    two ends within `corner` texels of each other are joined. A corner where two lines meet
    is no end, and nothing runs on from it."""
    from skimage.morphology import skeletonize
    mine, theirs = lines > 0.5, others > 0.5
    which = ndimage.label(mine, structure=np.ones((3, 3)))[0]
    thin = skeletonize(mine)
    count = ndimage.convolve(thin.astype(np.uint8), np.ones((3, 3), np.uint8), mode='constant') - 1
    H, W = mine.shape
    canvas = np.zeros((H, W), bool)
    # where three lines or more of the thinned picture meet: the ways on from a texel are its neighbours, those that
    # touch each other counted once
    ring = [np.roll(thin, (-dr, -dc), (0, 1)) for dr, dc in
            ((-1, -1), (-1, 0), (-1, 1), (0, 1), (1, 1), (1, 0), (1, -1), (0, -1))]
    meets = thin & (sum(ring[i] & ~ring[i - 1] for i in range(8)) >= 3)
    # each end of a straight line, and the way it points: a spur at a corner points nowhere, and the few texels
    # by which a line overshoots another are no end to run on from
    ends = []
    for r, c in np.argwhere(thin & (count <= 1)):
        r0, c0 = max(r - 8, 0), max(c - 8, 0)
        near = ndimage.label(thin[r0:r + 9, c0:c + 9], structure=np.ones((3, 3)))[0]
        rr, cc = np.nonzero(near == near[r - r0, c - c0])            # this line's own texels, not a neighbour's
        d = np.array((r - (rr.mean() + r0), c - (cc.mean() + c0)))
        if np.hypot(*d) < 1.5 or meets[max(r - corner, 0):r + corner + 1, max(c - corner, 0):c + corner + 1].any():
            continue
        d = d / np.hypot(*d)
        back = (r - rr - r0) * d[0] + (c - cc - c0) * d[1]
        aside = np.abs((r - rr - r0) * d[1] - (c - cc - c0) * d[0])
        if len(rr) >= 8 and ((aside < 1.5) & (back > -0.5)).mean() >= 0.8:
            ends.append((r, c, d))
    # two lines' ends that all but meet at a corner are joined there
    for i, (r, c, d) in enumerate(ends):
        for rr, cc, dd in ends[i + 1:]:
            if max(abs(rr - r), abs(cc - c)) <= corner and abs(d @ dd) < 0.5:
                n = max(abs(rr - r), abs(cc - c)) + 1
                canvas[np.round(np.linspace(r, rr, n)).astype(int), np.round(np.linspace(c, cc, n)).astype(int)] = True
    for r, c, d in ends:
        path = []
        for k in range(1, reach + 1):
            pr, pc = int(round(r + d[0] * k)), int(round(c + d[1] * k))
            if not (0 < pr < H - 1 and 0 < pc < W - 1) or not mask[pr, pc]:
                if path:
                    canvas[tuple(zip(*path))] = True
                break
            path.append((pr, pc))
            # another line, which at a corner may lie a texel or two aside; or this one again, further on
            beside = which[max(pr - 2, 0):pr + 3, max(pc - 2, 0):pc + 3]
            if theirs[pr - 1:pr + 2, pc - 1:pc + 2].any() or ((beside > 0) & (beside != which[r, c])).any() \
                    or (k >= 6 and mine[pr - 1:pr + 2, pc - 1:pc + 2].any()):
                canvas[tuple(zip(*path))] = True
                canvas[max(pr - 2, 0):pr + 3, max(pc - 2, 0):pc + 3] |= (beside > 0) & (beside != which[r, c])
                break
    if not canvas.any():
        return lines
    return np.maximum(lines, band(ndimage.distance_transform_edt(~canvas), 0.8, 1.5) * mask).astype(np.float32)


def closed(lines, others, mask, fittings, near=5):
    """An author's lines (`joined`, `run_on`) without those that end in open ply: from each loose end the line is
    taken back to where it meets another, until none is left, so that every line that remains ends at a line, at one
    of `others`, or within `near` texels of `fittings`. What goes stays in the paint, as a drawn line with no
    relief. The lines are drawn again along their middles, within `mask`."""
    from skimage.morphology import skeletonize
    mine, theirs = lines > 0.5, others > 0.5
    off = ndimage.distance_transform_edt(~fittings)
    H, W = mine.shape
    around = ((-1, -1), (-1, 0), (-1, 1), (0, 1), (1, 1), (1, 0), (1, -1), (0, -1))      # round a texel, in order
    thin = np.pad(skeletonize(mine | theirs), 1)
    theirs_, off_ = np.pad(theirs, 1), np.pad(off, 1)
    while True:
        count = ndimage.convolve(thin.astype(np.uint8), np.ones((3, 3), np.uint8), mode='constant') - 1
        ends = np.argwhere(thin & (count <= 1) & ~theirs_ & (off_ > near))
        if not len(ends):
            break
        for r, c in ends:
            while thin[r, c] and not theirs_[r, c]:
                ring = [thin[r + dr, c + dc] for dr, dc in around]
                # the ways on from here: neighbours that touch each other are one way, a step of the thinned line
                if sum(ring[i] and not ring[i - 1] for i in range(8)) > 1:
                    break                                            # where it meets another
                thin[r, c] = False
                ahead = [k for k in (1, 3, 5, 7, 0, 2, 4, 6) if ring[k]]
                if not ahead:
                    break
                r, c = r + around[ahead[0]][0], c + around[ahead[0]][1]
    thin = thin[1:-1, 1:-1]
    thin &= ndimage.binary_dilation(mine, iterations=1)
    return (band(ndimage.distance_transform_edt(~thin), 0.8, 1.5) * mask).astype(np.float32)


def domes(pins, radius=2.2):
    """The pins of `painted`, each drawn again as one round dome at its middle: a pin's own shape in the paint is a
    few ragged texels, and its relief a speck."""
    labels, count = ndimage.label(pins > 0.3)
    out = np.zeros(pins.shape, np.float32)
    if not count:
        return out
    where = np.array(ndimage.center_of_mass(pins, labels, range(1, count + 1)))
    sizes = ndimage.sum(pins > 0.3, labels, range(1, count + 1))
    where = where[sizes <= 40]                                       # a blot is no pin
    n = int(np.ceil(radius)) + 1
    for dr in range(-n, n + 1):
        for dc in range(-n, n + 1):
            r, c = np.round(where[:, 0]).astype(int) + dr, np.round(where[:, 1]).astype(int) + dc
            d2 = (r - where[:, 0]) ** 2 + (c - where[:, 1]) ** 2
            ok = (r >= 0) & (r < pins.shape[0]) & (c >= 0) & (c < pins.shape[1])
            np.maximum.at(out, (r[ok], c[ok]), np.clip(1 - d2[ok] / radius ** 2, 0, 1))
    return out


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


def faced(b, mask):
    """Turns the normals of `mask`'s texels to the side of the part that they lie on. A part that is drawn from both
    sides has each texel twice, and the bake keeps whichever face came last: the Albatros D.Va's left aileron came
    out as patches that looked up and patches that looked down, and its linen as crumpled foil, for `flying` took
    every patch's outline for an edge of the cloth."""
    wrong = mask & ((b.N[..., 1] < 0) != undersides(b, mask))
    b.N[wrong] *= -1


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
    `ailerons`, their parts' numbers; `specularity`, the material's; `tapes`, how much the tapes show; `hollows`, how much more shade the bays take; `plates`, if any, texels of the sheet that
    are no cloth, and painted smooth; `under`, if given, the texels that look down (`undersides`), for a model
    whose normals do not say; and `rim`, if given, each texel's distance in metres from its surface's rim, measured
    on the model (worn.py), in place of the distance to its piece's edge in the picture. Returns `maps`' pictures, the cloth's texels carried past its edge, and the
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
        if W.get('rim') is not None:
            edge = W['rim']
        out = wing(b, x, z, M, aileron, edge)
        h, tape, gap, crest, hollow, spars = (np.where(mask, new, old) for new, old in zip(out, (h, tape, gap, crest, hollow, spars)))
        lead_of = np.where(mask, lead, lead_of)
    # underneath the cloth lies on the spars, and they show
    spars = spars * under
    # on plain paint a tape's sheen and shade show more than on a printed pattern: `tapes` says how much of them
    # (and of the crests' rubbed line with them, which on plain paint is one more pale line a rib)
    tape, crest = tape * W.get('tapes', 1.0), crest * W.get('tapes', 1.0)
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
    # a printed pattern hides a flat sheet and plain paint shows it: `hollows` is how much more of the sag's shade a
    # plain wing takes in its bays (0: `finish`'s own, as a patterned wing has)
    shade = shade * (1 - 0.12 * W.get('hollows', 0.0) * np.clip(hollow, 0, 1) * cloth_)
    return maps(b, h, gloss, refl, shade, W['specularity']), ab.pad(cloth_, b.inside, reach=4), cloth_


def faint_lines(img, where, upright=True, least=15):
    """The thin lines of a picture that are a little darker than what lies 3 texels to either side, `least` texels
    long or more, within `where`: an author's painted joints, upright or level."""
    along, across = (0, 1) if upright else (1, 0)
    grey = ndimage.uniform_filter1d(img.astype(np.float32).mean(-1), 9, axis=along)
    dip = np.minimum(np.roll(grey, 3, across), np.roll(grey, -3, across)) - grey
    faint = ndimage.binary_opening((dip > 3) & (dip < 30) & where, structure=np.ones((least, 1) if upright else (1, least), bool))
    return ndimage.binary_dilation(faint, structure=np.ones((1, 3) if upright else (3, 1), bool)) & where


def relined(drawn, over_paint, wood, old=None, upright=None, level=None):
    """What is done to a skin before it is shaded, where a shell's joints are laid out anew (`laid`): the author's own
    joints and pins are taken out, filled from the wood or the paint beside them, and over paint the new ones are
    drawn more softly: a coat of paint fills a joint, and a dark line through a white cross is too loud.

    `old` is where the author's lines and pins are known to be; `upright` and `level` are where to look for faint
    upright and level lines besides (`faint_lines`). `drawn` is what the shade that follows darkens the new joints
    and pins by; this lightens by `over_paint` of it wherever the skin is not of the wood's colour, `wood`: the
    ratios green to red and blue to red, each (middle, half width)."""
    import cv2
    (gr, gr_half), (br, br_half) = wood

    def before(img):
        if old is not None:
            img = cv2.inpaint(img, old.astype(np.uint8), 3, cv2.INPAINT_TELEA)
        for where, up in ((upright, True), (level, False)):
            if where is not None:
                img = cv2.inpaint(img, faint_lines(img, where, up).astype(np.uint8), 3, cv2.INPAINT_TELEA)
        r, g, bl = (np.maximum(img[..., k].astype(np.float32), 1.0) for k in range(3))
        varnished = band(g / r - gr, gr_half, 0.05) * band(bl / r - br, br_half, 0.06)
        paint = np.clip(ndimage.gaussian_filter(1.0 - varnished, 1.5), 0.0, 1.0)
        return img.astype(np.float32) * (drawn ** (-over_paint * paint))[..., None]
    return before


LATER = ('red.json', )                   # the stamps of painters that run after a relief.py, beside the skins


def later(path):
    """Whether a skin is as a later painter left it: albatros-d3/red.py deepens Richthofen's red after the relief has
    shaded it, and writes the sha1 of what it made into red.json. Such a skin is shaded already."""
    import hashlib
    for name in LATER:
        stamp = os.path.join(os.path.dirname(path), name)
        if os.path.exists(stamp):
            with open(path, 'rb') as f:
                if json.load(open(stamp)).get(os.path.basename(path)) == hashlib.sha1(f.read()).hexdigest():
                    return True
    return False


def shaded(directory, stamp, name, shade, cloth=None, before=None):
    """Shades a diffuse map, once: the stamp says which are done. `cloth` loses the painted weave; `before` is
    applied to the picture first."""
    path = os.path.join(directory, name + '.jpg')
    if stamp.get(name) == digest(path) or later(path):
        return
    img = np.asarray(Image.open(path).convert('RGB'))
    if before is not None:
        img = before(img)
    if cloth is not None:
        img = np.where(cloth[..., None], unweave(img), img)
    img = np.clip(img.astype(np.float32) * shade[..., None], 0, 255).astype(np.uint8)
    Image.fromarray(img).save(path, quality=95, subsampling=0)
    stamp[name] = digest(path)


# ---- for a big sheet, and for surfaces whose ribs are a table of stations (the Ansaldo's, the Gotha's)

def rows_of(b, r0, r1):
    """A bake's rows from r0 to r1, as a bake: a whole sheet of 4096 at once takes 11 GB."""
    part = ab.Bake()
    for name, value in vars(b).items():
        whole = isinstance(value, np.ndarray) and value.shape[:1] == b.inside.shape[:1]
        setattr(part, name, value[r0:r1] if whole else value)
    return part


def bands_of(inside, most=1700):
    """Where to cut a sheet into bands of rows, each of `most` rows at the most where its empty rows allow: the cuts
    lie in rows that hold no texel, so that no piece is cut. From 0 to the sheet's height."""
    size = inside.shape[0]
    empty = np.nonzero(~inside.any(1))[0]
    cuts = [0]
    while size - cuts[-1] > most:
        free = empty[(empty > cuts[-1]) & (empty <= cuts[-1] + most)]
        if not len(free):
            free = empty[empty > cuts[-1]][:1]                        # a piece taller than `most`: past it
            if not len(free):
                break
        cuts.append(int(free[-1]))
    return cuts + [size]


def mirrored(stations):
    """A table of stations out from the middle, on both sides of it."""
    return np.unique(np.concatenate((-np.asarray(stations, float), np.asarray(stations, float))))


def to_stations(s, stations):
    """Each texel's distance to the nearest station, and the width of the bay that it lies in."""
    st = np.sort(np.asarray(stations, float))
    i = np.clip(np.searchsorted(st, s), 1, len(st) - 1)
    lo, hi = st[i - 1], st[i]
    return np.minimum(np.abs(s - lo), np.abs(hi - s)).astype(np.float32), (hi - lo).astype(np.float32)


def seam(moving, fixed, reach=32.0):
    """An open hinge, where a moving part and the fixed one are one piece of the picture: how far each texel lies
    from the line where they meet, in texels, and how much of its sag the cloth beside it has (none at the line, all
    of it `reach` texels off). Where they do not meet, far off everywhere and all of the sag."""
    line = moving & ndimage.binary_dilation(fixed, iterations=2)
    if line.sum() < 40:
        return np.full(moving.shape, 1e9, np.float32), np.ones(moving.shape, np.float32)
    far = ndimage.distance_transform_edt(~line).astype(np.float32)
    return far, smoothstep(1.5, reach, far)


def stepped(out, step):
    """cloth()'s or ribbed()'s answer with the tape `step` times as thick and as pale: a large aircraft's."""
    return (out[0] + (step - 1) * 0.0016 * out[1], step * out[1]) + tuple(out[2:4])


def outline(mask, u, v, step=0.01):
    """How far inside its outline each texel of `mask` lies, in metres, the surface seen flat along `u` and `v`. A
    surface lies on these sheets in several pieces, a wing's top in three and an aileron's in strips, with the crosses
    as pieces of their own that lie over it: a piece's edge on the sheet is not an edge of the surface."""
    out = np.zeros(u.shape, np.float32)
    if not mask.any():
        return out
    i = ((u[mask] - u[mask].min()) / step).astype(int) + 6
    j = ((v[mask] - v[mask].min()) / step).astype(int) + 6
    seen = np.zeros((i.max() + 7, j.max() + 7), bool)
    seen[i, j] = True
    seen = ndimage.binary_closing(seen, iterations=3)
    far = ndimage.gaussian_filter(ndimage.distance_transform_edt(seen).astype(np.float32), 0.8) * step
    out[mask] = far[i, j]
    return out


def ribbed(b, mask, stations, slope, taut=1.0, far=None, tape=0.030, root=0.0, every_other=None, edge=None,
           chord=None):
    """Cloth over ribs that run fore and aft at `stations` along the span (z), on the texels `mask`, a wing's or a
    tailplane's, above and below, with what hinges on it: the height, the tapes, the crests, how far each texel
    hangs, and the leading edge at each texel's station. The sag is `slope` of a bay's width. The cloth is taut where
    it wraps the leading edge, round the tip (the last station), at a `root` away from the middle, and by `taut`
    (`seam`'s, at an open hinge, with `far`); the trailing edge is a cord, with a hem. `every_other`, if given, is
    the texels whose ribs are `every_other[1]`, as an aileron's of half as many. A surface that lies on the sheet in
    several pieces gives its own `edge`, how far each texel is inside its outline, and `chord`, its leading and
    trailing edge at each texel: without them they are measured on `mask` as one piece."""
    x, z = b.P[..., 0], b.P[..., 2]
    far = np.full(x.shape, 1e9, np.float32) if far is None else far
    tip = float(np.max(stations))
    edge = rim(mask, b) if edge is None else edge
    lead, trail = edges_of(mask, np.abs(z), x) if chord is None else chord
    c = (lead - x) / np.maximum(lead - trail, 0.2)                   # 0 at the leading edge, 1 at the trailing
    d, bay = to_stations(z, mirrored(stations))
    if every_other is not None:
        d2, bay2 = to_stations(z, mirrored(every_other[1]))
        d, bay = np.where(every_other[0], d2, d), np.where(every_other[0], bay2, bay)
    amount = smoothstep(0.0, 0.08, c) * smoothstep(tip - 0.03, tip - 0.18, np.abs(z)) * taut
    amount = amount * np.maximum(smoothstep(0.0, 0.05, edge), smoothstep(0.80, 0.90, c))
    if root > 0:
        amount = amount * smoothstep(root, root + 0.10, np.abs(z))
    h, tapes, crest, sag = cloth(d, bay, x, amount, slope * bay, tape=tape)
    hem = band(edge - 0.010, 0.006, 0.004) * smoothstep(0.80, 0.92, c) * smoothstep(3.0, 8.0, far)
    h = h * smoothstep(1.5, 6.0, far) + 0.0008 * hem
    return h, np.maximum(tapes, 0.6 * hem), crest, sag, lead
