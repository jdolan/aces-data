"""The Sopwith Snipe: what each of its parts is made of, and how each looks. See acsurfaces.py.

Its conversion (scripts/aces/aircraft/mgg8.py) gave every face texture coordinates of its own, one place
on the model to each texel, and packed the charts of each class into a band of rows of its own: the clean
skins' atlas.json records the bands, which REGIONS classes by rectangle. Its source is the clean skins
themselves: the paint of 1918 that aircraft/sopwith-snipe/livery.py lays on them, PC10 and clear-doped linen,
and the maker's markings, laid by place."""
import json, os
from common import CLASSES, ridge

AIRCRAFT = 'sopwith-snipe'

HERE = os.path.dirname(os.path.abspath(__file__))
SOURCE = os.path.normpath(os.path.join(HERE, '..', '..', '..', 'src', 'aces', 'aircraft', AIRCRAFT))

# The ribs' flanks, in degrees: far softer than the fleet's 30, which stood as dark bands across the fabric.
# The Smithsonian's E8082 and the airworthy F2367 show their ribs as faint lines, with hardly a shadow, above and
# below (photos/sopwith-snipe/nasm-10192.jpg, nasm-palt-2014.jpg, f2367-wb-1.jpg).
RIB_LIMIT = 14.0

# The relief as the engine draws it, the D.IV's (see LIVERIES.md).
ROUGHNESS = 2.0

# The maker's paint is flat, with thin drawn rib and panel lines: raised as relief, its mottle
# reads as stucco and its lines as trenches, so little of it is.
CLASSES = dict(CLASSES,
               ribbed=dict(CLASSES['ribbed'], detail=1.0),
               fabric=dict(CLASSES['fabric'], detail=1.5),
               metal=dict(CLASSES['metal'], detail=1.0),
               leather=dict(colour=(140, 70, 40), about='the coamings and the seat: leather; a grain', detail=8.0,
                            spec=0.3, grime=0.4))

# Each band of the conversion's atlases, classed by its rectangle.
ATLAS = json.load(open(os.path.join(SOURCE, 'atlas.json')))
REGIONS = [dict(skin=skin, rect=tuple(rect), cls=cls) for skin, bands in sorted(ATLAS.items())
           for cls, rect in sorted(bands.items())]


def skin(name, cls, **kw):
    return dict(source=name + '.jpg', material='aircraft/%s/%s' % (AIRCRAFT, name), parts=[(name, None, cls)], **kw)


# The wings' ribs, fore and aft, every 0.32 m, mirrored about the centre line.
# At a third of the fleet's strength: the limit above caps their flanks, but the sag between them still shaded each
# bay as a band under a low sun, which neither photographed machine shows.
RIBS = dict(span='z', mirror=True, spacing=0.32, offset=0.16, scale=0.35)

SKINS = {
    'wings': skin('wings', 'ribbed', ribs=[ridge(ROUGHNESS, name='wings', objects=r'^wings$', **RIBS)]),
    'tail': skin('tail', 'ribbed', ribs=[ridge(ROUGHNESS, name='tail', objects=r'^tail$', **RIBS)]),
    'fuselage': skin('fuselage', 'fabric'),
    'fittings': skin('fittings', 'strut'),
    'propeller': skin('propeller', 'prop'),
    'dials': skin('dials', 'gauge'),
    # the engines' and the small fittings' faces all sample the middle of a texture of one colour
    'iron': skin('iron', 'fittings'),
    'alloy': skin('alloy', 'fittings'),
    'brass': skin('brass', 'fittings'),
    'gun': skin('gun', 'gunmetal'),
}

MATERIALS = [
    (r'nose(-[A-Za-z0-9_-]+)?', {}),            # the metal's own, which the detail recipe writes (acnose.py)
    (r'wings|fuselage|tail(-[a-z0-9]+)?', dict(hardness=2.0, specularity=1.5)),
    (r'fittings|iron|alloy|brass|gun', dict(hardness=2.0, specularity=2.0)),
    (r'dials', dict(hardness=2.5, specularity=3.0)),
    (r'propeller', dict(roughness=0.75, hardness=1.25, specularity=3.0)),
    (r'glass', dict()),                       # the windscreen, blended, as an aircraft's glass is
    # the struts', wheel covers', skid's and airscrew's own, which aircraft/sopwith-snipe/finishes.py writes whole,
    # last: the same values
    (r'strut', dict(roughness=1.0, hardness=1.25, specularity=1.5)),
    (r'disc', dict(roughness=1.0, hardness=1.0, specularity=1.25)),
    (r'skid', dict(roughness=1.0, hardness=1.0, specularity=2.5)),
    (r'vickers', dict(roughness=0.7, hardness=1.5, specularity=2.0)),
    (r'board', dict(roughness=1.0, hardness=1.5, specularity=2.0)),
    (r'hub', dict(roughness=0.5, hardness=2.0, specularity=2.5)),
]
