"""The Rumpler C.IV: what each of its parts is made of, and how each looks. See acsurfaces.py.

Its conversion (scripts/aces/aircraft/mgg8.py) gave every face texture coordinates of its own, one place
on the model to each texel, and packed the charts of each class into a band of rows of its own: the clean
skins' atlas.json records the bands, which REGIONS classes by rectangle. Its source is the clean skins
themselves: the maker's paint, with its seams and lacing drawn in, laid by place."""
import json, os
from common import CLASSES, ridge
from acmaterials import DIELECTRIC

AIRCRAFT = 'rumpler-c4'

HERE = os.path.dirname(os.path.abspath(__file__))
SOURCE = os.path.normpath(os.path.join(HERE, '..', '..', '..', 'src', 'aces', 'aircraft', AIRCRAFT))

# The relief as the engine draws it, the D.IV's (see LIVERIES.md).
ROUGHNESS = 2.0

CLASSES = dict(CLASSES, leather=dict(colour=(140, 70, 40), about='the coamings and the seats: leather; a grain',
                                     detail=8.0, reflectance=DIELECTRIC, grime=0.4))
# Its weave is a third of the classes', as the Fokker D.VIII's: at theirs the fin read as sacking.
CLASSES = dict(CLASSES, **{c: dict(CLASSES[c], weave=0.008, tint_weave=0.008) for c in ('fabric', 'ribbed')})

# Each band of the conversion's atlases, classed by its rectangle.
ATLAS = json.load(open(os.path.join(SOURCE, 'atlas.json')))
REGIONS = [dict(skin=skin, rect=tuple(rect), cls=cls) for skin, bands in sorted(ATLAS.items())
           for cls, rect in sorted(bands.items())]


def skin(name, cls, **kw):
    return dict(source=name + '.jpg', material='aircraft/%s/%s' % (AIRCRAFT, name), parts=[(name, None, cls)], **kw)


# The wings' ribs, fore and aft, every 0.322 m, mirrored about the centre line: where the maker's normal
# maps mark them. A German aircraft's take smooth ridges, not tapes.
# The museum's machine (Munich, Deutsches Museum; photographs in aces-sources/photos/rumpler-c4) wears its lozenge on
# taut fabric whose ribs barely show, so the ribs are drawn gently.
RIB_LIMIT = 8.0
RIBS = dict(span='z', mirror=True, spacing=0.322, offset=0.248)

SKINS = {
    'wings': skin('wings', 'ribbed', ribs=[ridge(ROUGHNESS, name='wings', objects=r'^wings$', **RIBS)]),
    'tail': skin('tail', 'ribbed', ribs=[ridge(ROUGHNESS, name='tail', objects=r'^tail$', **RIBS)]),
    'fuselage': skin('fuselage', 'fabric'),
    'fittings': skin('fittings', 'strut'),
    'propeller': skin('propeller', 'prop'),
    'dials': skin('dials', 'gauge'),
    'parabellum': skin('parabellum', 'gunmetal'),
    # the engine's, the guns' and the small fittings' faces all sample the middle of a texture of one colour
    'iron': skin('iron', 'fittings'),
    'alloy': skin('alloy', 'fittings'),
    'brass': skin('brass', 'fittings'),
    'exhaust': skin('exhaust', 'fittings'),
}

MATERIALS = [
    (r'wings|fuselage|tail(-[a-z0-9]+)?', dict(specularity=1.5)),
    (r'fittings|parabellum|iron|alloy|gun|exhaust', dict(specularity=2.0)),
    (r'brass|propeller|dials', dict(specularity=3.0)),
    (r'cylinder|crankcase|gunjacket|gunstock|cowl|manifold|spinner|strut|wire', dict()),     # finishes.py's own, whole
    (r'glass', dict()),                       # the windscreen, blended, as an aircraft's glass is
]
