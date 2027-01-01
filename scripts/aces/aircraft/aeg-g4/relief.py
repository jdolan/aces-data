"""The AEG G.IV as a built thing: the normal and specular maps of its three skins, `wings`, `tail` and `fuselage`,
drawn from where each texel lies on the aircraft.

    python3 -I -B scripts/aces/aircraft/aeg-g4/relief.py [directory]

It runs last in convert.sh, on acskinbake.py with the Albatros's tools (../albatros.py); the wings' sheet of 4096 in
bands of rows cut where it is empty (albatros.bands_of). What it draws, and from what:

- the ribs are where the paint has its pale tapes, measured on the sheets: 0.34 m apart on both wings and the
  ailerons, from 0.17 m either side of the middle; 0.249 m on the tailplane and the elevators, from 0.12 m; across the
  rudder and the fin, 0.27 m. One comb above and below. The survivor, 574/18 at Ottawa, has a tape on every rib at
  about that pitch, and cloth that hardly sags between them (looked at, nothing copied); the sag is SLOPE of a bay,
  half the fighters' (NOTES.md says why), with a tape over each rib. The rudder's and the fin's ribs are lines, a quarter as deep.
- ailerons, elevators and rudder are pieces of their own on the sheets, so each hinge is an edge of the model, open
  as it is built; the cloth is taut along it.
- the crosses on the wings are pieces of their own, laid over the skin: they take the ribs of the wing beneath them.
- fuselage: welded steel tube under cloth, taut and smooth, with plywood from the nose back to NOSE, where the paint
  goes from plain to lozenge (and the survivor's photographs show panels ahead of the lozenge). The paint has the
  plywood's joints, pale lines round the fuselage at JOINTS and along the sides at LONGS: the relief has a fine
  groove at each, and the colour is left as it is there.

Each skin is shaded once, lightly: a stamp (relief.json) says which are done, and a second run changes nothing. The
lozenge and the night colours keep their colours, and the painted tapes stay. The maps are made for `roughness 1`;
each material keeps the specularity that it has.
"""
import json, os, re, sys
import numpy as np
from scipy import ndimage

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path[:0] = [os.path.join(HERE, '..', '..'), os.path.join(HERE, '..')]
import acskinbake as ab
from acskinbake import band, smoothstep
import albatros as al

ROOT = os.path.normpath(os.path.join(HERE, '..', '..', '..', '..'))
DIRECTORY = os.path.join(ROOT, 'target', 'aces', 'models', 'aircraft', 'aeg-g4')
FILES = ['aeg-g4.obj', 'tail.obj', 'elevator.obj', 'rudder.obj', 'wing-left.obj', 'wing-right.obj',
         'aileron-left.obj', 'aileron-right.obj']
BODY, TAIL, ELEVATOR, RUDDER = 0, 1, 2, 3
AILERONS = (6, 7)
SIZES = {'wings': 4096, 'tail': 2048, 'fuselage': 2048}     # each skin's own: 4.2, 3.0 and 4.4 mm a texel
LEAST = {'wings': 200000, 'tail': 60000, 'fuselage': 200000}    # a smaller piece is a cross, an edge or a scrap

# In the model's metres: x forward, y up, z toward the left wing. Ribs out from the middle; the last is the tip.
COMB = tuple(round(0.17 + 0.34 * k, 3) for k in range(25))              # to 8.33
UPPER = COMB + (8.66, )
LOWER, LOWER_ROOT = COMB[2:] + (8.71, ), 0.70
AILERON, AILERON_ROOT = COMB[15:] + (8.70, 9.116, 9.21), 5.60
PLANE = tuple(round(0.12 + 0.2487 * k, 3) for k in range(6)) + (1.61, )
ELEVATORS, ELEVATOR_ROOT = tuple(round(0.12 + 0.2487 * k, 3) for k in range(8)) + (2.08, ), 0.21
ACROSS = {RUDDER: (-0.60, -0.328, -0.056, 0.24, 0.512, 0.78, 1.04, 1.312, 1.584, 1.86),    # up the rudder, and the fin
          TAIL: (-0.04, 0.228, 0.496, 0.764, 1.03)}
