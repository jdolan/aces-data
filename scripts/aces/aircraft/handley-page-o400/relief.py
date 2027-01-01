"""The Handley Page O/400 as a built thing: the normal and specular maps of its two skins, `wings` (both wings, the
tail, fins and rudders) and `hull` (the fuselage), drawn from where each texel lies on the aircraft.

    python3 -I -B scripts/aces/aircraft/handley-page-o400/relief.py [directory]

It runs last in polish.sh, on acskinbake.py with the Albatros's tools (../albatros.py), each sheet of 4096 in bands
of rows cut where it is empty (albatros.bands_of). Both sheets lay the left and right halves on one chart, mirrored:
all that is drawn is the same on both sides. No O/400 survives; what is drawn rests on this:

- the ribs are where wings.py paints their tapes, 0.33 m apart on the wings and 0.25 m on the tail, fins and rudders.
  That pitch is the painter's, from the model; no drawing was to hand. A period photograph (o400-mechanics.jpg, looked
  at only) shows the lower wing from beneath as smooth, its ribs hardly seen: the sag is SAG of the fighters' (NOTES.md says
  why), with a tape over each rib. The fins' and rudders' ribs are lines, a quarter as deep.
- ailerons and elevators lie in their wing's and tailplane's charts: each hinge is open, a groove, and the cloth is
  taut along it.
- fuselage: linen over a wire-braced frame. A second period photograph (o400-bomber.jpg) shows the uprights faintly
  through the cloth of the rear fuselage: the uprights stand at wartime.py's stations, 0.62 m apart, and the
  longerons along its edges, the cloth taut between them and FRAMES of a wing's sag deep; no stringers. The laced
  seam runs along the middle of the top and the underside, where the paint has it. Forward of PLY it is plywood, as
  wartime.py paints it and as the first photograph shows the nose: a hard, flat panel with one upright joint. The
  joints are the three that the paint has, each a fine groove; the colour is left as it is there.
- `exhaust` is burnt steel, not bare: it carries no metal flag, and reflects as a dull coat does (0.04), as
  fittings.py now writes it.

Each skin is shaded once, lightly: a stamp (relief.json) says which are done, and a second run changes nothing. The
roundels and the rudders' stripes keep their colours. The maps are made for `roughness 1`; each material keeps the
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
DIRECTORY = os.path.join(ROOT, 'target', 'aces', 'models', 'aircraft', 'handley-page-o400')
FILES = ['handley-page-o400.obj', 'tail.obj', 'elevator.obj', 'elevator-2.obj', 'rudder.obj', 'rudder-2.obj',
         'wing-left.obj', 'wing-right.obj', 'aileron-left.obj', 'aileron-right.obj']
ELEVATORS, AILERONS = (2, 3), (8, 9)
SIZE = 4096                             # both skins': 3.9 and 3.4 mm a texel
LEAST = 40000                           # a smaller piece is an edge or a scrap: plain cloth

# In the model's metres: x forward, y up, z toward the left wing. Ribs out from the middle; the last is the tip.
UPPER = tuple(round(0.33 * k, 3) for k in range(46)) + (14.94, )
LOWER, LOWER_ROOT = tuple(round(0.05 + 0.33 * k, 3) for k in range(32)) + (10.55, ), 0.71
TAILPLANE = tuple(0.25 * k for k in range(12)) + (2.96, )
ACROSS = tuple(0.25 * k for k in range(-8, 13))     # up the fins and the rudders
STEP = 1.4                              # the tape, against the fighters': the Gotha's
SAG = 0.65                              # the sag, against the fighters': see NOTES.md
SLOPE = 0.0139 * SAG                    # a bay's sag over its width
TAPE = 0.020                            # as wide as the paint has them
HINGE = 0.004                           # an open hinge's groove, as deep, 2 texels wide
LEVEL = 0.5                             # the upper wing is above this, the lower below
PLY = 5.87                              # the fuselage is plywood ahead of this (wartime.py's), and linen behind
JOINTS = (5.87, 7.64, 8.36)             # the plywood's joints, round the fuselage, where the paint has them
UPRIGHTS = tuple(round(-8.84 + 0.62 * k, 2) for k in range(24)) + (PLY, )      # the frames under the linen
FRAMES = 0.15                           # the linen's sag between them, against a fighter's wing's
# the fuselage's upper and lower edges from abeam, by station, and its half width from above (wartime.py's)
TOP = ((-9.6, 0.37), (-8.84, 0.38), (2.01, 0.40), (4.59, 0.41), (5.87, 0.37))
BOTTOM = ((-9.6, -0.09), (-8.84, -0.12), (2.01, -1.64), (4.59, -1.68), (5.87, -1.61))
HALF = ((-9.6, 0.5), (-8.84, 0.54), (2.01, 0.65), (4.59, 0.71), (5.87, 0.70))
LONGERON = 0.045                        # a longeron lies this far in from the edge
LACED = (1.5, PLY)                      # the laced seam along the middle: as far forward on the top, and underneath
DULL = 56 / 255.0                       # a reflectance of 0.04, as the specular map stores it
ENGINES = 2.4                           # the engines stand this far out


def specularity(directory, name):
    text = open(os.path.join(directory, name + '.mat')).read()
    return float(re.search(r'^\s*specularity\s+(\S+)', text, re.M).group(1))


def pieces(b):
    """Each great piece of a sheet: its texels, its mean normal, the same of the normals' sizes (a mirrored chart's
    normals cancel), and whether it is of the tail."""
    labels, count = ndimage.label(b.inside)
    for i, box in enumerate(ndimage.find_objects(labels), 1):
        m = np.zeros(b.inside.shape, bool)
        m[box] = labels[box] == i
        if int(m.sum()) >= LEAST:
            yield m, b.N[m].mean(0), np.abs(b.N[m]).mean(0), float(np.median(b.P[..., 0][m])) < 0


def stepped(out):
    """A tape a step thicker and paler than the fighters'."""
    return (out[0] + (STEP - 1) * 0.0016 * out[1], STEP * out[1]) + tuple(out[2:4])


