"""The Sopwith Triplane: what each of its parts is made of, and how each looks. See acsurfaces.py.

Its conversion (scripts/aces/aircraft/mgg8.py) gave every face texture coordinates of its own, one place
on the model to each texel, and packed the charts of each class into a band of rows of its own: the clean
skins' atlas.json records the bands, which REGIONS classes by rectangle. Its source is the clean skins
themselves: the maker's khaki paint and markings, laid by place."""
import json, os
from common import CLASSES, ridge

AIRCRAFT = 'sopwith-triplane'

HERE = os.path.dirname(os.path.abspath(__file__))
SOURCE = os.path.normpath(os.path.join(HERE, '..', '..', '..', 'src', 'aces', 'aircraft', AIRCRAFT))

# The relief as the engine draws it, the D.IV's (see LIVERIES.md).
ROUGHNESS = 2.0

# The ribs, far fainter than the fleet's 30 degrees, as the Pup's are, which is the same maker's wing: at 10 degrees
# each rib's broad ridge shaded as a dark band across the wing; at 3 the ribs show and no band does.
RIB_LIMIT = 3.0

CLASSES = dict(CLASSES,
               # the source's painted mottle, raised as relief, read as stucco on the linen: a quarter of it
               ribbed=dict(CLASSES['ribbed'], detail=1.0),
               fabric=dict(CLASSES['fabric'], detail=1.5),
               leather=dict(colour=(140, 70, 40), about='the coamings and the seat: leather; a grain', detail=8.0,
                            spec=0.3, grime=0.4))

# Each band of the conversion's atlases, classed by its rectangle.
ATLAS = json.load(open(os.path.join(SOURCE, 'atlas.json')))
REGIONS = [dict(skin=skin, rect=tuple(rect), cls=cls) for skin, bands in sorted(ATLAS.items())
           for cls, rect in sorted(bands.items())]


def skin(name, cls, **kw):
    return dict(source=name + '.jpg', material='aircraft/%s/%s' % (AIRCRAFT, name), parts=[(name, None, cls)], **kw)


# The ribs, fore and aft, mirrored about the centre line, where the source's own normal map draws them: the wings'
# every 0.29 m from 0.15, the tailplane's every 0.20 m from 0.12.
RIBS = dict(span='z', mirror=True, spacing=0.29, offset=0.15)
TAIL = dict(span='z', mirror=True, spacing=0.20, offset=0.12)

SKINS = {
    'wings': skin('wings', 'ribbed', ribs=[ridge(ROUGHNESS, name='wings', objects=r'^wings$', **RIBS)]),
    'tail': skin('tail', 'ribbed', ribs=[ridge(ROUGHNESS, name='tail', objects=r'^tail$', **TAIL)]),
    'fuselage': skin('fuselage', 'fabric'),
    'fittings': skin('fittings', 'strut'),
    'propeller': skin('propeller', 'prop'),
    'dials': skin('dials', 'gauge'),
    # the engine's and the small fittings' faces all sample the middle of a texture of one colour
    'iron': skin('iron', 'fittings'),
    'alloy': skin('alloy', 'fittings'),
    'brass': skin('brass', 'fittings'),
    'gun': skin('gun', 'gunmetal'),
}

MATERIALS = [
    # the instruments and controls, which are the X-Plane Triplane's (scripts/aces/acfittings.py): as Jay saved them
    (r'board|cockpit|dash|gauges|sight|sightglass_glass', dict()),
    (r'(wings|fuselage|tail)(-[a-z0-9-]+)?', dict(hardness=2.0, specularity=1.5)),
    (r'fittings|iron|alloy|brass|gun', dict(hardness=2.0, specularity=2.0)),
    (r'propeller|dials', dict(hardness=2.5, specularity=3.0)),
    # aircraft/sopwith-triplane/finishes.py's own, which writes them whole: its FINISH holds the same
    (r'cowl', dict(roughness=0.5, hardness=1.75, specularity=2.0)),
    (r'disc', dict(roughness=1.0, hardness=1.0, specularity=1.25)),
    (r'black', dict(roughness=0.5, hardness=1.5, specularity=1.5)),
    (r'glass', dict()),                       # the windscreen, blended, as an aircraft's glass is
]
