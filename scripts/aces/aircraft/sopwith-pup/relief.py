#!/usr/bin/env python3
"""The Sopwith Pup's relief and shine: the normal and specular maps of its wings, tail and fuselage, and the light
shading of their colour that goes with them, drawn from where its members lie (../sopwith.py, which says what is
drawn and how). The last step of convert.sh's textures; by itself:

    ~/Coding/quetoo/src/tools/.venv/bin/python3 -I -B scripts/aces/aircraft/sopwith-pup/relief.py [wings|tail|fuselage|small]

Where the members are (the OBJ's axes: x toward the nose, y up, z along the span, in metres):

- the wings' ribs every 0.157 m from 0.46 m out, which is where the source's paint draws them inboard; its lines
  are a square grid, though, along the span too, and twice as far apart outboard, so the paint's thin lines are
  taken out of the wings' picture and the ribs run on to the tips at one pitch, as those of the Shuttleworth
  Collection's 9917 and the RAF Museum's N5182 do (photos/sopwith-pup/shuttleworth-9917-a.jpg, cosford-n5182-b.jpg);
  the spars at 0.12 and 0.62 of the chord, by eye;
- the tailplane's and the elevator's ribs every 0.24 m from 0.12 m out, where the paint draws them, in a grid as
  the wings' is, which is taken out likewise; the fuselage's uprights every 0.3775 m, which are the paint's own
  lines, and stay;
- the fin's and the rudder's ribs by eye (faam-n6452-tail.jpg);
- the fuselage's lacing: along each side at three quarters of its height, from the stern post to the roundel's
  middle, and down the upright seam there (shuttleworth-9917-b.jpg, -c.jpg).

The cowl and the nose's panels are finishes.py's spun aluminium, with the finish that Jay saved, and are not touched.
"""
import os, sys
import numpy as np
from PIL import Image
from scipy import ndimage

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.normpath(os.path.join(HERE, '..', '..')))
sys.path.insert(1, os.path.normpath(os.path.join(HERE, '..')))
import acstructure as st
from acstructure import smooth, bump
import sopwith

AIRCRAFT = 'sopwith-pup'
FRAMES = 0.12 + 0.3775 * np.arange(-7, 5)

PLAN = dict(
    aircraft=AIRCRAFT,
    welded=[(AIRCRAFT, 'tail')],                      # the fuselage's end is the tail's file: one surface
    wings=dict(
        skins=['wings'],
        tiers=[(-0.5, 0.5), (0.9, 1.7)],              # the lower wing and the upper, by height
        ribs=0.46 + 0.1567 * np.arange(-3, 24),       # out from the centre line, which the first lies on
        spars=(0.12, 0.62),
        sag=0.0021,                                   # the cloth's true sag in a bay, in metres
        walk=0.55,                                    # the lower wing is stepped on as far out as this
        moving=('aileron-left', 'aileron-right', 'aileron-left-2', 'aileron-right-2'),
        unline=9),
    tail=dict(
        skins=['tail'],
        ribs=0.12 + 0.24 * np.arange(-1, 7),          # out from the centre line, a rib either side of it
        sag=0.0023,
        fin=0.56,                                     # the fin and the rudder stand above this
        fin_ribs=(0.40, 0.62, 0.84, 1.06),
        fin_sag=0.0012,
        unline=13,
        moving=('elevator', 'rudder')),
    fuselage=dict(
        skins=['fuselage'],
        frames=FRAMES,
        sag=0.0030,
        metal=1.47,                                   # the aluminium panels begin
        lace=(-2.30, 0.10, 0.75),                     # from, to, and how far up the side
        seam=0.10,
        seamless=True,
        deck=0.55,                                    # the cloth decking lies aft of the plywood's
        stringers=(0.0, 0.27, 0.5, 0.73, 1.0),        # across the decking, edge to edge
        cockpit=(0.75, 1.25),
        lift=-1.7,                                    # the tail is lifted by hand aft of this
        moving=()),
)


def deck():
    """The plywood decking about the cockpit, a tile a metre square: varnish over a faint grain. Its gloss was a
    painted sheet's; fresh varnish shines, in clouds, and is dulled where sleeves and hands rub it. The picture and
    the grain's relief stay."""
    base = sopwith.folder(PLAN)
    size = Image.open(os.path.join(base, 'deck.jpg')).size[::-1]
    broad = st.image_noise(size, 60, st.seed_of(AIRCRAFT, 'deck broad'))
    rubbed = smooth(0.1, 0.7, st.image_noise(size, 25, st.seed_of(AIRCRAFT, 'deck rubbed')))
    grain = st.image_noise(size, (1.5, 50), st.seed_of(AIRCRAFT, 'deck grain'))
    gloss = 330 * 2 ** (0.8 * broad + 0.25 * grain) * (1 - 0.7 * rubbed)
    f0 = np.full(size, 0.04) * (1 - 0.2 * rubbed)
    st.write_spec(np.repeat(f0[..., None], 3, 2), np.clip(gloss, 2, 620), 4.0, os.path.join(base, 'deck_spec.png'))
    sopwith.write_mat(AIRCRAFT, 'deck', 4.0, roughness=0.75)


def main():
    only = sys.argv[1] if len(sys.argv) > 1 else None
    if only in (None, 'small'):
        sopwith.disc(PLAN)
        deck()
        sopwith.propeller(PLAN)
    if only != 'small':
        sopwith.run(PLAN, only)


if __name__ == '__main__':
    main()
