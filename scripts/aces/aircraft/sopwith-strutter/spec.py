"""The Sopwith 1 1/2 Strutter, for ../mgg8.py: what each colour of the source's palette is, and where its moving
parts, guns, cockpits and crew are. Places are in the game's axes (x toward the nose, y toward the left wing, z
up, in metres), before centring: as the source has them, standing nose up, but for the eye and the seats, which
are in the aircraft as levelled."""

TITLE = 'Sopwith 1 1/2 Strutter'
SOURCE = 'sopwith-strutter/sopwith_1_12_strutter.glb'

COLOURS = {
    # the roundels, the rudder's stripes and serial, and the wheel covers
    '#2a407b': 'marking', '#ece7e0': 'marking', '#b63127': 'marking', '#993728': 'marking',
    '#3a3d60': 'marking', '#bebba3': 'marking',
    '#2a2524': 'tyre',
    '#c8571d': 'strut', '#9a9d9c': 'strut', '#4c413b': 'strut', '#c8c2ab': 'strut', '#1b1b1b': 'strut',
    '#2a2526': 'strut',                             # the wheels' inner discs
    '#262626': 'gunmetal',                          # the Vickers and the Scarff ring
    '#4c4235': 'cowl colour',
    '#5c5e5d': 'alloy', '#8f8e93': 'alloy', '#b9babe': 'alloy',
    '#3c4043': 'iron', '#55565a': 'iron', '#0e0d12': 'iron',     # the rotary's cylinders and ironwork
    '#a8633f': 'brass', '#8b6a3a': 'brass',
    '#a7683b': 'blade', '#bf7844': 'blade', '#9e783a': 'blade',  # the airscrew and its tips' sheathing
    '#a87844': 'interior', '#977646': 'interior',   # the cockpits' woodwork and the tail skid
    '#402a18': 'leather',                           # the coamings
    '#dfd8bf': 'dial',
    '#baccd1': 'glass',
}


def _mid(lo, hi):
    return (lo + hi) / 2


# The observer's Lewis, on its ring, and its stock.
LEWIS = ((0.1, -0.22, 1.5), (0.66, 0.22, 2.55))


def _lewis(c, lo, hi, n):
    mid = _mid(lo, hi)
    return (c in ('#262626', '#a87844', '#1b1b1b') and hi[1] - lo[1] < 0.3
            and all(a <= m <= b for a, m, b in zip(LEWIS[0], mid, LEWIS[1])))


# What a colour is in one place, before what it is elsewhere: (role, test(colour, lo, hi, triangles)).
PLACES = [('observer gun', _lewis)]

# The source stands on its wheels and skid: its rotary's cylinders and airscrew lie this far nose up.
PITCH = 12.66

TAIL_X = -2.0               # aft of this is the tail
AILERON_CHORD = 1.0
UPPER_Z = 2.0
COWL_X = 99.0               # the cowl is a colour of the palette
WING_Y = 1.0                # a marking farther out than this is on a wing

# The guns' stocks, by their colour; and each gunner's grip: ahead of its butt, and under its barrel.
STOCKS = ('#a87844',)
GRIP = (0.12, -0.10)

# The pilot's eye, behind his windscreen; and the seats, as aircraft.json takes them.
EYE = (2.30, 0.0, 1.76)
SEATS = [('the pilot', (2.45, 0.0, 0.99)), ('the observer, standing at his ring', (0.92, 0.0, 1.17))]

GLASS = (200, 215, 225, 50)     # the windscreen's

# The wings' atlas at 4096, and the tail's at 2048: at half those the roundels' edges, the serial and the weathering
# are soft from as near as the viewer goes.
SKINS = dict(wings=dict(size=(4096, 4096), margin=12), tail=dict(size=(2048, 2048), margin=8))
