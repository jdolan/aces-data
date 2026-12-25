"""The Halberstadt D.III: what each of its parts is made of, and how each looks. See acsurfaces.py.

Its conversion (scripts/aces/aircraft/halberstadt-d3/convert.py) gave every face texture coordinates of
its own, one place on the model to each texel, and packed the charts of each class into a band of rows
of its own: the clean skins' atlas.json records the bands, which REGIONS classes by rectangle. Its
source is the clean skins themselves, the paint the conversion laid by place: their only relief is
at the edges of the camouflage and the crosses, which their colour steps fade."""
import json, os
import numpy as np
from scipy import ndimage
from common import CLASSES, ridge, COAMING

AIRCRAFT = 'halberstadt-d3'

HERE = os.path.dirname(os.path.abspath(__file__))
SOURCE = os.path.normpath(os.path.join(HERE, '..', '..', '..', 'src', 'aces', 'aircraft', AIRCRAFT))

# The relief as the engine draws it, the D.IV's (see LIVERIES.md).
ROUGHNESS = 2.0

# The ribs, at a quarter of the fleet's ridge (half still drew dark bands across the upper wing): the Halberstadt CL.II at Krakow and the CL.IV at Dayton, the maker's
# surviving wings, show their ribs as low, soft swells under taut cloth, not as bands.
RIBS = 0.25

# The cloth is painted in its colours, so nothing of its paint is relief: no edge of a blotch or a cross
# stands up, and no mottle of the paint is raised into stucco.
CLASSES = dict(CLASSES, **{c: dict(CLASSES[c], detail=0.0) for c in ('fabric', 'ribbed')})
# The weave at a fifth of the fleet's: its threads are a centimetre apart at these skins' texels, and even at half
# they read as sacking close up, on the fuselage's white panel (class ribbed, as the tail's cloth) most of all.
for c in ('fabric', 'ribbed'):
    CLASSES[c] = dict(CLASSES[c], weave=0.005, tint_weave=0.004)

# Each band of the conversion's atlases, classed by its rectangle.
ATLAS = json.load(open(os.path.join(SOURCE, 'atlas.json')))
REGIONS = [dict(skin=skin, rect=tuple(rect), cls=cls) for skin, bands in sorted(ATLAS.items())
           for cls, rect in sorted(bands.items())]

# The fuselage's side, which the paint leaves blank, as the maker's D.II shows it unpainted and pale (the photographs
# period-40 and period-01): plywood forward, with hatches and the nails along its edges, laced to the fabric by an
# upright seam just ahead of the cross, and the longerons and frames showing faintly through the cloth aft. Metres,
# in the OBJ's axes: x toward the nose, y up, z toward the left wing.
SEAM_X = 0.04                   # the laced seam
JOINT_X = 1.30                  # where the nose's metal meets the plywood
HATCH = ((1.38, 0.17), (1.62, 0.43))        # the square hatch: its corners, x and y
PORT = (0.82, 0.40, 0.085)      # the round one beside the cockpit: x, y and radius


