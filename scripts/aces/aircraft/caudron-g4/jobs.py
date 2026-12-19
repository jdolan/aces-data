"""Normal map jobs for the Caudron G.4. Positions are in the OBJ files' own axes: x toward the nose,
y up, z toward the left wing (ac2obj.py writes `v X Z Y`), in caudron-g4.obj's frame."""
import os

ACES_SOURCES = os.environ.get('ACES_SOURCES', os.path.expanduser('~/Coding/aces-sources'))
ACES_DATA = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..', '..', '..'))
W = ACES_SOURCES + '/caudron-g4'
T = W + '/stage/target/aces/models/aircraft/caudron-g4'
OBJS = [T + '/caudron-g4.obj']

FABRIC = [(2, 0.0004, 1.0), (8, 0.0009, 0.5)]
WOOD = [(2, 0.0006, 1.0), (6, 0.0012, 0.6)]

# Rib stations, metres from the centre line, where the model's own ribs (aileH, aileB) stand.
UPPER = [0.02, 0.398, 0.827, 1.165, 1.503, 1.841, 2.231, 2.647, 3.063, 3.531, 3.999, 4.454, 4.948,
         5.416, 5.845, 6.300, 6.729, 7.171, 7.600, 7.990, 8.407]
LOWER = [0.157, 0.398, 0.657, 0.988, 1.411, 1.831, 2.317, 2.800, 3.273, 3.754, 4.200, 4.739, 5.260,
         5.740]


def wing(name, y, x, **kw):
    rs = dict(name=name, range={'y': y, 'x': x}, normal={'y': 0.7}, span='z', mirror=True,
              chord='x', stitch=0.065)
    rs.update(kw)
    return rs


def rudders(P, N):
    z = abs(P['z'])
    return (abs(z - 0.528) < 0.03) | (abs(z - 1.578) < 0.03)


JOBS = {
    'texture': dict(
        diffuse=W + '/up/texture.png', out=W + '/norm/texture_norm.png',
        objs=OBJS + [T + '/propeller-left.obj', T + '/propeller-right.obj'],
        material='aircraft/caudron-g4/texture',
        detail_bands=FABRIC, detail_strength=10.0,
        ribs=[
            # The upper wing and its ailerons, and the lower wing, over the nacelle too.
            wing('upper wing', (0.80, 1.32), (1.19, 2.82), stations=UPPER,
                 uv=[(0.025, 0.010, 0.975, 0.215)], mpp=(0.006, 0.012)),
            wing('lower wing', (-0.66, -0.29), (1.40, 2.87), stations=LOWER,
                 uv=[(0.028, 0.257, 0.793, 0.472)], mpp=(0.006, 0.012)),
            wing('tailplane and elevator', (-0.26, 0.03), (-3.63, -2.22), spacing=0.29, offset=0.268,
                 uv=[(0.0, 0.506, 0.865, 0.647)], mpp=(0.0035, 0.007)),
            dict(name='rudders', range={'x': (-3.55, -2.64), 'y': (0.0, 1.37)}, normal={'z': 0.7},
                 where=rudders, span='y', spacing=0.2, offset=0.0, chord='x', stitch=0.065,
                 uv=[(0.373, 0.810, 0.483, 0.953), (0.826, 0.235, 0.968, 0.461),
                     (0.431, 0.663, 0.573, 0.770)]),
        ]),
    'interior': dict(
        diffuse=W + '/up/interior.png', out=W + '/norm/interior_norm.png',
        objs=OBJS, material='aircraft/caudron-g4/interior', detail_bands=WOOD, detail_strength=8.0),
    'seat': dict(
        diffuse=W + '/up/seat.png', out=W + '/norm/seat_norm.png',
        objs=[], material='aircraft/caudron-g4/seat', detail_bands=WOOD, detail_strength=8.0,
        mask=False),
}
