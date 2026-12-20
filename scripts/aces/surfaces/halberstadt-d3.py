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

# The engine's own: its painted cylinder jackets, its cast aluminium crankcase and intake, its
# exhaust's steel and its coolant pipe's brass.
CLASSES = dict(
    CLASSES,
    fins=dict(CLASSES['metal'], colour=(120, 100, 90), about="the cylinders' water jackets, painted black",
              detail=4.0, spec=0.35, grime=0.5),
    alloy=dict(CLASSES['metal'], colour=(80, 200, 255), about='cast aluminium: the crankcase and the intake',
               detail=3.0, spec=0.5, grime=0.45),
    pipe=dict(CLASSES['metal'], colour=(200, 60, 200), about='the exhaust manifold and its pipe: steel',
              detail=4.0, spec=0.4, grime=0.5),
    brass=dict(CLASSES['fittings'], colour=(230, 190, 60), about='the coolant pipe: brass', spec=0.55),
)

# Each band of the conversion's atlases, classed by its rectangle.
ATLAS = json.load(open(os.path.join(SOURCE, 'atlas.json')))
REGIONS = [dict(skin=skin, rect=tuple(rect), cls=cls) for skin, bands in sorted(ATLAS.items())
           for cls, rect in sorted(bands.items())]

SKINS = {
    # The wings and ailerons, doped linen over ribs: smooth ridges at a spacing guessed (0.30 m), as the
    # D.IV's are, square to the span, mirrored about the centre line.
    'wings': dict(source='wings.jpg', material='aircraft/%s/wings' % AIRCRAFT, parts=[('wings', None, 'ribbed')],
                  ribs=[ridge(ROUGHNESS, name='wings', objects=r'^wings$', span='z', mirror=True, spacing=0.30,
                              offset=0.0)]),
    # The fuselage and tail, the cowl, the radiator, the struts, the undercarriage and the fittings.
    'fuselage': dict(source='fuselage.jpg', material='aircraft/%s/fuselage' % AIRCRAFT,
                     parts=[('airframe', None, 'fabric')]),
    # The engine, the gun, the exhaust and the cockpit.
    'engine': dict(source='engine.jpg', material='aircraft/%s/engine' % AIRCRAFT, parts=[('engine', None, 'fittings')],
                   edge_fade=(1.0, 2.0)),
    'propeller': dict(source='propeller.jpg', material='aircraft/%s/propeller' % AIRCRAFT,
                      parts=[('propeller', None, 'prop')]),
    'wires': dict(source='wires.jpg', material='aircraft/%s/wires' % AIRCRAFT, parts=[('wires', None, 'fittings')]),
}

# The cockpit's padded rim, in leather of its own (acleather.py): the engine skin's ring about the
# cockpit's opening, in the OBJ's axes (x toward the nose, y up, z toward the left wing).
RIMS = [dict(name='cockpit', material='engine', box=((0.98, 0.62, -0.31), (1.65, 0.85, 0.31)))]

MATERIALS = [
    (r'wings|fuselage|wires', dict(hardness=2.0, specularity=1.5)),
    (r'engine|propeller', dict(hardness=2.5, specularity=2.0)),
    (r'gun_jacket', dict(hardness=2.5, specularity=2.0)),
    (r'glass', dict(hardness=3.0, specularity=6.0)),
    COAMING,
]
