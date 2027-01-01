"""The SPAD VII's linen as a built thing: the normal and specular maps of its one skin sheet (wings, tail and
fuselage), drawn from where each texel lies on the aircraft.

    python3 -I -B scripts/aces/aircraft/spad-s7/relief.py [directory]

The sheet's maps had a rib every 0.29 m on the wings, none on the tailplane, the paint's mottle raised a little, and
one grey finish. Here the structure is placed in metres on the model (acskinbake.py), with the Sopwith Camel's tools
(sopwith-camel/relief.py: `cloth`, `tailplane`, `rudder`, `fin`, `outline`, `finish`, `slopes`), as the
photographs show it (~/Coding/aces-sources/photos/spad-s7, looked at, nothing copied; nothing is taken from the
SPAD XIII or the Nieuport 28 either):

- wings: a SPAD's ribs stand very close. The model's trailing edges are scalloped every 0.155 m, and the Dayton and
  Kbely machines show a fine ridge about every 8 cm, some eighteen between the two pairs of struts
  (dayton-overall-2.jpg, kbely-11583-1.jpg): so a rib at each cusp of the model, measured on it, and one midway. The
  cloth sags between them, at five times its true depth as on the rest of the fleet, and is taut at the wire of the
  trailing edge, which is why that edge is scalloped. The upper wing's ailerons have an open gap at the hinge and at
  their inboard end; the lower wing has none.
- their undersides, clear-doped: the same ribs, and the two spars, which stand under the struts, showing through
  (bourget-s254-struts-rigging.jpg).
- tailplane and elevators: a rib at each cusp of the elevators' scalloped edge, every 0.2 m (bourget-s254-tail.jpg).
- fin: flat, hemmed round its rim; rudder: its ribs at the cusps of its scalloped edge, shallow
  (bourget-s254-tail.jpg shows them hardly standing; the shipped map had them as deep as the wings').
- fuselage: linen over four longerons, taut and smooth on the flat sides, at its true depth (Jay, 1 January 2027, of
  the Camel's frames: overdone); the rounded decking and belly lie on stringers, which show as flats (the Le Bourget
  machine's decking). The uprights' places are by eye.

The sheet's small pieces (the tail skid, the tail's posts, fittings) are paint, and are left flat.

The specular map's rgb is the reflectance (doped linen 0.04, less under dirt and in the gaps), its alpha the gloss,
which is what differs from place to place. The three diffuse maps lose the source's painted weave and take a paler
tape, a darker hollow and the gaps, lightly; their colours and markings stay. The script is the last painter in
rebuild.sh; run again it changes nothing, as a stamp (relief.json) says which diffuse maps are done.

The cowl, the exhausts, the wires, the propeller, the wheels and the cockpit are other materials, and are not
touched.
"""
import importlib.util, json, os, sys
import numpy as np
from scipy import ndimage

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path[:0] = [os.path.join(HERE, '..', '..'), os.path.join(HERE, '..')]
import acskinbake as ab
from acskinbake import band, smoothstep
import albatros as al

_spec = importlib.util.spec_from_file_location('camel_relief', os.path.join(HERE, '..', 'sopwith-camel', 'relief.py'))
camel = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(camel)
Field, nearest, rim = camel.Field, camel.nearest, camel.rim

ROOT = os.path.join(HERE, '..', '..', '..', '..')
DIRECTORY = os.path.join(ROOT, 'target', 'aces', 'models', 'aircraft', 'spad-s7')
FILES = ['spad-s7.obj', 'tail.obj', 'elevator.obj', 'rudder.obj', 'wing-left.obj', 'wing-right.obj',
         'aileron-left.obj', 'aileron-right.obj', 'propeller-hub.obj']
BODY, TAIL, ELEVATOR, RUDDER = 0, 1, 2, 3
WINGS, AILERONS = (4, 5), (6, 7)
SKINS = ['texture', 'texture-guynemer', 'texture-baracca']
SPECULARITY = 3.25                      # Jay's, saved in the viewer: the sharpest highlight is (1 + 3.25)^4 = 326