def wings(b, fl, spec):
    x, y, z = b.P[..., 0], b.P[..., 1], b.P[..., 2]
    zero = np.zeros(x.shape, np.float32)
    none = zero > 1
    upper, lower, level, upright, under = (none.copy() for _ in range(5))
    for m, n, a, aft in pieces(b):
        if a[1] > 0.7:
            (level if aft else upper if np.median(y[m]) > LEVEL else lower)[m] = True
            if n[1] < 0:
                under |= m
        elif a[2] > 0.7:
            upright |= m

    # the hinges: where each moving part meets the fixed one in the picture
    aileron, elevator = np.isin(b.part, AILERONS), np.isin(b.part, ELEVATORS)
    far, taut = np.full(x.shape, 1e9, np.float32), np.ones(x.shape, np.float32)
    for moving, fixed in ((aileron & upper, upper & ~aileron), (aileron & lower, lower & ~aileron),
                          (elevator & level, level & ~elevator)):
        f, t = al.seam(moving, fixed)
        far, taut = np.minimum(far, f), taut * t
    hinged = upper | lower | level

    h, tape, crest, hollow = (zero.copy() for _ in range(4))
    for mask, stations, root in ((upper, UPPER, 0.0), (lower, LOWER, LOWER_ROOT), (level, TAILPLANE, 0.0)):
        if mask.any():
            out = stepped(al.ribbed(b, mask, stations, SLOPE, taut=taut, far=far, tape=TAPE, root=root))
            h, tape, crest, hollow = (np.where(mask, new, old) for new, old in zip(out, (h, tape, crest, hollow)))
    if upright.any():                                                # the fins and the rudders: their ribs as lines
        edge = al.rim(upright, b)
        d, bay = al.to_stations(y, ACROSS)
        out = stepped(al.cloth(d, bay, x, smoothstep(0.0, 0.07, edge), SLOPE * bay / 4, tape=TAPE))
        hem = band(edge - 0.018, 0.009, 0.005)
        out = (out[0] + 0.0006 * hem, np.maximum(0.6 * out[1], 0.7 * hem)) + out[2:]
        h, tape, crest, hollow = (np.where(upright, new, old) for new, old in zip(out, (h, tape, crest, hollow)))

    gap = np.clip(1.7 - far, 0, 1) * hinged
    grimy = np.where(lower & under, 0.4 * band(np.abs(z) - ENGINES, 0.7, 0.6), 0.0).astype(np.float32)
    K = dict(ply=none, metal=none, plain=none, fabric=b.inside, under=under, upright=upright, joint=zero, pins=zero,
             studs=zero, edges=zero, tape=tape, hollow=hollow, crest=crest, gap=gap, handled=zero, grimy=grimy,
             tone=zero)
    sx, sy, refl, alpha, shade = finished(b, fl, K, h, spec, none)
    # the hinges' grooves, from the distance to their lines, smooth
    gy, gx = np.gradient(-HINGE * np.exp(-(far / 2.0) ** 2))
    su, sv = np.where(b.inside, b.su, 1.0), np.where(b.inside, b.sv, 1.0)
    sx, sy = sx + np.where(hinged, gx / su, 0.0), sy + np.where(hinged, gy / sv, 0.0)
    return tuple(a.astype(np.float32) for a in (sx, sy, refl, alpha, shade))


