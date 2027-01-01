"""The Zeppelin-Staaken R.VI as a built thing: the normal and specular maps of its three skins, `wings`, `tail` and
`fuselage` (the fuselage and the engine nacelles), drawn from where each texel lies on the aircraft.

    python3 -I -B scripts/aces/aircraft/staaken-r6/relief.py [directory]
    python3 -I -B scripts/aces/aircraft/staaken-r6/relief.py --check     reads the maps back: see check()

It runs last in convert.sh, on acskinbake.py with the Albatros's tools (../albatros.py), the sheets of 4096 in bands
of rows cut where they are empty (albatros.bands_of). No R.VI survives; what is drawn rests on this:

- the ribs are 0.45 m apart from 0.225 m either side of the middle, on both wings and the tailplanes: the pitch
  that the skin's recipe (surfaces/staaken-r6.py) gave it, and the model's; no drawing with ribs was to hand. Period
  photographs (r27-16, the lower wing from beneath; r25-16, the tail; looked at only) show the cloth smooth under
  its polygons, ribs hardly to be seen: the sag is SAG of the fighters', with a tape over each rib. The rudders' and
  fins' ribs are lines, a quarter as deep; their stations are assumed (ACROSS).
- a surface lies on its sheet in several pieces: the upper wing's top in three, an aileron's in strips, and each
  cross, on the wings, the rudders and the hull, as pieces of its own that lie over the cloth. So each texel is
  drawn by its place on the surface (placed(), outline()), never by its piece: the ribs run under a cross as they
  do beside it, and a piece's edge on the sheet is no edge of the cloth. Each hinge is an edge of a surface.
- fuselage: cloth over a wooden girder. The photographs show its sides flat and smooth under the polygons, with no
  frame to be seen at their size, and the paint has none. A girder has longerons along its four corners and
  uprights between them: the longerons are drawn where the sides' edges are, and the uprights every UPRIGHT metres,
  which is assumed, the cloth taut at each and FRAMES of a wing's sag deep between. The nose ahead of NOSE is a
  hard, smooth box, as r26-16 shows its front: painted plywood, no joint drawn, as none is known.
- nacelles: sheet aluminium painted black (the relic of R.36/16 at Krakow): hard, with a fine groove at each joint
  that the paint has round them.
- `stack`, the exhaust stacks, is burnt steel, not bare: it carries no metal flag, and reflects as a dull coat does
  (0.04), as metals.py now writes it.

Each skin is shaded once, lightly: a stamp (relief.json) says which are done, and a second run changes nothing. The
polygons and the crosses keep their colours. The maps are made for `roughness 1`; each material keeps the
specularity that it has.
"""
import json, os, re, sys
import numpy as np
from PIL import Image
from scipy import ndimage

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path[:0] = [os.path.join(HERE, '..', '..'), os.path.join(HERE, '..')]
import acskinbake as ab
from acskinbake import band, smoothstep
import albatros as al

ROOT = os.path.normpath(os.path.join(HERE, '..', '..', '..', '..'))
DIRECTORY = os.path.join(ROOT, 'target', 'aces', 'models', 'aircraft', 'staaken-r6')
FILES = ['staaken-r6.obj', 'tail.obj', 'elevator.obj', 'elevator-2.obj', 'rudder-left.obj', 'rudder-right.obj',
         'wing-left.obj', 'wing-right.obj', 'aileron-left.obj', 'aileron-right.obj']
TAIL, ELEVATORS, RUDDERS, AILERONS = 1, (2, 3), (4, 5), (8, 9)     # the parts, as FILES counts them
SIZES = {'wings': 4096, 'tail': 2048, 'fuselage': 4096}     # each skin's own: 10.4, 7.5 and 5.4 mm a texel
GREAT = 90000                           # a piece of the fuselage's sheet of so many texels is a whole side
LEAST = 5000                            # and a smaller one than this is an edge or a scrap: plain

