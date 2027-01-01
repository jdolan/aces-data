"""The Airco D.H.2 as a built thing: the normal and specular maps of its skin, which its wings, its tail and its
nacelle wear, drawn from where each texel lies on the aircraft.

    python3 -I -B scripts/aces/aircraft/airco-dh2/relief.py [directory]

acsurfaces.py gave the skin a broad even wave a rib, and the nacelle a weave all over, metal and cloth alike. This
runs after it, last in rebuild.sh, on acskinbake.py with the Albatros's tools (../albatros.py) and the Camel's cloth:

- wings and ailerons: doped linen over ribs 0.2585 m apart from 0.156 m off the centre line, where skin.py's paint
  has a tape at each (the model's trailing edges are straight and give no station; the paint lies 14 mm to one side
  of the centre line, to the left above and to the right below, and the ribs go with it). The cloth sags between them, is
  taut at the leading edge, the trailing edge, the tips and either side of each aileron's hinge, which is open; a
  tape with its stitches stands over each rib. Underneath the cloth lies on two spars besides
  (classicwings-dh2-uncovered-airframe.jpg shows both, and no riblets);
- tailplane and elevator: the same, ribs where the paint has its six tapes a side; the fin a flat sheet in its
  hem; the rudder's cross ribs, at its painted tapes, a third as deep as a wing's, as no photograph shows them
  standing;
- the nacelle, by the photographs (omaka-redfern-display.jpg, classicwings-zk-dhr-first-flight.jpg and the uncovered
  airframe): its nose bowl, its decking and its floor are sheet metal in grey paint, smooth; its side is one panel
  of linen, drawn taut and laced along its edges to the frame, with no frame showing through. Which texels are the
  panel is read from the default's own paint, once, into src/aces/aircraft/airco-dh2/nacelle_cloth.png, and from
  that file after. The metal stands a millimetre proud of the cloth at its edge, and the lacing's eyelets run just
  inside the cloth's.

The livery shares the maps. The colour of each skin is shaded once, lightly: a stamp (relief.json) says which are
done, and a second run changes nothing. When a rebuild paints a skin again, this shades it again. The maps are made
for `roughness 1`.
"""
import json, os, sys
import numpy as np
from PIL import Image
from scipy import ndimage

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path[:0] = [os.path.join(HERE, '..', '..'), os.path.join(HERE, '..')]
import acskinbake as ab
from acskinbake import band, smoothstep
import albatros as al

camel = al.camel
ROOT = os.path.normpath(os.path.join(HERE, '..', '..', '..', '..'))
DIRECTORY = os.path.join(ROOT, 'target', 'aces', 'models', 'aircraft', 'airco-dh2')
PANEL = os.path.join(ROOT, 'src', 'aces', 'aircraft', 'airco-dh2', 'nacelle_cloth.png')
FILES = ['airco-dh2.obj', 'tail.obj', 'elevator.obj', 'rudder.obj', 'wing-left.obj', 'wing-right.obj',
         'aileron-left.obj', 'aileron-right.obj', 'aileron-left-2.obj', 'aileron-right-2.obj']
BODY, TAIL, ELEVATOR, RUDDER, WING_L, WING_R, AIL_L, AIL_R, AIL_L2, AIL_R2 = range(10)
SIZE = 4096
SKINS = ('texture', 'texture-hawker')
SPECULARITY = 2.75                      # (1 + 2.75)^4 = 198

# The structure, in the model's metres: x forward, y up, z along the span.
RIBS = 0.156 + 0.2585 * np.arange(0, 17)
ASIDE = 0.014                           # the paint's tapes lie this far to the left above, to the right below
WING = dict(hinge=0.939, root=2.46, spars=(0.17, 0.85), depth=0.0036)
LEVEL = 0.6                             # the upper wing is above this, the lower below
TAIL_RIBS = np.array((0.075, 0.322, 0.562, 0.793, 1.017, 1.260))
TAIL_DEPTH = 0.0032
RUDDER_RIBS = np.array((-0.09, 0.116, 0.347, 0.569, 0.758, 0.944, 1.134))       # by height
RUDDER_DEPTH = 0.0008
TAPE = 0.038


