#!/usr/bin/env python3
"""The Sopwith Dolphin's relief and shine: the normal and specular maps of its wings, tail and fuselage, and the
light shading of their colour that goes with them, drawn from where its members lie (../sopwith.py, which says what
is drawn and how, and which the Pup, the Triplane and the Snipe share). The last step of convert.sh; by itself:

    ~/Coding/quetoo/src/tools/.venv/bin/python3 -I -B scripts/aces/aircraft/sopwith-dolphin/relief.py [wings|tail|fuselage|small]

Where the members are (the OBJ's axes: x toward the nose, y up, z along the span, in metres):

- the wings' ribs every 0.27 m from 0.232 m out. The model's trailing edges are straight between their corners (the
  corners lie 0.07 to 0.1 m apart, and are the mesh's own), so they give no station; the source's paint draws a tape
  36 mm wide there, as two thin lines, which makes seventeen bays of a wing, and the RAF Museum's C3988 shows as many
  on its lower wing (photos/sopwith-dolphin/hendon-wing-top-tail-right.jpg). The paint's thin lines, which are a
  square grid, are taken out of the wings' picture, as the Pup's are; the spars lie at 0.12 and 0.65 of the chord,
  where the paint's lines along the span were;
- the tailplane's and the elevator's ribs every 0.24 m from 0.12 m out, and the fin's and the rudder's every 0.24 m
  of their height, where the paint draws them;
- the fuselage's uprights every 0.42 m, where the source paints a dark line down each side and across the belly.
  The sides are painted PC10, taut and smooth, and no frame shows through them (Jay, 1 January, of the Camel, whose
  frames he found overdone; hendon-side-left-overall.jpg): the plan's `taut` keeps their sag near life's depth and
  draws no upright on them, and the paint's grid is taken out of the sides, in both liveries. The belly keeps its
  bays;
- the decking's stringers aft of the grey panel behind the pilot, three between its edges;
- no lacing: C3988's sides show none.

The grey sheet of the nose, the sides ahead of the roundel and the decking behind the pilot is a material of its
own, `nose` (../../acnose.py), on the fuselage's sheet: it wears the fuselage's normal map at a roughness of its
own, with a specular map of its own. Its texels of the normal map are kept as they shipped, from
src/aces/aircraft/sopwith-dolphin/nose_norm.png, which is cut from the shipped map the first time this runs;
nose.mat, nose-no19.mat and nose-no19_spec.png are not touched.

The cabane's tubes and the undercarriage's legs, `tubes`, are dark grey paint on steel, and the engine's cover
between the guns, `cowl`, is light grey paint on sheet metal (finishes.py), and paint is no bare metal: both lose
`surface "metal"`. The tubes reflect as paint does; the cover keeps its specular map, which is the nose's beside it.
"""
import os, sys
import numpy as np
from PIL import Image
from scipy import ndimage

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.normpath(os.path.join(HERE, '..', '..')))
sys.path.insert(1, os.path.normpath(os.path.join(HERE, '..')))
import acstructure as st
import sopwith

AIRCRAFT = 'sopwith-dolphin'
X, Y, Z = 0, 1, 2
FRAMES = -0.176 + 0.42 * np.arange(-7, 6)
NOSE = os.path.join(sopwith.ROOT, 'src', 'aces', 'aircraft', AIRCRAFT, 'nose_norm.png')


def ungrid(T, rgb):
    """The fuselage's colour without the thin dark lines that the source paints on it, a grid on each side: the
    median that takes them out is taken only on the sides and only where it is a little the paler, so that the
    white letters and rings keep their edges and the dark between them is not filled."""
    side = T.used & (np.abs(T.nrm[..., Z]) > 0.5)
    plain = sopwith.unlined(T, rgb, 21)
    paler = plain.astype(np.int32).sum(2) - rgb.astype(np.int32).sum(2)
    return np.where((side & (paler > 0) & (paler < 60))[..., None], plain, rgb)


