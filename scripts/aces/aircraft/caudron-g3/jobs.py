"""Normal map jobs for the Caudron G.3. Positions are in caudron-g3.obj's own axes: x toward the
nose, y up, z toward the left wing (ac2obj.py writes `v X Z Y`), about the model's centre."""
import numpy as np

import os

ACES_SOURCES = os.environ.get('ACES_SOURCES', os.path.expanduser('~/Coding/aces-sources'))
ACES_DATA = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..', '..', '..'))
C = ACES_SOURCES + '/caudron-g3'
O = C + '/stage/target/aces/models/aircraft/caudron-g3'
OBJS = [O + '/caudron-g3.obj', O + '/propeller.obj']

FABRIC = [(2, 0.0004, 1.0), (8, 0.0009, 0.5)]
WOOD = [(3, 0.0006, 0.4), (8, 0.0012, 1.0)]


def wing(name, y, x, spacing, where=None):
    rs = dict(name=name, range={'y': y, 'x': x}, normal={'y': 0.7}, span='z', mirror=True,
              spacing=spacing, offset=0.0, chord='x', stitch=0.065)
    if where:
        rs['where'] = where
    return rs


JOBS = {
    'texture': dict(
        diffuse=O + '/texture.png', out=O + '/texture_norm.png', objs=OBJS,
        material='aircraft/caudron-g3/texture', detail_bands=FABRIC, detail_strength=10.0,
        ribs=[
            # The diffuse shows no ribs: about 0.3 m apart, from the centre line. Over the nacelle,
            # only above its coaming.
            wing('upper wing and ailerons', (0.70, 1.25), (0.95, 2.56), 0.3,
                 lambda P, N: (np.abs(P['z']) > 0.5) | (P['y'] > 0.86)),
            wing('lower wing', (-0.70, -0.27), (1.33, 2.56), 0.3,
                 lambda P, N: np.abs(P['z']) > 0.48),
            wing('tailplane and elevator', (-0.34, -0.08), (-3.40, -2.18), 0.25),
            dict(name='fins and rudders', range={'x': (-3.30, -2.18), 'y': (-0.25, 1.25)},
                 normal={'z': 0.7}, where=lambda P, N: (np.abs(P['z']) > 0.58) & (np.abs(P['z']) < 0.66),
                 span='y', spacing=0.2, offset=0.0, chord='x', stitch=0.065),
        ]),
    'interior': dict(
        diffuse=O + '/interior.png', out=O + '/interior_norm.png', objs=OBJS,
        material='aircraft/caudron-g3/interior', detail_bands=WOOD, detail_strength=8.0),
    'panel': dict(
        diffuse=O + '/panel.png', out=O + '/panel_norm.png', objs=OBJS,
        material='aircraft/caudron-g3/panel', detail_bands=WOOD, detail_strength=8.0),
    'seat': dict(
        diffuse=O + '/seat.png', out=O + '/seat_norm.png', objs=OBJS,
        material='aircraft/caudron-g3/seat', detail_bands=WOOD, detail_strength=8.0),
}
