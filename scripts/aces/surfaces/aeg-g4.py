"""The AEG G.IV: what each of its parts is made of, and how each looks. See acsurfaces.py.

Its conversion (scripts/aces/aircraft/mgg8.py) gave every face texture coordinates of its own, one place
on the model to each texel, and packed the charts of each class into a band of rows of its own: the clean
skins' atlas.json records the bands, which REGIONS classes by rectangle. Its source is the clean skins
themselves: the maker's night paint, printed hexagons, laid by place."""
import json, os
from common import CLASSES, ridge, COAMING

AIRCRAFT = 'aeg-g4'

HERE = os.path.dirname(os.path.abspath(__file__))
SOURCE = os.path.normpath(os.path.join(HERE, '..', '..', '..', 'src', 'aces', 'aircraft', AIRCRAFT))

# The relief as the engine draws it, the D.IV's (see LIVERIES.md).
ROUGHNESS = 2.0

CLASSES = dict(CLASSES,
               # the hexagons are printed, with pale edges that are no relief: little detail from the paint
               ribbed=dict(CLASSES['ribbed'], detail=3.0),
               fabric=dict(CLASSES['fabric'], detail=6.0),
               leather=dict(colour=(140, 70, 40), about='the coamings and the seat: leather; a grain', detail=8.0,
                            spec=0.3, grime=0.4))

# Each band of the conversion's atlases, classed by its rectangle.
ATLAS = json.load(open(os.path.join(SOURCE, 'atlas.json')))
REGIONS = [dict(skin=skin, rect=tuple(rect), cls=cls) for skin, bands in sorted(ATLAS.items())
           for cls, rect in sorted(bands.items())]


def skin(name, cls, **kw):
    return dict(source=name + '.jpg', material='aircraft/%s/%s' % (AIRCRAFT, name), parts=[(name, None, cls)], **kw)


# The wings' ribs, fore and aft, every 0.34 m, mirrored about the centre line, where the maker paints them.
# The paint marks each with a pale tape already, so their relief is softer than the fleet's: both together read
# as stripes.
# Half the shared limit: under the night finish's sheen a steeper rib throws a dark band beside each tape, where the
# survivor's wings show their tapes and hardly a rib (Ottawa, AEG_GIV_57418_2011-10-08_Andre_Gerwing_Collection_ID_000008.jpg)
RIB_LIMIT = 15
RIBS = dict(span='z', mirror=True, spacing=0.34, offset=0.17, scale=0.65)

SKINS = {
    'wings': skin('wings', 'ribbed', ribs=[ridge(ROUGHNESS, name='wings', objects=r'^wings$', **RIBS)]),
    'tail': skin('tail', 'ribbed', ribs=[ridge(ROUGHNESS, name='tail', objects=r'^tail$', **RIBS)]),
    'fuselage': skin('fuselage', 'fabric'),
    'fittings': skin('fittings', 'strut'),
    'propeller': skin('propeller', 'prop'),
    'dials': skin('dials', 'gauge'),
    'parabellum': skin('parabellum', 'gunmetal'),
    # the engines' and the small fittings' faces all sample the middle of a texture of one colour
    'iron': skin('iron', 'fittings'),
    'alloy': skin('alloy', 'fittings'),
    'exhaust': skin('exhaust', 'fittings'),
}

# The three cockpits' padded rims, pieces of the fittings, in leather of their own (acleather.py): the nose
# gunner's ring, the pilot's and the rear gunner's.
RIMS = [dict(name='nose', material='fittings', box=((3.64, 0.28, -0.48), (4.60, 0.50, 0.48))),
        dict(name='pilot', material='fittings', box=((1.79, 0.32, -0.51), (2.97, 0.48, 0.51))),
        dict(name='rear', material='fittings', box=((0.39, 0.23, -0.57), (1.33, 0.43, 0.57)))]

MATERIALS = [
    COAMING,
    (r'wings|fuselage|tail(-[a-z0-9]+)?', dict(hardness=2.0, specularity=1.5)),
    (r'fittings|parabellum|iron|alloy|exhaust', dict(hardness=2.0, specularity=2.0)),
    (r'dials', dict(hardness=2.5, specularity=3.0)),
    (r'glass', dict()),
    # the engines', propellers' and guns' own, which aircraft/aeg-g4/metals.py writes whole, last: the same values
    (r'cylinder', dict(roughness=1.0, hardness=1.5, specularity=2.0)),
    (r'gunjacket', dict(roughness=1.0, hardness=1.25, specularity=2.0)),
    (r'crankcase', dict(roughness=1.25, hardness=1.25, specularity=2.0)),
    (r'radiator', dict(roughness=1.25, hardness=1.25, specularity=2.0)),
    (r'manifold', dict(roughness=1.25, hardness=1.0, specularity=1.5)),
    (r'gunstock|skid', dict(roughness=1.0, hardness=1.0, specularity=2.5)),
    (r'disc', dict(roughness=1.0, hardness=1.0, specularity=1.25)),
    (r'propeller', dict(roughness=0.3, hardness=1.25, specularity=3.0)),                       # the windscreen, blended, as an aircraft's glass is
]
