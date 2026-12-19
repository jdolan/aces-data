"""Normal map jobs for the Nieuport 11 (normalgen.py --jobs). Positions are in the OBJ's own axes:
x toward the nose, y up, z toward the left wing."""
import os

ACES_SOURCES = os.environ.get('ACES_SOURCES', os.path.expanduser('~/Coding/aces-sources'))
ACES_DATA = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..', '..', '..'))
S = ACES_SOURCES
O = S + '/nieuport11/out'
U = S + '/nieuport11/up'
N = S + '/nieuport11/norm'

FABRIC = [(2, 0.0004, 1.0), (8, 0.0009, 0.5)]
WOOD = [(2, 0.0006, 1.0), (6, 0.0012, 0.6)]


def wing(name, x, y, spacing, offset):
    return dict(name=name, range={'x': x, 'y': y}, normal={'y': 0.6}, span='z', mirror=True,
                spacing=spacing, offset=offset, chord='x', stitch=0.065)


JOBS = {
    'texture': dict(
        diffuse=U + '/texture.png', out=N + '/texture_norm.png',
        objs=[O + '/nieuport11.obj', O + '/propeller.obj'], material='aircraft/nieuport11/texture',
        detail_bands=FABRIC, detail_strength=10.0,
        ribs=[
            # The diffuse shows no ribs, so they are drawn about 0.3 m apart, as on the SPAD: the
            # upper wing's (and its ailerons') from its centre line, kept below the Lewis gun's
            # body (y 1.15 up), the lower wing's from its roots at the fuselage's sides.
            wing('upper wing', (0.80, 2.40), (0.80, 1.04), 0.30, 0.0),
            wing('lower wing', (0.85, 1.75), (-0.40, -0.10), 0.30, 0.42),
            wing('tailplane', (-2.65, -1.60), (0.27, 0.56), 0.20, 0.0),
            dict(name='rudder', range={'x': (-2.95, -2.0), 'y': (0.13, 0.93), 'z': (-0.03, 0.03)},
                 normal={'z': 0.7}, where=lambda P, N: (P['x'] < -2.2) | (P['y'] > 0.45),
                 span='y', spacing=0.18, offset=0.3, chord='x', stitch=0.065),
        ]),
    'interior': dict(
        diffuse=U + '/interior.png', out=N + '/interior_norm.png', objs=[],
        material='aircraft/nieuport11/interior', detail_bands=WOOD, detail_strength=8.0,
        mask=False),
    'panel': dict(
        diffuse=U + '/panel.png', out=N + '/panel_norm.png', objs=[],
        material='aircraft/nieuport11/panel', detail_bands=WOOD, detail_strength=8.0, mask=False),
}
