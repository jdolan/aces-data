"""The Pfalz D.III as a built thing: the normal and specular maps of its wound plywood shell, its wings and its tail,
drawn from where each texel lies on the aircraft.

    python3 -I -B scripts/aces/aircraft/pfalz-d3/relief.py [directory]
    python3 -I -B scripts/aces/aircraft/pfalz-d3/relief.py --check

Its wings' and its tail's normal maps were flat, the ribs a thin line in the colour alone; its shell had skin.py's
ripples, weave and strip edges in one, which the light showed as a crumpled skin.

- shell: the Pfalz works wound the fuselage of two layers of thin plywood strips, some 6 to 9 cm wide, laid aslant over a
  mould, each layer across the other, in two halves that were joined along the spine and the keel, and covered it
  with cloth, doped and painted. So it has no panel joints as an Albatros has: what can show is the outer layer's
  strips, very faintly, and the tape over the two halves' joint above and below. The strips are laid out on the
  model (STRIP): by the place along the fuselage and the arc round the section from the spine, where the paint has
  their faint lines already (skin.py), so the strips of the two sides meet in a chevron on the spine and on the
  keel, at one place. (The model's two sides wear the same texels, mirrored, which alone makes them meet.) Between the strips' edges the shell is flat, and each strip has a
  gloss of its own, a little off its neighbours'. The hatches that the paint draws are a groove. The normal map is a
  PNG (albatros.save_normals says why). No photograph or drawing of an original's strips was at hand (NOTES.md):
  their width and their angle of 45 degrees are skin.py's, and which way the outer layer leans is a guess.
- fin: part of the shell, flat; wheel covers: flat.
- wings: linen over ribs, as deep as the Albatros D.Va's (albatros.flying): the ribs stand where the paint has its
  rib lines (UPPER, LOWER, measured on the plain silver wings), the cloth sags between them, lies on the spars
  underneath, and the ailerons' hinge is open.
- tailplane and elevator: the same, ribs where the paint has them.
- rudder: flat and matt, no ribs and no border: Jay's decision (NOTES.md).

The liveries share the maps: the copies that each livery's wings and hull had are removed. The wings' colour is
shaded once, each livery's own (a stamp, relief.json, says which are done; a second run changes nothing): the
printed cloth takes the hollows' shade and no pale tape, plain paint a little more of the hollows, as a plain
wing shows its form where a pattern hides it. A shade changes no hue. The maps are made for `roughness 1`.

`--check` changes nothing: it measures, at each strip's edge, how far apart the two sides' edges are where they meet on
the spine and the keel.
"""
import copy, json, os, sys
import numpy as np
from PIL import Image
from scipy import ndimage

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path[:0] = [os.path.join(HERE, '..', '..'), os.path.join(HERE, '..')]
import acskinbake as ab
from acskinbake import band, smoothstep
import albatros as al

ROOT = os.path.normpath(os.path.join(HERE, '..', '..', '..', '..'))
DIRECTORY = os.path.join(ROOT, 'target', 'aces', 'models', 'aircraft', 'pfalz-d3')
FILES = ['pfalz-d3.obj', 'tail.obj', 'elevator.obj', 'rudder.obj', 'wing-left.obj', 'wing-right.obj',
         'aileron-left.obj', 'aileron-right.obj', 'wheels.obj']
BODY, TAIL, ELEVATOR, RUDDER, WING_L, WING_R, AIL_L, AIL_R, WHEELS = range(9)
HULL_SIZE = (2048, 1024)                # each sheet's maps are its colour's size
WINGS_SIZE = (4096, 2800)

# The structure, in the model's metres: x forward, y up, z along the span.
STRIP = 0.09                            # a strip's edges are this far apart along the fuselage: 6.4 cm across, at 45 degrees
CHART = (340.0, 8, 8, -2.82)            # the shell's chart, as skin.py lays it out: texels a metre, the column of
                                        # x = -2.82, and the row of the spine
