#!/usr/bin/env python3
"""The Sopwith 1 1/2 Strutter's relief and shine: the normal and specular maps of its wings, tail and fuselage, and
the light shading of their colour that goes with them, drawn from where its members lie (../sopwith.py, which says
what is drawn and how, and which the Pup, the Triplane, the Snipe and the Dolphin share). The last step of
convert.sh; by itself:

    ~/Coding/quetoo/src/tools/.venv/bin/python3 -I -B scripts/aces/aircraft/sopwith-strutter/relief.py [wings|tail|fuselage]

Where the members are (the OBJ's axes: x toward the nose, y up, z along the span, in metres):

- the wings' ribs every 0.30 m from 0.171 m out. The model's trailing edges are straight, with no corner between
  root and tip, so they give no station; the source's paint draws a tape 44 mm wide there, as two thin lines, which
  makes seventeen bays of a wing, and the RAF Museum's A8226 shows as many on its upper wing
  (photos/sopwith-strutter/cosford-4.jpg), as Brussels' S.88 does on its lower (brussels-6.jpg). The paint's thin
  lines are taken out of the wings' picture, as the Pup's are; the spars lie at 0.13 and 0.65 of the chord, where
  the paint's lines along the span were;
- the tailplane's and the elevator's ribs every 0.20 m from 0.04 m out, and the fin's and the rudder's every 0.20 m
  of their height, where the paint draws them. The paint's lines are taken out of the tail's picture only where
  they are a little darker than what lies about them, so that the rudder's serial keeps its letters;
- the fuselage's uprights every 0.42 m, where the source paints a dark line down each side and across the belly.
  The sides are painted, taut and smooth, and no frame shows through them (Jay, 1 January, of the Camel, whose
  frames he found overdone; brussels-6.jpg): the plan's `taut` keeps their sag near life's depth and draws no
  upright on them, and the paint's lines are taken out of the sides. The belly keeps its bays;
- the decking's stringers behind the observer, three between its edges;
- no lacing: neither original shows any on its sides.

The fuselage's sheet is painted brown up to the cowling, the nose's panels too, which are bare aluminium on both
originals (NOTES.md): here they are paint, and shine as paint does. The cowling itself is a material of its own,
`cowl`, bare aluminium, as Jay saved it, and is not touched.
"""
import os, sys
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.normpath(os.path.join(HERE, '..', '..')))
sys.path.insert(1, os.path.normpath(os.path.join(HERE, '..')))
import sopwith

AIRCRAFT = 'sopwith-strutter'
X, Y, Z = 0, 1, 2
FRAMES = -0.175 + 0.42 * np.arange(-8, 6)


def darker(width, sides=False):
    """A skin's colour without the thin dark lines that the source paints on it: sopwith.unlined's median, taken
    only where it is a little the paler, so that letters and rings keep their edges; `sides`: on the fuselage's
    sides alone."""
    def unline(T, rgb):
        there = T.used & (np.abs(T.nrm[..., Z]) > 0.5) if sides else T.used
        plain = sopwith.unlined(T, rgb, width)
        paler = plain.astype(np.int32).sum(2) - rgb.astype(np.int32).sum(2)
        return np.where((there & (paler > 0) & (paler < 60))[..., None], plain, rgb)
    return unline


PLAN = dict(
    aircraft=AIRCRAFT,
    welded=[(AIRCRAFT, 'tail')],                      # the fuselage's end is the tail's file: one surface
    wings=dict(
        skins=['wings'],
        tiers=[(-0.7, 0.4), (0.9, 1.8)],              # the lower wing and the upper, by height
        ribs=0.171 + 0.30 * np.arange(-1, 18),
        spars=(0.13, 0.65),
        sag=0.0040,                                   # the sag drawn in a bay, over CLOTH, in metres
        knots=(0.075, 0.0009, 0.006, 0.006),          # every 7.5 cm
        walk=0.9,                                     # the lower wing is stepped on as far out as this
        moving=('aileron-left', 'aileron-right', 'aileron-left-2', 'aileron-right-2'),
        unline=15),                                   # this sheet is 4096 across
    tail=dict(
        skins=['tail'],
        ribs=0.04 + 0.20 * np.arange(-1, 11),
        sag=0.0022,
        knots=(0.06, 0.0008, 0.004, 0.004),
        fin=-1.0,                                     # the fuselage's end wears this sheet too: fin and rudder
        fin_span=0.06,                                # stand this near the centre line
        fin_ribs=(0.09, 0.30, 0.50, 0.70, 0.90, 1.10),
        fin_sag=0.0012,
        unline=darker(21),
        moving=('elevator', 'rudder')),
    fuselage=dict(
        skins=['fuselage'],
        unline=darker(21, sides=True),
        frames=FRAMES,
        sag=0.0030,
        taut=2.0,                                     # the painted sides' sag, in lives: no frame shows
        metal=1.9,                                    # the nose's panels begin, which are sheet under the paint
        lace=(0.0, 0.0, 0.5),                         # none
        seamless=True,
        seam=None,
        deck=-0.3,                                    # the cloth decking lies aft of the observer
        stringers=(0.0, 0.25, 0.5, 0.75, 1.0),        # across the decking, edge to edge
        cockpit=(0.6, 1.4),
        lift=-2.2,                                    # the tail is lifted by hand aft of this
        moving=()),
)


def main():
    sopwith.run(PLAN, sys.argv[1] if len(sys.argv) > 1 else None)


if __name__ == '__main__':
    main()
