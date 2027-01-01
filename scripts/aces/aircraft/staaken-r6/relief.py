"""The Zeppelin-Staaken R.VI as a built thing: the normal and specular maps of its three skins, `wings`, `tail` and
`fuselage` (the fuselage and the engine nacelles), drawn from where each texel lies on the aircraft.

    python3 -I -B scripts/aces/aircraft/staaken-r6/relief.py [directory]

It runs last in convert.sh, on acskinbake.py with the Albatros's tools (../albatros.py), the sheets of 4096 in bands
of rows cut where they are empty (albatros.bands_of). No R.VI survives; what is drawn rests on this:

- the ribs are 0.45 m apart from 0.225 m either side of the middle, on both wings and the tailplanes: the pitch
  that the skin's recipe (surfaces/staaken-r6.py) gave it, and the model's; no drawing with ribs was to hand. Period
  photographs (r27-16, the lower wing from beneath; r25-16, the tail; looked at only) show the cloth smooth under
  its polygons, ribs hardly to be seen: the sag is SAG of the fighters', with a tape over each rib. The rudders' and
  fins' ribs are lines, a quarter as deep; their stations are assumed (ACROSS).
- ailerons, elevators and rudders are pieces of their own on the sheets, so each hinge is an edge of the model.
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
WINGS = (6, 7)
SIZES = {'wings': 4096, 'tail': 2048, 'fuselage': 4096}     # each skin's own: 10.4, 7.5 and 5.4 mm a texel
GREAT = {'wings': 100000, 'tail': 40000, 'fuselage': 90000}     # a piece of so many texels is a whole surface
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
NACELLE = 3.0                           # the nacelles stand further out than this
JOINTS = (2.05, 2.25, 2.85, 3.65, 3.75, 3.95, 4.45, 4.85, 5.05, 5.25, 6.05, 6.5, 6.85)     # round each, in the paint


def specularity(directory, name):
    text = open(os.path.join(directory, name + '.mat')).read()
    return float(re.search(r'^\s*specularity\s+(\S+)', text, re.M).group(1))


def pieces(b, least=LEAST):
    """Each piece of a sheet of at least so many texels: its texels, how many, and its mean normal."""
    labels, count = ndimage.label(b.inside)
    sizes = np.bincount(labels.ravel())
    for i, box in enumerate(ndimage.find_objects(labels), 1):
        if sizes[i] >= least:
            m = np.zeros(b.inside.shape, bool)
            m[box] = labels[box] == i
            yield m, int(sizes[i]), b.N[m].mean(0)


def stepped(out):
    """A tape a step thicker and paler than the fighters'."""
    return (out[0] + (STEP - 1) * 0.0016 * out[1], STEP * out[1]) + tuple(out[2:4])


def flying(b, fl, spec, great, planes):
    """A sheet of wings or of the tail: `planes` gives a great level piece's stations and root."""
    x, y, z = b.P[..., 0], b.P[..., 1], b.P[..., 2]
    zero = np.zeros(x.shape, np.float32)
    none = zero > 1
    laid, upright, under = (none.copy() for _ in range(3))
    h, tape, crest, hollow = (zero.copy() for _ in range(4))
    for m, size, n in pieces(b):
        if abs(n[1]) > 0.7:
            if n[1] < 0:
                under |= m
            if size < great:
                laid |= m                                            # an aileron's or an elevator's strip, a small piece
                continue
            stations, root = planes(m, y)
            out = stepped(al.ribbed(b, m, stations, SLOPE, tape=TAPE, root=root))
            h, tape, crest, hollow = (np.where(m, new, old) for new, old in zip(out, (h, tape, crest, hollow)))
        elif abs(n[2]) > 0.7:
            upright |= m
    if laid.any():                                                   # the ribs of the surface that it is part of
        edge = al.rim(laid, b)
        d, bay = al.to_stations(z, al.mirrored(UPPER))
        out = stepped(al.cloth(d, bay, x, smoothstep(0.0, 0.06, edge), SLOPE * bay, tape=TAPE))
        h, tape, crest, hollow = (np.where(laid, new, old) for new, old in zip(out, (h, tape, crest, hollow)))
    if upright.any():                                                # the rudders and the fins: their ribs as lines
        edge = al.rim(upright, b)
        d, bay = al.to_stations(y, ACROSS)
        out = stepped(al.cloth(d, bay, x, smoothstep(0.0, 0.07, edge), SLOPE * bay / 4, tape=TAPE))
        hem = band(edge - 0.018, 0.009, 0.005)
        out = (out[0] + 0.0006 * hem, np.maximum(0.6 * out[1], 0.7 * hem)) + out[2:]
        h, tape, crest, hollow = (np.where(upright, new, old) for new, old in zip(out, (h, tape, crest, hollow)))
    K = dict(ply=none, metal=none, plain=none, fabric=b.inside, under=under, upright=upright, joint=zero, pins=zero,
             studs=zero, edges=zero, tape=tape, hollow=hollow, crest=crest, gap=zero, handled=zero, grimy=zero,
             tone=zero)
    return finished(b, fl, K, h, spec, none)


