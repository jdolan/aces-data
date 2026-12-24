"""The Sopwith Pup, for ../mgg8.py: what each colour of the source's palette is, and where its moving parts,
gun, cockpit and crew are. Places are in the game's axes (x toward the nose, y toward the left wing, z up, in
metres), before centring: as the source has them, standing nose up, but for the eye and the seat, which are in
the aircraft as levelled."""

TITLE = 'Sopwith Pup'
SOURCE = 'sopwith-pup/sopwith_pup.glb'

COLOURS = {
    # the roundels, the rudder's stripes and the serial
    '#202a6b': 'marking', '#b7212b': 'marking', '#ebe8e0': 'marking', '#19160e': 'marking',
    '#211e23': 'tyre',
    '#3b3935': 'strut', '#b9702b': 'strut', '#9c7346': 'strut', '#c4c4ab': 'strut', '#161819': 'strut',
    '#404040': 'iron', '#565859': 'iron', '#0e0d12': 'iron',    # the rotary's cylinders and ironwork
    '#6e7072': 'alloy', '#8c9091': 'alloy', '#9a9c9e': 'alloy', '#b9bbba': 'alloy',
    '#b8bab9': 'cowl colour',
    '#76421a': 'blade', '#a4612f': 'blade',        # the airscrew's laminations
    '#a46438': 'brass',
    '#26262a': 'gunmetal',                         # the Vickers
    '#463424': 'leather', '#a67940': 'interior', '#8f683c': 'interior',
    '#d7d3b2': 'wing mark',                        # the sheet over the front of the centre section
    '#dcd9c3': 'dial',
    '#b6ced3': 'glass',
}

PLACES = []
# The source sheets the front of the centre section with linen, over the ribs from the spar to the leading
# edge, and has no cut-out there. Its top is painted as the wing beside it, and the Pup's window is cut
# through it.
REPAINT = {'#d7d3b2': '#575130'}
WINDOWS = [('#d7d3b2', 1.10, 1.77, 0.19, '#b9702b')]          # walled in the ribs' wood

# The upper wing's ailerons are welded into it, their hinges painted on: cut there.
CUTS = [(lambda label, lo, hi: label.startswith('pup_wings_paint') and hi[1] - lo[1] > 7 and lo[2] > 2.0, 1.11, 2.42)]

# The source stands on its wheels and skid: its rotary and airscrew lie this far nose up.
PITCH = 17.64

TAIL_X = -1.2               # aft of this is the tail
AILERON_CHORD = 1.0
UPPER_Z = 1.7
COWL_X = 1.6                # the nose, ahead of the cockpit, is sheet metal
WING_Y = 1.0                # a marking farther out than this is on a wing

# The pilot's eye, behind his windscreen and under the centre section's cutout; and the seat.
EYE = (1.33, 0.0, 1.58)
SEATS = [('the pilot', (1.48, 0.0, 0.81))]

GLASS = (200, 215, 225, 50)     # the windscreen's
