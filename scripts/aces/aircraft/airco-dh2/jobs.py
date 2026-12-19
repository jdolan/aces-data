"""Normal map jobs for the Airco DH.2 (normalgen.py --jobs). Positions are dh2.obj's own axes:
x toward the nose, y up, z toward the left wing, centred."""
import os

ACES_SOURCES = os.environ.get('ACES_SOURCES', os.path.expanduser('~/Coding/aces-sources'))
ACES_DATA = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..', '..', '..'))
S = ACES_SOURCES + '/dh2'

FABRIC = [(2, 0.0004, 1.0), (8, 0.0009, 0.5)]
WOOD = [(3, 0.0006, 0.6), (8, 0.0012, 1.0)]


def wing(name, y, x=(0.55, 2.05)):
    # The painted rib lines lie 0.2575 m apart from 0.155 m off the centre line, on both wings.
    return dict(name=name, range={'y': y, 'x': x}, normal={'y': 0.7}, span='z', mirror=True,
                spacing=0.2575, offset=0.155, chord='x', stitch=0.065)


def tiling(name):
    return dict(diffuse='%s/up/%s.png' % (S, name), out='%s/norm/%s_norm.png' % (S, name), objs=[],
                material='aircraft/dh2/' + name, detail_bands=WOOD, detail_strength=10.0, mask=False)


JOBS = {
    'texture': dict(
        diffuse=S + '/up/texture.png', out=S + '/norm/texture_norm.png',
        objs=[S + '/out/dh2.obj', S + '/out/propeller.obj'], material='aircraft/dh2/texture',
        detail_bands=FABRIC, detail_strength=10.0,
        ribs=[
            wing('upper wing', (0.95, 1.45)),
            wing('lower wing', (-0.45, 0.05)),
            # No ribs are painted on the tail: about 0.22 m apart, from the centre line.
            dict(name='tailplane and elevator', range={'x': (-3.5, -1.95), 'y': (0.45, 1.15)},
                 normal={'y': 0.7}, span='z', mirror=True, spacing=0.22, offset=0.0, chord='x',
                 stitch=0.065),
            dict(name='rudder', range={'x': (-3.95, -2.85), 'y': (-0.2, 1.25), 'z': (-0.25, 0.25)},
                 normal={'z': 0.7}, span='y', spacing=0.2, offset=-0.15, chord='x', stitch=0.065),
        ]),
    'interior': tiling('interior'),
    'panel': tiling('panel'),
    'seat': tiling('seat'),
}
