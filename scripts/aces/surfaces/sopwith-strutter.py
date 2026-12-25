"""The Sopwith 1 1/2 Strutter: what each of its parts is made of, and how each looks. See acsurfaces.py.

Its conversion (scripts/aces/aircraft/mgg8.py) gave every face texture coordinates of its own, one place
on the model to each texel, and packed the charts of each class into a band of rows of its own: the clean
skins' atlas.json records the bands, which REGIONS classes by rectangle. Its source is the clean skins
themselves: the maker's khaki paint and markings, laid by place."""
import json, os
from common import CLASSES, ridge

AIRCRAFT = 'sopwith-strutter'

HERE = os.path.dirname(os.path.abspath(__file__))
SOURCE = os.path.normpath(os.path.join(HERE, '..', '..', '..', 'src', 'aces', 'aircraft', AIRCRAFT))

# The relief as the engine draws it, the D.IV's (see LIVERIES.md).
ROUGHNESS = 2.0

CLASSES = dict(CLASSES,
               ribbed=dict(CLASSES['ribbed'], detail=4.0),
               # the maker's paint is soft: raised as relief at the fleet's strength it is a smeared weave
               fabric=dict(CLASSES['fabric'], detail=3.0),
               leather=dict(colour=(140, 70, 40), about='the coamings and the seat: leather; a grain', detail=8.0,
                            spec=0.3, grime=0.4))

# Each band of the conversion's atlases, classed by its rectangle.
ATLAS = json.load(open(os.path.join(SOURCE, 'atlas.json')))
REGIONS = [dict(skin=skin, rect=tuple(rect), cls=cls) for skin, bands in sorted(ATLAS.items())
           for cls, rect in sorted(bands.items())]


def skin(name, cls, **kw):
    return dict(source=name + '.jpg', material='aircraft/%s/%s' % (AIRCRAFT, name), parts=[(name, None, cls)], **kw)


# The wings' ribs, fore and aft, every 0.32 m, mirrored about the centre line. At the fleet's strength each rib
# threw a dark band a hand wide across the khaki: half of it on the wings, and a third on the tail, whose upright
# rudder shows the same relief far more strongly.
RIBS = dict(span='z', mirror=True, spacing=0.32, offset=0.16)

SKINS = {
    'wings': skin('wings', 'ribbed', ribs=[ridge(ROUGHNESS, 0.5, name='wings', objects=r'^wings$', **RIBS)]),
    'tail': skin('tail', 'ribbed', ribs=[ridge(ROUGHNESS, 0.33, name='tail', objects=r'^tail$', **RIBS)]),
    'fuselage': skin('fuselage', 'fabric'),
    'fittings': skin('fittings', 'strut'),
    'propeller': skin('propeller', 'prop'),
    'dials': skin('dials', 'gauge'),
    'parabellum': skin('parabellum', 'gunmetal'),
    # the engines' and the small fittings' faces all sample the middle of a texture of one colour
    'iron': skin('iron', 'fittings'),
    'alloy': skin('alloy', 'fittings'),
    'brass': skin('brass', 'fittings'),
    'gun': skin('gun', 'gunmetal'),
}

MATERIALS = [
    (r'wings|fuselage|tail(-[a-z0-9]+)?', dict(hardness=2.0, specularity=1.5)),
    (r'fittings|parabellum|iron|alloy|brass|gun', dict(hardness=2.0, specularity=2.0)),
    (r'dials', dict(hardness=2.5, specularity=3.0)),
    (r'glass', dict()),                       # the windscreen, blended, as an aircraft's glass is
    # the engine's, cowling's, wheels' and propeller's own, which aircraft/sopwith-strutter/metals.py writes whole,
    # last: the same values
    (r'cylinder', dict(roughness=1.0, hardness=1.5, specularity=2.0)),
    (r'cowl', dict(roughness=0.5, hardness=1.25, specularity=2.0)),
    (r'cabin', dict(roughness=1.0, hardness=1.0, specularity=1.5)),
    (r'tyre', dict(roughness=1.0, hardness=0.6, specularity=1.0)),
    (r'cover|paint', dict(roughness=1.0, hardness=1.0, specularity=1.25)),
    (r'steel', dict(roughness=0.7, hardness=1.0, specularity=1.5)),
    (r'gunstock', dict(roughness=1.0, hardness=1.0, specularity=2.5)),
    (r'propeller', dict(roughness=0.75, hardness=1.0, specularity=3.0)),
]
