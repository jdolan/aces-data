"""Normal map jobs for the Handley Page O/400 (normalgen.py --jobs). Positions are in the OBJ's own
axes: x toward the nose, y up, z toward the left wing."""
import os

ACES_SOURCES = os.environ.get('ACES_SOURCES', os.path.expanduser('~/Coding/aces-sources'))
ACES_DATA = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..', '..', '..'))
S = ACES_SOURCES
O = S + '/hp-o400/out-both'
U = S + '/hp-o400/up'
N = S + '/hp-o400/norm'
OBJS = [O + '/hp-o400.obj', S + '/hp-o400/out-left/propeller.obj', S + '/hp-o400/out-right/propeller.obj']

FABRIC = [(2, 0.0004, 1.0), (8, 0.0009, 0.5)]
MATERIAL = [(2, 0.0006, 1.0), (6, 0.0012, 0.6)]
WOOD = [(3, 0.0006, 0.4), (8, 0.0012, 1.0)]


def mapped(name, bands, strength, flat=()):
    """A texture whose faces use only part of it: relief kept to the texels they use."""
    return dict(diffuse='%s/%s.png' % (U, name), out='%s/%s_norm.png' % (N, name),
                objs=[O + '/hp-o400.obj'], material='aircraft/hp-o400/' + name,
                detail_bands=bands, detail_strength=strength, flat=list(flat))


JOBS = {
    # No ribs are painted on: they are drawn from the model, about 0.33 m apart on the wings
    # (an estimate) and 0.25 m on the tail, with the diffuse's own fine relief.
    'texture': dict(
        diffuse=U + '/texture.png', out=N + '/texture_norm.png', objs=OBJS,
        material='aircraft/hp-o400/texture', detail_bands=FABRIC, detail_strength=8.0,
        ribs=[
            dict(name='upper wing', range={'y': (1.5, 3.0), 'x': (2.2, 5.95)}, normal={'y': 0.6},
                 span='z', mirror=True, spacing=0.33, offset=0.0, chord='x', stitch=0.065),
            dict(name='lower wing', range={'y': (-1.8, -0.8), 'x': (2.75, 5.95)},
                 normal={'y': 0.7}, where=lambda P, N: abs(P['z']) >= 0.72,
                 span='z', mirror=True, spacing=0.33, offset=0.71, chord='x', stitch=0.065),
            dict(name='tailplanes', range={'x': (-8.75, -6.8)}, normal={'y': 0.7},
                 where=lambda P, N: ((P['y'] > -0.55) & (P['y'] < -0.2)) | ((P['y'] > 1.5) & (P['y'] < 1.85)),
                 span='z', mirror=True, spacing=0.25, offset=0.0, chord='x', stitch=0.065),
            dict(name='fins and rudders', range={'x': (-9.25, -6.8)}, normal={'z': 0.7},
                 where=lambda P, N: (abs(P['z']) >= 2.0) & (abs(P['z']) <= 2.5),
                 span='y', spacing=0.25, offset=0.0, chord='x', stitch=0.065),
        ]),
    # The floor's half is a smooth gradient with a blocky light patch: no relief there.
    'interior': mapped('interior', WOOD, 10.0, flat=[(0.0, 0.5, 1.0, 1.0)]),
    'panel': mapped('panel', MATERIAL, 8.0),
    'pedals': mapped('pedals', MATERIAL, 6.0),
    'yoke': mapped('yoke', MATERIAL, 6.0),
    # The dials' quadrants stay flat: printed faces under glass.
    'alt': mapped('alt', MATERIAL, 6.0, flat=[(0.0, 0.0, 0.5, 0.5)]),
}
