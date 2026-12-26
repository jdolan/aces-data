"""The SPAD S.XIII: what each of its parts is made of, and how each looks. See acsurfaces.py.

X-Plane's OBJ8 names no parts, so each texture's faces are split by where they lie on the model, in
spad-s13.obj's axes: x toward the nose, y up, z toward the left wing."""
import os
from common import CLASSES, ridge, COAMING

AIRCRAFT = 'spad-s13'

# The source's paint has a mottle in its camouflage that, raised as relief, turned the fuselage's linen to stucco and
# rippled the tail: the fabric is smooth, as a doped SPAD's is, and its ribs are the ridges below alone.
CLASSES = dict(CLASSES, fabric=dict(CLASSES['fabric'], detail=1.5), ribbed=dict(CLASSES['ribbed'], detail=2.0))

# The relief as the engine draws it: the maps' slopes times this. acview's engine-lit renders put
# the change the maps make to the wings at 0.087 of their brightness at 1; this brings it to about
# 0.17, the D.IV's (the D.VII's is 0.19). See LIVERIES.md.
ROUGHNESS = 2.5
# but for the wings', which Jay lowered from 2.5 to 1 in game, in every livery (2026-12-17), when they
# had tapes. Their ridges are still drawn for 2.5, so that they show about as much as the tapes did at
# the 1 Jay chose: a mean tilt of 6.4 degrees, where the tapes' was 7.4.
WING_ROUGHNESS = 1.0

# SPAD_XIII.zip, extracted: X-Plane's own `SPAD XIII` directory. Each texture here is the original
# that the shipped one was upscaled from.
SOURCE = '~/Coding/aces-sources/spad13/x/SPAD XIII'
UP = '~/Coding/aces-sources/spad13/up/'


def upper_wing(P, N):
    return P['y'] > 0.75


def lower_wing(P, N):
    return P['y'] < -0.02


SKINS = {
    'ali': dict(
        # the bare airframe, which plain.py paints with no squadron's markings on it, so that no livery shows
        # another's through its paint, in its relief or its wear
        source=os.path.expanduser(UP + 'ALI_bare.png'), material='aircraft/spad-s13/ali',
        diffuse=UP + 'ALI_bare_ultrasharp-4x.png',
        parts=[
            ('upper wing', lambda P, N: upper_wing(P, N) & (abs(N['y']) > 0.3), 'ribbed'),
            ('lower wing', lambda P, N: lower_wing(P, N) & (abs(N['y']) > 0.3), 'ribbed'),
            ('wing edges and the cutout', None, 'fabric'),
        ],
        rewooded=True,          # finishes.py has taken the struts, wires and fittings to materials of their own
        # The paint's ribs are a row of faint lines 0.156 m apart, the clearest under the upper wing.
        ribs=[ridge(ROUGHNESS, name='wings', objects=r'wing$', span='z', stations='comb', spacing=0.156, min_island=100000)],
    ),
    'stab': dict(
        source='objects/STAB.png', material='aircraft/spad-s13/stab', diffuse=UP + 'STAB_ultrasharp-4x.png',
        parts=[('tailplane and elevator', None, 'ribbed')],
        rewooded=True,
        # Faint lines 0.258 m apart, found under the tailplane, where they are clearest.
        ribs=[ridge(ROUGHNESS, name='tailplane', objects=r'^tailplane', span='z', stations='comb', spacing=0.258,
                   min_island=100000)],
    ),
    'fuso': dict(
        source=os.path.expanduser(UP + 'FUSO_bare.png'), material='aircraft/spad-s13/fuso',
        aliases=['aircraft/spad-s13/nose'],         # the cowling and panels, which acnose.py moves
        diffuse=UP + 'FUSO_bare_ultrasharp-4x.png',
        parts=[
            ('fin and rudder', lambda P, N: (P['x'] < -2.0) & (P['y'] > 0.4) & (abs(N['z']) > 0.5), 'ribbed'),
            ('wheel covers', lambda P, N: (P['y'] < -0.8) & (P['x'] > 1.6) & (abs(N['z']) > 0.7), 'fabric'),
            ('undercarriage', lambda P, N: (P['y'] < -0.42) & (P['x'] > 1.4), 'strut'),
            ('cowl and panels', lambda P, N: P['x'] > 1.2, 'metal'),
            ('fuselage', None, 'fabric'),
        ],
        rewooded=True,
        # An upright surface in the sun shows its ribs far more than a wing does (the O/400's and the Caudron's
        # lesson): 0.4 of the wings' strength, so that the rudder's ribs read as faint lines and not as corrugation.
        ribs=[ridge(ROUGHNESS, 0.4, name='fin and rudder', objects=r'^fin and rudder$', span='y', spacing=0.2,
                   offset=0.0)],
    ),
    'dentro': dict(
        # cockpit.py's: the walls doped linen and the tank painted, where the package had them red and blue
        source=os.path.expanduser(UP + 'DENTRO_plain.png'), material='aircraft/spad-s13/dentro',
        diffuse=UP + 'DENTRO_plain_ultrasharp-4x.png',
        parts=[('cockpit', None, 'interior')],
        rewooded=True,
    ),
    'cockpit': dict(source='cockpit_inn.png', material='aircraft/spad-s13/cockpit',
                    parts=[('instruments and controls', None, 'fittings')]),
    'panel': dict(source='cockpit/-PANELS-/panel.png', material='aircraft/spad-s13/panel',
                  parts=[('instrument faces', None, 'gauge')]),
    'propeller': dict(source='objects/elica.png', material='aircraft/spad-s13/propeller',
                      parts=[('propeller', None, 'prop')], rewooded=True),
}

# The cockpit's padded rim, in leather of its own (acleather.py).
RIMS = [dict(name='cockpit', material='fuso', box=((0.85, 0.57, -0.29), (1.52, 0.70, 0.29)))]

MATERIALS = [
    (r'nose(-[A-Za-z0-9_-]+)?', {}),            # the metal's own, which the detail recipe writes (acnose.py)
    (r'ali(-[A-Za-z0-9_-]+)?', dict(hardness=2.0, specularity=1.5, roughness=WING_ROUGHNESS)),  # and its liveries'
    (r'(stab|fuso)(-[A-Za-z0-9_-]+)?', dict(hardness=2.0, specularity=1.5)),     # and their liveries'
    (r'dentro', dict(hardness=2.0, specularity=1.5)),
    (r'cockpit', dict(hardness=3.0, specularity=2.0)),
    (r'panel', dict(hardness=2.0, specularity=2.0)),
    (r'propeller', dict(hardness=2.5, specularity=2.0)),
    (r'fuso_glass', dict(hardness=3.0, specularity=6.0, roughness=0.0)),
    (r'exhaust', dict(hardness=1.0, specularity=2.2, roughness=1.0)),      # finishes.py's own
    (r'strut', dict(hardness=1.0, specularity=3.25, roughness=1.25)),      # the shared spruce's values
    COAMING,
]
