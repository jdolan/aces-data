"""Normal map jobs for the Caproni Ca.3. Positions are in ca3.obj's own axes: x toward the nose,
y up, z toward the left wing, metres, about ac2obj.py's centre."""
import numpy as np

import os

ACES_SOURCES = os.environ.get('ACES_SOURCES', os.path.expanduser('~/Coding/aces-sources'))
ACES_DATA = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..', '..', '..'))
S = ACES_SOURCES
O = S + '/ca3/stage/target/aces/models/aircraft/ca3'
OBJS = [O + '/ca3.obj', O + '/propeller.obj', O + '/propeller-left.obj', O + '/propeller-right.obj']

FABRIC = [(2, 0.0004, 1.0), (8, 0.0009, 0.5)]
WOOD = [(2, 0.0006, 1.0), (6, 0.0012, 0.6)]


def wing(name, y, spacing, x=(0.2, 2.7)):
    return dict(name=name, range={'y': y, 'x': x}, normal={'y': 0.7}, span='z', mirror=True,
                spacing=spacing, offset=0.0, chord='x', stitch=0.065)


def off_booms(P, N):
    """Not the booms' upper faces, which come within millimetres of the tailplane's height."""
    return ~((np.abs(P['z']) > 1.9) & (np.abs(P['z']) < 2.55) & (P['x'] > -4.4))


def rudders(P, N):
    """The middle rudder on the centre line, and the two on the booms."""
    z = np.abs(P['z'])
    return (z < 0.08) | ((z > 2.0) & (z < 2.6))


JOBS = {
    'texture': dict(
        diffuse=S + '/ca3/up/texture.png', out=S + '/ca3/norm/texture_norm.png', objs=OBJS,
        material='aircraft/ca3/texture', detail_bands=FABRIC, detail_strength=10.0,
        ribs=[
            # No reference gives the Ca.3's rib spacing: 0.38 m on a 2.2 m chord is an estimate.
            wing('upper wing', (1.2, 1.8), 0.38),
            wing('lower wing', (-1.1, -0.45), 0.38),
            dict(wing('tailplane and elevator', (0.065, 0.3), 0.3, x=(-5.3, -3.5)), where=off_booms),
            dict(name='rudders', range={'x': (-6.0, -3.6), 'y': (0.14, 1.45)}, normal={'z': 0.7},
                 where=rudders, span='y', spacing=0.25, offset=0.14, chord='x', stitch=0.065),
        ]),
    'interior': dict(
        diffuse=S + '/ca3/up/interior.png', out=S + '/ca3/norm/interior_norm.png', objs=OBJS,
        material='aircraft/ca3/interior', detail_bands=WOOD, detail_strength=8.0),
    'panel': dict(
        diffuse=S + '/ca3/up/panel.png', out=S + '/ca3/norm/panel_norm.png', objs=OBJS,
        material='aircraft/ca3/panel', detail_bands=WOOD, detail_strength=8.0),
    'seat': dict(
        diffuse=S + '/ca3/up/seat.png', out=S + '/ca3/norm/seat_norm.png', objs=OBJS,
        material='aircraft/ca3/seat', detail_bands=WOOD, detail_strength=8.0),
}