def wings(b, fl, spec):
    return flying(b, fl, spec, GREAT['wings'],
                  lambda m, y: (UPPER, 0.0) if np.median(y[m]) > LEVEL else (LOWER, LOWER_ROOT))


def tail(b, fl, spec):
    return flying(b, fl, spec, GREAT['tail'], lambda m, y: (TAILPLANE, 0.0))


def fuselage(b, fl, spec):
    x, y, z = b.P[..., 0], b.P[..., 1], b.P[..., 2]
    zero = np.zeros(x.shape, np.float32)
    none = zero > 1
    girder, side, belly, nacelle = (none.copy() for _ in range(4))
    rail = np.full(x.shape, 9.0, np.float32)
    for m, size, n in pieces(b):
        out = float(np.median(np.abs(z[m]))) > NACELLE
        if out:
            nacelle |= m
        elif size >= GREAT['fuselage'] and (abs(n[1]) > 0.7 or abs(n[2]) > 0.7):
            girder |= m
            rail = np.where(m, np.abs(al.rim(m, b) - LONGERON), rail)
        if abs(n[2]) > 0.7:
            side |= m
        if n[1] < -0.7:
            belly |= m
    linen = girder & (x < NOSE)
    hard = nacelle | (b.inside & ~linen & ~nacelle & (x > NOSE))
    # the nacelles' sheets: a fine groove at each joint round them
    joint = band(al.to_stations(x, JOINTS)[0], 0.004, 0.004) * nacelle
    h = -0.0006 * joint
    # the cloth over the uprights and the longerons: taut at each, hanging a little between
    d, bay = al.to_stations(x, UPRIGHTS)
    t = np.clip(d / (bay / 2), 0, 1)
    sag = (1 - (1 - t) ** 2) * smoothstep(0.0, 0.12, rail) * linen
    depth = 0.0139 * FRAMES * bay * al.CLOTH
    stood = np.maximum(np.exp(-(d / 0.016) ** 2), np.exp(-(rail / 0.016) ** 2)) * linen
    h = h - depth * sag + 0.10 * depth * stood
    grimy = np.where(belly, 0.3, 0.0).astype(np.float32)
    K = dict(ply=none, metal=hard, plain=none, fabric=b.inside & ~hard, under=belly, upright=side, joint=joint,
             pins=zero, studs=zero, edges=zero, tape=zero, hollow=sag.astype(np.float32), crest=zero, gap=zero,
             handled=zero, grimy=grimy, tone=zero, joints_drawn=np.ones(x.shape, np.float32))
    return finished(b, fl, K, h, spec, hard)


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
    stack(directory)
    with open(stamp_path, 'w') as f:
        json.dump(stamp, f, indent=1, sort_keys=True)
        f.write('\n')


if __name__ == '__main__':
    main()
