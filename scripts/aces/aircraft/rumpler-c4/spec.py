"""The Rumpler C.IV, for ../mgg8.py: what each colour of the source's palette is, and where its moving parts,
cockpits and crew are. Places are in the game's axes (x toward the nose, y toward the left wing, z up, in
metres), before centring: as the source has them, standing nose up, but for the eye and the seats, which
are in the aircraft as levelled."""

TITLE = 'Rumpler C.IV'
SOURCE = 'rumper-c4/rumpler_c.iv__c.850016.glb'     # the folder's name is the download's

COLOURS = {
    '#e9eee6': 'marking', '#111316': 'marking',     # the crosses, the 3, the arrows and the serial
    '#1e1d1c': 'tyre',
    '#abb5bf': 'strut', '#3d3431': 'strut',         # struts, wires, the ring's mount; the undercarriage
    '#492c1a': 'leather',                           # the coamings and the seats' cushions
    '#7c5b3f': 'interior',                          # the cockpits' walls, floor and panel
    '#dfd9c2': 'dial',
    '#794d2a': 'blade', '#4d2116': 'blade',         # the propeller's laminations
    '#5c5a59': 'iron', '#1b1e1d': 'iron',           # the engine's cylinders
    '#4a3126': 'exhaust',
    '#adacb0': 'alloy', '#8c8e93': 'alloy', '#ecefec': 'alloy', '#d6d4bc': 'alloy',
    '#a15d41': 'brass', '#b48b43': 'brass', '#a97339': 'brass', '#0e0e0a': 'brass',
    '#282c2a': 'gunmetal',                          # the pilot's Spandau
    '#2e2e28': 'radiator', '#71392d': 'radiator',
    '#cbcecb': 'glass',
}


def _mid(lo, hi):
    return (lo + hi) / 2


# What a colour is in one place, before what it is elsewhere: (role, test(colour, lo, hi, triangles)).
PLACES = [
    ('spinner', lambda c, lo, hi, n: c in ('#71392d', '#0e0e0a') and _mid(lo, hi)[0] > 3.6),
    ('interior', lambda c, lo, hi, n: c == '#a97339' and _mid(lo, hi)[0] < -2.5),   # the tail skid, wood
    # the observer's Parabellum, its stock and its pivot, stowed tilted up and ahead over its ring
    ('observer gun', lambda c, lo, hi, n: (c in ('#282c2a', '#a97339') or (c == '#abb5bf' and n == 108))
     and _mid(lo, hi)[0] < 1.3 and 0.1 < _mid(lo, hi)[1] < 0.35 and lo[2] > 1.6 and hi[2] < 2.3),
]

# The source stands on its wheels and skid: its nose this far up, as its cylinders and propeller have it.
PITCH = 13.48

TAIL_X = -2.0               # aft of this is the tail
AILERON_CHORD = 1.0         # a painted piece of less chord than this, outboard, is an aileron
UPPER_Z = 1.9               # and one above this is on the upper wing
COWL_X = 3.0                # the fuselage ahead of this is the engine's metal cowl
WING_Y = 0.9                # a marking farther out than this is on a wing

# The observer's gun's stock, by its colour; and his grip: ahead of its butt, and under its barrel.
STOCKS = ('#a97339',)
GRIP = (0.12, -0.10)

# The pilot's eye, under the upper wing and over the coaming; and the seats, as aircraft.json takes them.
EYE = (1.52, 0.0, 1.78)
SEATS = [('the pilot', (1.67, 0.0, 1.01)), ('the observer, standing at his ring', (0.66, 0.0, 0.95))]

GLASS = (200, 215, 225, 50)     # the windscreen's
DIAL_PROUD = -0.01              # the source sinks its dials into the panel: moved aft, to stand proud of it

# Its paint's rib tapes, as the AEG's: the museum's C.IV shows hardly a rib on its wings (Deutsches Museum photographs,
# see ../POLISHING.md, Ribs), so the tapes are a faint trace; and the wings' atlas at 4096, for the texel density that they want.
TAPES = 0.075
# The tail at 2048: at 1024 its weave broke up into coarse bumps on the fin.
SKINS = dict(wings=dict(size=(4096, 4096), margin=12), fuselage=dict(size=(4096, 4096), margin=8),
             tail=dict(size=(2048, 2048), margin=8))

# A plain machine of its nation, not one unit's: the white arrow along each side of the fuselage and the one on its
# back, and the 3 beside them. Here the axes are the source's: x, then sideways, then up. The fuselage crosses' white
# fields lie aft of x -0.95 on its sides; the wings' are 4 m and more from the centre line.
def _unit(c, lo, hi, n):
    x, side, up = _mid(lo, hi)
    return c == '#e9eee6' and abs(side) < 0.7 and (-0.95 < x < 1.6 or (abs(side) < 0.1 and -1.3 < x < 0 and up > 1.1))


REMOVE = [_unit]