EDGE, TAPE = 0.00012, 0.0003            # how deep a strip's edge shows through the cloth; the tape over the halves' joint
PAINT = 62.0                            # the shell's gloss, an exponent: paint over doped cloth on a hard shell
HULL, WINGS = 2.25, 2.75                # the materials' specularity: (1 + 2.25)^4 = 111, (1 + 2.75)^4 = 198
# The wings' ribs, where the paint has its rib lines: 0.2785 m apart. The spars are by eye.
PITCH = 0.2785
UPPER = dict(root=2.40, spars=(0.24, 0.90), depth=0.0022, riblets=0.0,
             ribs=tuple(PITCH * k for k in range(17)) + (4.70, ))
LOWER = dict(root=99.0, spars=(0.18, 0.70), depth=0.0022, riblets=0.0,
             ribs=tuple(0.415 + PITCH * k for k in range(14)))
LEVEL = 0.5                             # the upper wing is above this, the lower below
AILERON = (2.40, 1.27, 0.0)             # the ailerons' hinge: the span at its inboard end, x there, its sweep
PLANE = dict(ribs=tuple(0.221 * k for k in range(7)), depth=0.0022)
HULLS = ('hull', 'hull-berthold')
# each wing livery: its sheet, and how much more of the hollows' shade its colour takes (none: a printed pattern)
LIVERIES = {'wings': 0.0, 'wings-silver': 0.5, 'wings-berthold': 0.5}


def rect(directory, materials, size):
    """acskinbake's bake for a sheet that is wider than high: baked square, and every other row of it kept."""
    W, H = size
    b = ab.bake(directory, FILES, materials, W)
    rows = ((np.arange(H) + 0.5) * W / H).astype(int)
    for name in ('P', 'N', 'part', 'mat', 'su', 'sv', 'inside'):
        setattr(b, name, getattr(b, name)[rows])
    b.sv = b.sv * (W / H)
    return b


def only(b, mask):
    """The bake with nothing but `mask` on it."""
    c = copy.copy(b)
    c.inside = b.inside & mask
    return c


def pieces(mask, least):
    lab, n = ndimage.label(mask)
    size = np.bincount(lab.ravel())
    keep = size >= least
    keep[0] = False
    return keep[lab]


# --- the shell -------------------------------------------------------------------------------------------------------

def strips(b, shell):
    """The outer layer's strips: each texel's distance in metres from the nearest strip's edge, the nearest edge's
    number and the strip's, and the arcs from the spine and from the keel.
    The shell's chart is one side of the fuselage, unrolled at one scale, that both sides wear: its top row is the
    spine (CHART, as skin.py lays it out). So the arc from the spine is the rows below that row. The paint has the
    strips' edges as faint lines already, by the same measure, and the relief's edges lie on them: one layout, not
    two. Behind x = -1.55 the chart is stretched round the section, up to 2.2 times at the sternpost, so the strips
    lean further back there than 45 degrees, the paint's and the relief's alike; `--check` measures the chart's arc
    against the model's."""
    lines = al.girth(b, shell)
    arcs = al.section(b, shell, lines)
    keel = np.abs(arcs['keel'])
    scale, col, row, start = CHART
    ys, xs = np.mgrid[:shell.shape[0], :shell.shape[1]]
    along = (start + (xs - col + 0.5) / scale).astype(np.float32)
    spine = ((ys - row + 0.5) / scale).astype(np.float32)
    # a strip leans 45 degrees back from the spine: both sides have one arc, so one chevron
    p = (along + spine - STRIP / 2) / STRIP
    f = p - np.floor(p)
    return np.minimum(f, 1 - f) * STRIP / np.sqrt(2.0), np.round(p).astype(np.int64), np.floor(p).astype(np.int64), spine, keel