# In the model's metres: x forward, y up, z toward the left wing. Ribs out from the middle; the last is the tip.
COMB = tuple(round(0.225 + 0.45 * k, 3) for k in range(47))            # to 20.925
UPPER = COMB + (21.11, )
LOWER, LOWER_ROOT = COMB[2:] + (21.11, ), 0.87
TAILPLANE = COMB[:10] + (4.61, )
ACROSS = tuple(round(0.77 + 0.45 * k, 2) for k in range(-4, 5))         # up the rudders and the fins: assumed
STEP = 1.4                              # the tape, against the fighters': the Gotha's
SAG = 0.4                               # the sag, against the fighters': see NOTES.md
SLOPE = 0.0139 * SAG                    # a bay's sag over its width
TAPE = 0.025                            # two texels and a half of the wings' sheet
LEVEL = 0.5                             # the upper wing is above this, the lower below
NOSE = 9.6                              # the fuselage's nose box is ahead of this: hard and smooth
UPRIGHT = 1.0                           # the girder's uprights, so far apart: assumed
UPRIGHTS = tuple(round(-11.0 + UPRIGHT * k, 2) for k in range(21)) + (NOSE, )
FRAMES = 0.18                           # the cloth's sag between them, against a fighter's wing's
LONGERON = 0.04                         # a longeron lies this far in from a side's edge
DULL = 56 / 255.0                       # a reflectance of 0.04, as the specular map stores it
FLANK = 0.6                             # the hull's sides stand further out than this
NACELLE = 3.0                           # the nacelles stand further out than this
JOINTS = (2.05, 2.25, 2.85, 3.65, 3.75, 3.95, 4.45, 4.85, 5.05, 5.25, 6.05, 6.5, 6.85)     # round each, in the paint


def specularity(directory, name):
    text = open(os.path.join(directory, name + '.mat')).read()
    return float(re.search(r'^\s*specularity\s+(\S+)', text, re.M).group(1))


def stepped(out):
    """A tape a step thicker and paler than the fighters'."""
    return (out[0] + (STEP - 1) * 0.0016 * out[1], STEP * out[1]) + tuple(out[2:4])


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


def placed(name, b):
    """Says of a whole sheet, before it is cut in bands, which surface of the aircraft each texel is part of, by its
    place and not by its piece: `b.surface` (an index into the list returned, from 1), `b.edge` (outline's), `b.lead`
    and `b.trail` (a wing's chord at the texel), `b.level`, `b.under` and `b.upright`. The list holds each surface's
    name, its ribs' stations, its root and the axis that its ribs are counted along."""
    x, y, z = b.P[..., 0], b.P[..., 1], b.P[..., 2]
    labels, count = ndimage.label(b.inside)
    index = np.arange(count + 1)
    size = np.bincount(labels.ravel())
    ny = ndimage.mean(b.N[..., 1], labels, index)[labels]
    nz = ndimage.mean(b.N[..., 2], labels, index)[labels]
    big = (size >= LEAST)[labels]
    b.level = b.inside & (np.abs(ny) > 0.7)
    b.under = b.level & (ny < 0)
    b.upright = b.inside & ~b.level & (np.abs(nz) > 0.6)
    b.labels = labels
    part = b.part
    if name == 'wings':
        aileron = np.isin(part, AILERONS)
        found = [('upper wing', b.level & ~aileron & (y > LEVEL + 1.5), UPPER, 0.0, 'z'),
                 ('ailerons', b.level & aileron, UPPER, 0.0, 'z'),
                 ('lower wing', b.level & (y < LEVEL - 1.0), LOWER, LOWER_ROOT, 'z')]
    elif name == 'tail':
        found = [('tailplanes', b.level & big & (part == TAIL), TAILPLANE, 0.0, 'z'),
                 ('elevators', b.level & big & np.isin(part, ELEVATORS), TAILPLANE, 0.0, 'z'),
                 ('fin', b.upright & big & (part == TAIL), ACROSS, 0.0, 'y')]
        found += [('rudders %d' % k, b.upright & (part == k), ACROSS, 0.0, 'y') for k in RUDDERS]
    else:
        far = (np.abs(ndimage.median(np.abs(z), labels, index)) > NACELLE)[labels]
        great = (size >= GREAT)[labels]
        b.nacelle = b.inside & far
        hull = b.inside & ~far & (x < NOSE)
        b.girder = hull & great & (b.level | b.upright)
        flank = hull & b.upright & (np.abs(z) > FLANK)               # a side of the hull, and a cross that lies on it
        found = [('flanks', flank, UPRIGHTS, 0.0, 'x'), ('decks', b.girder & b.level, UPRIGHTS, 0.0, 'x')]
    b.surface = np.zeros(x.shape, np.int8)
    b.edge, b.lead, b.trail = (np.zeros(x.shape, np.float32) for _ in range(3))
    for k, (_, m, stations, root, axis) in enumerate(found, 1):
        if not m.any():
            continue
        b.surface[m] = k
        if axis == 'z':
            b.edge[m] = outline(m, z, x)[m]
            lead, trail = al.edges_of(m, np.abs(z), x)
            b.lead[m], b.trail[m] = lead[m], trail[m]
        elif name == 'fuselage' and k == 2:
            b.edge[m] = al.rim(m, b)[m]                              # top and belly: each is one piece
        else:
            b.edge[m] = outline(m, x, y)[m]
    return found


