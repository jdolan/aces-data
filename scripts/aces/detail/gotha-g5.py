"""The Gotha G.V: what each texel is made of, and where it is worn and dirtied. See acdetail.py.

Two Mercedes D.IVa pushers on the wings: their oil goes aft onto the wings' trailing edges and
the tail. The engines' and guns' textures are each shared, and laid in the texture. Some of its faces
tile a texture many times over, and are left out of its texels' places (max_uv_span)."""
from shared import COAMING, FG, from_surfaces, places, grey, hue, dark

AIRCRAFT = 'gotha-g5'

globals().update(places(AIRCRAFT))
PATCHES = 9

SKINS = {
    # The nacelles' shells (their side views, and the panels aircraft/gotha-g5/edges.py laid out) take half the
    # grime: at the fuselage's strength their paint was all brown blotches.
    'texture': dict(classes=from_surfaces(*FG), max_uv_span=3.0,
                    regions=[dict(rect=(1980, 2800, 3160, 3580), grime=0.5), dict(rect=(1032, 3600, 1620, 3832), grime=0.5)]),
    'interior': dict(classes=from_surfaces(), positional=False, max_uv_span=3.0),
    'panel': dict(classes=from_surfaces(), positional=False, max_uv_span=3.0),
    'engine': dict(classes=['iron'], positional=False, oil=0.9, max_uv_span=3.0),
    'guns': dict(classes=['blued'], positional=False, machining=2.0, max_uv_span=3.0),
    'coaming': dict(COAMING, max_uv_span=3.0),
}
