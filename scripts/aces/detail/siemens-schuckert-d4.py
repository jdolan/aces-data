"""The Siemens-Schuckert D.IV: what each texel is made of, and how it is worn and dirtied. See
acdetail.py.

Its Siemens-Halske Sh.III, a rotary whose crankcase and propeller turn apart, throws its castor oil
aft along the fuselage. Its wings have UVs of their own (acunwrap.py), laid by place; the fuselage,
engine and guns are palettes (surfaces/siemens-schuckert-d4.py's REGIONS), laid in the texture. The
propeller wears the engine's texture."""
from shared import COAMING, from_surfaces, places

AIRCRAFT = 'siemens-schuckert-d4'

globals().update(places(AIRCRAFT, rotary=True))
PATCHES = 5

SKINS = {
    'wings': dict(classes=from_surfaces()),
    'fuselage': dict(classes=from_surfaces(), positional=False, oil=0.35, grain=3.0),
    'engine': dict(classes=['iron', ('lacquer', dict(surf='prop'))], positional=False, oil=0.0,
                   regions=[dict(rect=(0, 0, 1790, 2048), oil=0.9)]),
    'spandau': dict(classes=['blued'], positional=False, machining=2.0),
    'coaming': COAMING,
}