def flying(b, fl, spec, found):
    """A band of the wings' sheet or of the tail's, its surfaces `found` by placed()."""
    x, y = b.P[..., 0], b.P[..., 1]
    zero = np.zeros(x.shape, np.float32)
    none = zero > 1
    h, tape, crest, hollow = (zero.copy() for _ in range(4))
    for k, (_, _, stations, root, axis) in enumerate(found, 1):
        m = b.surface == k
        if not m.any():
            continue
        if axis == 'z':
            out = stepped(al.ribbed(b, m, stations, SLOPE, tape=TAPE, root=root, edge=b.edge,
                                    chord=(b.lead, b.trail)))
        else:                                                        # the rudders and the fins: their ribs as lines
            d, bay = al.to_stations(y, stations)
            out = stepped(al.cloth(d, bay, x, smoothstep(0.0, 0.07, b.edge), SLOPE * bay / 4, tape=TAPE))
            hem = band(b.edge - 0.018, 0.009, 0.005)
            out = (out[0] + 0.0006 * hem, np.maximum(0.6 * out[1], 0.7 * hem)) + out[2:]
        h, tape, crest, hollow = (np.where(m, new, old) for new, old in zip(out, (h, tape, crest, hollow)))
    K = dict(ply=none, metal=none, plain=none, fabric=b.inside, under=b.under, upright=b.upright, joint=zero,
             pins=zero, studs=zero, edges=zero, tape=tape, hollow=hollow, crest=crest, gap=zero, handled=zero,
             grimy=zero, tone=zero)
    return finished(b, fl, K, h, spec, none)


def fuselage(b, fl, spec, found):
    x = b.P[..., 0]
    zero = np.zeros(x.shape, np.float32)
    none = zero > 1
    linen = b.surface > 0
    rail = np.where(linen, np.abs(b.edge - LONGERON), 9.0).astype(np.float32)
    belly = b.under
    hard = b.nacelle | (b.inside & ~b.nacelle & (x > NOSE))
    # the nacelles' sheets: a fine groove at each joint round them
    joint = band(al.to_stations(x, JOINTS)[0], 0.004, 0.004) * b.nacelle
    h = -0.0006 * joint
    # the cloth over the uprights and the longerons: taut at each, hanging a little between
    d, bay = al.to_stations(x, UPRIGHTS)
    t = np.clip(d / (bay / 2), 0, 1)
    sag = (1 - (1 - t) ** 2) * smoothstep(0.0, 0.12, rail) * linen
    depth = 0.0139 * FRAMES * bay * al.CLOTH
    stood = np.maximum(np.exp(-(d / 0.016) ** 2), np.exp(-(rail / 0.016) ** 2)) * linen
    h = h - depth * sag + 0.10 * depth * stood
    grimy = np.where(belly, 0.3, 0.0).astype(np.float32)
    K = dict(ply=none, metal=hard, plain=none, fabric=b.inside & ~hard, under=belly, upright=b.upright, joint=joint,
             pins=zero, studs=zero, edges=zero, tape=zero, hollow=sag.astype(np.float32), crest=zero, gap=zero,
             handled=zero, grimy=grimy, tone=zero, joints_drawn=np.ones(x.shape, np.float32))
    return finished(b, fl, K, h, spec, hard)


