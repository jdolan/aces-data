"""The Gotha G.V as a built thing: the normal and specular maps of its skin, `texture` (fuselage, both wings with
their four ailerons, the tail, the nacelles' shells, the wheels and the airscrews, on one sheet of 4096), drawn from
where each texel lies on the aircraft.

    python3 -I -B scripts/aces/aircraft/gotha-g5/relief.py [directory]

It runs last in rebuild.sh, on acskinbake.py with the Albatros's tools (../albatros.py), in bands of rows cut where
the sheet is empty (albatros.bands_of): 4 GB at the most. What it draws, and from what:

- wings, ailerons, tailplane and elevator: ribs fore and aft, 0.35 m apart on the wings and 0.25 m on the tail, from
  the middle, one comb above and below, at 1.4 times the fighters' sag and tape (STEP): over the lozenge the
  fighters' measure read softer from above than the ridges that it replaced. Neither the model's trailing edge nor the paint says where they are (the
  edge's steps are the picture's texels, 8 mm each, on a swept edge), so they stay where acsurfaces had them, which is
  about what the survivors of its kind show. On the one twin-engined German bomber left, the AEG G.IV at Ottawa, the
  ribs are fine lines that hardly stand (looked at, nothing copied): the sag is SLOPE of a bay, with a tape over
  each rib.
- the hinges of the four ailerons and of the elevator are open: a groove where the moving part meets the fixed one
  in the picture, and the cloth taut either side.
- rudder and fin: plain taut cloth. The rudder's ribs read as bars beside the plain fin (NOTES.md), and have none.
- fuselage: painted plywood all over, as the G.IV's and the G.V's were (the G.III's was cloth in part), with a butt
  joint across at each station of JOINTS, 0.7 m apart, the same stations on the sides, the belly and the deck, so
  that they meet. The stations are set so that none lies within 0.25 m of either end of the gun tunnel in the belly
  (x -3.118 to 0.983), nor within 0.1 m of the side window's edges. The fin, which shares the sides' pieces, is
  cloth, taut and flat. No tacks: a texel is 8 mm, and a tack's head is less. No photograph shows a Gotha's joints
  (none survives): the pitch is a guess at its formers.
- the nacelles' shells: painted panels, smooth.
- the airscrews: varnish. The wheels: dull. Flat, both.

The skin is shaded once, lightly: a stamp (relief.json) says that it is done, and a second run changes nothing. The
lozenge and the night colours keep their colours; the painted weave is left in them (unweaving would soften the
lozenge's edges). The maps are made for `roughness 1`.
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
DIRECTORY = os.path.join(ROOT, 'target', 'aces', 'models', 'aircraft', 'gotha-g5')
FILES = ['gotha-g5.obj', 'tail.obj', 'elevator.obj', 'rudder.obj', 'wing-left.obj', 'wing-right.obj',
         'aileron-left.obj', 'aileron-right.obj', 'aileron-left-2.obj', 'aileron-right-2.obj',
         'wheels-left.obj', 'wheels-right.obj', 'propeller-left.obj', 'propeller-right.obj',
         'propeller-left-hub.obj', 'propeller-right-hub.obj']
BODY, TAIL, ELEVATOR, RUDDER = 0, 1, 2, 3
WINGS, AILERONS, WHEELS, AIRSCREWS = (4, 5), (6, 7, 8, 9), (10, 11), (12, 13, 14, 15)
SIZE = 4096                             # the skin's own: 8 mm a texel
SPECULARITY = 3.25                      # as the material had: (1 + 3.25)^4 = 326
LEAST = 6000                            # a piece of fewer texels is a scrap: plain

# In the model's metres: x forward, y up, z toward the left wing.
UPPER = tuple(0.35 * k for k in range(34)) + (11.83, )      # ribs, out from the middle; the last is the tip
LOWER = tuple(0.35 * k for k in range(2, 33)) + (11.27, )
LOWER_ROOT = 0.41
TAILPLANE = tuple(0.25 * k for k in range(9)) + (2.10, )
STEP = 1.4                              # the sag and the tape, against the fighters'
SLOPE = 0.0139 * STEP                   # a bay's sag over its width
TAPE = 0.030
HINGE = 0.004                           # an open hinge's groove, as deep, 2 texels wide
LEVEL = 0.5                             # the upper wing is above this, the lower below
PITCH = 0.7
JOINTS = tuple(round(PITCH * k - 0.05, 3) for k in range(-8, 10))   # clear of the gun tunnel's ends and the window
FIN = (-3.3, 0.51, 0.025)               # the fin: behind this x, above this y at x = 0 and so much less a metre aft
JOINT_SHADE = 0.15                      # a joint under paint, in the colour
VARNISHED, DULL = 120.0, 10.0           # the airscrews' exponent, and the wheels'


def classes(b):
    """The sheet's pieces, by what each is part of and which way it faces."""
    none = np.zeros(b.inside.shape, bool)
    C = {name: none.copy() for name in ('upper', 'lower', 'level', 'rudder', 'side', 'deck', 'belly', 'nacelle',
                                        'leading', 'wheel', 'airscrew', 'plain', 'under')}
    x, y = b.P[..., 0], b.P[..., 1]
    labels, count = ndimage.label(b.inside)
    for i, box in enumerate(ndimage.find_objects(labels), 1):
        m = np.zeros_like(none)
        m[box] = labels[box] == i
        parts = set(np.unique(b.part[m]).tolist())
        most = int(np.bincount(b.part[m]).argmax())                  # a few texels of a neighbour's lie in some pieces
        n = b.N[m].mean(0)
        a = np.abs(n)
        if int(m.sum()) < LEAST:
            name = 'plain'
        elif most in WHEELS:
            name = 'wheel'
        elif most in AIRSCREWS:
            name = 'airscrew'
        elif ELEVATOR in parts:
            name = 'level'
        elif most in WINGS + AILERONS:
            name = ('upper' if np.median(y[m]) > LEVEL else 'lower') if a[1] > 0.7 else 'leading' if a[0] > 0.7 \
                else 'nacelle'
        elif most in (BODY, TAIL):
            name = 'side' if a[2] > 0.5 else 'deck' if n[1] > 0 else 'belly'
        elif most == RUDDER:
            name = 'rudder'
        else:
            name = 'plain'
        C[name] |= m
        if name in ('upper', 'lower', 'level', 'belly') and n[1] < 0:
            C['under'] |= m
    return C