def linen(b, x, span, W, aileron, edge):
    """A wing's linen and its ailerons', above or below (the Camel's `wing`, without riblets): height, tape, crest,
    hollow, and where its spars lie."""
    chord = W['lead'] - W['trail']
    c = (W['lead'] - x) / chord                                      # 0 at the leading edge, 1 at the trailing
    d, bay = camel.nearest(span, RIBS)
    outboard = span > W['root'] - 0.004
    amount = smoothstep(0.0, 0.10, c) * smoothstep(1.0, 0.93, c) * smoothstep(0.0, 0.07, edge)
    amount = amount * np.where(outboard, smoothstep(W['hinge'], W['hinge'] + 0.09, x), 1.0)
    # an aileron is a frame of its own: taut at its spar, behind the hinge, and at its trailing edge
    ca = (W['hinge'] - x) / np.maximum(W['hinge'] - W['trail'], 0.05)
    amount = np.where(aileron, smoothstep(0.0, 0.22, ca) * smoothstep(1.0, 0.85, ca) * smoothstep(0.0, 0.05, edge), amount)
    h, tape, crest, hollow = camel.cloth(d, bay, x, amount, W['depth'], tape=TAPE)
    strip = band(c - 0.03, 0.012, 0.006) * ~aileron                  # the tape round the leading edge
    h = h + 0.0005 * strip
    tape = np.maximum(tape, 0.7 * strip)
    spars = np.zeros_like(x)
    for back in W['spars']:
        spars = np.maximum(spars, band(x - (W['lead'] - back), 0.016, 0.02))
    return h, tape, crest, hollow, spars * ~aileron


def panel_of(directory, nacelle):
    """The nacelle's linen panel: the texels that the default's paint has in khaki, with the roundel on them."""
    if not os.path.exists(PANEL):
        rgb = np.asarray(Image.open(os.path.join(directory, 'texture.jpg')).convert('RGB')).astype(np.float32)
        high = rgb.max(2)
        coloured = nacelle & ((high - rgb.min(2)) / np.maximum(high, 1.0) > 0.25)
        coloured = ndimage.binary_opening(ndimage.binary_closing(coloured, iterations=3), iterations=4)
        coloured = ndimage.binary_fill_holes(coloured)               # the roundel's white ring
        labels, count = ndimage.label(coloured)
        sizes = ndimage.sum(coloured, labels, range(1, count + 1))
        coloured = np.isin(labels, np.flatnonzero(sizes > 50000) + 1)
        os.makedirs(os.path.dirname(PANEL), exist_ok=True)
        Image.fromarray((coloured * 255).astype(np.uint8)).save(PANEL, optimize=True)
    return nacelle & (np.asarray(Image.open(PANEL).convert('L')) > 127)


