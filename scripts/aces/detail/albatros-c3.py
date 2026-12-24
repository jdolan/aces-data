"""The Albatros C.III: what each texel is made of, and where it is worn and dirtied. See acdetail.py.

Its Mercedes D.III's exhaust pipe is on the right, its plywood fuselage varnished where the paint leaves the wood. Its
Spandau and its observer's Parabellum have a texture each."""
from shared import FG, WOOD_HUE, from_surfaces, hue, places

AIRCRAFT = 'albatros-c3'

globals().update(places(AIRCRAFT, exhausts='right'))
PATCHES = 6

SKINS = {
    'albatros_ciii_f': dict(classes=from_surfaces(*FG, ('exhaust', dict(any_parts=r'/exhaust$')))),
    'albatros_ciii_w': dict(classes=from_surfaces()),
    'wood2': dict(classes=from_surfaces(), positional=False),
    # their finishes as Jay set them in the aircraft viewer
    'mercedes160': dict(classes=from_surfaces(*FG, ('exhaust', dict(any_parts=r'/exhaust$'))),
                        finish=dict(roughness=3, hardness=2, specularity=3.25)),
    'spandau': dict(classes=['blued'], positional=False, finish=dict(roughness=2, hardness=2.52, specularity=3.5)),
    # the stock is wood, and the rest of it blued steel
    'parabellum': dict(classes=['blued', ('lacquer', dict(select=hue(*WOOD_HUE)))], positional=False,
                       finish=dict(roughness=1.87, hardness=1.81, specularity=3.25)),
}
