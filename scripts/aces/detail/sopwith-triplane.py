"""The Sopwith Triplane: what each texel is made of, and how it is worn and dirtied. See acdetail.py.

Its textures are palettes (surfaces/sopwith-triplane.py): each swatch is sampled by many places on
the model, a wing's olive by every wing's top, so nothing here is laid by place. Each swatch is
classed by what it is painted as, and takes its wear, grime and oil in the texture, small enough
that its repeats do not show, and as much as the parts that sample it want: the black cowl the
most castor oil, the sides less, the tail's linen none. A rib, a streak behind an exhaust or the
oil aft of the cowl, laid where it is on the model, would want each part's UVs of its own (as
acunwrap.py gives a wing's)."""
from shared import COAMING, grey, dark, hue

AIRCRAFT = 'sopwith-triplane'

# The fuselage's swatches (surfaces/sopwith-triplane.py's REGIONS): x0, y0, x1, y1 in texels.
OLIVE_SIDE = (0, 0, 2048, 465)
NAME = (40, 470, 1210, 960)
STRUTS = (1214, 470, 1756, 1676)
BLACK = (580, 966, 936, 1336)
TYRES = (942, 970, 1210, 1340)
COCKPIT = (580, 1360, 926, 1630)
LEATHER = (66, 1646, 594, 1904)
ALUMINIUM = (674, 1784, 2024, 2016)
UNDERSIDE = (935, 1350, 1215, 1700)

SKINS = {
    'fuselage': dict(
        classes=['linen',
                 ('lacquer', dict(rect=STRUTS)),
                 ('paint', dict(rect=BLACK)),                     # the black cowl and wheel covers
                 ('rubber', dict(rect=TYRES)),
                 ('wood', dict(rect=COCKPIT)),
                 ('leather', dict(rect=LEATHER)),
                 ('aluminium', dict(rect=ALUMINIUM))],
        positional=False, streak='u', grain=3.0, relief=0.8,
        regions=[dict(rect=BLACK, oil=0.85, grime=1.3), dict(rect=OLIVE_SIDE, oil=0.35, up=0.3),
                 dict(rect=NAME, oil=0.25, up=0.3), dict(rect=ALUMINIUM, oil=0.6),
                 dict(rect=UNDERSIDE, grime=0.4)]),
    # The wings' swatches: their tops olive, faded; their undersides clear-doped, and a little dirty: at 1.35 the
    # grime read as brown blotches a metre across, on every underside alike.
    'wings': dict(
        classes=['linen', ('aluminium', dict(rect=(0, 1836, 2048, 2048)))],
        # the tops' grime and fade are light too: a face takes whatever part of its swatch, so a blot of either lies
        # across a wing as a dark band a metre wide
        positional=False, streak='u', relief=0.5, scratches=0.5, fade_amount=0.2,
        regions=[dict(rect=(0, 0, 2048, 458), up=1.0, grime=0.3), dict(rect=(0, 458, 2048, 890), up=0.0, grime=0.4),
                 dict(rect=(0, 890, 2048, 1392), up=1.0, grime=0.3),
                 dict(rect=(0, 1392, 2048, 1836), up=0.0, grime=0.4)]),
    # The Vickers: its body's greys and black blued, its brass, grips, ammunition leather and
    # turned discs.
    'gun': dict(
        classes=['blued',
                 ('brass', dict(select=hue(58, 20, 0.5, 0.5))),
                 ('lacquer', dict(rect=(1060, 532, 1948, 988))),
                 ('leather', dict(rect=(32, 1020, 1040, 1600))),
                 ('aluminium', dict(rect=(1060, 1020, 2020, 1600))),
                 ('steel', dict(select=grey(0.6, 0.8)))],
        positional=False, blacken=1.0, scratches=1.2, machining=2.0,
        blued=(0.13, 0.135, 0.15)),         # lighter than the builder's: at its blue-black the gun showed no form
    'coaming': COAMING,
}
