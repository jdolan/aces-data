"""The Halberstadt D.III: what each of its parts is made of, and how each looks. See acsurfaces.py.

Its conversion (scripts/aces/aircraft/halberstadt-d3/convert.py) gave every face texture coordinates of
its own, one place on the model to each texel, and packed the charts of each class into a band of rows
of its own: the clean skins' atlas.json records the bands, which REGIONS classes by rectangle. Its
source is the clean skins themselves, the paint the conversion laid by place: their only relief is
at the edges of the camouflage and the crosses, which their colour steps fade."""
import json, os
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
                     parts=[('airframe', None, 'fabric')]),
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