def hatches(directory, shell):
    """The hatches that the paint draws as thin dark lines, upright and level."""
    img = np.asarray(Image.open(os.path.join(directory, 'hull.jpg')).convert('RGB'))
    lines = al.faint_lines(img, shell, upright=True, least=12) | al.faint_lines(img, shell, upright=False, least=12)
    # a hatch is a small closed outline: the cross's border and the cloth's streaks are not
    lab, n = ndimage.label(ndimage.binary_dilation(lines, iterations=2))
    keep = np.zeros(n + 1, bool)
    for k, sl in enumerate(ndimage.find_objects(lab), 1):
        h, w = sl[0].stop - sl[0].start, sl[1].stop - sl[1].start
        filled = ndimage.binary_fill_holes(lab[sl] == k)
        keep[k] = 14 <= h <= 70 and 14 <= w <= 90 and filled.sum() > 2.5 * (lab[sl] == k).sum()
    return lines & keep[lab]


def hull(directory, fl):
    b = rect(directory, ('hull', ), HULL_SIZE)
    x, y = b.P[..., 0], b.P[..., 1]
    shell = pieces(b.inside & np.isin(b.part, (BODY, TAIL)), 100000)
    d, at, number, spine, keel = strips(b, shell)
    edge = band(d, 0.002, 0.004) * shell
    seam = np.maximum(band(spine, 0.016, 0.008), band(keel, 0.016, 0.008)) * shell
    hatch = hatches(directory, shell).astype(np.float32)
    hatch = ndimage.gaussian_filter(hatch, 0.8)
    h = -EDGE * edge + TAPE * seam - 0.0003 * hatch
    sx, sy = al.slopes(h, b, limit=al.GENTLE)
    al.save_normals(sx, sy, os.path.join(directory, 'hull_norm.png'))
    # one gloss a strip, a little off its neighbours'; the paint's own unevenness is broad; dull where hands and
    # boots go at the cockpit, and along the belly
    tone = ((number * 7919 + 13) * 2654435761 % 1000) / 500.0 - 1.0
    cloud = fl['cloud'](x, y, 0.5)
    gloss = PAINT * np.exp(0.07 * tone * shell + 0.18 * cloud)
    gloss = gloss * (1 - 0.25 * edge) * (1 - 0.2 * seam) * (1 - 0.3 * hatch)
    low = np.where(shell, smoothstep(0.25, 0.0, keel), 0.0)
    gloss = np.clip(gloss * (1 - 0.35 * low), 8.0, (1 + HULL) ** 4)
    alpha = ab.pad(np.where(b.inside, ab.gloss_alpha(gloss, HULL), 0.5), b.inside)
    al.save_specular(np.full(x.shape, 0.04, np.float32), alpha, os.path.join(directory, 'hull_spec.png'))
    for name in HULLS:
        for old in (name + '_norm.jpg', name + '_spec.png') if name != 'hull' else ('hull_norm.jpg', ):
            if os.path.exists(os.path.join(directory, old)):
                os.remove(os.path.join(directory, old))
        write_mat(directory, name, 'hull', HULL)


