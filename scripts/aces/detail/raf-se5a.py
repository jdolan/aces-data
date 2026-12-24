"""The RAF S.E.5a: what each texel is made of, and where it is worn and dirtied. See acdetail.py.

Its Hispano-Suiza V8 is water-cooled, not a rotary: no castor oil spray, but oil weeping from the
cowling's panels, and its exhausts, long pipes down each side of the fuselage, stain the fuselage
aft of their ends."""
from shared import COAMING, grey, dark, hue

AIRCRAFT = 'raf-se5a'

ENGINE = dict(hub=(2.45, 0.1, 0.0), radius=0.55, rotary=False, weep=1.2)
# The pipes' open ends, under the cockpit, and their manifolds' hot ends, each side.
EXHAUSTS = [dict(at=(-0.22, 0.28, 0.36), length=1.6, spread=0.05, widen=0.09, drop=0.06, side=0.25, amount=1.6)]
PORTS = [dict(at=(2.5, 0.33, 0.36), reach=0.7)]
COCKPITS = [dict(at=(0.3, 0.45, 0.0), radius=0.55)]
WALKWAYS = [((0.3, -0.45, 0.35), (1.5, 0.05, 1.0))]
WHEELS = [dict(at=(1.84, -1.15, 0.75), reach=1.4)]
PATCHES = 7


def engine_bay(P, N):
    return P['x'] > 1.75


SKINS = {
    'texture': dict(classes=[
        'linen',
        ('lacquer', dict(surf='strut')),                         # varnished spruce struts
        ('steel', dict(parts=r'/(axes|support|cables|liaison[DG])$')),
        ('paint', dict(parts=r'/fuselage$', where=engine_bay)),  # the engine bay's panels
        ('paint', dict(parts=r'/capot$')),
        ('aluminium', dict(parts=r'/(trous|moteur|bol|bouchon|air|tourvitres)$')),
        ('exhaust', dict(parts=r'/echapes$')),
        ('lacquer', dict(parts=r'/helice$')),
        ('linen', dict(parts=r'/roue[DG]$')),                    # the wheel covers
        ('rubber', dict(parts=r'/roue[DG]$', select=dark(0.3))),
    ], finish=dict(roughness=2.75, hardness=1.56, specularity=2.18),     # the fabric, as Jay set it
       # the parts that are not fabric, each with a finish of its own (aircraft/raf-se5a/finishes.py)
       also=dict(texture_cowl=dict(roughness=2.0, hardness=2.5, specularity=2.25),
                 texture_radiator=dict(roughness=2.5, hardness=3.0, specularity=2.5),
                 texture_engine=dict(roughness=2.5, hardness=3.5, specularity=2.25),
                 texture_exhaust=dict(roughness=2.0, hardness=2.5, specularity=1.75),
                 texture_wood=dict(roughness=1.5, hardness=2.5, specularity=3.0),
                 texture_fittings=dict(roughness=1.0, hardness=3.0, specularity=2.5))),
    # The Lewis on the Foster mount: blackened steel, worn bright at its edges.
    'gun': dict(classes=['blued', ('lacquer', dict(select=hue(25, 22, 0.35, 0.15)))], blacken=1.0, scratches=1.5,
                machining=2.0, finish=dict(roughness=5.38, hardness=3.47, specularity=2.36)),
    # The Vickers' flat colors (FlightGear's palette): its body blued, its fittings steel.
    'palette': dict(classes=['blued', ('steel', dict(select=grey(0.45, 0.7))), ('steel', dict(select=grey(0.9, 1.0)))],
                    positional=False, surfaces=False, relief=0.0, scratches=0.0),
    'wood1': dict(classes=['lacquer'], positional=False, surfaces=False),
    'brushed_alloy': dict(classes=['aluminium'], positional=False, surfaces=False),
    'brushed_brass2': dict(classes=['brass'], positional=False, surfaces=False),
    'bolt-m8': dict(classes=['steel'], positional=False, surfaces=False),
    'bolt-m8_888888': dict(classes=['steel'], positional=False, surfaces=False),
    'rivet_888888': dict(classes=['steel'], positional=False, surfaces=False),
    'interior': dict(classes=['wood'], grime=1.2),
    'coaming': COAMING,
}
