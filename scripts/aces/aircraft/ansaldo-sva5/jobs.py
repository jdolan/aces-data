"""Normal map jobs for the Ansaldo SVA.5 (normalgen.py --jobs). Positions are in the OBJ file's own
axes: x toward the nose, y up, z toward the left wing."""
import os

ACES_SOURCES = os.environ.get('ACES_SOURCES', os.path.expanduser('~/Coding/aces-sources'))
ACES_DATA = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..', '..', '..'))
S = ACES_SOURCES
O = S + '/sva5/out'
U = S + '/sva5/up'
N = S + '/sva5/norm'

FABRIC = [(2, 0.0004, 1.0), (8, 0.0009, 0.5)]
WOOD = [(2, 0.0006, 1.0), (6, 0.0012, 0.6)]


def wing(name, y, x, spacing, offset):
    return dict(name=name, range={'y': y, 'x': x}, normal={'y': 0.7}, span='z', mirror=True,
                spacing=spacing, offset=offset, chord='x', stitch=0.065)


def tiling(name, strength):
    return dict(diffuse='%s/%s.png' % (U, name), out='%s/%s_norm.png' % (N, name), objs=[],
                material='aircraft/sva5/' + name, detail_bands=WOOD, detail_strength=strength,
                mask=False)


JOBS = {
    'texture': dict(
        diffuse=U + '/texture.png', out=N + '/texture_norm.png',
        objs=[O + '/sva5.obj', O + '/propeller.obj'], material='aircraft/sva5/texture',
        detail_bands=FABRIC, detail_strength=10.0,
        ribs=[
            # The diffuse shows no ribs: tapes about 0.3 m apart (an estimate), the upper wing's
            # from its centre line, the lower wing's from its roots at the fuselage's sides.
            wing('upper wing', (0.95, 1.25), (0.85, 2.9), 0.30, 0.0),
            wing('lower wing', (-0.6, -0.2), (1.15, 2.9), 0.30, 0.414),
            wing('tailplane', (-0.05, 0.22), (-4.05, -2.7), 0.22, 0.0),
            # The fin above the fuselage, and the rudder behind its end.
            dict(name='fin and rudder', range={'x': (-4.05, -2.1), 'y': (-0.25, 1.25), 'z': (-0.17, 0.17)},
                 normal={'z': 0.7}, where=lambda P, N: (P['x'] < -3.37) | (P['y'] > 0.14),
                 span='y', spacing=0.2, offset=0.1, chord='x', stitch=0.065),
        ]),
    'interior': tiling('interior', 8.0),
    'panel': tiling('panel', 8.0),
    'seat': tiling('seat', 8.0),
    'yoke': tiling('yoke', 6.0),
}