def check(directory):
    """Reads the normal maps back and says, of each wing's and each tail surface's cloth, whether its ridges run along
    the chord at the stations meant and nowhere else. The slopes are turned to the aircraft's axes by each texel's
    own place, so that a piece that lies another way on the sheet is judged as it is seen. Of each surface: the
    ridges found by adding up the slope along the span, against the stations; and of each piece of it, how well its
    slope along the span follows the surface's (1 is wholly) and how much slope it has along the chord, against the
    slope along the span, away from the surface's edges. A cross drawn flat follows by 0; a strip drawn with an edge
    of its own has slope along the chord."""
    faults = 0
    for name in ('wings', 'tail'):
        b = ab.bake(directory, FILES, (name, ), SIZES[name])
        found = placed(name, b)
        rgb = np.asarray(Image.open(os.path.join(directory, name + '_norm.jpg')).convert('RGB')).astype(np.float32)
        n = rgb / 127.5 - 1

        def along(axis):
            step = np.roll(b.P, -1, axis) - b.P
            ok = b.inside & np.roll(b.inside, -1, axis) & (np.abs(step).sum(2) < 0.09)
            return np.where(ok[..., None], step / np.maximum(np.linalg.norm(step, axis=2, keepdims=True), 1e-9), 0), ok

        (tu, oku), (tv, okv) = along(1), along(0)
        lean = n[..., 0:1] * tu + n[..., 1:2] * tv                   # the normal's lean, in the aircraft's axes
        slope = -lean / np.maximum(n[..., 2:3], 0.2)
        for k, (title, _, stations, root, axis) in enumerate(found, 1):
            m = (b.surface == k) & oku & okv
            if not m.any():
                continue
            span = b.P[..., 2] if axis == 'z' else b.P[..., 1]
            sign = np.sign(span) if axis == 'z' else 1.0
            across = slope[..., 2] * sign if axis == 'z' else slope[..., 1]      # along the span, outward
            chord = slope[..., 0]
            place = np.abs(span) if axis == 'z' else span
            core = m & (b.edge > 0.15)
            if axis == 'z':
                c = (b.lead - b.P[..., 0]) / np.maximum(b.lead - b.trail, 0.2)
                core &= (c > 0.2) & (c < 0.75) & (place < max(stations) - 0.3) & (place > root + 0.15)
            low = float(place[core].min())
            bins = ((place - low) / 0.01).astype(int)
            total = np.bincount(bins[core], across[core])
            count = np.bincount(bins[core])
            mean = total / np.maximum(count, 1)
            height = np.cumsum(mean) * 0.01
            height -= ndimage.uniform_filter1d(height, 91, mode='nearest')
            strong = 0.35 * np.percentile(height, 98)
            peaks = [i for i in range(2, len(height) - 2) if height[i] == height[i - 2:i + 3].max()
                     and height[i] > strong and count[i] > 0]
            ridges = []
            for i in peaks:
                if not ridges or i - ridges[-1] > 5:
                    ridges.append(i)
            at = low + 0.01 * (np.array(ridges) + 1.0)
            meant = np.array([s for s in stations if at.min() - 0.1 < s < at.max() + 0.1]) if len(at) else np.array([])
            stray = [round(float(a), 2) for a in at if np.abs(np.array(stations) - a).min() > 0.04]
            missed = [round(float(s), 2) for s in meant if np.abs(at - s).min() > 0.04]
            typical = float(np.sqrt(np.mean((across[core] - 0) ** 2)))
            want = mean[np.clip(bins, 0, len(mean) - 1)]
            bad, judged = [], 0
            for i in np.unique(b.labels[core]):
                piece = core & (b.labels == i)
                size = int(piece.sum())
                if size < 300:
                    continue
                judged += 1
                a, w = across[piece], want[piece]
                follows = float((a * w).sum() / max(np.sqrt((a * a).sum() * (w * w).sum()), 1e-9))
                reach = float(np.sqrt((a * a).mean()) / max(np.sqrt((w * w).mean()), 1e-9))
                cross = float(np.sqrt((chord[piece] ** 2).mean())) / typical
                if follows < 0.8 or cross > 0.35 or not 0.6 < reach < 1.6:
                    rows, cols = np.nonzero(piece)
                    bad.append('rows %d-%d cols %d-%d: follows %.2f, as deep %.2f, along the chord %.2f' % (
                        rows.min(), rows.max(), cols.min(), cols.max(), follows, reach, cross))
            faults += len(stray) + len(missed) + len(bad)
            print('%-5s %-11s %2d ridges for %2d stations, stray %s, missed %s; %d of %d pieces at fault' % (
                name, title, len(at), len(meant), stray or 'none', missed or 'none', len(bad), judged))
            for line in bad[:12]:
                print('      ' + line)
    print('%d faults' % faults)
    return faults


