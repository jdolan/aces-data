"""Normal map jobs for the Fokker E.III, for normalgen.py --jobs. Positions are in the OBJ's own
axes: x toward the nose, y up, z toward the left wing, about ac2obj's centre."""
import os

ACES_SOURCES = os.environ.get('ACES_SOURCES', os.path.expanduser('~/Coding/aces-sources'))
ACES_DATA = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..', '..', '..'))
S = ACES_SOURCES
O = S + '/fokker-e3/stage/target/aces/models/aircraft/fokker-e3'

FABRIC = [(2, 0.0004, 1.0), (8, 0.0009, 0.5)]
WOOD = [(3, 0.0006, 0.4), (8, 0.0012, 1.0)]

JOBS = {
    'texture': dict(
        diffuse=O + '/texture.png', out=O + '/texture_norm.png',
        objs=[O + '/fokker-e3.obj', O + '/propeller.obj'], material='aircraft/fokker-e3/texture',
        detail_bands=FABRIC, detail_strength=10.0,
        ribs=[
            # The wing, its warping panels with it: ribs 0.30 m apart from its roots at the
            # fuselage's sides.
            dict(name='wing', range={'x': (0.85, 2.75), 'y': (0.0, 0.4)}, normal={'y': 0.6},
                 where=lambda P, N: abs(P['z']) > 0.36,
                 span='z', mirror=True, spacing=0.30, offset=0.37, chord='x', stitch=0.065),
            # The all-moving elevator, from its centre line.
            dict(name='elevator', range={'x': (-3.5, -2.6), 'y': (0.08, 0.27)}, normal={'y': 0.7},
                 span='z', mirror=True, spacing=0.22, offset=0.0, chord='x', stitch=0.065),
            # The all-moving rudder: aft of its hinge at the sternpost, or above the fuselage.
            dict(name='rudder', range={'x': (-3.6, -2.7), 'z': (-0.07, 0.07)}, normal={'z': 0.7},
                 where=lambda P, N: (P['x'] < -2.96) | (P['y'] > 0.30),
                 span='y', spacing=0.2, offset=0.0, chord='x', stitch=0.065),
        ]),
    'interior': dict(
        diffuse=O + '/interior.png', out=O + '/interior_norm.png',
        objs=[O + '/fokker-e3.obj'], material='aircraft/fokker-e3/interior',
        detail_bands=WOOD, detail_strength=10.0),
    'panel': dict(
        diffuse=O + '/panel.png', out=O + '/panel_norm.png',
        objs=[], material='aircraft/fokker-e3/panel', detail_bands=WOOD, detail_strength=6.0,
        mask=False),
}
