"""The SPAD VII: what each texel is made of, and where it is worn and dirtied. See acdetail.py.

Its Hispano-Suiza's exhausts are its own parts, stubs each side of the cowl."""
from shared import COAMING, FG, from_surfaces, places, grey, hue, dark

AIRCRAFT = 'spad-s7'

globals().update(places(AIRCRAFT))
PATCHES = 6



def engine_bay(P, N):
    return P['x'] > 1.62


SKINS = {
    'texture': dict(classes=from_surfaces(('paint', dict(parts=r'/fuselage$', where=engine_bay))),
                    # chips of bare metal and scratches read as white flecks on the nose's panels in the sun: few
                    wear=0.25, scratches=0.25,
                    finish=dict(roughness=1.5, hardness=1.0, specularity=3.25),      # the fabric, as Jay saved it
                    # the engine's panels, painted sheet (aircraft/spad-s7/finishes.py)
                    also=dict(texture_cowl=dict(roughness=1.0, hardness=1.5, specularity=2.25))),
    'interior': dict(classes=from_surfaces()),
    'coaming': COAMING,
}
