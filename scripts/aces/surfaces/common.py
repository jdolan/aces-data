"""What the aces aircraft's parts are made of, and how each looks: the classes and rib tapes that a
recipe here starts from, as tuned on the Fokker Dr.I. See acsurfaces.py.

detail: the source texture's own relief. weave and grain: generated linen and wood grain, as slope per
unit height, and tint_weave and tint_grain the same laid into the diffuse map's colour, as a fraction
of its brightness. reflectance: the specular map's value (acmaterials.DIELECTRIC and the rest), varied by grime by up to `grime`.
"""

from acmaterials import DIELECTRIC, CAST_IRON, GUNMETAL, STEEL, ALUMINIUM

CLASSES = {
    'ribbed': dict(colour=(230, 60, 60), about='doped linen over ribs: wings, tailplane, elevator, fin and '
                   'rudder; strong ribs', detail=12.0, weave=0.025, tint_weave=0.02, reflectance=DIELECTRIC, grime=0.5),
    'metal': dict(colour=(60, 140, 255), about='sheet metal: cowls and panels; nearly flat, bright',
                  detail=2.0, reflectance=STEEL, grime=0.3),
    'gunmetal': dict(colour=(90, 90, 200), about='guns; nearly flat, oily', detail=4.0, reflectance=GUNMETAL,
                     grime=0.5),
    'fittings': dict(colour=(150, 150, 220), about='small metal parts: levers, switches, fittings',
                     detail=4.0, reflectance=STEEL, grime=0.4),
    'strut': dict(colour=(60, 220, 220), about='painted struts, wooden and steel, and wires; smooth, faint '
                  'grain', grain=0.015, tint_grain=0.03, reflectance=DIELECTRIC),
    'prop': dict(colour=(255, 140, 0), about='varnished laminated wood propeller; faint grain',
                 detail=10.0, grain=0.03, reflectance=DIELECTRIC, grime=0.25),
    'interior': dict(colour=(170, 120, 70), about='the cockpit\'s walls, floor and seat: wood and linen; '
                     'faint', detail=8.0, reflectance=DIELECTRIC, grime=0.4),
    'gauge': dict(colour=(255, 255, 255), about='printed instrument faces; flat, with a glint for their '
                  'glass', reflectance=DIELECTRIC, grime=0.1),
    'tyre': dict(colour=(40, 40, 40), about='rubber tyres; flat, dull', reflectance=DIELECTRIC, grime=0.3),
    'fabric': dict(colour=(240, 200, 40), about='doped linen over the fuselage frame; faint weave',
                   detail=16.0, weave=0.025, tint_weave=0.02, reflectance=DIELECTRIC, grime=0.5),
    'plywood': dict(colour=(200, 150, 90), about='plywood skin, painted or varnished; smooth, faint grain',
                    detail=4.0, grain=0.01, reflectance=DIELECTRIC, grime=0.4),
}

# Rib tapes: half-width, its rounded shoulders, height and the sag between ribs, in metres, and the
# stitches along the chord. strength scales their slopes. Only the British machines take them, the
# Camel, the S.E.5a and the Sopwith Triplane; the rest take smooth ridges (RIDGE). As tuned on the Dr.I
# (1.8 mm tapes on 8 mm shoulders, 0.6 mm stitches, at 8) their shoulders stood at up to 73 degrees and
# their stitches at 48 as the engine drew them at a roughness of 1.25, a row of rivets down every rib:
# now half the height on softer shoulders, at 5: about 40 and 20 degrees, rivets still, but quiet.
TAPE = dict(chord='x', tape=0.02, tape_soft=0.010, tape_height=0.0009, sag=0.0015, stitch=0.065,
            stitch_height=0.0004, strength=5.0)

# Smooth ridges, the Fokker D.VII's own maps' style: the fabric rounded over each rib and sagging a
# little between them, with no tape, stitching or seam. Measured from the D.VII's upper wing as the
# engine shades it (its normal map times its roughness of 8): each ridge about 14 cm wide, its
# flanks at most 27 to 28 degrees, 5.4 cm apart at their steepest, and the bays between them within
# 3 degrees of flat. A Gaussian of deviation 2.7 cm and 2.9 mm high, at a strength of 8, is that
# ridge, and 0.5 mm of sag, that bay.
RIDGE = dict(chord='x', tape_height=0.0, ridge=0.027, ridge_height=0.0029, sag=0.0005, strength=8.0)

# The D.IV's ridges as the engine draws them: RIDGE's strength of 8 at its roughness of 2, the relief
# Jay chose for it (LIVERIES.md). ridge() gives a recipe of another ROUGHNESS ridges that draw as the
# D.IV's, and gentler ones where its ribs stand closer than 0.30 m: a ridge's flanks are as steep
# whatever the spacing, so that close ridges read as corrugation, as the Nieuport 17's tail did
# (tailplane 0.6 of the wings' strength at 0.19 m, rudder 0.75 at 0.223 m). `scale` softens or
# sharpens them from there, where a recipe's own paint wants it.
RIDGE_DRAWN = 16.0

# The one limit on ribs and tapes, for every aircraft: the steepest that a rib set's flanks are drawn, in degrees,
# as the engine shades them (its normal map times its material's roughness, the one saved in its .mat).
# acsurfaces.py softens any set that is steeper, and makes none stronger. Lower it, and rebuild, to soften the
# ribs everywhere. The Albatroses that Jay found too strong drew 46 to 48; at 30 the B.II's ribs still read.
# An aircraft whose ribs show more or less than this sets its own RIB_LIMIT in its recipe, with what says so: modern
# colour photographs of surviving or replica machines, where there are good ones.
RIB_LIMIT = 30.0


def ridge(roughness, scale=1.0, **kw):
    return dict(RIDGE, strength=RIDGE_DRAWN / roughness * min(1.0, kw.get('spacing', 0.30) / 0.30) * scale,
                **kw)

# A cockpit's leather rim, which acleather.py moves to a material of its own: its maps are drawn for a
# roughness of 1, whatever the aircraft's ROUGHNESS, and it shines as the Camel's leather does.
COAMING = (r'coaming', dict(specularity=1.5, roughness=1.0))
