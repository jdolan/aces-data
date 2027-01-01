"""The Caproni Ca.3 as a built thing: the normal and specular maps of its two skins of 4096, `wings` (both wings with
their four ailerons) and `hull` (the nacelle, the booms, the tailplane and elevator, the three rudders and the wheels'
covers), drawn from where each texel lies on the aircraft, for the default and for the livery `vigna`.

    python3 -I -B scripts/aces/aircraft/caproni-ca3/relief.py [directory]

It runs last in rebuild.sh, on acskinbake.py with the Albatros's tools (../albatros.py), in bands of rows cut where
a sheet is empty (albatros.bands_of), as the Gotha's does. What it draws, and from what (photographs of the two that
are left, the Ca.36 at Dayton and the one at Vigna di Valle, looked at only: photos/caproni-ca3):

- wings and ailerons, tailplane and elevator: ribs fore and aft, 0.38 m apart on the wings and 0.30 m on the tail,
  out from the middle, where paint.py draws them showing through the clear dope, so that the relief and the colour
  agree; one comb above and below, at the fighters' sag and tape (STEP). The Gotha's took 1.4 times that, to read
  over its lozenge: on this plain pale linen 1.4 reads as slats from above and behind, in the sun. Dayton's outer
  bays hold eight or nine ribs in some three metres, which is that pitch. The spars lie under the cloth and are in
  the colour alone.
- the hinges of the four ailerons and of the elevator are open: a groove where the moving part meets the fixed one
  in the picture, and the cloth taut either side.
- the rudders: painted cloth on a tube frame, taut and flat in its hem. All three turn whole: no hinge line.
- the booms: cloth over a wire-braced wooden girder, flat sides. Dayton's show the girder's uprights faintly through
  the cloth, and Vigna's show seams there: a frame each 0.55 m, where paint.py draws them, the same stations on all
  four faces so that they meet, under a tape, with a fifth of a wing's sag between them (BOOM).
- the nacelle: plywood, varnished in the default and painted in `vigna`, flat between butt joints at the four
  stations where paint.py draws them on the sides, here on the underside too, so that they meet. No tacks: Dayton's
  are 6 mm heads each 4 cm, two texels, and under varnish a pin that steep shows the game's blocks (albatros.py).
- the wheels' covers: dull cloth, plain.

Each skin is shaded once, lightly: a stamp (relief.json) says that it is done, and a second run changes nothing. The
ribs' lines in the colour are paint.py's, darker through the dope, and are left as they are: the cloth's shade is of
its hinges and its grime alone. The maps are made for
`roughness 1`. The two liveries' relief is one: `vigna` wears the default's normal maps and the wings' specular map,
and has a specular map of its own for its painted nacelle.
"""
import json, os, sys
import numpy as np
from scipy import ndimage

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path[:0] = [os.path.join(HERE, '..', '..'), os.path.join(HERE, '..')]
import acskinbake as ab
from acskinbake import band, smoothstep
import albatros as al

ROOT = os.path.normpath(os.path.join(HERE, '..', '..', '..', '..'))
DIRECTORY = os.path.join(ROOT, 'target', 'aces', 'models', 'aircraft', 'caproni-ca3')
FILES = ['caproni-ca3.obj', 'tail.obj', 'elevator.obj', 'rudder.obj', 'rudder-2.obj', 'rudder-3.obj',
         'wing-left.obj', 'wing-right.obj', 'aileron-left.obj', 'aileron-right.obj', 'aileron-left-2.obj',
         'aileron-right-2.obj', 'wheels-left.obj', 'wheels-right.obj', 'wheels-2.obj']
BODY, TAIL, ELEVATOR, RUDDERS = 0, 1, 2, (3, 4, 5)
WINGS, AILERONS, WHEELS = (6, 7), (8, 9, 10, 11), (12, 13, 14)
SIZE = 4096                             # the skins' own: 3 mm a texel on the wings, 2.5 mm on the hull
SPECULARITY = 3.25                      # as the materials had: (1 + 3.25)^4 = 326
LEAST = 6000                            # a piece of fewer texels is a scrap: plain
LIVERIES = ('', '-vigna')

# In the model's metres: x forward, y up, z toward the left wing.
RIBS = tuple(0.38 * k for k in range(30)) + (11.36, )       # out from the middle; the last is the tip
TAILPLANE = tuple(0.30 * k for k in range(14)) + (3.98, )
STEP = 1.0                              # the sag and the tape, against the fighters'
SLOPE = 0.0139 * STEP                   # a bay's sag over its width
TAPE = 0.030
HINGE = 0.004                           # an open hinge's groove, as deep
LEVEL = 0.5                             # the upper wing is above this, the lower below
FRAMES = tuple(0.55 * k for k in range(-9, 7))              # the booms' uprights
BOOM = 0.2                              # a boom's sag between two frames, of a wing's
JOINTS = (0.75, 1.75, 2.75, 3.75)       # the nacelle's butt joints
JOINT_SHADE = 0.15                      # a joint, in the colour, where paint.py has drawn none
ENGINES = 2.1                           # the tractors' engines are this far out
DULL = 10.0                             # the wheel covers' exponent


