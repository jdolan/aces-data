"""Normal map jobs for normalgen.py. Positions are in the OBJ files' own axes: x toward the nose,
y up, z toward the left wing (ac2obj.py writes `v X Z Y`)."""
import os

ACES_SOURCES = os.environ.get('ACES_SOURCES', os.path.expanduser('~/Coding/aces-sources'))
ACES_DATA = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..', '..', '..'))
S = ACES_SOURCES
D = ACES_DATA + '/target/aces/models/aircraft'

# Fine grain and scratches, then a broader band for panel-scale relief.
FABRIC = [(2, 0.0004, 1.0), (8, 0.0009, 0.5)]
WOOD = [(2, 0.0006, 1.0), (6, 0.0012, 0.6)]


def wing(name, y, spacing, offset, x=(-9, 9)):
    return dict(name=name, range={'y': y, 'x': x}, normal={'y': 0.7}, span='z', mirror=True,
                spacing=spacing, offset=offset, chord='x', stitch=0.065)


JOBS = {
    'spad7_texture': dict(
        diffuse=S + '/up/spad7_texture.png', out=S + '/norm/spad7_texture_norm.png',
        objs=[D + '/spad7/spad7.obj', D + '/spad7/propeller.obj'], material='aircraft/spad7/texture',
        detail_bands=FABRIC, detail_strength=10.0, rib_exaggeration=1.0,
        ribs=[
            # 53 wing ribs in all, about 0.29 m apart: the upper wing's from its centre line, the
            # lower wing's from its roots at the fuselage's sides.
            wing('upper wing', (0.75, 1.05), 0.29, 0.0, x=(0.85, 2.3)),
            wing('lower wing', (-0.35, -0.08), 0.29, 0.40, x=(0.85, 2.3)),
            wing('tailplane', (0.44, 0.57), 0.22, 0.0, x=(-2.9, -1.55)),
            # The fin, x -2.32 to -2.16, and the rudder behind it, from y 0.40 up.
            dict(name='fin and rudder', range={'x': (-3.1, -2.15), 'y': (0.42, 1.3), 'z': (-0.07, 0.07)},
                 normal={'z': 0.7}, span='y', spacing=0.2, offset=0.5, chord='x', stitch=0.065),
        ]),
    'spad7_interior': dict(
        diffuse=S + '/up/spad7_interior.png', out=S + '/norm/spad7_interior_norm.png',
        objs=[D + '/spad7/spad7.obj'], material='aircraft/spad7/interior',
        # The upscale's finest grain reads as pebbling in relief: weight the grain and the scratches.
        detail_bands=[(3, 0.0006, 0.4), (8, 0.0012, 1.0)], detail_strength=10.0, mask=False,
        # The floor is a smooth gradient with a blocky light patch: nothing there is relief.
        flat=[(0.0, 0.5, 1.0, 1.0)]),
    'dr1_dr1': dict(
        diffuse=S + '/up/dr1_dr1.png', out=S + '/norm/dr1_dr1_norm.png',
        objs=[D + '/dr1/dr1.obj', D + '/dr1/propeller.obj'], material='aircraft/dr1/dr1',
        # Its rib tapes are painted on, lit from above: they are the relief.
        detail_bands=FABRIC + [(16, 0.0015, 0.6)], detail_strength=18.0),
    'dr1_leather': dict(
        diffuse=S + '/up/dr1_leather.png', out=S + '/norm/dr1_leather_norm.png',
        objs=[], material='aircraft/dr1/leather', detail_bands=WOOD, detail_strength=8.0, mask=False),
    'dr1_wood1': dict(
        diffuse=S + '/up/dr1_wood1.png', out=S + '/norm/dr1_wood1_norm.png',
        objs=[], material='aircraft/dr1/wood1', detail_bands=WOOD, detail_strength=8.0, mask=False),
}
