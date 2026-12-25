"""The Fokker D.VIII: what each texel is made of, and where it is worn and dirtied. See acdetail.py.

Its Oberursel rotary throws its castor oil aft under the cowl and along the fuselage. Its conversion
gave every texel one place on the model, and its surfaces recipe classes them by its atlas's bands."""
from shared import from_surfaces, places

AIRCRAFT = 'fokker-d8'

globals().update(places(AIRCRAFT, rotary=True))
PATCHES = 3
# A new aircraft, in service weeks: less oil and grime than the recipes' measure, which left the pale
# underside of its wing near as dark as its top.
# (That underside is pale blue by Jay's choice, 24 Dec 2026, though the reproductions' are olive: it stays.)
OIL = 0.08
# Little bleaching: the printed fabric's colours came out pastel on every upper surface, where the photographs of
# Old Rhinebeck's (photos/fokker-d8/replica-rhinebeck-ev157-nose-side.jpg) show them dark and muted.
FADE = 0.35
GRIME = 0.5


SKINS = {
    # painted plywood, which chips and scratches little, and the pilot sees it close
    'wings': dict(classes=from_surfaces(plywood='paint'), wear=0.0, scratches=0.3),
    # The cowl, the decking, the axle's wing and the wheel covers, painted sheet and cloth (finishes.py takes the
    # struts, tyres and fittings off this skin): no chips, which stood white all over the cowl, little grime and
    # a third of the relief, so that the paint reads as paint on metal and not as stone.
    'fuselage': dict(classes=from_surfaces(metal='lacquer', strut='paint'), wear=0.0, scratches=0.1, grime=0.08, relief=0.2),
    # cloth drawn tight and doped: less of the wear's relief and few scratches, which read as creases
    'fabric': dict(classes=from_surfaces(), relief=0.4, scratches=0.3),
    'tail': dict(classes=from_surfaces(), relief=0.4, scratches=0.3),
}