def hull(b, fl, spec):
    x, y, z = b.P[..., 0], b.P[..., 1], b.P[..., 2]
    zero = np.zeros(x.shape, np.float32)
    none = zero > 1
    side, top, belly, across = (none.copy() for _ in range(4))
    for m, n, a, aft in pieces(b):
        if a[2] > 0.7:
            side |= m
        elif a[1] > 0.7:
            (top if n[1] > 0 else belly)[m] = True
        else:
            across |= m                                              # the faces that stand across it: painted plywood
    ply = b.inside & ((x > PLY) | across)
    joint = band(al.to_stations(x, JOINTS)[0], 0.004, 0.004) * (side | top | belly)
    lace = band(z, 0.004, 0.004) * ((top & (x < LACED[0])) | (belly & (x < LACED[1])))
    h = -0.0006 * joint - 0.0005 * lace

    # the linen over the uprights and the longerons: taut at each, hanging a little between
    linen = (side | top | belly) & (x < PLY)
    along = lambda table: np.interp(x, [s for s, _ in table], [v for _, v in table])
    rail = np.where(side, np.minimum(np.abs(y - (along(TOP) - LONGERON)), np.abs(y - (along(BOTTOM) + LONGERON))),
                    np.abs(np.abs(z) - (along(HALF) - LONGERON)))
    d, bay = al.to_stations(x, UPRIGHTS)
    t = np.clip(d / (bay / 2), 0, 1)
    sag = (1 - (1 - t) ** 2) * smoothstep(0.0, 0.12, rail) * linen
    depth = 0.0139 * FRAMES * bay * al.CLOTH
    stood = np.maximum(np.exp(-(d / 0.016) ** 2), np.exp(-(rail / 0.016) ** 2)) * linen
    h = h - depth * sag + 0.10 * depth * stood
    sag = sag.astype(np.float32)
    grimy = np.where(belly, 0.3, 0.0).astype(np.float32)
    # the paint has the joints and the lacing: they are not drawn again in the colour
    K = dict(ply=none, metal=ply, plain=none, fabric=b.inside & ~ply, under=belly, upright=side, joint=joint,
             pins=zero, studs=zero, edges=zero, tape=zero, hollow=sag, crest=zero, gap=zero, handled=zero,
             grimy=grimy, tone=zero, joints_drawn=np.ones(x.shape, np.float32))
    return finished(b, fl, K, h, spec, ply)


def finished(b, fl, K, h, spec, sharp):
    gloss, refl, shade = al.finish(b, fl, K, (1 + spec) ** 4)
    (sx, sy), refl, alpha, shade = al.maps(b, h, gloss, refl, shade, spec, sharp=sharp)
    return tuple(a.astype(np.float32) for a in (sx, sy, refl, alpha, shade))


def exhaust(directory):
    """The exhaust pipes are burnt steel, not bare: no flag, and a dull coat's reflectance in place of a metal's."""
    path = os.path.join(directory, 'exhaust.mat')
    text = open(path).read()
    if 'surface "metal"' in text:
        with open(path, 'w') as f:
            f.write(''.join(line for line in text.splitlines(True) if 'surface "metal"' not in line))
        print('exhaust: burnt steel, no longer flagged metal')
    path = os.path.join(directory, 'exhaust_spec.png')
    rgba = np.asarray(Image.open(path).convert('RGBA')).astype(np.float32) / 255.0
    if abs(float(np.median(rgba[..., :3])) - DULL) > 0.01:
        rgba[..., :3] *= DULL / float(np.median(rgba[..., :3]))
        Image.fromarray(np.clip(np.round(rgba * 255), 0, 255).astype(np.uint8), 'RGBA').save(path, optimize=True)
        print('exhaust: reflects as a dull coat does')


def main():
    directory = sys.argv[1] if len(sys.argv) > 1 else DIRECTORY
    fl = al.fields()
    stamp_path = os.path.join(directory, 'relief.json')
    stamp = json.load(open(stamp_path)) if os.path.exists(stamp_path) else {}
    for name, draw in (('wings', wings), ('hull', hull)):
        spec = specularity(directory, name)
        whole = ab.bake(directory, FILES, (name, ), SIZE)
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
    exhaust(directory)
    with open(stamp_path, 'w') as f:
        json.dump(stamp, f, indent=1, sort_keys=True)
        f.write('\n')


if __name__ == '__main__':
    main()
