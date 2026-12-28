"""The Sopwith Triplane, for ../mgg8.py: what each colour of the source's palette is, and where its moving parts,
gun, cockpit and crew are. Places are in the game's axes (x toward the nose, y toward the left wing, z up, in
metres), before centring: as the source has them, standing nose up, but for the eye and the seat, which are in
the aircraft as levelled."""
import math

TITLE = 'Sopwith Triplane'
SOURCE = 'sopwith-triplane/sopwith_triplane.glb'

COLOURS = {
    # the roundels, and the serial on the rear fuselage
    '#273d85': 'marking', '#b3252c': 'marking', '#eae9e3': 'marking', '#131517': 'marking',
    '#241f21': 'tyre',
    # the struts' and the tail skid's wood, the undercarriage, the wheels' covers, the axle's ends, the strut
    # sockets and what is enamelled black, the windscreen's frame, the stick and the rudder bar: finishes.py knows
    # each by its colour, and gives it a material
    '#be6a27': 'strut', '#9a7544': 'strut', '#4e4335': 'strut', '#49473a': 'strut', '#c8c2ab': 'strut',
    '#1c1c1c': 'strut', '#16171b': 'strut',
    '#797b7c': 'iron', '#0c0e10': 'iron',          # the Clerget's cylinders, and the plate behind them
    # the Clerget's crankcase and push rods, the cowling's inside, the nose's round doors, the fasteners, the horns,
    # the wires and the rods
    '#6e6f76': 'alloy', '#8e8f95': 'alloy', '#b9bbbc': 'alloy', '#8e8f93': 'alloy', '#9c9c9e': 'alloy',
    '#9f663c': 'brass',                            # the induction pipes, of copper
    '#babcbd': 'cowl colour',
    '#7e3d1c': 'blade', '#a8612b': 'blade',        # the airscrew's laminations
    '#252728': 'gunmetal',                         # the Vickers
    '#473621': 'leather', '#a8793e': 'interior', '#8e6a3d': 'interior',
    '#e3d6bf': 'dial',
    '#b6cdd5': 'glass',
}

# The source stands on its wheels and skid: its airscrew's disc lies this far nose up.
PITCH = 16.96
_C, _S = math.cos(math.radians(PITCH)), math.sin(math.radians(PITCH))


def _ahead(lo, hi):
    """Where a piece's middle lies along the levelled aircraft."""
    return _C * (lo[0] + hi[0]) / 2 + _S * (lo[2] + hi[2]) / 2


# The airscrew's boss, its two plates, their bolts and the nut, which turn with it. And what is the Vickers' in
# another colour, on the centre line ahead of the cockpit: the rings about its jacket, its feed block and muzzle
# fitting, and the tube beside its breech, which go with it when acborrow.py sets the Camel's in its place.
PLACES = [('spinner', lambda c, lo, hi, n: c in ('#8e8f95', '#16171b') and _ahead(lo, hi) > 2.95),
          ('gunmetal', lambda c, lo, hi, n: (c, n) in (('#1c1c1c', 64), ('#8e8f93', 108), ('#16171b', 48))
           and abs(lo[1] + hi[1]) < 0.3 and _ahead(lo, hi) > 1.0)]

# Every aileron is welded into its wing, its hinge and its inner end painted on: cut there. The paint is laid
# square to the levelled wings, 6 m to its height and 8.6 m to its width, and draws the three hinges at rows
# 736, 809 and 882 of 1024 and the inner ends at columns 398 and 1650 of 2048: 0.35 m ahead of each trailing edge,
# and 2.63 m out.
_WING = lambda low, high: (lambda label, lo, hi: label.startswith('tri_wings_paint') and hi[1] - lo[1] > 3
                           and low < (lo[2] + hi[2]) / 2 < high)
CUTS = [(_WING(0.9, 1.4), 1.2794, 2.63, PITCH), (_WING(1.8, 2.4), 1.7042, 2.63, PITCH),
        (_WING(2.8, 3.4), 2.1320, 2.63, PITCH)]


def CONTROLS(label, lo, hi):
    """The control surfaces by name: three ailerons a side, which ../mgg8.py's rule of an upper and a lower does
    not serve. The elevator's halves are one part; the rudder is the upright piece that reaches the stern."""
    wide, long, mid = hi[1] - lo[1], hi[0] - lo[0], (lo + hi) / 2
    if label.startswith('tri_wings_paint'):
        if mid[0] < -2.2:
            return 'elevator'
        if abs(mid[1]) > 2.5 and wide < 1.6 and long < 0.6:
            level = 'lower' if mid[2] < 1.6 else 'middle' if mid[2] < 2.6 else 'upper'
            return 'aileron-%s-%s' % ('left' if mid[1] > 0 else 'right', level)
    elif label.startswith('tri_fus_paint') and wide < 0.3 and lo[0] < -2.7:
        return 'rudder'
    return None


TAIL_X = -1.7               # aft of this is the tail: the serial stands just ahead of it
AILERON_CHORD = 0.6
UPPER_Z = 2.6
COWL_X = 1.72               # the nose, ahead of the cockpit, is sheet metal: the paint's grey ends at 1.60 to 1.84
WING_Y = 1.0                # a marking farther out than this is on a wing

# The pilot's eye and the seat, as the Pup's are by its own cushion and windscreen, which are this model's too:
# the eye over the cushion's middle and 4 cm above the windscreen's top, level with the middle wing.
EYE = (1.18, 0.0, 1.66)
SEATS = [('the pilot', (1.33, 0.0, 0.89))]

GLASS = (200, 215, 225, 50)     # the windscreen's
