"""The Fokker D.VIII: what each of its parts is made of, and how each looks. See acsurfaces.py.

Its conversion (scripts/aces/aircraft/fokker-d8/convert.py) gave every face texture coordinates of its
own, one place on the model to each texel, and packed the charts of each class into a band of rows of
its own: the clean skins' atlas.json records the bands, which REGIONS classes by rectangle. Its source is
the clean skins themselves, the paint the conversion laid by place."""
import json, os
from common import CLASSES, ridge

AIRCRAFT = 'fokker-d8'

HERE = os.path.dirname(os.path.abspath(__file__))
SOURCE = os.path.normpath(os.path.join(HERE, '..', '..', '..', 'src', 'aces', 'aircraft', AIRCRAFT))

# The relief as the engine draws it, the D.IV's (see LIVERIES.md).
ROUGHNESS = 2.0

# Each band of the conversion's atlases, classed by its rectangle.
ATLAS = json.load(open(os.path.join(SOURCE, 'atlas.json')))
REGIONS = [dict(skin=skin, rect=tuple(rect), cls=cls) for skin, bands in sorted(ATLAS.items())
           for cls, rect in sorted(bands.items())]


def skin(name, cls, **kw):
    return dict(source=name + '.jpg', material='aircraft/%s/%s' % (AIRCRAFT, name), parts=[(name, None, cls)], **kw)


# The fabric is printed in its colours, so nothing of its paint is relief: no edge of a polygon stands up.
CLASSES = dict(CLASSES, **{c: dict(CLASSES[c], detail=0.0) for c in ('fabric', 'ribbed')})

SKINS = {
    # The wing is skinned in plywood, smooth; its ailerons are fabric.
    'wings': skin('wings', 'plywood'),
    # finishes.py takes the struts, tyres and fittings off it, onto materials of their own
    'fuselage': skin('fuselage', 'fabric', rewooded=True),
    'fabric': skin('fabric', 'fabric'),
    # The tailplane and elevator, doped linen over ribs that run fore and aft, at a spacing guessed
    # (0.25 m), mirrored about the centre line.
    # Half the drawn height: the tailplane lies level in the sun, where 0.25 m ribs at full height banded it.
    'tail': skin('tail', 'ribbed', ribs=[ridge(ROUGHNESS, 0.5, name='tail', objects=r'^tail$', span='z', mirror=True,
                                               spacing=0.25, offset=0.0)]),
    'propeller': skin('propeller', 'prop'),
    # The rotary's cylinders and crankcase and the guns, whose faces all sample the middle of a texture
    # of one colour.
    'iron': skin('iron', 'fittings'),
    'alloy': skin('alloy', 'fittings'),
}

# Hardness and specularity are what Jay saved from the viewer, material by material.
MATERIALS = [
    (r'wings', dict(hardness=1.0, specularity=2.5)),
    (r'fuselage', dict(hardness=1.0, specularity=3.25)),
    (r'fabric', dict(hardness=1.0, specularity=2.25)),
    (r'tail(-[a-z0-9]+)?', dict(hardness=1.0, specularity=1.25)),                                 # and its liveries'
    (r'propeller', dict(hardness=1.0, specularity=3.25)),
    (r'iron', dict(hardness=1.0, specularity=2.0)),
    (r'alloy', dict(hardness=1.0, specularity=2.25)),
    (r'gun', dict(hardness=2.5, specularity=2.0)),
    # the steel tubes' paint, which finishes.py writes whole
    (r'tube', dict()),
    # the Dr.I's cockpit, as the Dr.I's recipes made it
    (r'(brushed_alloy|dirtmap|wood1)(_[0-9a-f]{6})?|spring|dials', dict()),
]