# The structure, in the model's metres: x forward, y up, z along the span.
# The cusps of each wing's scalloped trailing edge, measured on the model (outboard of the fuselage; inboard of it
# they run on at the same pitch). There is a rib at each and one midway between each two.
UPPER_CUSPS = (0.0, 0.152, 0.305, 0.457, 0.61, 0.762, 0.91, 1.06, 1.214, 1.376, 1.535, 1.69, 1.854, 2.016, 2.172,
               2.324, 2.484, 2.644, 2.796, 2.964, 3.116, 3.268, 3.428, 3.58, 3.74)
LOWER_CUSPS = (0.0, 0.155, 0.31, 0.47, 0.62, 0.77, 0.918, 1.06, 1.202, 1.362, 1.51, 1.666, 1.83, 1.986, 2.136, 2.29,
               2.446, 2.604, 2.758, 2.912, 3.068, 3.22, 3.368, 3.52, 3.67)


def halved(cusps):
    """The ribs: one at each cusp and one midway between each two."""
    c = np.asarray(cusps)
    return tuple(sorted(c.tolist() + ((c[1:] + c[:-1]) / 2).tolist()))


# A wing: its ailerons' hinge and inboard end, its spars behind the leading edge (under the struts, which stand 0.28
# and 0.73 m behind it), how deep its cloth truly hangs, and its ribs. Its edges are measured on the model.
UPPER = dict(hinge=1.302, root=1.98, spars=(0.28, 0.73), depth=0.0013, ribs=halved(UPPER_CUSPS))
LOWER = dict(hinge=-9.0, root=99.0, spars=(0.28, 0.73), depth=0.0013, ribs=halved(LOWER_CUSPS))
LEVEL = 0.5                             # the upper wing is above this, the lower below
PLANE = dict(hinge=-2.322, depth=0.003, ribs=(0.0, 0.2, 0.4, 0.6, 0.8, 0.98, 1.18))
VANE = dict(hinge=-2.42, post=0.03, ribs=(0.2, 0.408, 0.628, 0.828, 1.02), depth=0.0025)
FIN = dict(thick=0.0235, base=0.47)     # the tail's side piece is the fin where it is thinner than this, above that
# The fuselage: its linen begins at the metal panels' aft edge (`front`); the uprights between the longerons, by
# eye; the decking's and the belly's stringers, as shares of the half width, and how far apart they are in those
# shares; how deep the cloth truly hangs between two stringers (`flats`) and between the uprights (`sag`).
HULL = dict(front=1.60, frames=(1.60, 1.25, 0.92, 0.55, 0.18, -0.19, -0.56, -0.93, -1.30, -1.66, -2.0, -2.3),
            stringers=(0.0, 0.17, 0.34, 0.5, 0.65, 0.79, 0.92), pitch=0.15, flats=0.0012, stern=-2.42,
            cockpit=(1.25, 0.62), sag=0.0025, pipe=(0.58, 0.28))      # `pipe`: where the exhaust pipes end, x and y


