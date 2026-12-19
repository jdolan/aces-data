"""The SPAD S.XIII: what each texel is made of, and where it is worn and dirtied. See acdetail.py.

Its Hispano-Suiza 8B is water-cooled: oil weeps from about its cowl, and its exhausts, a manifold
down each side of the cowl into a long pipe, stain the fuselage aft of the pipes' ends. X-Plane's
OBJ8 names no parts: the surfaces recipe's are split by place, and the classes take them, with
rectangles of the texture where a swatch is one thing."""
from shared import COAMING, grey, dark

AIRCRAFT = 'spad-s13'

ENGINE = dict(hub=(2.3, 0.15, 0.0), radius=0.55, rotary=False, weep=1.2)
# The pipes' open ends, aft along each side, and the manifolds' stubs at the cowl.
EXHAUSTS = [dict(at=(0.55, 0.285, 0.58), length=1.4, spread=0.05, widen=0.09, drop=0.05, side=0.25, amount=1.6)]
PORTS = [dict(at=(2.35, 0.36, 0.53), reach=0.45)]
COCKPITS = [dict(at=(1.2, 0.62, 0.0), radius=0.5)]
WALKWAYS = [((0.6, -0.7, 0.35), (1.8, 0.0, 1.0))]
WHEELS = [dict(at=(2.26, -1.04, 0.75), reach=1.4)]
PATCHES = 7

FUSO = [
    'linen',
    ('lacquer', dict(parts=r'^cabane struts$')),
    ('paint', dict(parts=r'^cowl and panels$')),
    ('rubber', dict(parts=r'^tyres$')),
    ('linen', dict(parts=r'^wheel covers$')),
    ('paint', dict(rect=(0, 1180, 222, 1490))),                # the radiator's shutters
    ('aluminium', dict(rect=(0, 1605, 222, 2048))),            # the spinner
    ('exhaust', dict(rect=(890, 1505, 1462, 1765))),           # the exhaust pipes' swatch
]

SKINS = {
    'fuso': dict(classes=FUSO),
    'ali': dict(classes=[
        'linen',
        ('lacquer', dict(parts=r'^struts and wires$')),
        ('steel', dict(parts=r'^struts and wires$', select=dark(0.28))),
    ]),
    'stab': dict(classes=['linen']),
    'propeller': dict(classes=['lacquer'], positional=False),
    'dentro': dict(classes=['wood', ('blued', dict(parts=r'^guns$'))], blacken=0.85, machining=2.0),
    'coaming': COAMING,
}
