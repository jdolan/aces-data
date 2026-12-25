"""The Albatros C.III's liveries: see aclivery.py. Its one livery besides the model's own is FlightGear's, painted
whole by its author on the model's layout, a fuselage (albatros_ciii_f) and a wing (albatros_ciii_w) texture: each is
its upscale (scripts/aces/aircraft/albatros-c3/upscale.sh), cleaned as the default's is (clean.py), laid over the clean skin, and acdetail.py wears it as it
wears the default, the model's own albatros_ciii_F and albatros_ciii_w."""
import os

AIRCRAFT = 'albatros-c3'
UP = os.path.join(os.environ.get('ACES_SOURCES', '~/Coding/aces-sources'), 'albatros-c3', 'up')


def whole(fuse, wings):
    """A livery of FlightGear's fuselage and wing textures, by their upscales' names."""
    return {'albatros_ciii_f': [dict(op='image', image=os.path.join(UP, fuse + '-clean.png'))],
            'albatros_ciii_w': [dict(op='image', image=os.path.join(UP, wings + '-clean.png'))]}


ABOUT, LIVERIES = {}, {}

ABOUT['c1359'] = ("An Albatros C.III of 1916 as FlightGear paints it, its fin's serial C.159/16, though FlightGear "
                  "names the livery 1359: the wings' and the fuselage's undersides pale blue, the upper surfaces in "
                  "clear-doped linen, with a white band slanting across the fuselage behind the observer, and a cross "
                  "on a white field on each side.")
LIVERIES['c1359'] = whole('ciii1359-16F', 'ciii1359-16W')