def check(directory):
    """Whether the strips of the two sides meet: the chart's top and bottom rims must lie on the aircraft's middle,
    and every edge must reach a rim."""
    b = rect(directory, ('hull', ), HULL_SIZE)
    shell = pieces(b.inside & np.isin(b.part, (BODY, TAIL)), 100000)
    d, at, number, spine, keel = strips(b, shell)
    x, z = b.P[..., 0], b.P[..., 2]
    print('the shell: %d texels, one chart that both sides wear (%d baked from the side z > 0, %d from z < 0)'
          % (shell.sum(), (shell & (z > 0)).sum(), (shell & (z < 0)).sum()))
    rim = shell & ~ndimage.binary_erosion(shell)
    for name, arc in (('spine', spine), ('keel', keel)):
        on = rim & (arc < 0.02)
        print('  the rim on the %s: %d texels, at most %.1f mm from the middle (the 95th percentile %.1f mm)'
              % (name, on.sum(), np.abs(z[on]).max() * 1000, np.percentile(np.abs(z[on]), 95) * 1000))
    # the arc from the spine as the chart has it, against the same measured on the model: down each column, the
    # distance from texel to texel
    P = b.P * np.array((1.0, 1.0, 0.0), np.float32) + np.abs(b.P) * np.array((0.0, 0.0, 1.0), np.float32)   # either side
    step = np.linalg.norm(P[1:] - P[:-1], axis=-1) * (shell[1:] & shell[:-1])
    walked = np.concatenate([np.zeros((1, shell.shape[1]), np.float32), np.cumsum(step, 0)], 0)
    whole = shell.all(0, where=(np.arange(shell.shape[0])[:, None] >= np.argmax(shell, 0)[None, :])
                      & (np.arange(shell.shape[0])[:, None] <= shell.shape[0] - 1 - np.argmax(shell[::-1], 0)[None, :]))
    top = np.argmax(shell, 0)
    cols = np.nonzero(shell.any(0) & whole & (top <= CHART[2] + 1))[0]
    off = np.concatenate([np.abs(walked[:, c] - (spine[:, c] - spine[top[c], c]))[shell[:, c]] for c in cols])
    print('  the arc from the spine, by the chart and walked on the model, in %d columns: median %.1f mm apart, '
          '95th percentile %.1f mm, at most %.1f mm' % (len(cols), np.median(off) * 1000, np.percentile(off, 95) * 1000, off.max() * 1000))
    # each edge, as one line: its ends must lie on the chart's rim
    edges = shell & (d < 0.003)
    near = ndimage.binary_dilation(~shell, iterations=5)
    loose = total = 0
    for k in np.unique(at[edges]):
        line = edges & (at == k)
        lab, n = ndimage.label(line, structure=np.ones((3, 3)))
        for i in range(1, n + 1):
            piece = lab == i
            if piece.sum() < 12:
                continue
            total += 1
            if not (piece & near).any():
                loose += 1
    print('  %d runs of the strips\' edges, %d that touch no rim of the chart' % (total, loose))


# --- the cloth -------------------------------------------------------------------------------------------------------

