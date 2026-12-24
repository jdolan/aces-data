"""The Airco D.H.2: what each texel is made of, and where it is worn and dirtied. See acdetail.py.

A pusher: its Gnome Monosoupape sits at the back of the nacelle, behind the pilot, and throws its
castor oil aft, onto the booms, the tailplane and the propeller, not onto the nacelle."""
from shared import COAMING, grey, hue, dark

AIRCRAFT = 'airco-dh2'

# The rotary, its centre in the OBJ's axes, and how far its oil reaches.
ENGINE = dict(hub=(0.95, 0.2, 0.0), radius=1.25, rotary=True, reach=2.6, oil=0.9, weep=1.0)
COCKPITS = [dict(at=(2.7, 0.4, 0.0), radius=0.55)]
# The main wheels, whose mud spatters the lower wing's underside and the nacelle's belly.
WHEELS = [dict(at=(1.87, -1.15, 0.75), reach=1.4)]
PATCHES = 7


SKINS = {
    'texture': dict(classes=[
        'linen',
        ('wood', dict(surf='strut')),                           # struts, skid, horns: painted spruce
        ('paint', dict(parts=r'/structure$', rect=(880, 1900, 1610, 2016))),    # the booms
        ('steel', dict(parts=r'/(cables|cable\w+|\w+cables\d|liaison[DG])$')),
        ('steel', dict(parts=r'/trous$')),
        ('paint', dict(parts=r'/portemunitions$')),             # the drums' racks
        ('blued', dict(parts=r'/gun$')),
        ('lacquer', dict(parts=r'/helice$')),
        ('linen', dict(parts=r'/roue[DG]$')),                   # the wheel covers' doped linen
        ('rubber', dict(parts=r'/roue[DG]$', select=grey(0.0, 0.62))),
        ('steel', dict(parts=r'/roue[DG]$', select=grey(0.62, 1.0))),
    ], finish=dict(roughness=1.3, hardness=1, specularity=3.25)),     # as Jay set it in the aircraft viewer
    # The Monosoupape's nine cylinders share one block's texels, so its oil is laid in the texture.
    'gnome': dict(classes=['iron'], positional=False, oil=1.0),
    'interior': dict(classes=['wood'], grime=1.2),
    'seat': dict(classes=['leather'], positional=False),
    'coaming': COAMING,
}
