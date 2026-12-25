"""The Albatros D.I's liveries: see aclivery.py. Each is one of FlightGear's, painted whole by its author on the
model's own layout, a fuselage (albd2_f) and a wing (albd2_w) texture: each is its upscale (scripts/aces/aircraft/
albatros-d1/upscale.sh), laid over the clean skin, and acdetail.py wears it as it wears the default, the model's own
albd2_F and albd2_W."""
import os

AIRCRAFT = 'albatros-d1'
UP = os.path.join(os.environ.get('ACES_SOURCES', '~/Coding/aces-sources'), 'albatros-d1', 'up')


def whole(fuse, wings):
    """A livery of FlightGear's fuselage and wing textures, by their upscales' names."""
    return {'albd2_f': [dict(op='image', image=os.path.join(UP, fuse + '_varnished.png'))],     # plywood.py's
            'albd2_w': [dict(op='image', image=os.path.join(UP, wings + '_clean.png'))]}     # plywood.py's too


ABOUT, LIVERIES = {}, {}

# The default: the model's own albd2_F, a plain varnished machine with the national crosses, laid over the clean skin,
# which is the bare airframe without them (aircraft/albatros-d1/plywood.py).
DEFAULT = {'albd2_f': [dict(op='image', image=os.path.join(UP, 'albd2_F_varnished.png'))],
           'albd2_w': [dict(op='image', image=os.path.join(UP, 'albd2_W_clean.png'))]}

ABOUT['jasta4'] = ("An Albatros D.I of Jasta 4, autumn 1916, as FlightGear paints its serial D.460/16, one of the "
                   "D.I's first fifty (D.421/16 to D.470/16): a varnished plywood fuselage, the tail green, the wings "
                   "green, red-brown and pale khaki above and pale blue below.")
LIVERIES['jasta4'] = whole('460-16F', '460-16W')

ABOUT['jasta7'] = ("An Albatros D.I as FlightGear paints it with a D.II's serial, D.1782/16, of the order of September "
                   "1916 for D.1700/16 to D.1799/16, and names it for Jasta 7: a varnished fuselage with a broad red "
                   "band, a death's head on either side of it, and a red wheel cover. The one account found of the "
                   "serial puts it with Jasta 14, flown by Vzfw. Otto Gerbig in 1917.")
LIVERIES['jasta7'] = whole('1782-16F', '1782-16W')

ABOUT['jasta10'] = ("An Albatros D.I as FlightGear paints it with a D.II's serial, D.1773/16, of the same order, and "
                    "names it for Jasta 10: a varnished fuselage with a white letter E along its side. No account of "
                    "the serial was found.")
LIVERIES['jasta10'] = whole('1773-16F', '1773-16W')

ABOUT['jasta16'] = ("An Albatros D.I as FlightGear paints it with a D.II's serial, D.910/16, one that OAW built, and "
                    "names it for Jasta 16: the fuselage painted in the wings' green and red-brown, with a blue band "
                    "and a white figure eight. The accounts found of the serial put it with Ltn. Max Böhme of Jasta 5, "
                    "lost on 3 March 1917.")
LIVERIES['jasta16'] = whole('910-16F', '910-16W')
