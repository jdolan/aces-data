"""Normal map jobs for the Gotha G.V. Positions are in the OBJ files' own axes: x toward the nose,
y up, z toward the left wing (ac2obj.py writes `v X Z Y`)."""
import os

ACES_SOURCES = os.environ.get('ACES_SOURCES', os.path.expanduser('~/Coding/aces-sources'))
ACES_DATA = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..', '..', '..'))
G = ACES_SOURCES + '/gotha-g5'
D = G + '/stage/target/aces/models/aircraft/gotha-g5'

FABRIC = [(2, 0.0004, 1.0), (8, 0.0009, 0.5)]
WOOD = [(2, 0.0006, 1.0), (6, 0.0012, 0.6)]


def wing(name, y, spacing, x=(-9, 9)):
    return dict(name=name, range={'y': y, 'x': x}, normal={'y': 0.7}, span='z', mirror=True,
                spacing=spacing, offset=0.0, chord='x', stitch=0.065)


def tiling(name, bands=WOOD, strength=8.0):
    return dict(diffuse=D + '/%s.png' % name, out=D + '/%s_norm.png' % name, objs=[],
                material='aircraft/gotha-g5/' + name, detail_bands=bands, detail_strength=strength,
                mask=False)


JOBS = {
    'texture': dict(
        diffuse=D + '/texture.png', out=D + '/texture_norm.png',
        objs=[D + '/gotha-g5.obj', D + '/propeller-left.obj', D + '/propeller-right.obj'],
        material='aircraft/gotha-g5/texture', detail_bands=FABRIC, detail_strength=10.0,
        ribs=[
            # The diffuse shows no ribs: tapes 0.35 m apart on both wings and their ailerons, from
            # the centre line; 0.25 m on the tailplane and elevator, and on the rudder, horizontal.
            wing('upper wing', (1.6, 2.25), 0.35),
            wing('lower wing', (-0.85, -0.3), 0.35),
            wing('tailplane', (0.2, 0.47), 0.25, x=(-5.7, -3.4)),
            dict(name='rudder', range={'x': (-6.35, -5.0), 'y': (0.1, 2.25), 'z': (-0.06, 0.06)},
                 normal={'z': 0.7}, span='y', spacing=0.25, offset=0.0, chord='x', stitch=0.065),
        ]),
    'interior': tiling('interior'),
    'panel': tiling('panel'),
    'seat': tiling('seat'),
    'guns': tiling('guns', FABRIC, 8.0),
}
