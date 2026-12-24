"""The Sopwith 7F.1 Snipe, for ../mgg8.py: what each colour of the source's palette is, and where its moving parts,
guns, cockpit and crew are. Places are in the game's axes (x toward the nose, y toward the left wing, z up, in
metres), before centring: as the source has them, standing nose up, but for the eye and the seat, which are in
the aircraft as levelled."""

TITLE = 'Sopwith Snipe'
SOURCE = 'sopwith-snipe/sopwith_7f.1_snipe.glb'

COLOURS = {
    # the roundels, the rudder's stripes and serial, the flight letter and the yellow wheel covers
    '#1f295d': 'marking', '#b0262e': 'marking', '#e8ebe8': 'marking', '#d99322': 'marking', '#181c1d': 'marking',
    '#1e211d': 'tyre',
    '#1b1a1d': 'strut', '#282a2c': 'strut', '#9a979b': 'strut', '#cbc1ab': 'strut', '#cccaad': 'strut',
    '#745832': 'strut',
    '#3d3f41': 'iron', '#57595b': 'iron', '#0c0e10': 'iron',     # the rotary's cylinders and ironwork
    '#6e7072': 'alloy', '#8e9091': 'alloy', '#b9bbbc': 'alloy',
    '#b4b6b8': 'cowl colour',
    '#9fa2a8': 'blade', '#6e401b': 'blade',                     # the airscrew and its boss
    '#a6643b': 'brass',
    '#252728': 'gunmetal',                                      # the Vickers and their ring sight
    '#3d2a1e': 'leather', '#a57a3e': 'interior', '#8d693e': 'interior',
    '#ddd6c6': 'dial',
    '#b7cdd3': 'glass',
}

# The Aldis sight's tube, over the guns.
PLACES = [('gunmetal', lambda c, lo, hi, n: c == '#1b1a1d' and lo[2] > 2.3 and abs(lo[1] + hi[1]) < 0.2)]

# The source stands on its wheels and skid: its rotary and airscrew lie this far nose up.
PITCH = 14.24

TAIL_X = -1.2               # aft of this is the tail
AILERON_CHORD = 1.0         # the horns past the wingtips are part of them
UPPER_Z = 1.8
COWL_X = 1.5                # the nose, ahead of the cockpit, is sheet metal
WING_Y = 1.0                # a marking farther out than this is on a wing

# The pilot's eye, along his sights; and the seat.
EYE = (1.55, 0.0, 1.85)
SEATS = [('the pilot', (1.70, 0.0, 1.08))]

GLASS = (200, 215, 225, 50)     # the windscreen's
