"""Normal map jobs for the Albatros B.II. Positions are in albatros.obj's own axes: x toward the
nose, y up, z toward the left wing (ac2obj.py writes `v X Z Y`)."""
import os

ACES_SOURCES = os.environ.get('ACES_SOURCES', os.path.expanduser('~/Coding/aces-sources'))
ACES_DATA = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..', '..', '..'))
O = ACES_SOURCES + '/albatros/stage/target/aces/models/aircraft/albatros'

T = ACES_SOURCES + '/albatros/tmp'

FABRIC = [(2, 0.0004, 1.0), (8, 0.0009, 0.5)]
WOOD = [(3, 0.0006, 0.4), (8, 0.0012, 1.0)]


def wing(name, y, spacing, offset, x=(-9, 9), where=None):
    rs = dict(name=name, range={'y': y, 'x': x}, normal={'y': 0.7}, span='z', mirror=True,
              spacing=spacing, offset=offset, chord='x', stitch=0.065)
    if where:
        rs['where'] = where
    return rs


def beside_fuselage(P, N):
    """Off the plywood fuselage, whose half-width runs from 0.48 m at x -0.35 to nothing at the tail."""
    half = 0.48 * (P['x'] + 3.8) / 3.45
    return abs(P['z']) > half + 0.02


JOBS = {
    # Made at 4096 px from the diffuse doubled by Lanczos, then averaged down to 2048, so that
    # the rib tapes' edges are antialiased.
    'texture': dict(
        diffuse=T + '/texture4k.png', out=T + '/texture4k_norm.png',
        objs=[O + '/albatros.obj', O + '/propeller.obj'], material='aircraft/albatros/texture',
        detail_bands=FABRIC, detail_strength=10.0,
        ribs=[
            # About 0.3 m apart, the upper wing's from its centre line, the lower wing's from its
            # roots at the fuselage's sides; the ailerons are in the upper wing's range.
            wing('upper wing', (1.30, 1.60), 0.30, 0.0, x=(0.75, 2.65)),
            wing('lower wing', (-0.52, -0.22), 0.30, 0.48, x=(0.75, 2.65)),
            wing('tailplane', (0.15, 0.26), 0.25, 0.0, x=(-3.85, -0.3), where=beside_fuselage),
            # The rudder, behind its hinge at x -3.27: horizontal ribs.
            dict(name='rudder', range={'x': (-3.9, -3.27), 'y': (-0.05, 1.3), 'z': (-0.2, 0.2)},
                 normal={'z': 0.7}, span='y', spacing=0.22, offset=0.0, chord='x', stitch=0.065),
        ]),
    'interior': dict(
        diffuse=O + '/interior.png', out=O + '/interior_norm.png', objs=[],
        material='aircraft/albatros/interior', detail_bands=WOOD, detail_strength=10.0, mask=False),
    'panel': dict(
        diffuse=O + '/panel.png', out=O + '/panel_norm.png', objs=[],
        material='aircraft/albatros/panel', detail_bands=WOOD, detail_strength=8.0, mask=False),
    'seat': dict(
        diffuse=O + '/seat.png', out=O + '/seat_norm.png', objs=[],
        material='aircraft/albatros/seat', detail_bands=WOOD, detail_strength=8.0, mask=False),
}