def finished(b, fl, K, h, spec, sharp):
    gloss, refl, shade = al.finish(b, fl, K, (1 + spec) ** 4)
    (sx, sy), refl, alpha, shade = al.maps(b, h, gloss, refl, shade, spec, sharp=sharp)
    return tuple(a.astype(np.float32) for a in (sx, sy, refl, alpha, shade))


def stack(directory):
    """The exhaust stacks are burnt steel, not bare: no flag, and a dull coat's reflectance in place of a metal's."""
    path = os.path.join(directory, 'stack.mat')
    text = open(path).read()
    if 'surface "metal"' in text:
        with open(path, 'w') as f:
            f.write(''.join(line for line in text.splitlines(True) if 'surface "metal"' not in line))
        print('stack: burnt steel, no longer flagged metal')
    path = os.path.join(directory, 'stack_spec.png')
    rgba = np.asarray(Image.open(path).convert('RGBA')).astype(np.float32) / 255.0
    if abs(float(np.median(rgba[..., :3])) - DULL) > 0.01:
        rgba[..., :3] *= DULL / float(np.median(rgba[..., :3]))
        Image.fromarray(np.clip(np.round(rgba * 255), 0, 255).astype(np.uint8), 'RGBA').save(path, optimize=True)
        print('stack: reflects as a dull coat does')


def main():
    if '--check' in sys.argv:
        sys.exit(1 if check(DIRECTORY) else 0)
    directory = sys.argv[1] if len(sys.argv) > 1 else DIRECTORY
    fl = al.fields()
    stamp_path = os.path.join(directory, 'relief.json')
    stamp = json.load(open(stamp_path)) if os.path.exists(stamp_path) else {}
    for name, draw in (('wings', flying), ('tail', flying), ('fuselage', fuselage)):
        spec = specularity(directory, name)
        whole = ab.bake(directory, FILES, (name, ), SIZES[name])
        found = placed(name, whole)
        cuts = al.bands_of(whole.inside)
        done = [draw(al.rows_of(whole, r0, r1), fl, spec, found) for r0, r1 in zip(cuts, cuts[1:])]
        sx, sy, refl, alpha, shade = (np.concatenate(a) for a in zip(*done))
        del whole, done
        ab.save_normals(ab.encode_normals(sx, sy), os.path.join(directory, name + '_norm.jpg'))
        ab.save_specular(refl, alpha, os.path.join(directory, name + '_spec.png'))
        al.shaded(directory, stamp, name, shade)
        path = os.path.join(directory, name + '.mat')
        text = open(path).read()
        new = re.sub(r'^(\s*roughness\s+)\S+', r'\g<1>1', text, flags=re.M)
        if new != text:
            with open(path, 'w') as f:
                f.write(new)
        print('%s: drawn in %d bands, specularity %g' % (name, len(cuts) - 1, spec))
    stack(directory)
    with open(stamp_path, 'w') as f:
        json.dump(stamp, f, indent=1, sort_keys=True)
        f.write('\n')


if __name__ == '__main__':
    main()
