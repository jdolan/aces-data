"""The Zeppelin-Staaken R.VI, R.39/16, for ../mgg8.py: what each colour and paint of the source is, and where
its moving parts, guns, cockpit and crew are. Places are in the game's axes (x toward the nose, y toward the
left wing, z up, in metres), before centring: as the source has them, standing nose up, but for the eye and
the seats, which are in the aircraft as levelled."""

TITLE = 'Staaken R.VI'
SOURCE = 'zeppelin-staaken/zeppelin-staaken_r.vi__r.3916.glb'

COLOURS = {
    '#e5e3de': 'marking', '#0e0e12': 'marking',     # the crosses
    '#1b1716': 'tyre',
    '#282f30': 'strut', '#33343c': 'strut', '#817f84': 'strut', '#20272f': 'strut',     # struts, wires, frames
    '#221e1e': 'leather',                           # the rings' cushions and the pilots' seats
    '#4c3427': 'interior',                          # the floor, the panel board and the tail skid
    '#9c7857': 'blade', '#866e3f': 'brass',
    '#6e6f78': 'alloy', '#363936': 'alloy', '#d9d4c8': 'alloy',   # fittings and the nose lamps
    '#929290': 'iron', '#222126': 'iron',           # the engines' heads, and ironwork
    '#3f322c': 'exhaust',                           # the exhaust stubs
    '#22241d': 'radiator',
    '#b8cdd1': 'glass',
}


def _mid(lo, hi):
    return (lo + hi) / 2


def _in(lo, hi, low, high):
    """Whether a piece's middle lies in the box from low to high."""
    mid = _mid(lo, hi)
    return all(a <= c <= b for a, c, b in zip(low, mid, high))


GUN_COLOURS = ('#222126', '#4c3427')
NOSE = ((9.9, -0.3, 3.4), (11.0, 0.3, 4.4))
DORSAL = ((-0.6, -0.35, 2.7), (1.0, 0.35, 3.1))
VENTRAL = ((-0.6, -0.3, 0.5), (0.5, 0.3, 1.5))

# What a colour is in one place, before what it is elsewhere: (role, test(colour, lo, hi, triangles)).
PLACES = [
    # the Parabellums of the nose ring and the dorsal ring's pair, to be held by their gunners
    ('observer gun', lambda c, lo, hi, n: c in GUN_COLOURS and any(_in(lo, hi, *box) for box in (NOSE, DORSAL))),
    # its gunner is within the fuselage, so it stays where the source has it, pointing down and aft
    ('gunmetal', lambda c, lo, hi, n: c in GUN_COLOURS and _in(lo, hi, *VENTRAL)),
    # the radiators over the nacelles
    ('radiator', lambda c, lo, hi, n: c == '#6e6f78' and abs(_mid(lo, hi)[1]) > 3 and _mid(lo, hi)[2] > 4.3
     and (hi - lo)[1] > 0.5),
]
GUNS = [('nose', lambda mid: mid[0] > 5), ('dorsal', lambda mid: True)]

# 890 square metres of fabric at 48 texels a metre: the wings and the fuselage on sheets of 4096, the tail on 2048.
SKINS = dict(wings=dict(size=(4096, 4096), margin=12), fuselage=dict(size=(4096, 4096), margin=10),
             tail=dict(size=(2048, 2048), margin=8))

# The source stands on its wheels and skid: the line from its rear propellers' hubs to its front ones' is this
# far nose up.
PITCH = 8.06

TAIL_X = -7.0               # aft of this is the tail
AILERON_CHORD = 1.0
UPPER_Z = 3.0
COWL_X = 99.0
WING_Y = 1.0                # a marking farther out than this is on a wing

# The crosses' black lies in the plane of their white, which it would flicker against: it stands 3 mm proud.
PROUD = {'#0e0e12': 0.003}

# The nacelles are sheet metal.
PAINTED = {'rvi_nac_': 'cowl'}

# The upper wing's ailerons are welded into its top, their undersides apart: cut at the hinge.
CUTS = [(lambda label, lo, hi: label == 'rvi_upper_paint_top' and hi[1] - lo[1] > 40, 2.22, 14.0)]


def CONTROLS(label, lo, hi):
    """The control surface that a painted piece is: the ailerons, outboard on the upper wing; an elevator
    behind each of the two tailplanes; and the two rudders, either side of the fixed central fin."""
    mid, size = _mid(lo, hi), hi - lo
    side = 'left' if mid[1] > 0 else 'right'
    if label.startswith('rvi_upper_paint') and mid[2] > 4 and abs(mid[1]) > 14 and hi[0] < 2.25:
        return 'aileron-' + side
    if label.startswith('rvi_upper_paint') and mid[0] < -9.9 and hi[0] < -9.8:
        return 'elevator' if mid[2] > 2 else 'elevator-2'
    if label == 'rvi_fus_paint_side' and mid[0] < -9 and abs(mid[1]) > 1.5 and size[1] < 0.3:
        return 'rudder-' + side
    return None


# The guns' stocks, by their colour; and each gunner's grip: ahead of its butt, and under its barrel.
STOCKS = ('#4c3427',)
GRIP = (0.12, -0.10)

# The cabin, lined within: the box of the fuselage that is turned in, and the paint it takes there.
LINING = ((7.3, -0.95, 2.2), (10.0, 0.95, 4.1))
LINING_PAINT = '#a08c68'

# The pilot's eye, on the right, behind the windscreen; and the seats, as aircraft.json takes them. The pilots sit
# 17 cm under the source's seats, in the cabin that cabin.py builds: the source's eye was level with the windows' heads.
EYE = (8.72, -0.36, 2.25)
SEATS = [('the pilot', (8.87, -0.36, 1.48)), ('the second pilot', (8.87, 0.36, 1.48)),
         ('the nose gunner, standing at his ring', (10.65, 0.0, 1.66)),
         ('the rear gunner, standing at his ring', (0.85, 0.0, 2.07))]

# The windows': clear panes, near white and all but clear, as everything the pilots see is seen through them
# (at 26 of 255, and two faces a pane, a gunner's brown coat seen through one was grey)
GLASS = (236, 240, 244, 10)

# The source paints the insides black; bare wood and canvas, as they were.
PAINT = {}

# Dials on the pilot's side of the source's panel board, before the right seat, in the aircraft as levelled.
PANEL = (9.63, -0.36, 1.95)
