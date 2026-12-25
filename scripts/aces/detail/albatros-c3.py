"""The Albatros C.III: what each texel is made of, and where it is worn and dirtied. See acdetail.py.

Its Mercedes D.III's exhaust pipe is on the right, its plywood fuselage varnished where the paint leaves the wood. Its
Spandau and its observer's Parabellum have a texture each."""
from shared import FG, WOOD_HUE, from_surfaces, hue, places

AIRCRAFT = 'albatros-c3'

globals().update(places(AIRCRAFT, exhausts='right'))
PATCHES = 6
# the weathering's oil and grime lay grey and brown blotches over the wings and the plywood, which the source paints
# clean but for its rib lines
OIL = 0.3

SKINS = {
    # The plywood is classed wood, not lacquer: a lacquer's sharp gloss sparkles white where the sun grazes the turtle
    # deck. Its sheen is the material's hardness, which varnish.py raises, as the Albatros D.Va's does.
    'albatros_ciii_f': dict(classes=from_surfaces(*FG, ('exhaust', dict(any_parts=r'/exhaust$')),
                                                  ('wood', dict(surf='plywood', select=hue(*WOOD_HUE)))), grime=0.12),
    'albatros_ciii_w': dict(classes=from_surfaces(), grime=0.35),
    'wood2': dict(classes=from_surfaces(), positional=False),
    # their finishes as Jay set them in the aircraft viewer
    'mercedes160': dict(classes=from_surfaces(),
                        finish=dict(roughness=3, hardness=2, specularity=3.25)),
    'spandau': dict(classes=['blued'], positional=False, finish=dict(roughness=2, hardness=2.52, specularity=3.5)),
    # the stock is wood, and the rest of it blued steel
    'parabellum': dict(classes=['blued', ('lacquer', dict(select=hue(*WOOD_HUE)))], positional=False,
                       finish=dict(roughness=1.87, hardness=1.81, specularity=3.25)),
}
