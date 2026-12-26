"""The Sopwith 5F.1 Dolphin: what each of its parts is made of, and how each looks. See acsurfaces.py.

Its conversion (scripts/aces/aircraft/mgg8.py) gave every face texture coordinates of its own, one place
on the model to each texel, and packed the charts of each class into a band of rows of its own: the clean
skins' atlas.json records the bands, which REGIONS classes by rectangle. Its source is the clean skins
themselves: the maker's khaki paint and markings, laid by place."""
import json, os
from common import CLASSES, ridge

AIRCRAFT = 'sopwith-dolphin'

HERE = os.path.dirname(os.path.abspath(__file__))
SOURCE = os.path.normpath(os.path.join(HERE, '..', '..', '..', 'src', 'aces', 'aircraft', AIRCRAFT))

# The relief as the engine draws it, the D.IV's (see LIVERIES.md).
ROUGHNESS = 2.0
# The RAF Museum's C3988 shows low ridges on the lower wing's top at a raking angle, and under the upper wing flat
# linen with the ribs marked by their tapes' lines alone (photos/sopwith-dolphin/hendon-wing-top-tail-right.jpg,
# hendon-underside-lower-wing-left.jpg). acsurfaces.py softens a ridge's flanks to this limit and no further, so
# ridges as wide as these shade as broad dark bands at 30 and at 22 alike: at 8 they are low ridges.
RIB_LIMIT = 8.0

CLASSES = dict(CLASSES,
               # the source's paint is mottled and streaked: raised as relief it is stucco on flat linen
               ribbed=dict(CLASSES['ribbed'], detail=1.5),
               fabric=dict(CLASSES['fabric'], detail=1.5),
               # the nose's panels are painted sheet: no relief from the paint but its lines (aircraft/.../paint.py)
               metal=dict(CLASSES['metal'], detail=1.0),
               leather=dict(colour=(140, 70, 40), about='the coamings and the seat: leather; a grain', detail=8.0,
                            spec=0.3, grime=0.4))

# Each band of the conversion's atlases, classed by its rectangle.
ATLAS = json.load(open(os.path.join(SOURCE, 'atlas.json')))
REGIONS = [dict(skin=skin, rect=tuple(rect), cls=cls) for skin, bands in sorted(ATLAS.items())
           for cls, rect in sorted(bands.items())]


def skin(name, cls, **kw):
    return dict(source=name + '.jpg', material='aircraft/%s/%s' % (AIRCRAFT, name), parts=[(name, None, cls)], **kw)


# The wings' ribs, fore and aft, every 0.32 m, mirrored about the centre line. The paint marks each with a line
# already, so their relief is softer than the fleet's: both together read as stripes.
RIBS = dict(span='z', mirror=True, spacing=0.32, offset=0.16, scale=0.65)

SKINS = {
    'wings': skin('wings', 'ribbed', ribs=[ridge(ROUGHNESS, name='wings', objects=r'^wings$', **RIBS)]),
    'tail': skin('tail', 'ribbed', ribs=[ridge(ROUGHNESS, name='tail', objects=r'^tail$', **RIBS)]),
    'fuselage': skin('fuselage', 'fabric'),
    'fittings': skin('fittings', 'strut'),
    'propeller': skin('propeller', 'prop'),
    'dials': skin('dials', 'gauge'),
    # the engines' and the small fittings' faces all sample the middle of a texture of one colour
    'alloy': skin('alloy', 'fittings'),
    'gun': skin('gun', 'gunmetal'),
    'exhaust': skin('exhaust', 'fittings'),
}

MATERIALS = [
    (r'nose(-[A-Za-z0-9_-]+)?', {}),            # the metal's own, which the detail recipe writes (acnose.py)
    (r'(wings|fuselage|tail)(-[a-z0-9]+)?', dict(hardness=2.0, specularity=1.5)),
    (r'fittings|alloy|gun|exhaust', dict(hardness=2.0, specularity=2.0)),
    (r'dials', dict(hardness=2.5, specularity=3.0)),
    # the airscrew's own picture, which aircraft/sopwith-dolphin/finishes.py writes whole, last: the same values
    (r'propeller', dict(roughness=0.5, hardness=1.25, specularity=3.0)),
    # finishes.py's own: painted metal, burnt steel, the wheel covers' fabric. Their .mat files are its own.
    (r'cowl|tubes|manifold|disc|spruce', {}),
    (r'glass', dict()),                       # the windscreen, blended, as an aircraft's glass is
]
