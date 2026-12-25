"""The Bristol Scout: what each of its parts is made of, and how each looks. See acsurfaces.py."""
import os
import numpy as np
from PIL import Image
from scipy import ndimage
from common import CLASSES, ridge, COAMING

AIRCRAFT = 'bristol-scout'

# The relief as the engine draws it: the maps' slopes times this.
ROUGHNESS = 2

# The ribs' ridges, of the D.IV's that ridge() draws: on its pale clear dope, at a rib every 0.24 m,
# those read as corrugated iron (Jay, 2026-12-21).
RIBS = 0.5

# FlightGear's Bristol-Scout/Models, converted as target/aces/docs/models-bristol-scout.txt says. Its
# fuselage, cowl, rudder, struts, wheels and propeller are Bristol1.png, its wings, tailplane and
# elevator Bristol2.png, and its cockpit, its rigging and its controls BScoutCp.png. Its fuselage is
# linen over a wooden frame, with aluminium panels from the cowl back past the cockpit; its rudder,
# wings and tail are linen over ribs.
SOURCE = '~/Coding/aces-sources/bristol-scout/dl/Bristol-Scout/Models'
UP = os.path.join(os.environ.get('ACES_SOURCES', '~/Coding/aces-sources'), 'bristol-scout', 'up')
# The fuselage's skin with its aluminium panels painted afresh, by aircraft/bristol-scout/panels.py.
WORK = os.path.join(os.environ.get('ACES_OUT', os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..',
                                                              '..', 'build', 'aircraft')), 'bristol-scout.work')
# Sheet aluminium is smooth: the source's clouding, raised as relief, read as plaster (photos/bristol-scout,
# a1742-and-1264.jpg: plain satin panels on both machines).
CLASSES = dict(CLASSES, metal=dict(CLASSES['metal'], detail=0.0),
               # the source's painted mottle, raised as relief, read as stucco under the wings in shade
               ribbed=dict(CLASSES['ribbed'], detail=4.0), fabric=dict(CLASSES['fabric'], detail=2.5))    # the X of bracing embossed too deep at 6
FILES = [('bristol-scout.ac', 'bristol-scout')]
# What aircraft/bristol-scout/finishes.py takes off the skins, onto materials of its own and the shared ones: the
# cowling, the struts and skids, the wheels, the propeller, the horns and axles, and the wires.
DROPS = [r'^bristol-scout/propdisk$',
         r'/(engcowl-ext|engcowl-int|firewall|intakes|eng-axle|axle|propbol|propeller|prophub)$',
         r'/(LG-struts|cabanes|R-cabanes|L-wingstruts|R-wingstruts|LG-spreader|tailskid|leftwheel|rightwheel)$',
         r'/(lewisMG1|lewisMG2|lewisdrum1|lewisdrum2|lewismount)$', r'ailerhorn$', r'/(L|R)-wingskid$', r'ailercable$',
         r'/(rigging|cabane-rigg|dragwires|LGwires|upelev-cables|lowelev-cables|Rrudd-cable|Lrudd-cable)$']

SKINS = {
    'bristol1': dict(
        source='Bristol1.png', material='aircraft/bristol-scout/bristol1', diffuse=WORK + '/Bristol1.png',
        rules=[
            (r'/rudder$', 'ribbed'),
            (r'.', 'fabric'),
        ],
        # an upright surface in the sun shows its ribs far more strongly than a wing does: fainter still
        ribs=[ridge(ROUGHNESS, RIBS * 0.4, name='rudder', objects=r'/rudder$', span='y', spacing=0.2, offset=0.0)],
    ),
    'bristol2': dict(
        source='Bristol2.png', material='aircraft/bristol-scout/bristol2', diffuse=WORK + '/Bristol2.png',
        rules=[(r'.', 'ribbed')],
        # The paint draws the rib tapes as pale lines, the wings' 0.24 m apart: a comb laid on them, island by
        # island, and on the tailplane's and elevator's at the spacing their paint repeats. The upper wings
        # share their texels, the left's mirrored over the right's, so the span is the distance from the centre
        # line (mirror), whose direction in the texture a comb is laid along: the span itself, which runs
        # from one wing's tip to the other's over the same texels, fits no direction, and laid the comb
        # askew across the chord. The right upper aileron, on islands of its own of about 42,000 texels,
        # takes ribs as the left, which shares the wing's, does.
        # Half the fleet's rib: on 1264 and A1742 no rib stands in full sun (1264-unionflag-2015.jpg, a1742-b.jpg).
        ribs=[
            ridge(ROUGHNESS, RIBS * 0.5, name='wings', objects=r'/(L|R|C)-(up|low)wing(#2)?$|/(L|R)-(up|low)aileron$',
                  span='z', mirror=True, stations='comb', spacing=0.24, min_island=40000),
            ridge(ROUGHNESS, RIBS * 0.5, name='tailplane and elevator', objects=r'/(stabilizer|elevators)$', span='z',
                  stations='comb', min_island=50000),
        ],
    ),
    'bscoutcp': dict(
        source='BScoutCp.png', material='aircraft/bristol-scout/bscoutcp', diffuse=WORK + '/BScoutCp.png',
        rules=[
            (r'/(joystick|rudderbar|throttle-quad|throttlelever|pumphandle|pumpcyl|windshield-frame|mapbox)$',
             'fittings'),
            (r'.', 'interior'),
        ],
    ),
    # its Le Rhone, whose cylinders share their texels
    'lerhone-9c': dict(source='Lerhone-9C.png', material='aircraft/bristol-scout/lerhone-9c',
                       diffuse=WORK + '/Lerhone-9C.png', rules=[(r'.', 'fittings')]),
}