def rows(b, fl):
    """The slopes, the reflectance, the gloss's alpha and the colour's shade of one band."""
    x, y, z = b.P[..., 0], b.P[..., 1], b.P[..., 2]
    zero = np.zeros(x.shape, np.float32)
    C = classes(b)
    print('texture: ' + ', '.join('%s %d' % (name, C[name].sum()) for name in C if C[name].any()))
    upper, lower, level = C['upper'], C['lower'], C['level']
    hull = C['side'] | C['deck'] | C['belly']
    fin = C['side'] & (x < FIN[0]) & (y > FIN[1] + FIN[2] * x)
    ply = hull & ~fin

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
    for mask, stations, root in ((upper, UPPER, 0.0), (lower, LOWER, LOWER_ROOT), (level, TAILPLANE, 0.0)):
        if mask.any():
            out = al.ribbed(b, mask, stations, SLOPE, taut=taut, far=far, tape=TAPE, root=root)
            out = (out[0] + (STEP - 1) * 0.0016 * out[1], STEP * out[1]) + out[2:]     # the tape, a step thicker and paler
            h, tape, crest, hollow = (np.where(mask, new, old) for new, old in zip(out, (h, tape, crest, hollow)))
    # the rudder: taut, in its hem
    if C['rudder'].any():
        edge = al.rim(C['rudder'], b)
        hem = band(edge - 0.020, 0.012, 0.008)
        h, tape = np.where(C['rudder'], 0.0006 * hem, h), np.where(C['rudder'], 0.7 * hem, tape)

    # ---- the fuselage's plywood: a joint across at each station
    joint = band(al.to_stations(x, JOINTS)[0], 0.006, 0.006) * ply
    h = np.where(ply, -0.0006 * joint, h)

    gap = np.clip(1.7 - far, 0, 1) * hinged
    flying = upper | lower | level
    cloth = flying | C['rudder'] | C['leading'] | (hull & ~ply)
    hard = ply | C['nacelle']
    plain = C['plain'] | C['wheel'] | C['airscrew']
    # the belly, the nacelles' undersides and the lower wing behind the engines: oil and dust
    grimy = np.where(C['belly'], 0.4, 0.0) + np.where(lower & C['under'], 0.4 * band(np.abs(z) - 2.15, 0.7, 0.6), 0.0)
    grimy = grimy + np.where(C['nacelle'], 0.4 * smoothstep(0.1, -0.2, y), 0.0)
    K = dict(ply=zero > 1, metal=hard, plain=plain, fabric=cloth, under=C['under'], upright=C['side'] | C['rudder'] | C['nacelle'],
             joint=joint, pins=zero, studs=zero, edges=zero, tape=tape, hollow=hollow, crest=crest, gap=gap,
             handled=zero, grimy=grimy.astype(np.float32), tone=zero, joint_shade=JOINT_SHADE)
    gloss, refl, shade = al.finish(b, fl, K, (1 + SPECULARITY) ** 4)
    gloss = np.where(C['airscrew'], VARNISHED, np.where(C['wheel'], DULL, gloss))
    (sx, sy), refl, alpha, shade = al.maps(b, h, gloss, refl, shade, SPECULARITY, sharp=hard | plain)
    # the hinges' grooves, from the distance to their lines, smooth
    gy, gx = np.gradient(-HINGE * np.exp(-(far / 2.0) ** 2))
    su, sv = np.where(b.inside, b.su, 1.0), np.where(b.inside, b.sv, 1.0)
    sx, sy = sx + np.where(hinged, gx / su, 0.0), sy + np.where(hinged, gy / sv, 0.0)
    return tuple(a.astype(np.float32) for a in (sx, sy, refl, alpha, shade))


MAT = """{
	diffusemap aircraft/gotha-g5/texture
	roughness 1
	specularity %g
	normalmap aircraft/gotha-g5/texture_norm
	specularmap aircraft/gotha-g5/texture_spec
}
"""


def main():
    directory = sys.argv[1] if len(sys.argv) > 1 else DIRECTORY
    fl = al.fields()
    stamp_path = os.path.join(directory, 'relief.json')
    stamp = json.load(open(stamp_path)) if os.path.exists(stamp_path) else {}
    whole = ab.bake(directory, FILES, ('texture', ), SIZE)
    cuts = al.bands_of(whole.inside)
    done = [rows(al.rows_of(whole, r0, r1), fl) for r0, r1 in zip(cuts, cuts[1:])]
    sx, sy, refl, alpha, shade = (np.concatenate(a) for a in zip(*done))
    del whole, done
    ab.save_normals(ab.encode_normals(sx, sy), os.path.join(directory, 'texture_norm.jpg'))
    ab.save_specular(refl, alpha, os.path.join(directory, 'texture_spec.png'))
    al.shaded(directory, stamp, 'texture', shade)
    with open(os.path.join(directory, 'texture.mat'), 'w') as f:
        f.write(MAT % SPECULARITY)
    with open(stamp_path, 'w') as f:
        json.dump(stamp, f, indent=1, sort_keys=True)
        f.write('\n')


if __name__ == '__main__':
    main()