STEP = 1.4                              # the tape, against the fighters': the Gotha's
SAG = 0.5                               # the sag, against the fighters': see NOTES.md
SLOPE = 0.0139 * SAG                    # a bay's sag over its width
TAPE = 0.020                            # as wide as the paint has them
LEVEL = 0.5                             # the upper wing is above this, the lower below
NOSE = 1.60                             # the fuselage is plywood ahead of this, and cloth behind
JOINTS = (1.684, 2.484, 3.532)          # the plywood's joints, round the fuselage, where the paint has them
LONGS = (-0.490, -0.094)                # and along its sides, at these heights
ENGINES = 2.2                           # the engines stand this far out


def specularity(directory, name):
    text = open(os.path.join(directory, name + '.mat')).read()
    return float(re.search(r'^\s*specularity\s+(\S+)', text, re.M).group(1))


def pieces(b, least):
    """Each piece of a sheet: its texels, whether it is one of the great ones, its mean normal and its main part."""
    labels, count = ndimage.label(b.inside)
    for i, box in enumerate(ndimage.find_objects(labels), 1):
        m = np.zeros(b.inside.shape, bool)
        m[box] = labels[box] == i
        yield m, int(m.sum()) >= least, b.N[m].mean(0), int(np.bincount(b.part[m]).argmax())


def stepped(out):
    """A tape a step thicker and paler, as the sag is a step deeper."""
    return (out[0] + (STEP - 1) * 0.0016 * out[1], STEP * out[1]) + tuple(out[2:4])


def wings(b, fl, spec):
    x, y, z = b.P[..., 0], b.P[..., 1], b.P[..., 2]
    zero = np.zeros(x.shape, np.float32)
    none = zero > 1
    upper, lower, aileron, laid, under = (none.copy() for _ in range(5))
    for m, great, n, part in pieces(b, LEAST['wings']):
        if abs(n[1]) > 0.7:
            which = aileron if part in AILERONS and int(m.sum()) > 40000 else \
                (upper if np.median(y[m]) > LEVEL else lower) if great else laid
            which |= m
            if n[1] < 0:
                under |= m
    h, tape, crest, hollow = (zero.copy() for _ in range(4))
    for mask, stations, root in ((upper, UPPER, 0.0), (lower, LOWER, LOWER_ROOT), (aileron, AILERON, AILERON_ROOT)):
        if mask.any():
            out = stepped(al.ribbed(b, mask, stations, SLOPE, tape=TAPE, root=root))
            h, tape, crest, hollow = (np.where(mask, new, old) for new, old in zip(out, (h, tape, crest, hollow)))
    if laid.any():                                                   # a cross: the ribs of the wing beneath it
        d, bay = al.to_stations(z, al.mirrored(COMB + (8.70, 9.116)))
        out = stepped(al.cloth(d, bay, x, np.ones(x.shape, np.float32), SLOPE * bay, tape=TAPE))
        h, tape, crest, hollow = (np.where(laid, new, old) for new, old in zip(out, (h, tape, crest, hollow)))
    cloth = b.inside
    grimy = np.where(lower & under, 0.4 * band(np.abs(z) - ENGINES, 0.6, 0.5), 0.0).astype(np.float32)
    K = dict(ply=none, metal=none, plain=none, fabric=cloth, under=under, upright=none, joint=zero, pins=zero,
             studs=zero, edges=zero, tape=tape, hollow=hollow, crest=crest, gap=zero, handled=zero, grimy=grimy,
             tone=zero)
    return finished(b, fl, K, h, spec, none)


