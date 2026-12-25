"""The Ansaldo SVA.5's liveries: see aclivery.py. The default is the plain machine that aircraft/ansaldo-sva5/
plywood.py paints; the one livery is the package's own skin, which that script lays over the same plywood from its
upscale, so that its lion and lettering are sharp and no texel of its old paint is left."""
import os

AIRCRAFT = 'ansaldo-sva5'
UP = os.path.join(os.environ.get('ACES_SOURCES', '~/Coding/aces-sources'), 'sva5', 'up')

ABOUT, LIVERIES = {}, {}

ABOUT['serenissima'] = ("SVA.5 11721 of the 87a Squadriglia, La Serenissima, the squadron that flew to Vienna in "
                        "August 1918: the lion of St Mark on a red field with its ribbons, and the list of the "
                        "machine's later flights on its nose, as the aircraft kept at Vigna di Valle is painted.")
LIVERIES['serenissima'] = {'texture': [dict(op='image', image=os.path.join(UP, 'texture_serenissima.png'))]}