def wing(b, x, z, W, aileron, edge, lead, trail):
    """A closely ribbed wing's linen and its ailerons', above or below: height, tape, gap, crest, hollow, and where
    its spars lie. `lead` and `trail` are its edges at each texel's station, `edge` each texel's distance from its
    piece's edge. The trailing edge is a wire, which the cloth draws forward between the ribs."""
    span = np.abs(z)
    chord = np.maximum(lead - trail, 0.2)
    c = (lead - x) / chord                                           # 0 at the leading edge, 1 at the trailing
    d, bay = nearest(span, W['ribs'])
    outboard = span > W['root'] - 0.004
    amount = smoothstep(0.0, 0.10, c) * smoothstep(1.0, 0.94, c) * smoothstep(0.0, 0.05, edge)
    amount = amount * np.where(outboard, smoothstep(W['hinge'], W['hinge'] + 0.07, x), 1.0)
    # an aileron is a frame of its own: taut at its spar, behind the hinge, and at its trailing wire
    ca = (W['hinge'] - x) / np.maximum(W['hinge'] - trail, 0.05)
    amount = np.where(aileron, smoothstep(0.0, 0.2, ca) * smoothstep(1.0, 0.88, ca) * smoothstep(0.0, 0.04, edge), amount)
    h, tape, crest, hollow = camel.cloth(d, bay, x, amount, W['depth'], tape=0.02, thick=0.0007)
    # the tape round the leading edge
    strip = band(c - 0.03, 0.012, 0.006) * ~aileron
    h = h + 0.0005 * strip
    tape = np.maximum(tape, 0.7 * strip)
    # the ailerons' hinge, open, and their inboard ends; the false spar ahead of the hinge and the aileron's behind it
    gap = np.maximum(band(x - W['hinge'], 0.004, 0.004) * outboard,
                     band(span - W['root'], 0.004, 0.004) * (x < W['hinge'] + 0.004))
    roll = band(x - (W['hinge'] - 0.035), 0.012, 0.03) + band(x - (W['hinge'] + 0.04), 0.012, 0.03)
    h = h + 0.0012 * roll * outboard
    spars = np.zeros_like(x)
    for back in W['spars']:
        spars = np.maximum(spars, band(x - (lead - back), 0.016, 0.02))
    return h, tape, gap, crest, hollow, spars * ~aileron


def sort(b):
    """The sheet's pieces, by what they are: the wings' and the tail's plan pieces, the fuselage's two sides with
    the stern's, the fin's, the rudder's, and the small painted ones."""
    x, y, z = b.P[..., 0], b.P[..., 1], b.P[..., 2]
    ny = b.N[..., 1]
    none = np.zeros(x.shape, bool)
    kinds = dict(wings=none.copy(), plane=none.copy(), body=none.copy(), vane=none.copy(), rudder=none.copy(),
                 plain=none.copy())
    for part in range(len(FILES)):
        for m, lo, hi in al.pieces(b.inside & (b.part == part), b):
            size, count = hi - lo, m.sum()
            lies = abs(ny[m].mean()) > 0.7
            if part in WINGS + AILERONS and lies and count > 5000:
                kind = 'wings'
            elif part == BODY and lies and size[2] > 0.3 and size[1] < 0.2:
                kind = 'wings'                                       # the wings' middles are the fuselage's faces
            elif part == BODY and count > 100000:
                kind = 'body'
            elif part in (TAIL, ELEVATOR) and lies and count > 5000:
                kind = 'plane'
            elif part == TAIL and size[1] > 0.8 and count > 20000:
                kind = 'body'                                        # the stern, and the fin on it
            elif part == RUDDER and count > 20000:
                kind = 'rudder'
            else:
                kind = 'plain'
            kinds[kind] |= m
            if kind in ('wings', 'plane'):
                # a part drawn from both sides is baked as patches of up and down, and its cloth comes out as foil
                # (the Albatros D.Va's left aileron): none here, and a later model that has one must not pass
                up = ny[m] > 0
                wrong = min(up.mean(), 1 - up.mean())
                if wrong > 0.01:
                    sys.exit('relief: a piece of %s faces both ways (%.1f%% of its texels)' % (FILES[part], 100 * wrong))
    # the fin is the thin blade above the stern
    fin = kinds['body'] & (b.part == TAIL) & (np.abs(z) < FIN['thick']) & (y > FIN['base'])
    fin = ndimage.binary_opening(fin, iterations=2)
    kinds['vane'] = fin
    kinds['body'] &= ~fin
    return kinds


