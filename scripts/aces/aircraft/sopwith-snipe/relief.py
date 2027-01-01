#!/usr/bin/env python3
"""The Sopwith Snipe's relief and shine: the normal and specular maps of its wings, tail and fuselage, and the light
shading of their colour that goes with them, drawn from where its members lie (../sopwith.py, which says what is
drawn and how, and which the Pup and the Triplane share). The last step of convert.sh; by itself:

    ~/Coding/quetoo/src/tools/.venv/bin/python3 -I -B scripts/aces/aircraft/sopwith-snipe/relief.py [wings|tail|fuselage|small]

Where the members are (the OBJ's axes: x toward the nose, y up, z along the span, in metres):

- the wings' ribs every 0.30 m from 0.148 m out. The model's trailing edges are straight between their corners, so
  they give no station; the source's paint draws a tape 36 mm wide there, as two thin lines, and the undersides of
  the Smithsonian's E8105 (photos/sopwith-snipe/nasm-10195.jpg) show seven bays along an aileron of 2.05 m, which
  is the same. The paint's thin lines, which are a square grid, are taken out of the wings' picture, as the Pup's
  are; the spars lie at 0.09 and 0.61 of the chord, where the paint's lines along the span were;
- the tailplane's and the elevator's ribs every 0.20 m from 0.10 m out, and the rudder's every 0.20 m of its height,
  where the paint draws them (nasm-10194.jpg shows as many);
- the fuselage's uprights every 0.356 m, where the source paints a dark line down each side and across the belly.
  The sides are painted PC10, taut and smooth, and no frame shows through them (Jay, 1 January, of the Camel, whose
  frames he found overdone): the plan's `taut` keeps their sag near life's depth and draws no upright on them, and
  the paint's grid is taken out of the sides. The belly keeps its bays;
- the decking's stringers behind the cockpit, five between its edges;
- the fuselage's lacing along each side under the decking, from the stern post to the cockpit (nasm-10194.jpg).

The wings' bays are twice the Pup's in width, so the same slope at a rib makes a sag that is deeper than the Pup's
and still does not read as corrugated iron from straight above.

The nose's sheet metal is a material of its own, `nose` (../../acnose.py), on the fuselage's sheet: it wears the
fuselage's normal map at a roughness of its own, with a specular map of its own, and Jay tuned it as it stood. Its
texels of the normal map are kept as they shipped, from src/aces/aircraft/sopwith-snipe/nose_norm.png, which is
cut from the shipped map the first time this runs; nose.mat and nose_spec.png are not touched.

The undercarriage's legs, `strut`, are black paint on steel tube (finishes.py), and paint is no bare metal: they
lose `surface "metal"` and reflect as paint does.

fuselage.mat and wings.mat held the finish that Jay saved for the old maps (roughness 4.51 and 2.55, specularity
2.75 and 2); these maps are made for roughness 1 and specularity 4, so acsaved.py no longer puts those back.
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

AIRCRAFT = 'sopwith-snipe'
X, Y, Z = 0, 1, 2
FRAMES = -0.966 + 0.356 * np.arange(-4, 8)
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
        tiers=[(-0.5, 0.5), (0.9, 1.7)],              # the lower wing and the upper, by height
        ribs=0.148 + 0.30 * np.arange(-1, 17),
        spars=(0.09, 0.61),
        sag=0.0040,                                   # the sag drawn in a bay, over CLOTH, in metres
        knots=(0.075, 0.0009, 0.006, 0.006),          # every 7.5 cm, and two texels across
        walk=0.75,                                    # the lower wing is stepped on as far out as this
        moving=('aileron-left', 'aileron-right', 'aileron-left-2', 'aileron-right-2'),
        unline=9),
    tail=dict(
        skins=['tail'],
        ribs=0.10 + 0.20 * np.arange(-1, 8),
        sag=0.0022,
        knots=(0.06, 0.0008, 0.004, 0.004),
        fin=-1.0,                                     # the rudder reaches below the tailplane:
        fin_span=0.25,                                # what stands within this of the centre line is fin and rudder
        fin_ribs=(0.086, 0.286, 0.486, 0.686, 0.886, 1.086),
        fin_sag=0.0012,
        unline=13,
        moving=('elevator', 'rudder')),
    fuselage=dict(
        skins=['fuselage'],
        unline=ungrid,
        frames=FRAMES,
        sag=0.0030,
        taut=2.0,                                     # the painted sides' sag, in lives: no frame shows
        metal=1.41,                                   # the aluminium panels begin
        lace=(-2.25, 0.55, 0.9),                      # from and to; the sides are rounded, so its height is
        lace_y=0.36,                                  # the model's: under the upper longeron, which the tailplane lies on
        lace_scale=1.4,
        seamless=True,
        seam=None,
        deck=0.75,                                    # the cloth decking lies aft of the cockpit
        stringers=(0.0, 0.17, 0.335, 0.5, 0.665, 0.83, 1.0),    # across the decking, edge to edge
        cockpit=(0.85, 1.35),
        lift=-1.5,                                    # the tail is lifted by hand aft of this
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


def strut():
    """The undercarriage's legs: black paint on steel tube, a satin coat in clouds. Paint reflects as a dielectric
    does, and does not mirror the sky. The picture and its flat normal map stay."""
    base = sopwith.folder(PLAN)
    size = Image.open(os.path.join(base, 'strut.jpg')).size[::-1]
    broad = st.image_noise(size, 40, st.seed_of(AIRCRAFT, 'strut broad'))
    gloss = 170 * 2 ** (0.6 * broad)
    st.write_spec(np.full(size + (3, ), 0.04), np.clip(gloss, 2, 620), 4.0, os.path.join(base, 'strut_spec.png'))
    sopwith.write_mat(AIRCRAFT, 'strut', 4.0)


def main():
    only = sys.argv[1] if len(sys.argv) > 1 else None
    if only in (None, 'small'):
        strut()
    if only in (None, 'wings'):
        sopwith.run(PLAN, 'wings')
    if only in (None, 'tail'):
        sopwith.run(PLAN, 'tail')
    if only in (None, 'fuselage'):
        fuselage()


if __name__ == '__main__':
    main()