def fuselage_relief(pos, nrm, used):
    x, y, z = pos[..., 0], pos[..., 1], pos[..., 2]
    body = used & (x > -2.75) & (np.abs(z) < 0.46) & (y < 0.9)       # not the tail's surfaces
    side = body & (np.abs(nrm[..., 2]) > 0.6)
    h = np.zeros(x.shape, np.float32)

    def line(d, width, height):
        return height * np.exp(-(d / width) ** 2)

    # the side's upper and lower edges, along its length, where its longerons run
    at = np.arange(-2.75, 1.85, 0.04)
    k = np.clip(np.round((x - at[0]) / 0.04).astype(int), 0, len(at) - 1)
    top, low = np.full(len(at), -np.inf), np.full(len(at), np.inf)
    np.maximum.at(top, k[side], y[side])
    np.minimum.at(low, k[side], y[side])
    has = np.isfinite(top)
    top, low = (np.interp(x, at[has], ndimage.gaussian_filter1d(v[has], 1.5, mode='nearest')) for v in (top, low))
    edge = np.minimum(np.abs(top - 0.035 - y), np.abs(y - low - 0.035))

    cloth, ply = side & (x < SEAM_X), side & (x >= SEAM_X)
    h += np.where(cloth, line(edge, 0.018, 0.004), 0)
    for former in (-0.50, -1.05, -1.60, -2.15):
        h += np.where(cloth, line(x - former, 0.014, 0.0025), 0)

    # the laced seam, right round: the fabric's hem, and the cord zigzagging across it
    t = y + z
    zig = 0.014 * (2.0 * np.abs(2.0 * np.mod(t / 0.05, 1.0) - 1.0) - 1.0)
    h += np.where(body, line(x - SEAM_X + 0.012, 0.012, 0.0018), 0)
    h -= np.where(body, line(x - SEAM_X - 0.006, 0.003, 0.0015), 0)
    h += np.where(body & (np.abs(x - SEAM_X) < 0.022), line(x - SEAM_X - zig, 0.0035, 0.0022), 0)

    # the plywood's nails, and the joint where the metal begins
    nail = np.hypot(np.mod(x, 0.075) - 0.0375, edge)
    h += np.where(ply, line(nail, 0.006, 0.0018), 0)
    h -= np.where(body, line(x - JOINT_X, 0.0035, 0.002), 0)
    h += np.where(side, line(np.hypot(x - JOINT_X - 0.022, np.mod(y, 0.07) - 0.035), 0.006, 0.0018), 0)

    # the square hatch: a plate, its gap and four screws
    (x0, y0), (x1, y1) = HATCH
    out = np.maximum(np.maximum(x0 - x, x - x1), np.maximum(y0 - y, y - y1))      # metres outside it
    h += np.where(side & (out < 0), 0.0015, 0) - np.where(side, line(out, 0.0035, 0.0022), 0)
    for cx in (x0 + 0.022, x1 - 0.022):
        for cy in (y0 + 0.022, y1 - 0.022):
            h += np.where(side, line(np.hypot(x - cx, y - cy), 0.007, 0.002), 0)

    # the round one, the same, with six
    cx, cy, radius = PORT
    r = np.hypot(x - cx, y - cy)
    h += np.where(side & (r < radius), 0.0015, 0) - np.where(side, line(r - radius, 0.0035, 0.0022), 0)
    a = np.arctan2(y - cy, x - cx)
    turn = np.mod(a, np.pi / 3) - np.pi / 6
    h += np.where(side, line(np.hypot(r - radius + 0.018, turn * radius), 0.006, 0.0018), 0)
    return h


SKINS = {
    # The wings and ailerons, doped linen over ribs: smooth ridges at a spacing guessed (0.30 m), as the
    # D.IV's are, square to the span, mirrored about the centre line.
    'wings': dict(source='wings.jpg', material='aircraft/%s/wings' % AIRCRAFT, parts=[('wings', None, 'ribbed')],
                  ribs=[ridge(ROUGHNESS, RIBS, name='wings', objects=r'^wings$', span='z', mirror=True, spacing=0.30,
                              offset=0.0)]),
    # The lower wing, as the upper.
    'lower': dict(source='lower.jpg', material='aircraft/%s/lower' % AIRCRAFT, parts=[('lower', None, 'ribbed')],
                  ribs=[ridge(ROUGHNESS, RIBS, name='lower', objects=r'^lower$', span='z', mirror=True, spacing=0.30,
                              offset=0.0)]),
    # The fuselage and the tail. What is not cloth wears a shared wood or metal, or a paint of its own, which
    # the conversion lays (convert.py's ROLE and PAINTS).
    'fuselage': dict(source='fuselage.jpg', material='aircraft/%s/fuselage' % AIRCRAFT,
                     parts=[('airframe', None, 'fabric')], relief=fuselage_relief),
    # The cockpit: its seat, its instruments and their dials.
    'cockpit': dict(source='cockpit.jpg', material='aircraft/%s/cockpit' % AIRCRAFT,
                    parts=[('cockpit', None, 'interior')], edge_fade=(1.0, 2.0)),
    'propeller': dict(source='propeller.jpg', material='aircraft/%s/propeller' % AIRCRAFT,
                      parts=[('propeller', None, 'prop')]),
}

# The cockpit's padded rim, in leather of its own (acleather.py): the cockpit skin's ring about the
# cockpit's opening, in the OBJ's axes (x toward the nose, y up, z toward the left wing).
RIMS = [dict(name='cockpit', material='cockpit', box=((0.98, 0.62, -0.31), (1.65, 0.85, 0.31)))]

MATERIALS = [
    (r'(wings|lower|fuselage)(-.*)?', dict(hardness=2.0, specularity=1.5)),
    (r'cockpit|propeller', dict(hardness=2.5, specularity=2.0)),
    (r'gun_jacket', dict(hardness=1.5, specularity=2.0)),
    (r'dials', dict(hardness=2.0, specularity=4.0, roughness=0.0)),
    # the conversion's own paints, whose finish it writes
    (r'tube|cowl(-.*)?|cover|exhaust', dict()),
    COAMING,
]