def classes(b):
    """The sheet's pieces, by what each is part of and which way it faces."""
    none = np.zeros(b.inside.shape, bool)
    C = {name: none.copy() for name in ('upper', 'lower', 'level', 'rudder', 'nacelle', 'boom', 'cover', 'plain',
                                        'under', 'upright')}
    y = b.P[..., 1]
    labels, count = ndimage.label(b.inside)
    for i, box in enumerate(ndimage.find_objects(labels), 1):
        m = np.zeros_like(none)
        m[box] = labels[box] == i
        parts = set(np.unique(b.part[m]).tolist())
        most = int(np.bincount(b.part[m]).argmax())                  # a few texels of a neighbour's lie in some pieces
        n = b.N[m].mean(0)
        wings = b.materials[0].endswith('wings')
        if int(m.sum()) < LEAST:
            name = 'plain'
        elif wings:
            name = 'upper' if np.median(y[m]) > LEVEL else 'lower'
        elif most in WHEELS:
            name = 'cover'
        elif most in RUDDERS:
            name = 'rudder'
        elif ELEVATOR in parts:
            name = 'level'
        elif most == BODY:
            name = 'nacelle'
        else:
            name = 'boom' if abs(n[0]) < 0.4 else 'plain'                # a boom's end is a panel
        C[name] |= m
        if n[1] < -0.5:
            C['under'] |= m
        if abs(n[1]) < 0.5:
            C['upright'] |= m
    return C


def rows(b, fl):
    """The slopes, the reflectance, each livery's gloss as an alpha, the colour's shade and the texels under a sharp
    finish, of one band."""
    x, y, z = b.P[..., 0], b.P[..., 1], b.P[..., 2]
    zero = np.zeros(x.shape, np.float32)
    C = classes(b)
    print('%s: ' % b.materials[0] + ', '.join('%s %d' % (name, C[name].sum()) for name in C if C[name].any()))
    upper, lower, level = C['upper'], C['lower'], C['level']
    rudder, nacelle, boom = C['rudder'], C['nacelle'], C['boom']

    # ---- the hinges: where each moving part meets the fixed one in the picture
    aileron = (upper | lower) & np.isin(b.part, AILERONS)
    elevator = level & (b.part == ELEVATOR)
    far, taut = np.full(x.shape, 1e9, np.float32), np.ones(x.shape, np.float32)
    for moving, fixed in ((aileron & upper, upper & ~aileron), (aileron & lower, lower & ~aileron),
                          (elevator, level & ~elevator)):
        f, t = al.seam(moving, fixed)
        far, taut = np.minimum(far, f), taut * t
    hinged = upper | lower | level

    # ---- the cloth of the wings and the tail
    h, tape, crest, hollow = (zero.copy() for _ in range(4))
    for mask, stations in ((upper, RIBS), (lower, RIBS), (level, TAILPLANE)):
        if mask.any():
            out = al.ribbed(b, mask, stations, SLOPE, taut=taut, far=far, tape=TAPE)
            out = (out[0] + (STEP - 1) * 0.0016 * out[1], STEP * out[1]) + out[2:]     # the tape, a step thicker
            h, tape, crest, hollow = (np.where(mask, new, old) for new, old in zip(out, (h, tape, crest, hollow)))
    # the rudders: taut, in their hem
    if rudder.any():
        hem = band(al.rim(rudder, b) - 0.020, 0.012, 0.008)
        h, tape = np.where(rudder, 0.0006 * hem, h), np.where(rudder, 0.7 * hem, tape)
    # the booms: a frame under a tape each 0.55 m, and the cloth taut between the longerons at the corners
    if boom.any():
        d, bay = al.to_stations(x, FRAMES)
        amount = smoothstep(0.0, 0.08, al.rim(boom, b))
        t = d / (bay / 2)
        t = np.sqrt(t * t + 0.18 ** 2) - 0.18                        # the cloth turns over the upright, not an edge
        sag = (1 - (1 - np.clip(t, 0, 1)) ** 2) * amount
        on = band(d, TAPE / 2, 0.007) * amount
        deep = al.CLOTH * BOOM * SLOPE * bay
        h = np.where(boom, -deep * sag + 0.0008 * on, h)
        tape, hollow = np.where(boom, 0.5 * on, tape), np.where(boom, BOOM * sag, hollow)

    # ---- the nacelle's plywood: a joint across at each station
    joint = band(al.to_stations(x, JOINTS)[0], 0.005, 0.005) * nacelle * (x < JOINTS[-1] + 0.1) * (np.abs(b.N[..., 0]) < 0.5)
    h = np.where(nacelle, -0.0006 * joint, h)
    tone = np.where(nacelle, np.sin(7.0 * np.searchsorted(JOINTS, x) + 2.0 * (z > 0) + 4.0 * C['under']), 0.0)

    gap = np.clip(1.7 - far, 0, 1) * hinged
    cloth = upper | lower | level | rudder | boom | C['cover']
    # the underside of the nacelle, of the booms and of the lower wing behind the tractors' engines: oil and dust
    grimy = np.where((nacelle | boom) & C['under'], 0.4, 0.0) \
        + np.where(lower & C['under'], 0.4 * band(np.abs(z) - ENGINES, 0.7, 0.6), 0.0)
    K = dict(ply=nacelle, metal=zero > 1, plain=C['plain'], fabric=cloth, under=C['under'], upright=C['upright'],
             joint=joint, pins=zero, studs=zero, edges=zero, tape=tape, hollow=hollow, crest=crest, gap=gap,
             handled=zero, grimy=grimy.astype(np.float32), tone=tone.astype(np.float32), joint_shade=JOINT_SHADE,
             joints_drawn=(nacelle & C['upright']).astype(np.float32))
    limit = (1 + SPECULARITY) ** 4
    gloss, refl, shade = al.finish(b, fl, K, limit)
    # paint.py has the ribs' lines, darker through the clear dope: over them a paler tape and a darker hollow would
    # draw a second comb, and in the sun the bays read as slats. The cloth's shade is of its hinges and its grime
    if cloth.any():
        shade = al.finish(b, fl, dict(K, tape=zero, hollow=zero, crest=zero), limit)[2]
    gloss = np.where(C['cover'], DULL, gloss)
    sharp = nacelle | C['plain']
    (sx, sy), refl, alpha, shade = al.maps(b, h, gloss, refl, shade, SPECULARITY, sharp=sharp)
    # `vigna`: its nacelle is painted, a satin coat, one gloss a panel as the varnish is
    painted = np.clip(np.where(nacelle, gloss * al.ENAMEL / al.VARNISH, gloss), 4.0, limit)
    vigna = ab.pad(np.where(b.inside, ab.gloss_alpha(painted, SPECULARITY), 0.4), b.inside)
    # the hinges' grooves, from the distance to their lines, smooth
    gy, gx = np.gradient(-HINGE * np.exp(-(far / 2.0) ** 2))
    su, sv = np.where(b.inside, b.su, 1.0), np.where(b.inside, b.sv, 1.0)
    sx, sy = sx + np.where(hinged, gx / su, 0.0), sy + np.where(hinged, gy / sv, 0.0)
    return tuple(a.astype(np.float32) for a in (sx, sy, refl, alpha, vigna, shade)) + (sharp, )


