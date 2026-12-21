"""The Albatros D.III's liveries: see aclivery.py. Each is one of FlightGear's, painted whole by its author on the
model's own layout, a fuselage (fuse) and a wing (wings1) texture: each is its upscale (scripts/aces/aircraft/
albatros-d3/upscale.sh), laid over the clean skin, and acdetail.py wears it as it wears the default. The clean
fuselage is the factory livery's (surfaces/albatros-d3.py), so that no livery's markings stand in the relief or the
grime that every livery shares. The default wears factory-2, DEFAULT_LIVERY."""
import os

AIRCRAFT = 'albatros-d3'
UP = os.path.join(os.environ.get('ACES_SOURCES', '~/Coding/aces-sources'), 'albatros-d3', 'up')


def whole(fuse, wings):
    """A livery of FlightGear's fuselage and wing textures, by their upscales' names."""
    return {'fuse': [dict(op='image', image=os.path.join(UP, fuse + '.png'))],
            'wings1': [dict(op='image', image=os.path.join(UP, wings + '.png'))]}


ABOUT, LIVERIES = {}, {}

ABOUT['krefft'] = ("An Albatros D.III of Jasta 11, spring 1917, probably Konstantin Krefft's, the Staffel's technical "
                   "officer: a red nose, a red snake line along the sides and top of a varnished fuselage, and a "
                   "red-edged white band. The model's own paint; its D.2958 is the decal sheets' serial for this "
                   "machine, which is disputed, as is its pilot.")
LIVERIES['krefft'] = whole('fuse', 'wings1')

ABOUT['richthofen'] = ("Manfred von Richthofen's red Albatros D.III of Jasta 11, spring 1917, as FlightGear's livery paints "
                       "it: red all over but the wings' pale blue undersides, the crosses kept.")
LIVERIES['richthofen'] = whole('mvrfuses', 'mvrwings')

ABOUT['jasta5'] = ("An Albatros D.III of Jasta 5: a varnished fuselage, the tail green, edged in red, with blue and white "
                   "Bavarian lozenges on the fin and rudder.")
LIVERIES['jasta5'] = whole('Jasta5F', 'Jasta5W')

ABOUT['factory'] = ("The Albatros D.III as it left the factory: a varnished fuselage, and the wings green and mauve above "
                    "and pale blue below.")
LIVERIES['factory'] = whole('basefuses', 'basewings')

ABOUT['factory-2'] = ("The Albatros D.III as it left the factory, with its wings green and brown above and pale blue "
                      "below.")
LIVERIES['factory-2'] = whole('basefuses2', 'basewings2')
DEFAULT_LIVERY = 'factory-2'

ABOUT['voss'] = ("Werner Voss's Albatros D.III of Jasta Boelcke, spring 1917: a varnished fuselage with a red heart, "
                 "and a white swastika, the old good-luck sign, in a green wreath.")
LIVERIES['voss'] = whole('vossfuses', 'vosswings')
