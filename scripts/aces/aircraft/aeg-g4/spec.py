"""The AEG G.IV, for ../mgg8.py: what each colour of the source's palette is, and where its moving parts, guns,
cockpits and crew are. Places are in the game's axes (x toward the nose, y toward the left wing, z up, in
metres), before centring: as the source has them, standing nose up, but for the eye and the seats, which
are in the aircraft as levelled."""

TITLE = 'AEG G.IV'
SOURCE = 'aeg-g4/aeg_g.iv__57418.glb'

COLOURS = {
    '#eaeae5': 'marking', '#121012': 'marking',     # the crosses and the IV
    '#171812': 'tyre',
    '#8f9190': 'strut', '#1b1d20': 'strut', '#191b19': 'strut',     # wires, struts, wheel covers
    '#2a2224': 'leather',                           # the coamings and the pilot's seat
    '#5f3a22': 'interior',                          # the tail skid
    '#773922': 'blade',
    '#383d3b': 'iron',                              # the engines' cylinders
    '#abaca9': 'alloy', '#7e8084': 'alloy', '#2a2e2c': 'alloy',     # crankcases, fittings, wheel hubs
    '#9a7b42': 'exhaust',                           # the exhaust pipes
    '#2e2928': 'radiator', '#9f9f91': 'radiator',
    '#bccad3': 'glass',
}


def _mid(lo, hi):
    return (lo + hi) / 2


# What a colour is in one place, before what it is elsewhere: (role, test(colour, lo, hi, triangles)).
PLACES = [
    # the nose and rear gunners' Parabellums, their drums, stocks and pivot, above the decks
    ('observer gun', lambda c, lo, hi, n: c in ('#2a2e2c', '#5f3a22') and _mid(lo, hi)[2] > 1.7
     and abs(_mid(lo, hi)[1]) < 0.25),
    ('tub', lambda c, lo, hi, n: c == '#121012' and (hi - lo)[0] > 3),          # the cockpits' inside
    # the bombs on their racks under the lower wing, the markings' black: 24 pieces of 108 triangles, each
    # 0.31 m long, 0.13 high and 0.035 across. (A test of thickness alone takes the crosses too: the wings slope.)
    ('strut', lambda c, lo, hi, n: c == '#121012' and n == 108 and (hi - lo).max() < 0.4),
]
GUNS = [('nose', lambda mid: mid[0] > 2.5), ('rear', lambda mid: mid[0] <= 2.5)]

# The source stands on its wheels and skid: its nose this far up, as its propellers have it.
PITCH = 8.54

TAIL_X = -1.5               # aft of this is the tail
AILERON_CHORD = 1.0         # a painted piece of less chord than this, outboard, is an aileron
UPPER_Z = 2.5               # and one above this is on the upper wing
COWL_X = 99.0               # no engine in the nose
WING_Y = 1.0                # a marking farther out than this is on a wing

# The guns' stocks, by their colour; and each gunner's grip: ahead of its butt, and under its barrel.
STOCKS = ('#5f3a22',)
GRIP = (0.12, -0.10)

# The pilot's eye, on the right, over the coaming; and the seats, as aircraft.json takes them.
EYE = (2.55, -0.12, 2.05)
SEATS = [('the pilot', (2.70, -0.12, 1.28)), ('the nose gunner, standing at his ring', (4.45, 0.0, 1.42)),
         ('the rear gunner, standing at his ring', (1.15, 0.0, 1.37))]

# The windscreen's, as the fleet's screen_glass, and fainter: it is a slab, seen through both its faces.
GLASS = (211, 209, 228, 18)

# The source's pale rib tapes, at four fifths of their strength: plain, paler lines, as the survivor's are (Ottawa,
# AEG_GIV_CASM_2012_10.jpg); whole, they read as white stripes on the night's dark fabric.
TAPES = 0.8
# The wings, 155 square metres of them, on a larger atlas.
SKINS = dict(wings=dict(size=(4096, 4096), margin=12),
             # the tail larger too: its tapes are two texels of the source's paint, and smear at 1024
             tail=dict(size=(2048, 2048), margin=8))

# The source paints the cockpits' inside the night's black; bare wood and canvas, as they were.
PAINT = {'tub': '#5c4830'}

# The source's cockpits have no instruments: a panel with three dials under the pilot's front coaming.
PANEL = (3.26, -0.12, 1.76)