def flying(b, kinds, K):
    """The wings', the tailplane's and the elevators' linen: fills `K`, and gives the height."""
    x, y, z = b.P[..., 0], b.P[..., 1], b.P[..., 2]
    zero = np.zeros(x.shape, np.float32)
    span = np.abs(z)
    under = b.N[..., 1] < 0
    wings, plane = kinds['wings'], kinds['plane']
    upper = y > LEVEL
    aileron = np.isin(b.part, AILERONS)
    h, tape, gap, crest, hollow, spars = (zero.copy() for _ in range(6))
    for level, W in ((upper, UPPER), (~upper, LOWER)):
        for face in (under, ~under):
            mask = wings & level & face
            lead, trail = al.edges_of(mask, span, x)
            out = wing(b, x, z, W, aileron, rim(mask, b), lead, trail)
            h, tape, gap, crest, hollow, spars = (np.where(mask, new, old)
                                                  for new, old in zip(out, (h, tape, gap, crest, hollow, spars)))
    for face in (under, ~under):
        mask = plane & face
        lead, trail = al.edges_of(mask, span, x)
        T = dict(PLANE, lead=lead, trail=trail)
        out = camel.tailplane(b, x, z, T, b.part == ELEVATOR, rim(mask, b))
        h, tape, gap, crest, hollow = (np.where(mask, new, old) for new, old in zip(out, (h, tape, gap, crest, hollow)))
    # the cloth lies on the spars from below, and they show
    spars = spars * under
    h = h + 0.0010 * spars
    lower = wings & ~upper
    # the lower wing's roots are stepped on; the leading edges are sanded by what the airscrew throws back
    lead = al.edges_of(wings & ~under, span, x)[0]
    walked = np.where(lower & ~under, (1 - smoothstep(0.55, 1.0, span)) * smoothstep(0.2, 0.5, lead - x), 0.0)
    sanded = np.where(wings, 1 - smoothstep(0.0, 0.12, lead - x), 0.0)
    # a little oil and soot from the engine under the lower wing's roots and the tail
    oiled = np.where(lower & under, 0.5 * (1 - smoothstep(0.5, 1.2, span)), 0.0)
    oiled = np.maximum(oiled, np.where(plane & under, 0.35 * (1 - smoothstep(0.15, 0.6, span)), 0.0))
    fabric = wings | plane
    for key, value in dict(tape=tape, hollow=hollow, crest=crest, gap=gap, spars=spars, walked=walked, sanded=sanded,
                           oiled=oiled).items():
        K[key] = np.where(fabric, value, K[key])
    K['fabric'] |= fabric
    K['under'] |= fabric & under
    return np.where(fabric, h, 0.0)


