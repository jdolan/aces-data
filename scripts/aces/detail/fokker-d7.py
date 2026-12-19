"""The Fokker D.VII: what each texel is made of, and where it is worn and dirtied. See acdetail.py.

Its Mercedes D.IIIa's exhaust stack is on the right. Its maps are hand-made, and it has no surfaces
recipe: its texels are classed by place and colour. Its default is painted from the clean skins by the
liveries recipe's DEFAULT, as aclivery.py painted it, and every livery likewise; the D.VIIF wears its
model."""
from shared import from_surfaces, places, grey, hue, dark

AIRCRAFT = 'fokker-d7'

globals().update(places(AIRCRAFT, exhausts='right'))
PATCHES = 6


def nose(P, N):
    return P['x'] > 1.6


def wheels(P, N):
    return P['y'] < -0.85


WOOD = ('lacquer', dict(select=hue(28, 16, 0.4, 0.25)))

SKINS = {
    'hull': dict(classes=['linen', ('paint', dict(where=nose)), WOOD, ('steel', dict(select=grey(0.25, 0.6, 0.08)))]),
    'wings': dict(classes=['linen', WOOD]),
    'floaters': dict(classes=['linen', ('paint', dict(where=nose)), WOOD,
                              ('rubber', dict(where=wheels, select=dark(0.2))),
                              ('steel', dict(where=wheels, select=grey(0.3, 1.0)))]),
    'engine': dict(classes=['iron', ('brass', dict(select=hue(45, 15, 0.4, 0.3)))], oil=0.6, machining=1.0),
    'gun': dict(classes=['blued'], machining=1.5),
    'cockpit': dict(classes=['wood', ('steel', dict(select=grey(0.5, 1.0, 0.1))), ('leather', dict(select=hue(15, 12, 0.5, 0.15)))],
                    grime=1.2),
}