def skin(directory, fl, stamp):
    b = ab.bake(directory, FILES, ('texture', ), SIZE)
    x, y, z = b.P[..., 0], b.P[..., 1], b.P[..., 2]
    zero = np.zeros(x.shape, np.float32)
    none = zero > 1
    # the sheet's pieces: wings (whatever holds a wing's or an aileron's texels), the tailplane with its elevator,
    # the fin, the rudder, the nacelle's two sides, and the stitches' scraps
    flying, level, fin, rudder, nacelle, scraps = (none.copy() for _ in range(6))
    labels, count = ndimage.label(b.inside)
    for i in range(1, count + 1):
        m = labels == i
        parts = set(np.unique(b.part[m]).tolist())
        if parts & {WING_L, WING_R, AIL_L, AIL_R, AIL_L2, AIL_R2}:
            flying |= m
        elif ELEVATOR in parts:
            level |= m
        elif parts == {TAIL}:
            fin |= m
        elif parts == {RUDDER}:
            rudder |= m
        elif m.sum() > 100000:
            nacelle |= m
        else:
            scraps |= m
    upper = flying & (y > LEVEL)
    under = (flying | level) & (b.N[..., 1] < 0)
    span = np.where(flying, np.abs(z - np.where(under, -ASIDE, ASIDE)), np.abs(z))
    aileron = flying & np.isin(b.part, (AIL_L, AIL_R, AIL_L2, AIL_R2))
    plane, elevator = level & (b.part == TAIL), level & (b.part == ELEVATOR)

    h, tape, crest, hollow, spars = (zero.copy() for _ in range(5))
    lead_of = zero.copy()
    for mask in (upper, flying & ~upper):
        lead, trail = al.edges_of(mask, span, x)
        edge = np.minimum(al.rim(mask & under, b) + 9.0 * ~(mask & under), al.rim(mask & ~under, b) + 9.0 * ~(mask & ~under))
        out = linen(b, x, span, dict(WING, lead=lead, trail=trail), aileron, edge)
        h, tape, crest, hollow, spars = (np.where(mask, new, old) for new, old in zip(out, (h, tape, crest, hollow, spars)))
        lead_of = np.where(mask, lead, lead_of)
    gap = al.along_edge(aileron, flying & ~aileron, b) + al.along_edge(flying & ~aileron, aileron, b)
    spars = spars * under                                            # underneath the cloth lies on the spars
    h = h + 0.0010 * spars

    # the tailplane and the elevator: each a frame of its own, taut at its rim and at the hinge
    for mask in (plane, elevator):
        d, bay = camel.nearest(span, TAIL_RIBS)
        out = camel.cloth(d, bay, x, smoothstep(0.0, 0.07, al.rim(mask, b)), TAIL_DEPTH, tape=TAPE)
        h, tape, crest, hollow = (np.where(mask, new, old) for new, old in zip(out, (h, tape, crest, hollow)))
    gap = gap + al.along_edge(elevator, plane, b) + al.along_edge(plane, elevator, b)
    # the rudder: cross ribs, faintly; the fin: one sheet; each in its hem
    d, bay = camel.nearest(y, RUDDER_RIBS)
    out = camel.cloth(d, bay, x, smoothstep(0.0, 0.07, al.rim(rudder, b)), RUDDER_DEPTH, tape=TAPE)
    h, tape, crest, hollow = (np.where(rudder, new, old) for new, old in zip(out, (h, tape, crest, hollow)))
    for mask in (rudder, fin):
        hem = band(al.rim(mask, b) - 0.022, 0.011, 0.006) * mask
        h = np.where(mask, np.where(fin, 0.0, h) + 0.0006 * hem, h)
        tape = np.where(mask, np.maximum(np.where(fin, 0.0, tape), 0.7 * hem), tape)
    gap = np.clip(gap, 0, 1)
    h = h + al.open_hinge(gap)

    # the nacelle: a laced panel of linen in sheet metal
    panel = panel_of(directory, nacelle)
    metal = nacelle & ~panel
    size = ndimage.gaussian_filter(np.where(b.inside, np.minimum(b.su, b.sv), 0.002), 3)
    within = ndimage.distance_transform_edt(panel) * size             # metres inside the panel's edge
    beyond = ndimage.distance_transform_edt(~panel) * size
    inner = ndimage.binary_erosion(nacelle, iterations=6)             # not where the sheet's piece itself ends
    lap = 0.0010 * smoothstep(-0.005, 0.005, beyond - within) * nacelle
    edges = band(beyond - within, 0.003, 0.004) * inner
    gy, gx = np.gradient(ndimage.gaussian_filter(within - beyond, 4))
    along = np.where(np.abs(gy) * b.su > np.abs(gx) * b.sv, x, y)
    eyes = camel.dots(along, within - 0.014, 0.04, 0.005) * panel * inner
    cord = band(within - 0.014, 0.004, 0.004) * panel * inner
    h = np.where(nacelle, lap + 0.0005 * eyes + 0.0003 * cord, h)
    h = np.where(scraps, 0.0, h)
    tape = np.where(panel, 0.5 * cord, tape)

    cloth = flying | level | fin | rudder | panel
    lower = flying & ~upper
    # the lower wing's roots are stepped on; underneath, the roots take what the wheels throw; hands at the cockpit
    handled = np.where(lower & ~under, (1 - smoothstep(0.6, 1.1, span)) * smoothstep(0.15, 0.4, lead_of - x), 0.0)
    handled = np.maximum(handled, np.where(nacelle, band(np.hypot(x - 2.4, y - 0.45), 0.15, 0.3), 0.0))
    grimy = np.where(lower & under, 0.6 * (1 - smoothstep(0.5, 1.5, span)), 0.0)
    K = dict(ply=none, metal=metal, plain=scraps, fabric=cloth, under=under, upright=nacelle | rudder | fin, joint=zero,
             pins=zero, studs=zero, edges=edges, tape=tape, hollow=hollow, crest=crest, gap=gap, handled=handled,
             grimy=grimy, tone=zero)
    gloss, refl, shade = al.finish(b, fl, K, (1 + SPECULARITY) ** 4)
    # skin.py paints the tapes, a little darker than the dope: they take no more of the shade
    shade = shade / (1 + 0.08 * tape * cloth)
    shade = shade * np.where(under, 1 - 0.06 * spars, 1.0)
    (sx, sy), refl, alpha, shade = al.maps(b, h, gloss, refl, shade, SPECULARITY, sharp=metal | scraps)
    ab.save_normals(ab.encode_normals(sx, sy), os.path.join(directory, 'texture_norm.jpg'))
    ab.save_specular(refl, alpha, os.path.join(directory, 'texture_spec.png'))
    for name in SKINS:
        al.shaded(directory, stamp, name, shade, ab.pad(cloth | nacelle, b.inside, reach=4))
        with open(os.path.join(directory, name + '.mat'), 'w') as f:
            f.write(MAT % (name, SPECULARITY))


MAT = """{
	diffusemap aircraft/airco-dh2/%s
	normalmap aircraft/airco-dh2/texture_norm
	specularmap aircraft/airco-dh2/texture_spec
	roughness 1
	specularity %g
}
"""


def main():
    directory = sys.argv[1] if len(sys.argv) > 1 else DIRECTORY
    fl = al.fields()
    stamp_path = os.path.join(directory, 'relief.json')
    stamp = json.load(open(stamp_path)) if os.path.exists(stamp_path) else {}
    skin(directory, fl, stamp)
    with open(stamp_path, 'w') as f:
        json.dump(stamp, f, indent=1, sort_keys=True)
        f.write('\n')


if __name__ == '__main__':
    main()
