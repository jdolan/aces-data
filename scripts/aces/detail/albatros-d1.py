"""The Albatros D.I: what each texel is made of, and where it is worn and dirtied. See acdetail.py.

Its Mercedes D.III's exhaust pipe is on the right, its plywood fuselage varnished where the paint leaves the wood.
Its two Spandaus share their texels."""
from shared import from_surfaces, places

AIRCRAFT = 'albatros-d1'

globals().update(places(AIRCRAFT, exhausts='right'))
# The oil that weeps about the engine stood as brown blots on the plywood ahead of the louvre, where the flying D.II
# is clean wood (photos/albatros-d1): a little of it stays.
for engine in ENGINES:
    engine['weep'] = 0.2
PATCHES = 6
# The chips along every panel's edge stood as a comb of white glints along the varnished fuselage's top, and the
# grime's streaks as fans in its sheen: a varnished machine shows a broad, even satin (photos/albatros-d1).
WEAR = 0.3
SCRATCHES = 0.4
GRIME = 0.2

SKINS = {
    # The plywood is classed wood, not lacquer: lacquer's sharp sheen glinted white on every grain of the relief along
    # the fuselage's sunlit top. Its varnish is the material's specularity (aircraft/albatros-d1/varnish.py), as the
    # Albatros D.Va's is. The propeller the same: as lacquer its blade speckled white.
    # No repair patches on it: a patch is doped linen, and on the plywood each one stood as a faint pale rectangle.
    'albd2_f': dict(classes=from_surfaces(('wood', dict(surf='plywood')), ('wood', dict(surf='prop'))), patches=0),
    # the wings' linen hardly worn: at the recipe's wear its pale blotches clouded the undersides' blue from below
    'albd2_w': dict(classes=from_surfaces(), wear=0.25, scratches=0.3),
    'albintwalls': dict(classes=from_surfaces(), positional=False),
    'wood2': dict(classes=from_surfaces(), positional=False),
    'spandau': dict(classes=['blued'], positional=False),
}