def panels():
    """The fuselage's aluminium panels, from the cowl back past the cockpit, which its paint draws on the
    same strips as its linen, behind a slanted edge: its grey texels in each strip, as rectangles 16
    texels high, and the belly's forward panel, which the engine's oil blackens past grey, whole. In
    texels of the 2048 skin."""
    im = np.asarray(Image.open(os.path.expanduser(UP + '/Bristol1.png')).convert('RGB'), np.float32) / 255
    hi, lo = im.max(-1), im.min(-1)
    lum = im @ np.array([0.2126, 0.7152, 0.0722], np.float32)
    grey = ((hi - lo) / np.maximum(hi, 1e-3) < 0.10) & (lum > 0.25) & (lum < 0.9)
    grey = ndimage.binary_closing(ndimage.binary_opening(grey, iterations=2), iterations=6)
    out = []
    for x0, y0, x1, y1 in ((13, 13, 640, 220), (120, 290, 1880, 592), (150, 548, 1925, 850)):  # the decking, the sides
        lab, n = ndimage.label(grey[y0:y1, x0:x1])
        big = [k for k in range(1, n + 1) if (lab == k).sum() > 20000]          # the panels, not the lettering
        panel = np.isin(lab, big)
        for y in range(y0, y1, 16):
            xs = np.flatnonzero(panel[y - y0:min(y + 16, y1) - y0].any(0))
            for run in np.split(xs, np.flatnonzero(np.diff(xs) > 8) + 1) if xs.size else []:
                if run.size > 24:
                    out.append(dict(skin='bristol1', rect=(x0 + int(run[0]), y, x0 + int(run[-1]) + 1, min(y + 16, y1)),
                                    cls='metal'))
    out.append(dict(skin='bristol1', rect=(1405, 935, 1930, 1190), cls='metal'))
    return out


REGIONS = panels()

# Textures that one class covers: relief from their own source, shine from the class.
TEXTURES = {
    'cockpitmisc': dict(source='cockpitMisc.png', cls='metal'),
    'canvas': dict(source='Canvas.png', cls='interior'),
}

UNIFORM = {k: 0.6 for k in ('instruments', 'alt', 'asi', 'tach', 'compass', 'compassdisc')}

# The cockpit's padded rim (coaming, in BScoutCp.png), in leather of its own (acleather.py), as the rest of
# the fleet's: its bounds, in the OBJ's axes, are 0.517 to 1.112 m along, 0.271 to 0.519 m up and 0.343 m
# to each side.
RIMS = [dict(name='cockpit', material='bscoutcp', box=((0.50, 0.25, -0.36), (1.13, 0.54, 0.36)))]

MATERIALS = [
    (r'.*glass.*', dict(hardness=3.0, specularity=6.0)),
    (r'(bristol1|bristol2)(-[A-Za-z0-9_-]+)?', dict(hardness=2.0, specularity=1.5)),     # and their liveries'
    (r'bscoutcp|canvas', dict(hardness=2.0, specularity=1.5)),
    (r'lerhone-9c|cockpitmisc', dict(hardness=3.0, specularity=2.5)),
    (r'instruments|alt|asi|tach|compass|compassdisc', dict(hardness=2.0, specularity=2.0)),
    # the small fittings' textures: the magneto switches' brass, the sight's ring and the palette's parts
    (r'ringsight', dict(hardness=1.0, specularity=2.0)),            # black (acringsight.py)
    (r'brushed_brass(_[0-9a-f]+)?|palette', dict(hardness=2.5, specularity=2.0)),
    # finishes.py's own: the cowl's aluminium, the wheel covers' linen and the propeller, which keep its values
    (r'cowl|linen|propeller|walnut|cane|ash|strut', {}),
    # the guns' sheet, which the Breguet 14's and the O/400's guns wear by its name: kept as it is
    (r'lewis3', {}),
    COAMING,
]