MAT = """{
	diffusemap aircraft/caproni-ca3/%s%s
	roughness 1
	specularity %g
	normalmap aircraft/caproni-ca3/%s_norm
	specularmap aircraft/caproni-ca3/%s%s_spec
}
"""


def main():
    directory = sys.argv[1] if len(sys.argv) > 1 else DIRECTORY
    fl = al.fields()
    stamp_path = os.path.join(directory, 'relief.json')
    stamp = json.load(open(stamp_path)) if os.path.exists(stamp_path) else {}
    path = lambda name: os.path.join(directory, name)
    for name in ('wings', 'hull'):
        whole = ab.bake(directory, FILES, (name, ), SIZE)
        cuts = al.bands_of(whole.inside)
        done = [rows(al.rows_of(whole, r0, r1), fl) for r0, r1 in zip(cuts, cuts[1:])]
        sx, sy, refl, alpha, vigna, shade, sharp = (np.concatenate(a) for a in zip(*done))
        del whole, done
        # paint.py writes each livery its own maps, as JPEGs: the relief is one, and a sharp finish's is a PNG
        for old in [name + '_norm.jpg'] + [name + '-vigna' + end for end in ('_norm.jpg', '_norm.png', '_spec.png')]:
            if os.path.exists(path(old)):
                os.remove(path(old))
        al.save_normals(sx, sy, path(name + '_norm.png'), sharp=sharp)
        al.save_specular(refl, alpha, path(name + '_spec.png'))
        own = name == 'hull'                                         # the painted nacelle's gloss
        if own:
            al.save_specular(refl, vigna, path(name + '-vigna_spec.png'))
        for livery in LIVERIES:
            al.shaded(directory, stamp, name + livery, shade)
            with open(path(name + livery + '.mat'), 'w') as f:
                f.write(MAT % (name, livery, SPECULARITY, name, name, livery if own else ''))
        del sx, sy, refl, alpha, vigna, shade, sharp
    with open(stamp_path, 'w') as f:
        json.dump(stamp, f, indent=1, sort_keys=True)
        f.write('\n')


if __name__ == '__main__':
    main()
