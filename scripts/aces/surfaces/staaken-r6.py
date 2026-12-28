"""The Zeppelin-Staaken R.VI: what each of its parts is made of, and how each looks. See acsurfaces.py.

Its conversion (scripts/aces/aircraft/mgg8.py) gave every face texture coordinates of its own, one place
on the model to each texel, and packed the charts of each class into a band of rows of its own: the clean
skins' atlas.json records the bands, which REGIONS classes by rectangle. Its source is the clean skins
themselves: the maker's night paint, laid by place."""
import json, os
from common import CLASSES, ridge

AIRCRAFT = 'staaken-r6'

HERE = os.path.dirname(os.path.abspath(__file__))
SOURCE = os.path.normpath(os.path.join(HERE, '..', '..', '..', 'src', 'aces', 'aircraft', AIRCRAFT))

# The relief as the engine draws it, the D.IV's (see LIVERIES.md).
ROUGHNESS = 2.0

CLASSES = dict(CLASSES,
               # the paint's hexagons are colour, not shape: raised as relief, they turn the fabric to stucco
               ribbed=dict(CLASSES['ribbed'], detail=1.5),
               fabric=dict(CLASSES['fabric'], detail=1.5),
               leather=dict(colour=(140, 70, 40), about='the coamings and the seat: leather; a grain', detail=8.0,
                            spec=0.3, grime=0.4))

# Each band of the conversion's atlases, classed by its rectangle.
ATLAS = json.load(open(os.path.join(SOURCE, 'atlas.json')))
REGIONS = [dict(skin=skin, rect=tuple(rect), cls=cls) for skin, bands in sorted(ATLAS.items())
           for cls, rect in sorted(bands.items())]


def skin(name, cls, **kw):
    return dict(source=name + '.jpg', material='aircraft/%s/%s' % (AIRCRAFT, name), parts=[(name, None, cls)], **kw)


# The wings' ribs, fore and aft, every 0.45 m, mirrored about the centre line.
# On the surviving AEG G.IV (photos/aeg-g4/AEG_GIV_57418_2011-10-08_Andre_Gerwing_Collection_ID_000008.jpg) the ribs
# are a line of tape and a gentle rise, no more: softer than the fleet's; and softer again on the tail, whose
# upright fins and rudders show a relief several times as strongly as a wing does.
# the ribs show under the polygons only as faint fine lines (photos/staaken-r6/r27-16-nacelle-wheels-wing-underside.jpg):
# at the common limit of 30 degrees their flanks shade as broad dark bands across the wings
RIB_LIMIT = 14.0
RIBS = dict(span='z', mirror=True, spacing=0.45, offset=0.22, scale=0.6)
TAIL_RIBS = dict(RIBS, scale=0.35)

SKINS = {
    'wings': skin('wings', 'ribbed', ribs=[ridge(ROUGHNESS, name='wings', objects=r'^wings$', **RIBS)]),
    'tail': skin('tail', 'ribbed', ribs=[ridge(ROUGHNESS, name='tail', objects=r'^tail$', **TAIL_RIBS)]),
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
    'exhaust': skin('exhaust', 'fittings'),
}

MATERIALS = [
    (r'wings|fuselage|tail(-[a-z0-9]+)?', dict(hardness=2.0, specularity=1.5)),
    (r'fittings|parabellum|iron|alloy|brass|gun|exhaust', dict(hardness=2.0, specularity=2.0)),
    (r'dials', dict(hardness=2.5, specularity=3.0)),
    (r'propeller', dict(roughness=0.35, hardness=1.0, specularity=2.5)),
    (r'glass', dict()),                       # the cabin's windows, blended, as an aircraft's glass is
    # the exhausts', propellers', wheels' and guns' own, which aircraft/staaken-r6/metals.py writes whole, last: the
    # same values
    (r'stack', dict(roughness=1.0, hardness=1.0, specularity=1.5)),
    (r'gunjacket', dict(roughness=1.0, hardness=1.25, specularity=2.0)),
    (r'gunstock', dict(roughness=1.0, hardness=1.0, specularity=2.5)),
    (r'disc', dict(roughness=1.0, hardness=1.0, specularity=1.25)),
    # the cabin's own, which aircraft/staaken-r6/cabin.py writes whole, maps and all: left as they are
    (r'cabin|boards|cloth|panel|leather', dict()),
]
