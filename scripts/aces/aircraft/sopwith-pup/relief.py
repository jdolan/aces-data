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
        deck=0.55,                                    # the cloth decking lies aft of the plywood's
        stringers=(0.0, 0.27, 0.5, 0.73, 1.0),        # across the decking, edge to edge
        cockpit=(0.75, 1.25),
        lift=-1.7,                                    # the tail is lifted by hand aft of this
        moving=()),
)


def tile_slopes(height, tpm):
    """A repeating tile's slopes, from its height in metres."""
    return ((np.roll(height, -1, 1) - np.roll(height, 1, 1)) * 0.5 * tpm, (np.roll(height, -1, 0) - np.roll(height, 1, 0)) * 0.5 * tpm)


def disc():
    """The wheel covers: doped linen laced over the spokes, a cone 57 cm across on a picture of 60 cm. The spokes
    show through as faint ridges, the cloth is laced to the rim, and the dope shines as dope does: it was as matt
    as felt. The picture stays."""
    base = sopwith.folder(PLAN)
    size = Image.open(os.path.join(base, 'disc.jpg')).size[::-1]
    yy, xx = (np.mgrid[0:size[0], 0:size[1]] + 0.5) / size[0] - 0.5
    r, a = np.hypot(xx, yy) * 0.6, np.arctan2(yy, xx)                       # metres from the hub
    spoke = np.abs(((a / (2 * np.pi) * 20) % 1.0) - 0.5) * 2                # 0 on a spoke, 1 midway; twenty show
    between = 1 - (1 - spoke) ** 2
    on = smooth(0.045, 0.10, r) * smooth(0.285, 0.25, r)
    h = -sopwith.CLOTH * 0.0010 * between * on * (r / 0.285)
    h += 0.0012 * bump(r - 0.272, 0.004, 0.006)                             # the rim's bead, where it is laced
    h += 0.0015 * bump(r, 0.035, 0.008)                                     # the hub's cap
    sx, sy = tile_slopes(h, size[0] / 0.6)
    st.write_normal(sx, sy, os.path.join(base, 'disc_norm.jpg'))
    broad = st.image_noise(size, 50, st.seed_of(AIRCRAFT, 'disc broad'))
    fine = st.image_noise(size, 5, st.seed_of(AIRCRAFT, 'disc fine'))
    gloss = 70 * 2 ** (1.1 * broad + 0.4 * fine) * (1 + 0.65 * (1 - between) * on) * (1 - 0.45 * between * on)
    gloss = gloss * (1 - 0.6 * smooth(0.20, 0.29, r))                       # the rim is dusty, from the ground
    f0 = 0.04 * (1 - 0.3 * smooth(0.20, 0.29, r))
    st.write_spec(np.repeat(f0[..., None], 3, 2), np.clip(gloss, 2, 620), 3.0, os.path.join(base, 'disc_spec.png'))
    sopwith.write_mat(AIRCRAFT, 'disc', 3.0)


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


def propeller():
    """The airscrew's shine: varnished mahogany, in clouds, dulled along the edges and toward the tips, where grit
    strikes it, and smeared a third of the way out, where it is swung by hand; the boss's plates are steel, blued and
    oiled, not bare. Its picture stays, and so does its flat normal map: the blades are in 113 charts, and any slope
    turned from one to the next and broke the highlight into flecks (NOTES.md)."""
    base = sopwith.folder(PLAN)
    rgb = np.asarray(Image.open(os.path.join(base, 'propeller.jpg')).convert('RGB')).astype(np.float32) / 255
    T = st.Texels(base, 'aircraft/%s/propeller' % AIRCRAFT, rgb.shape[:2])
    P = T.pos
    r = np.hypot(P[..., 1], P[..., 2])                                      # the file's origin is the hub
    reach = float(r[T.used].max())
    edge = T.edge_distance()
    clouds = st.fbm3(P, 0.12, st.seed_of(AIRCRAFT, 'varnish'), octaves=3)
    fine = st.fbm3(P, 0.02, st.seed_of(AIRCRAFT, 'varnish fine'), octaves=3)
    gloss = 380 * 2 ** (0.7 * clouds + 0.2 * fine)
    worn = np.clip(smooth(0.010, 0.0, edge) * (0.35 + 0.65 * smooth(0.45 * reach, reach, r))
                   + smooth(0.8 * reach, reach, r) * (0.3 + 0.5 * fine), 0, 1)
    gloss = gloss * (1 - worn) + 55 * worn
    hands = bump(r - 0.38 * reach, 0.08 * reach, 0.12 * reach) * np.clip(0.5 + 1.2 * fine, 0, 1)
    gloss = gloss * (1 - 0.6 * hands) + 140 * 0.6 * hands
    f0 = np.full(T.size, 0.04, np.float32) * (1 - 0.3 * worn)
    plate = (r < 0.098) & (np.abs(T.nrm[..., 0]) > 0.7) & T.used            # finishes.py's plates
    gloss = np.where(plate, 150 * 2 ** (0.8 * clouds), gloss)
    f0 = np.where(plate, 0.18, f0)
    st.write_spec(np.repeat(f0[..., None], 3, 2), np.clip(gloss, 2, 620), 4.0, os.path.join(base, 'propeller_spec.png'), T.used)
    sopwith.write_mat(AIRCRAFT, 'propeller', 4.0, roughness=0.75)
    print('propeller: plates over %d texels; gloss median %.0f, 5%% %.0f, 95%% %.0f'
          % (plate.sum(), *np.percentile(gloss[T.used], (50, 5, 95))))


def main():
    only = sys.argv[1] if len(sys.argv) > 1 else None
    if only in (None, 'small'):
        disc()
        deck()
        propeller()
    if only != 'small':
        sopwith.run(PLAN, only)


if __name__ == '__main__':
    main()
