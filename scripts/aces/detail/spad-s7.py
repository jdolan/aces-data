"""The SPAD VII: what each texel is made of, and where it is worn and dirtied. See acdetail.py.

Its Hispano-Suiza's exhausts are its own parts, stubs each side of the cowl."""
from shared import COAMING, FG, from_surfaces, places, grey, hue, dark

AIRCRAFT = 'spad-s7'

globals().update(places(AIRCRAFT))
WHEELS = []                                     # the wheels' mud was the speckle under the wings
PATCHES = 6



SKINS = {
    'texture': dict(classes=from_surfaces(),
                    # chips and scratches read as white flecks in the sun: few
                    wear=0.05, scratches=0.1,
                    # the grime that suits the sunlit top read as brown blotches under the wings and the belly
                    grime=0.15,
                    finish=dict(roughness=1.5, hardness=1.0, specularity=3.25)),     # the fabric, as Jay saved it
    'interior': dict(classes=from_surfaces()),
    'coaming': COAMING,
}