def wings(directory, fl, stamp):
    b = rect(directory, ('wings', ), WINGS_SIZE)
    x, z = b.P[..., 0], b.P[..., 2]
    zero = np.zeros(x.shape, np.float32)
    flying = np.isin(b.part, (BODY, WING_L, WING_R, AIL_L, AIL_R))
    level = np.abs(b.N[..., 1]) > 0.7
    tail = pieces(b.inside & np.isin(b.part, (TAIL, ELEVATOR)) & level, 20000)
    rudder = b.inside & (b.part == RUDDER)
    bw, bt = only(b, flying), only(b, tail)
    W = dict(upper=UPPER, lower=LOWER, level=LEVEL, hinge=AILERON, ailerons=(AIL_L, AIL_R), specularity=WINGS, tapes=0.3)

    # the tailplane and the elevator: ribs along the fuselage, the cloth taut at each one's rim
    plane, elevator = tail & (b.part == TAIL), tail & (b.part == ELEVATOR)
    rim = np.minimum(al.rim(plane, b) + 9.0 * ~plane, al.rim(elevator, b) + 9.0 * ~elevator)
    dist, bay = al.nearest(np.abs(z), PLANE['ribs'])
    ht, tape, crest, hollow = al.cloth(dist, bay, x, smoothstep(0.0, 0.08, rim) * tail, PLANE['depth'], tape=0.03)
    gap = np.maximum(al.along_edge(plane, elevator, b), al.along_edge(elevator, plane, b))
    K = dict(ply=zero > 1, metal=zero > 1, plain=zero > 1, fabric=tail, under=tail & (b.N[..., 1] < 0), upright=zero > 1,
             joint=zero, pins=zero, studs=zero, edges=zero, tape=0.3 * tape, hollow=hollow, crest=0.3 * crest, gap=zero,
             handled=zero, grimy=zero, tone=zero)
    gloss_t, refl_t, shade_t = al.finish(bt, fl, K, (1 + WINGS) ** 4)
    (sxt, syt), refl_t, alpha_t, shade_t = al.maps(bt, ht + al.open_hinge(gap), gloss_t, refl_t, shade_t, WINGS)

    shades = {}
    for more in sorted(set(LIVERIES.values())):
        ((sx, sy), refl, alpha, shade), padded, cloth = al.flying(bw, fl, dict(W, hollows=more))
        # (at the very tip a station has one texel, and no chord to measure along: flat there)
        bad = ~(np.isfinite(sx) & np.isfinite(sy) & np.isfinite(alpha) & np.isfinite(refl) & np.isfinite(shade))
        print('wings: %d texels of the cloth without a chord, left flat' % (bad & bw.inside).sum())
        sx, sy, shade = np.where(bad, 0.0, sx), np.where(bad, 0.0, sy), np.where(bad, 1.0, shade)
        alpha, refl = np.where(bad, 0.4, alpha), np.where(bad, 0.04, refl)
        shades[more] = np.where(tail, shade_t * (1 - 0.12 * more * np.clip(hollow, 0, 1)), shade)
    sx, sy = np.where(tail, sxt, sx), np.where(tail, syt, sy)
    sx, sy = np.where(rudder, 0.0, sx), np.where(rudder, 0.0, sy)
    alpha = np.where(tail, alpha_t, alpha)
    # the rudder: flat and matt
    alpha = np.where(rudder, ab.gloss_alpha(12.0, WINGS), alpha)
    inside = b.inside & (flying | tail | rudder)
    alpha = ab.pad(np.where(inside, alpha, 0.4), inside)
    refl = ab.pad(np.where(inside, np.where(tail, refl_t, np.where(rudder, 0.04, refl)), 0.04), inside)
    ab.save_normals(ab.encode_normals(sx, sy), os.path.join(directory, 'wings_norm.jpg'))
    ab.save_specular(refl, alpha, os.path.join(directory, 'wings_spec.png'))
    for name, more in LIVERIES.items():
        shade = np.where(rudder, 1.0, shades[more])
        if more == 0.0:
            shade = np.minimum(shade, 1.0)                            # no pale tape on the printed cloth (Jay)
        al.shaded(directory, stamp, name, ab.pad(np.where(inside, shade, 1.0), inside, reach=3))
        if name != 'wings':
            for old in (name + '_norm.jpg', name + '_spec.png'):
                if os.path.exists(os.path.join(directory, old)):
                    os.remove(os.path.join(directory, old))
        write_mat(directory, name, 'wings', WINGS)


MAT = """{
	diffusemap aircraft/pfalz-d3/%s
	normalmap aircraft/pfalz-d3/%s_norm
	specularmap aircraft/pfalz-d3/%s_spec
	roughness 1
	specularity %g
}
"""


def write_mat(directory, material, maps, specularity):
    with open(os.path.join(directory, material + '.mat'), 'w') as f:
        f.write(MAT % (material, maps, maps, specularity))


def main():
    args = [a for a in sys.argv[1:] if not a.startswith('--')]
    directory = args[0] if args else DIRECTORY
    if '--check' in sys.argv:
        return check(directory)
    fl = al.fields()
    stamp_path = os.path.join(directory, 'relief.json')
    stamp = json.load(open(stamp_path)) if os.path.exists(stamp_path) else {}
    hull(directory, fl)
    wings(directory, fl, stamp)
    with open(stamp_path, 'w') as f:
        json.dump(stamp, f, indent=1, sort_keys=True)
        f.write('\n')


if __name__ == '__main__':
    main()
