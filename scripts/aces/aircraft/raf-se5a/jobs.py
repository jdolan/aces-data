"""Normal map jobs for the RAF S.E.5a (normalgen.py --jobs). Positions are in se5a.obj's own axes:
x toward the nose, y up, z toward the left wing (ac2obj.py writes `v X Z Y`)."""
import os

ACES_SOURCES = os.environ.get('ACES_SOURCES', os.path.expanduser('~/Coding/aces-sources'))
ACES_DATA = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..', '..', '..'))
S = ACES_SOURCES
O = S + '/se5a/out'
U = S + '/se5a/up'
N = S + '/se5a/norm'

FABRIC = [(2, 0.0004, 1.0), (8, 0.0009, 0.5)]
WOOD = [(2, 0.0006, 1.0), (6, 0.0012, 0.6)]


def wing(name, y, spacing, offset, x):
    return dict(name=name, range={'y': y, 'x': x}, normal={'y': 0.7}, span='z', mirror=True,
                spacing=spacing, offset=offset, chord='x', stitch=0.065)


JOBS = {
    'texture': dict(
        diffuse=U + '/texture.png', out=N + '/texture_norm.png',
        objs=[O + '/se5a.obj', O + '/propeller.obj'], material='aircraft/se5a/texture',
        detail_bands=FABRIC, detail_strength=10.0,
        ribs=[
            # The livery shows no ribs: tapes about 0.30 m apart, the upper wing's from its centre
            # line, the lower wing's from its roots beside the fuselage.
            wing('upper wing', (0.90, 1.42), 0.30, 0.0, x=(0.58, 2.15)),
            wing('lower wing', (-0.45, 0.04), 0.30, 0.30, x=(0.13, 1.70)),
            wing('tailplane', (0.02, 0.09), 0.22, 0.0, x=(-3.18, -2.10)),
            # The fin and rudder above the fuselage, and the rudder behind it.
            dict(name='fin and rudder', range={'x': (-3.2, -1.62), 'z': (-0.035, 0.035)},
                 normal={'z': 0.7}, where=lambda P, N: (P['y'] > 0.2) | (P['x'] < -2.73),
                 span='y', spacing=0.2, offset=0.0, chord='x', stitch=0.065),
        ]),
    'interior': dict(
        diffuse=U + '/interior.png', out=N + '/interior_norm.png',
        objs=[O + '/se5a.obj'], material='aircraft/se5a/interior',
        detail_bands=WOOD, detail_strength=8.0, mask=False),
    'panel': dict(
        diffuse=U + '/panel.png', out=N + '/panel_norm.png',
        objs=[O + '/se5a.obj'], material='aircraft/se5a/panel',
        detail_bands=WOOD, detail_strength=8.0, mask=False),
}
