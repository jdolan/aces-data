"""Normal map jobs for the Breguet 14. Positions are in breguet14.obj's own axes: x toward the
nose, y up, z toward the left wing (ac2obj.py writes `v X Z Y`)."""
import os

ACES_SOURCES = os.environ.get('ACES_SOURCES', os.path.expanduser('~/Coding/aces-sources'))
ACES_DATA = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..', '..', '..'))
B = ACES_SOURCES + '/breguet14'
O = B + '/stage/target/aces/models/aircraft/breguet14'

FABRIC = [(2, 0.0004, 1.0), (8, 0.0009, 0.5)]
WOOD = [(3, 0.0006, 0.4), (8, 0.0012, 1.0)]


def wing(name, x, y, spacing, offset):
    return dict(name=name, range={'x': x, 'y': y}, normal={'y': 0.6}, span='z', mirror=True,
                spacing=spacing, offset=offset, chord='x', stitch=0.065)


JOBS = {
    'texture': dict(
        diffuse=O + '/texture.png', out=O + '/texture_norm.png',
        objs=[O + '/breguet14.obj', O + '/propeller.obj'], material='aircraft/breguet14/texture',
        detail_bands=FABRIC, detail_strength=10.0,
        ribs=[
            # 0.30 m apart: the upper wing's (with its ailerons) from its centre line, the lower
            # wing's from its roots at the fuselage's sides.
            wing('upper wing', (0.45, 2.8), (1.0, 1.75), 0.30, 0.0),
            wing('lower wing', (0.7, 3.05), (-0.6, -0.1), 0.30, 0.45),
            wing('tailplane and elevator', (-4.05, -2.25), (0.45, 0.8), 0.25, 0.0),
            # The fin, a knife edge of the fuselage aft of x -2.0 above its top line, and the
            # rudder behind it, from its foot up.
            dict(name='fin and rudder', range={'x': (-4.45, -2.0), 'z': (-0.12, 0.12)},
                 normal={'z': 0.6}, where=lambda P, N: (P['x'] < -3.45) | (P['y'] > 0.62),
                 span='y', spacing=0.25, offset=0.0, chord='x', stitch=0.065),
        ]),
    'interior': dict(
        diffuse=O + '/interior.png', out=O + '/interior_norm.png',
        objs=[], material='aircraft/breguet14/interior',
        detail_bands=WOOD, detail_strength=10.0, mask=False,
        # The floor, the lower left quarter, is a smooth gradient with a blocky light patch.
        flat=[(0.0, 0.48, 0.5, 1.0)]),
    'panel': dict(
        diffuse=O + '/panel.png', out=O + '/panel_norm.png', objs=[],
        material='aircraft/breguet14/panel', detail_bands=WOOD, detail_strength=8.0, mask=False),
    'seat': dict(
        diffuse=O + '/seat.png', out=O + '/seat_norm.png', objs=[],
        material='aircraft/breguet14/seat', detail_bands=WOOD, detail_strength=8.0, mask=False),
    'pedals-yoke': dict(
        diffuse=O + '/pedals-yoke.png', out=O + '/pedals-yoke_norm.png',
        objs=[O + '/breguet14.obj'], material='aircraft/breguet14/pedals-yoke',
        detail_bands=WOOD, detail_strength=8.0),
}