def hull(b, x, y, z, H, lines):
    """A wire-braced box of four longerons under a rounded decking and belly: height, tape, how far the decking's
    cloth hangs between its stringers, and its parts. `H` is its measures, `lines` its outline's tables. The flat
    sides are taut: they hang at their true depth, and nothing but the light along them shows an upright."""
    top, bottom, half = (camel.interp(t, x) for t in lines)
    ny = b.N[..., 1]
    belly = ny < -0.5
    deck = ~belly & (ny > 0.35) & (y > top - 0.03)
    side = ~belly & ~deck
    t = np.clip((y - bottom) / np.maximum(top - bottom, 1e-3), 0.0, 1.0)
    across = np.clip(np.abs(z) / np.maximum(half, 1e-3), 0, 1)
    fade = smoothstep(H['front'], H['front'] - 0.12, x) * smoothstep(H['stern'], H['stern'] + 0.15, x)
    # the sides: the cloth drops off a longeron or an upright within a hand's breadth
    # (the longerons' tables are smooth, and the side's own edge is not: the cloth comes up to the edge that is drawn)
    frames = np.min([np.abs(x - f) for f in H['frames']], axis=0)
    edge = rim(b.inside & side, b)
    sag = np.minimum(np.clip(4 * t * (1 - t), 0, 1) ** 0.6, smoothstep(0.0, 0.2, edge)) * smoothstep(0.0, 0.13, frames) ** 0.8
    h = -H['sag'] * np.where(side, sag * fade, 0.0)
    # a tape along each longeron, unbroken, where the side's cloth is sewn to the decking's and the belly's
    # (not at the stern, where the fin's foot and the tailplane's cut the side into slivers)
    tape = band(edge - 0.03, 0.015, 0.005) * side * smoothstep(0.12, 0.2, half)
    h = h + 0.0005 * tape
    # the decking and the belly: cloth over stringers, flat from one to the next; where the sheet, drawn from the
    # side, is too coarse to hold them they are left out (a texel's size steps from face to face: it is taken smoothed)
    d = np.min([np.abs(across - s) for s in tuple(H['stringers']) + (1.0, )], axis=0)
    between = 1 - (1 - np.clip(d / (0.5 * H['pitch']), 0, 1)) ** 2
    coarse = ndimage.gaussian_filter(np.where(b.inside, np.maximum(b.su, b.sv), 0.02), 5)
    drawn = fade * (1 - smoothstep(0.008, 0.014, coarse))
    drawn = drawn * np.clip((ndimage.distance_transform_edt(b.inside) - 1.5) / 2.0, 0.0, 1.0)
    drawn = drawn * smoothstep(0.16, 0.24, half)                     # nor at the stern, where they run together
    flats = np.where(deck | belly, between * drawn, 0.0)
    h = h - camel.CLOTH * H['flats'] * flats
    # the cloth is tacked to the metal panels' aft edge, under a tape
    joint = band(x - H['front'], 0.02, 0.005) * ~belly
    h = h + 0.0006 * joint
    tape = np.maximum(tape, 0.8 * joint)
    return h, tape, flats, dict(side=side, deck=deck, belly=belly, t=t)


def upright(b, kinds, fields, K):
    """The fuselage's, the fin's and the rudder's linen: fills `K`, and gives the height and the decking's flats."""
    x, y, z = b.P[..., 0], b.P[..., 1], b.P[..., 2]
    zero = np.zeros(x.shape, np.float32)
    body, vane, rud = kinds['body'], kinds['vane'], kinds['rudder']
    h, tape, flats, F = hull(b, x, y, z, HULL, camel.outline(b, body & (x < 1.5)))
    h, tape, flats = (np.where(body, v, 0.0) for v in (h, tape, flats))
    crest, gap, hollow = zero.copy(), zero.copy(), zero.copy()
    for mask, draw in ((rud, camel.rudder), (vane, camel.fin)):
        out = draw(b, x, y, VANE, rim(mask, b))
        h, tape, gap, crest, hollow = (np.where(mask, new, old) for new, old in zip(out, (h, tape, gap, crest, hollow)))
    mine = body | vane | rud
    # hands and boots about the cockpit; the exhausts' soot and the engine's oil along the lower sides and the belly
    cx, cy = HULL['cockpit']
    walked = np.where(body & ~F['belly'], band(np.hypot(x - cx, y - cy), 0.15, 0.3), 0.0)
    oiled = np.where(body, 0.5 * smoothstep(-1.0, 1.6, x) * np.where(F['belly'], 1.0, smoothstep(0.6, 0.05, F['t'])), 0.0)
    # the sides' sag is in the normal map alone: no band at an upright in the gloss or in the colour; the decking's
    # flats between its stringers are dull as any hollow is
    for key, value in dict(tape=np.where(body, 0.6 * tape, tape), hollow=np.where(body, 0.6 * flats, hollow), crest=crest,
                           gap=gap, walked=walked, oiled=oiled).items():
        K[key] = np.where(mine, value, K[key])
    K['fabric'] |= mine
    K['body'] |= body
    K['upright'] |= vane | rud
    # what the cloth's colour takes besides: the exhausts' soot, trailing aft from the pipes' ends and thinning, and
    # the brushed dope's uneven coat with the dust on it, lightly: an even colour from nose to tail is plastic
    px, py = HULL['pipe']
    soot = band(y - py + 0.04 * (px - x), 0.04, 0.16) * smoothstep(px + 0.15, px - 0.1, x) * smoothstep(-1.9, -0.2, x)
    soot = soot * np.clip(0.7 + 0.5 * fields['cloud'](x, y, 0.3), 0.0, 1.0) * F['side']
    coat = 0.035 * fields['streak'](x, y, 0.06, stretch=6.0) + 0.03 * fields['cloud'](x, y, 0.5)
    life = np.where(body, (1 - 0.13 * soot) * (1 + coat), 1.0)
    K['oiled'] = np.where(body, np.maximum(K['oiled'], 0.6 * soot), K['oiled'])
    return np.where(mine, h, 0.0), flats, life


