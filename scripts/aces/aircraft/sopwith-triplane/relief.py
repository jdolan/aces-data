#!/usr/bin/env python3
"""The Sopwith Triplane's relief and shine: the normal and specular maps of its wings, tail and fuselage, and the
light shading of their colour that goes with them, drawn from where its members lie (../sopwith.py, which says what
is drawn and how, and which the Pup shares). The last step of convert.sh's textures; by itself:

    ~/Coding/quetoo/src/tools/.venv/bin/python3 -I -B scripts/aces/aircraft/sopwith-triplane/relief.py [wings|tail|fuselage|small]

Where the members are (the OBJ's axes: x toward the nose, y up, z along the span, in metres):

- the wings' ribs every 0.145 m. The source's paint draws a line every 0.29 m from 0.431 m out, in a square grid,
  along the span too; the RAF Museum's N5912 and the Shuttleworth Collection's N6290 have twice as many ribs as
  that (photos/sopwith-triplane/n5912-wings-upper-surface-struts.jpg, n6290-rear-quarter-upper-surfaces-tail.jpg),
  so the paint's thin lines are taken out of the wings' picture, as the Pup's are, and a rib stands on each of them
  and midway between; the spars at 0.16 and 0.62 of the chord, where the paint's lines along the span were;
- the tailplane's and the elevator's ribs every 0.20 m from 0.118 m out, where the paint draws them, which is taken
  out likewise; the fin's and the rudder's where the paint draws them across the rudder's stripes;
- the fuselage's uprights every 0.3807 m, where the source paints a dark line down each side and across the belly.
  The sides are painted PC10, taut and smooth, and no frame shows through them (Jay, 1 January, beside a Camel in
  flight): the plan's `taut` keeps their sag at life's depth and draws no upright on them, and the painted lines are
  taken out of the sides, in every livery. So is the square grid of 0.115 m that the source paints on each side
  ahead of 0.345 m, which nothing under a Triplane's cloth is. The belly keeps its bays;
- the decking's six stringers where the paint draws them, which stay;
- the fuselage's lacing: along each side at three quarters of its height, from the stern post to the upright
  behind the cockpit, and down that upright (n6290-rear-quarter-upper-surfaces-tail.jpg).

The wings' sag is a third shallower than the Pup's, whose ribs read as corrugated iron from straight above; the
stitches' knots and the lacing are drawn larger than life, as neither read at the Pup's size.

The black of the Black Flight's fins shines as paint does, and not as the PC10 of the plain machine's, so those five
tails, which are one picture, wear a specular map of their own.

The cowl and the nose's panels are finishes.py's spun aluminium, and are not touched.
"""
import os, sys
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.normpath(os.path.join(HERE, '..', '..')))
sys.path.insert(1, os.path.normpath(os.path.join(HERE, '..')))
import sopwith

AIRCRAFT = 'sopwith-triplane'
X, Y, Z = 0, 1, 2
BLACK = ['black-death', 'black-maria', 'black-prince', 'black-roger', 'black-sheep']
FRAMES = 0.326 + 0.3807 * np.arange(-7, 5)
GRID = (0.36, 1.77, 0.22)                             # the sides' painted grid: from and to along x, and below this height


def ungrid(T, rgb):
    """A fuselage's colour without the lines that the source paints on each side: the square grid ahead of the
    cockpit and the uprights aft of it, five texels wide and a fifth darker than the paint. The median that takes
    them out is taken only there and only where it is a little the paler, so that a name's white letters, which lie
    on the grid, keep every serif, the dark between them is not filled, and a serial by an upright stays."""
    x, y = T.pos[..., X], T.pos[..., Y]
    side = T.used & (np.abs(T.nrm[..., Z]) > 0.5)
    upright = np.min([np.abs(x - f) for f in FRAMES], axis=0) < 0.03
    there = side & (((x > GRID[0]) & (x < GRID[1]) & (y < GRID[2])) | (upright & (x < GRID[0] + 0.03)))
    plain = sopwith.unlined(T, rgb, 21)
    paler = plain.astype(np.int32).sum(2) - rgb.astype(np.int32).sum(2)
    return np.where((there & (paler > 0) & (paler < 60))[..., None], plain, rgb)


PLAN = dict(
    aircraft=AIRCRAFT,
    welded=[(AIRCRAFT, 'tail')],                      # the fuselage's end is the tail's file: one surface
    wings=dict(
        skins=['wings'],
        tiers=[(-0.7, 0.2), (0.2, 1.1), (1.1, 2.0)],  # the lower wing, the middle and the upper, by height
        ribs=0.431 + 0.145 * np.arange(-3, 26),       # out from the centre line, which the first lies on
        spars=(0.16, 0.62),
        sag=0.0012,                                   # the cloth's true sag in a bay, in metres
        knots=(0.075, 0.0009, 0.006, 0.006),          # every 7.5 cm, and two texels across
        walk=0.6,                                     # the lower wing is stepped on as far out as this
        moving=tuple('aileron-%s-%s' % (a, b) for a in ('left', 'right') for b in ('lower', 'middle', 'upper')),
        unline=9),
    tail=dict(
        skins=['tail'] + ['tail-' + n for n in BLACK],
        specs={'tail-' + n: 'tail-' + BLACK[0] for n in BLACK},
        ribs=0.118 + 0.20 * np.arange(-1, 7),         # out from the centre line, a rib either side of it
        sag=0.0017,
        knots=(0.06, 0.0008, 0.004, 0.004),
        fin=-1.0,                                     # the rudder reaches below the tailplane:
        fin_span=0.25,                                # what stands within this of the centre line is fin and rudder
        fin_ribs=(-0.07, 0.157, 0.462, 0.762),
        fin_sag=0.0012,
        unline=13,
        moving=('elevator', 'rudder')),
    fuselage=dict(
        skins=['fuselage'] + ['fuselage-' + n for n in BLACK + ['dixie']],
        unline=ungrid,
        frames=FRAMES,
        sag=0.0030,
        taut=1.5,                                     # the painted sides' sag, in lives: no frame shows
        metal=1.76,                                   # the aluminium panels begin
        lace=(-2.25, 0.326, 0.75),                    # from, to, and how far up the side
        lace_scale=1.4,
        seamless=True,
        seam=0.326,
        deck=0.6,                                     # the cloth decking lies aft of the cockpit
        stringers=(0.0, 0.18, 0.305, 0.43, 0.555, 0.68, 0.805, 1.0),    # across the decking, edge to edge
        cockpit=(0.68, 1.23),
        lift=-1.3,                                    # the tail is lifted by hand aft of this
        moving=()),
)


def main():
    only = sys.argv[1] if len(sys.argv) > 1 else None
    if only in (None, 'small'):
        sopwith.disc(PLAN)
        sopwith.propeller(PLAN, plates=False)         # the boss's plates are a part of their own, of gun steel
    if only != 'small':
        sopwith.run(PLAN, only)


if __name__ == '__main__':
    main()