PLAN = dict(
    aircraft=AIRCRAFT,
    welded=[(AIRCRAFT, 'tail')],                      # the fuselage's end is the tail's file: one surface
    wings=dict(
        skins=['wings'],
        tiers=[(-0.6, 0.3), (0.6, 1.4)],              # the lower wing and the upper, by height
        ribs=0.232 + 0.27 * np.arange(-1, 19),
        spars=(0.12, 0.65),
        sag=0.0036,                                   # the sag drawn in a bay, over CLOTH, in metres
        knots=(0.075, 0.0009, 0.006, 0.006),          # every 7.5 cm, and two texels across
        walk=0.8,                                     # the lower wing is stepped on as far out as this
        moving=('aileron-left', 'aileron-right', 'aileron-left-2', 'aileron-right-2'),
        unline=9),
    tail=dict(
        skins=['tail'],
        ribs=0.12 + 0.24 * np.arange(-1, 8),
        sag=0.0024,
        knots=(0.06, 0.0008, 0.004, 0.004),
        fin=-1.0,                                     # the rudder reaches below the tailplane, and the fuselage's
        fin_span=0.06,                                # end wears this sheet too: fin and rudder stand this near the centre line
        fin_ribs=(0.06, 0.30, 0.54, 0.80),
        fin_sag=0.0012,
        unline=21,                                    # this sheet is twice as fine as the Snipe's
        moving=('elevator', 'rudder')),
    fuselage=dict(
        skins=['fuselage', 'fuselage-no19'],
        unline=ungrid,
        frames=FRAMES,
        sag=0.0030,
        taut=2.0,                                     # the painted sides' sag, in lives: no frame shows
        metal=-0.35,                                  # the grey sheet begins
        lace=(0.0, 0.0, 0.5),                         # none
        seamless=True,
        seam=None,
        deck=-0.35,                                   # the cloth decking lies aft of the grey panel
        stringers=(0.0, 0.25, 0.5, 0.75, 1.0),        # across the decking, edge to edge
        cockpit=(1.3, 1.9),
        lift=-1.2,                                    # the tail is lifted by hand aft of this
        moving=()),
)


def nose_kept(size):
    """The nose's texels of the normal map, as they shipped, and where they are: each texel of the nose's own, and
    each that no face takes and that lies nearer the nose than the cloth."""
    base = sopwith.folder(PLAN)
    if not os.path.exists(NOSE):
        os.makedirs(os.path.dirname(NOSE), exist_ok=True)
        shipped = np.asarray(Image.open(os.path.join(base, 'fuselage_norm.jpg')).convert('RGB'))
        nose = st.Texels(base, 'aircraft/%s/nose' % AIRCRAFT, size).used
        near = ndimage.binary_dilation(nose, iterations=12)
        Image.fromarray(np.where(near[..., None], shipped, np.uint8([128, 128, 255]))).save(NOSE, optimize=True)
        print('the nose\'s normals cut from the shipped map into %s' % NOSE)
    nose = st.Texels(base, 'aircraft/%s/nose' % AIRCRAFT, size).used
    cloth = st.Texels(base, 'aircraft/%s/fuselage' % AIRCRAFT, size, welded=PLAN['welded']).used
    idx = ndimage.distance_transform_edt(~(nose | cloth), return_indices=True)[1]
    return np.asarray(Image.open(NOSE).convert('RGB')), nose[idx[0], idx[1]]


def fuselage():
    """The fuselage's skin, with the nose's normals laid back into its map."""
    size = Image.open(os.path.join(sopwith.folder(PLAN), 'fuselage.jpg')).size[::-1]
    kept, nose = nose_kept(size)
    plain = st.write_normal

    def write(sx, sy, path):
        Image.fromarray(np.where(nose[..., None], kept, st.encode_normal(sx, sy))).save(path, quality=98, subsampling=0)

    st.write_normal = write
    try:
        sopwith.skin(PLAN, 'fuselage', sopwith.fuselage, unline=ungrid)
    finally:
        st.write_normal = plain


def unflagged(name):
    """A material's .mat without `surface "metal"`: what it wears is paint."""
    path = os.path.join(sopwith.folder(PLAN), name + '.mat')
    lines = [line for line in open(path).read().splitlines() if 'surface "metal"' not in line]
    open(path, 'w').write('\n'.join(lines) + '\n')


def tubes():
    """The cabane's tubes and the undercarriage's legs: dark grey paint on steel tube, a satin coat in clouds. Paint
    reflects as a dielectric does, and does not mirror the sky. The picture and its flat normal map stay."""
    base = sopwith.folder(PLAN)
    size = Image.open(os.path.join(base, 'tubes.jpg')).size[::-1]
    broad = st.image_noise(size, 40, st.seed_of(AIRCRAFT, 'tubes broad'))
    gloss = 170 * 2 ** (0.6 * broad)
    st.write_spec(np.full(size + (3, ), 0.04), np.clip(gloss, 2, 620), 4.0, os.path.join(base, 'tubes_spec.png'))
    sopwith.write_mat(AIRCRAFT, 'tubes', 4.0)


def main():
    only = sys.argv[1] if len(sys.argv) > 1 else None
    if only in (None, 'small'):
        tubes()
        unflagged('cowl')
    if only in (None, 'wings'):
        sopwith.run(PLAN, 'wings')
    if only in (None, 'tail'):
        sopwith.run(PLAN, 'tail')
    if only in (None, 'fuselage'):
        fuselage()


if __name__ == '__main__':
    main()