def maps(b, h, gloss, refl, shade, hinges):
    """The picture's slopes, its specular map's reflectance and alpha, and the shade, each carried past its pieces."""
    sx, sy = camel.slopes(h - 0.012 * hinges, b)                     # a hinge's gap is open to the dark inside
    alpha = ab.gloss_alpha(gloss, SPECULARITY)
    refl = ab.pad(np.where(b.inside, refl, 0.04), b.inside)
    alpha = ab.pad(np.where(b.inside, alpha, 0.4), b.inside)
    shade = ab.pad(np.where(b.inside, shade, 1.0), b.inside, reach=3)
    return (sx, sy), refl, alpha, shade


MAT = """{
	diffusemap aircraft/spad-s7/%s
	roughness 1
	specularity %g
	normalmap aircraft/spad-s7/texture_norm
	specularmap aircraft/spad-s7/texture_spec
}
"""


def main():
    directory = sys.argv[1] if len(sys.argv) > 1 else DIRECTORY
    fields = dict(panel=Field(71), streak=Field(73), cloud=Field(74), wear=Field(75), fine=Field(76, cell=0.002))
    stamp_path = os.path.join(directory, 'relief.json')
    stamp = json.load(open(stamp_path)) if os.path.exists(stamp_path) else {}

    b = ab.bake(directory, FILES, ('texture', ), 2048)
    kinds = sort(b)
    zero = np.zeros(b.inside.shape, np.float32)
    K = dict(fabric=zero > 1, under=zero > 1, body=zero > 1, upright=zero > 1, plain=kinds['plain'], boards=zero > 1,
             pins=zero, seams=zero, tape=zero, hollow=zero, crest=zero, gap=zero, spars=zero, walked=zero, sanded=zero,
             oiled=zero)
    h = flying(b, kinds, K)
    sides, flats, life = upright(b, kinds, fields, K)
    gloss, refl, shade = camel.finish(b, fields, K)
    # a decking's flats, as the wings' hollows; and those a little more than the Camel's, whose bays are wider
    shade = shade * (1 - 0.10 * flats) * life
    shade = shade * np.where(kinds['wings'] & ~K['under'], 1 - 0.06 * np.clip(K['hollow'], 0, 1), 1.0)
    # ribs this close, each with a pale tape, paint stripes over a roundel: the tapes' paleness is halved, and the
    # hollows' shade stays
    shade = np.where(kinds['wings'] & (shade > 1), 1 + 0.5 * (shade - 1), shade)
    h = h + sides
    (sx, sy), refl, alpha, shade = maps(b, h, gloss, refl, shade, np.clip(K['gap'], 0, 1))
    ab.save_normals(ab.encode_normals(sx, sy), os.path.join(directory, 'texture_norm.jpg'))
    ab.save_specular(refl, alpha, os.path.join(directory, 'texture_spec.png'))
    cloth = ab.pad(K['fabric'], b.inside, reach=4)
    for skin in SKINS:
        camel.shaded(directory, stamp, skin, cloth, shade)
        with open(os.path.join(directory, skin + '.mat'), 'w') as f:
            f.write(MAT % (skin, SPECULARITY))

    with open(stamp_path, 'w') as f:
        json.dump(stamp, f, indent=1, sort_keys=True)
        f.write('\n')


if __name__ == '__main__':
    main()
