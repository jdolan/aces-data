"""The Fokker D.VIII's liveries, over the clean skins of its conversion, its factory finish. See
aclivery.py; acdetail.py paints and wears them.

- jasta6: Jasta 6, the first unit to fly it, in August 1918, marked its aircraft with black and white
  stripes on their tails: the tailplane and elevator, striped aslant."""
import numpy as np

AIRCRAFT = 'fokker-d8'

WHITE = np.array((228, 224, 214), np.float32) / 255
BLACK = np.array((26, 24, 24), np.float32) / 255
STRIPE = 0.16                                                   # metres across a stripe


def stripes(P, N):
    """Black and white stripes aslant, mirrored about the centre line (the OBJ's z), on what faces up or
    down, which the fin and the rudder do not."""
    at = (P['x'] - np.abs(P['z'])) / (STRIPE * 2 ** 0.5)
    black = (np.floor(at) % 2)[..., None]
    return WHITE * (1 - black) + BLACK * black, (np.abs(N['y']) > 0.5).astype(np.float32)


LIVERIES = {
    'jasta6': {'tail': [dict(op='draw', draw=stripes)]},
}

# What each livery is, for its <livery>.skin.
ABOUT = {
    'jasta6': 'A D.VIII of Jasta 6, August 1918: the factory finish, its tail striped black and white.',
}
