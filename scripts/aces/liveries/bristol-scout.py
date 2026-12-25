"""The Bristol Scout's liveries: see aclivery.py. The default is the model's own paint, the clean skin: A1789 in clear
doped linen, its cowl and forward panels bare aluminium. Its other is FlightGear's, painted whole by its author on the
model's layout, a fuselage (bristol1) and a wing (bristol2) texture, 2048 texels square as it comes, laid over the clean
skin, and acdetail.py wears it as it wears the default."""
import os

AIRCRAFT = 'bristol-scout'
LIVERIES_DIR = os.path.join(os.environ.get('ACES_SOURCES', '~/Coding/aces-sources'), 'bristol-scout', 'dl',
                            'Bristol-Scout', 'Models', 'Liveries')


# The fuselage's with its aluminium panels painted afresh, as the default's are, by aircraft/bristol-scout/panels.py.
WORK = os.path.join(os.environ.get('ACES_OUT', os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..',
                                                              '..', 'build', 'aircraft')), 'bristol-scout.work')


def whole(fuse, wings):
    """A livery of FlightGear's fuselage and wing textures, by their names in its Liveries."""
    return {'bristol1': [dict(op='image', image=os.path.join(WORK, fuse + '.png'))],
            'bristol2': [dict(op='image', image=os.path.join(LIVERIES_DIR, wings + '.png'))]}


ABOUT, LIVERIES = {}, {}

ABOUT['khaki'] = ("A1789 as the RFC finished its aircraft from 1916, FlightGear's 'late' livery: khaki-green PC10 dope over "
                  "the fuselage's linen and the wings' and tailplane's upper surfaces, clear doped linen beneath.")
LIVERIES['khaki'] = whole('Bristol1_late', 'Bristol2_late')
