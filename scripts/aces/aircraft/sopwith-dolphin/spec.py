"""The Sopwith 5F.1 Dolphin, for ../mgg8.py: what each colour of the source's palette is, and where its moving
parts, guns, cockpit and crew are. Places are in the game's axes (x toward the nose, y toward the left wing, z
up, in metres), before centring: as the source has them, standing nose up, but for the eye and the seat, which
are in the aircraft as levelled."""

TITLE = 'Sopwith Dolphin'
SOURCE = 'sopwith-dolphin/sopwith_5f.1_dolphin.glb'

COLOURS = {
    # the roundels, the rudder's stripes and the serial
    '#21366c': 'marking', '#b1202b': 'marking', '#ebe6e8': 'marking', '#191514': 'marking',
    '#272322': 'tyre',
    '#4f4436': 'strut', '#d19f4b': 'strut', '#2c2c2c': 'strut', '#c9c3a5': 'strut',
    '#8f908d': 'alloy', '#b6bdba': 'alloy', '#c1bfbd': 'alloy', '#abacb4': 'alloy',
    '#5c594c': 'blade', '#a55b29': 'blade',        # the airscrew and its wooden boss
    '#a37b3e': 'interior', '#3d2b1c': 'leather',   # the cockpit's woodwork and coaming
    '#1f1f2b': 'radiator',                         # the side radiators
    '#0b0e0b': 'exhaust', '#2f2627': 'exhaust',    # the manifolds and their pipes
    '#1a1d1c': 'gunmetal', '#292532': 'gunmetal', '#232321': 'gunmetal',  # the Vickers, the Lewis and their mounts
    '#ded9bf': 'dial',
    '#b4ced5': 'glass',
}


# The airscrew's metal boss plate, which turns with it.
PLACES = [('spinner', lambda c, lo, hi, n: c == '#abacb4' and (lo[0] + hi[0]) / 2 > 2.8)]

# The source stands on its wheels and skid: its airscrew and Vickers lie this far nose up.
PITCH = 13.4

TAIL_X = -1.5               # aft of this is the tail
AILERON_CHORD = 1.0
UPPER_Z = 1.6
COWL_X = 2.0                # the nose, ahead of the cockpit, is sheet metal
WING_Y = 1.0                # a marking farther out than this is on a wing

# The pilot's eye, his head above the centre section, behind the Lewis guns' drums and high enough that they
# stand below the line ahead: nearer, they hid the view as two great discs. And the seat.
EYE = (1.45, 0.0, 2.12)
SEATS = [('the pilot', (1.70, 0.0, 1.25))]

GLASS = (200, 215, 225, 50)     # the windscreen's

# The tail's skin at 2048: at 1024 the fin and rudder had 150 texels to the metre, and the linen's weave on them was
# a coarse cross-hatch, the rudder's stripes soft.
SKINS = dict(tail=dict(size=(2048, 2048), margin=6))