def tail(b, fl, spec):
    x, y, z = b.P[..., 0], b.P[..., 1], b.P[..., 2]
    zero = np.zeros(x.shape, np.float32)
    none = zero > 1
    plane, elevator, upright, under = (none.copy() for _ in range(4))
    h, tape, crest, hollow = (zero.copy() for _ in range(4))
    for m, great, n, part in pieces(b, LEAST['tail']):
        if not great:
            continue
        if abs(n[1]) > 0.7:
            (elevator if part == ELEVATOR else plane)[m] = True
            if n[1] < 0:
                under |= m
        elif abs(n[2]) > 0.7:                                        # the rudder or the fin: its ribs as lines
            upright |= m
            edge = al.rim(m, b)
            d, bay = al.to_stations(y, ACROSS[part])
            out = stepped(al.cloth(d, bay, x, smoothstep(0.0, 0.07, edge), SLOPE * bay / 4, tape=TAPE))
            hem = band(edge - 0.018, 0.009, 0.005)
            out = (out[0] + 0.0006 * hem, np.maximum(0.6 * out[1], 0.7 * hem)) + out[2:]
            h, tape, crest, hollow = (np.where(m, new, old) for new, old in zip(out, (h, tape, crest, hollow)))
    for mask, stations, root in ((plane, PLANE, 0.0), (elevator, ELEVATORS, ELEVATOR_ROOT)):
        if mask.any():
            out = stepped(al.ribbed(b, mask, stations, SLOPE, tape=TAPE, root=root))
            h, tape, crest, hollow = (np.where(mask, new, old) for new, old in zip(out, (h, tape, crest, hollow)))
    K = dict(ply=none, metal=none, plain=none, fabric=b.inside, under=under, upright=upright, joint=zero, pins=zero,
             studs=zero, edges=zero, tape=tape, hollow=hollow, crest=crest, gap=zero, handled=zero, grimy=zero,
             tone=zero)
    return finished(b, fl, K, h, spec, none)


def fuselage(b, fl, spec):
    x, y, z = b.P[..., 0], b.P[..., 1], b.P[..., 2]
    zero = np.zeros(x.shape, np.float32)
    none = zero > 1
    side, belly = none.copy(), none.copy()
    for m, great, n, part in pieces(b, LEAST['fuselage']):
        if great and abs(n[2]) > 0.5:
            side |= m
        if great and n[1] < -0.5:
            belly |= m
    ply = b.inside & (x > NOSE)
    joint = band(al.to_stations(x, JOINTS)[0], 0.004, 0.004)
    joint = np.maximum(joint, band(al.to_stations(y, LONGS)[0], 0.004, 0.004) * side) * ply
    h = -0.0006 * joint
    grimy = np.where(belly, 0.3, 0.0).astype(np.float32)
    # the paint has the joints: they are not drawn again in the colour
    K = dict(ply=none, metal=ply, plain=none, fabric=b.inside & ~ply, under=belly, upright=side, joint=joint,
             pins=zero, studs=zero, edges=zero, tape=zero, hollow=zero, crest=zero, gap=zero, handled=zero,
             grimy=grimy, tone=zero, joints_drawn=np.ones(x.shape, np.float32))
    return finished(b, fl, K, h, spec, ply)


def finished(b, fl, K, h, spec, sharp):
    gloss, refl, shade = al.finish(b, fl, K, (1 + spec) ** 4)
    (sx, sy), refl, alpha, shade = al.maps(b, h, gloss, refl, shade, spec, sharp=sharp)
    return tuple(a.astype(np.float32) for a in (sx, sy, refl, alpha, shade))


def main():
    directory = sys.argv[1] if len(sys.argv) > 1 else DIRECTORY
    fl = al.fields()
    stamp_path = os.path.join(directory, 'relief.json')
    stamp = json.load(open(stamp_path)) if os.path.exists(stamp_path) else {}
    for name, draw in (('wings', wings), ('tail', tail), ('fuselage', fuselage)):
        spec = specularity(directory, name)
        whole = ab.bake(directory, FILES, (name, ), SIZES[name])
        cuts = al.bands_of(whole.inside)
        done = [draw(al.rows_of(whole, r0, r1), fl, spec) for r0, r1 in zip(cuts, cuts[1:])]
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
    with open(stamp_path, 'w') as f:
        json.dump(stamp, f, indent=1, sort_keys=True)
        f.write('\n')


if __name__ == '__main__':
    main()
