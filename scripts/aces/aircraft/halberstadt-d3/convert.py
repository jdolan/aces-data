#!/usr/bin/env python3
"""
Converts the Halberstadt D.III, a SketchUp model that reached us as an FBX by way of KeyShot and
Blender, to the files aces expects of an aircraft: the airframe as halberstadt-d3.obj, its ailerons,
elevator and rudder as parts of their own with their parts in aircraft.json, its propeller as
propeller.obj and the hub that turns with it as propeller-hub.obj, a .mat for each material, its
clean skins, and a model.cfg. It keeps ac2obj.py's OBJ conventions (see there), as fbx2obj.py does.

The FBX is read as fbx2obj.py reads the Fokker D.VII's: `assimp dump` writes it as XML, each node's
matrix composed down the tree, and the scene turned into the game's axes (x toward the nose, y toward
the left wing, z up, in metres, about the centre of the bounds of everything converted). It is in
centimetres, y up, nose toward +z, with +x the left wing, as the D.VII's is. Nothing is decimated or
merged, and nothing left out but the loose rods (LOOSE): every other triangle is written, and every file
is read back and proved to hold, with the others, each triangle converted, corner for corner.

Its paint is lost. Its nodes are named for the SketchUp colours they wore (Color_A03 above, <Beige>
below), and KeyShot gave them materials of its own whose colours did not survive the export, so the
FBX says what each piece is, not how it was painted. ROLES says what each node is, by its name, and
PAINT how each is painted: the factory finish of the D.III's first batch, D.392-421/16, ordered in
July 1916, as its photographs are read: dark green and rust brown sprayed in soft-edged blotches over
the upper surfaces and the fuselage, pale sky blue beneath, and the model's own black crosses on their
white fields; varnished wooden struts and propeller, bare aluminium panels about the engine.

Its UVs are SketchUp's, tiling at whatever scale each texture had, one tile a millimetre on the
propeller: no texture can be laid by them. So each skin is given UVs of its own, every texel one
place on the model, as acdetail.py and acsurfaces.py lay their layers by place. Each node's faces are
grouped by the axis they face most (x, y or z, either way), and each group's joined faces are a chart,
projected along that axis at one scale for the skin and turned so that its longest extent runs along
the texture's width, as a strut's grain or a wing's span. A chart that would overlap itself is cut
into its faces. The charts of each material class are packed into a band of their own (SKINS), so
that the surfaces recipe can class them by rectangle (REGIONS there), and baked: each texel painted
as PAINT says for its place, its facing and its role. The gun's perforated jacket is wrapped in texture
coordinates of the converter's own, about its tube, and in a swatch it draws: gunmetal with staggered oval
slots, as an LMG 08/15's, alpha-tested. The instruments' faces are drawn on the discs of their glasses (DIALS).

Some pieces are not where the aircraft could have had them, as the FBX itself has them. The two vee struts
(Color_005.005 and .011) are the centre section's front pair, hung in the air by the nose: each is moved,
whole, to stand with its apex under the front spar and its feet on the fuselage's side (FRONT_CABANE), where
their lengths fit. Five rods that end in the air about the tail, and the dots at their ends, are left out
(LOOSE). One of the rear cabane's crossed struts is misplaced, and is its twin mirrored (MIRRORED). The
covering is cut at the cowl's front, COWL_X, where the aluminium begins, and the decking is lapped over the
fuselage's side where their edges fall short of each other (SEAM).

The ailerons, the elevator, a pair of balanced halves with no fixed tailplane, and the rudder, which
has no fin, are each nodes of their own, and are lifted whole. Their hinges are measured from the
mesh, in the direction rules of acparts.py: the ailerons' by a line through the leading edge of each
aileron's straight span; the elevator's through its control horns, where the balanced halves pivot;
the rudder's along its leading edge. The parts are written afresh into the "parts" of OUT's
aircraft.json, which must exist, and nothing else in it is touched (acjson.py): the wheels and the
wings and tail, which acwheels.py and acbreak.py lift, are in the airframe again, so run those after.

The pilot is the shared pilot model; SEAT is where it sits, printed for aircraft.json's first seat,
0.41 m ahead of the eye and 0.865 m below it, as the other aircraft's are.

Usage: python3 -I convert.py FBX TEXTURES OUT [--work DIR] [--src DIR]
  FBX       Halberstad+D.fbx, from aces-sources' halberstadt/
  TEXTURES  the extracted txt.zip, which holds txt/Diffuse Texture*.{jpg,png}
  OUT       target/aces/models/aircraft/halberstadt-d3
  --work    a scratch directory for assimp's XML
  --src     where the clean skins go (src/aces/aircraft/halberstadt-d3 of this checkout)
Needs assimp, numpy, scipy and Pillow.
"""
import argparse, collections, json, os, re, subprocess, sys
import numpy as np
import xml.etree.ElementTree as ET
from PIL import Image

HERE = os.path.dirname(os.path.abspath(__file__))
SCRIPTS = os.path.dirname(os.path.dirname(HERE))                    # scripts/aces
DATA = os.path.dirname(os.path.dirname(SCRIPTS))                    # this aces-data checkout

sys.path.insert(0, SCRIPTS)
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..', '..', '..', 'tools', 'aircraftfu', 'convert'))
import acjson, materials, woods
from acmaps import noise, write_material
from acatlas import (Tri, atlas, bake, components, face_normals, fail, fmt, lattice_noise, mottle, part_list, points, prove,
                     save_jpeg, write_mat, write_obj)

NAME = 'halberstadt-d3'
CENTIMETRES = 0.01

# ---------------------------------------------------------------------------------------------------
# What each node is: the first pattern that its name matches. Every node must match one.

ROLES = [
    # The airframe's covering, which SketchUp painted Color_A03 above and <Beige> below.
    (r'^Color_A03(\.004)?$', 'wire'),                               # the flying and landing wires
    (r'^Color_A03\.00[15]$', 'upper wing'),
    (r'^<Beige>1(\.003)?$', 'upper wing under'),
    (r'^Color_A03\.00[26]$', 'aileron'),
    (r'^<Beige>1\.00[14]$', 'aileron under'),
    (r'^Color_A03\.00[37]$', 'lower wing'),
    (r'^<Beige>1\.00[25]$', 'lower wing under'),
    (r'^Color_A03\.00[89]$', 'elevator'),
    (r'^Color_A03\.010$', 'rudder'),
    (r'^(Color_A03\.011|<Beige>1\.006)$', 'fuselage'),
    (r'^Color_A03\.012$', 'decking'),
    # The crosses: on the wings and ailerons, then on the rudder and the fuselage.
    (r'^Color_000(\.00[0-5])?$', 'wing field'),
    (r'^Color_009(\.00[0-5])?$', 'wing cross'),
    (r'^\[Color_000\]\.00[345]$', 'field'),
    (r'^(\[Color_009\](\.001)?|Color_009\.00[78])$', 'cross'),
    # The interplane struts, wooden, with their metal ends and bands, and the steel cabane.
    (r'^\[Wood_ Floor\]', 'strut'),
    (r'^\[Color_001\]', 'strut band'),
    (r'^Color_005\.(00[45]|01[01])$', 'cabane'),
    (r'^Color_005', 'strut end'),
    # The undercarriage.
    (r'^\[Color_C21\]\.00[14]$', 'wheel cover'),
    (r'^\[Color_C21\]', 'undercarriage'),
    (r'^\[Color_D13\]', 'tyre'),
    (r'^Color_008\.01[02]$', 'hub cap'),
    (r'^Color_008\.0(09|11)$', 'axle'),
    # The tail: the skid, the elevator's horns, the tailplane's bracing and its fittings.
    (r'^Wood_Grain_Stain1\.002$', 'skid'),
    (r'^Wood_Grain_Stain1(\.001)?$', 'horn'),
    (r'^Wood_Grain_Stain(\.003)?$', 'fitting'),
    (r'^(Color_008\.00[4-8]|\[Color_000\](\.00[12])?)$', 'tail strut'),
    (r'^Wood_Bamboo_Dark\.00[2-6]$', 'fitting'),
    # The propeller, and what turns with it: its wooden boss, its plate and its bolts.
    (r'^Wood_Grain_Stain\.001$', 'blade'),
    (r'^Wood_Grain_Stain\.002$', 'boss'),
    (r'^Color_002$', 'hub plate'),
    (r'^Color_008$', 'bolt'),
    # The nose: the cowl's front plate and the crankcase's nose, which do not turn.
    (r'^(\[Color_E19\]|\[Color_003\]\.025)$', 'nose'),
    # The radiator in the upper wing's centre section.
    (r'^\[Blinds_Vertical_Stripe_Gray\]$', 'radiator core'),
    (r'^\[Color_003\]\.026$', 'radiator'),
    # The gravity tank beside it.
    (r'^\[Color_003\]\.027$', 'tank'),
    # The gun, low to starboard of the engine, its breech before the cockpit, and its sight.
    (r'^Fencing_Diamond_Mesh$', 'gun jacket'),
    (r'^(<Charcoal>(\.001)?|Color_008\.00[1-3]|Color_009\.006|Color_007)$', 'gun'),
    # The exhaust: a branch from each pair of cylinders into a manifold to starboard, and its pipe aft.
    (r'^(Color_C10|\[Color_006\])$', 'exhaust'),
    # The coolant pipe from the engine up to the radiator.
    (r'^\[Color_003\]\.028$', 'coolant pipe'),
    # The cockpit: its padded rim, the seat, the instruments and their glass.
    (r'^Color_B16$', 'rim'),
    (r'^Wood_Bamboo_Dark(\.001)?$', 'seat'),
    (r'^<Gray Glass>', 'glass'),
    (r'^<GhostWhite>', 'dial'),
    (r'^(<Charcoal>\.00[2-6]|<Gold>|<Wood-cherry>|Color_001(\.00[12])?|Color_007\.00[12]|Color_H04|Color_I02|'
     r'Color_B19)$', 'instrument'),
    (r'^Metal_Corrogated_Shiny1$', 'pump'),
    # The Argus As.II: its cylinders in pairs, each pair in one jacket, the crankcase, the pushrods and
    # rockers over the valve springs, the plugs, the intake manifold and the magnetos.
    (r'^\[Blinds_Roman_Hobbled_Blue\]', 'spring'),
    (r'^\[Color_002\]', 'valve gear'),
    (r'^\[Color_003\]', 'crankcase'),
    (r'^\[Color_008\](\.00[0-3]|\.01[01])?$', 'cylinder'),
    (r'^\[Color_008\]\.018$', 'engine'),
    (r'^\[Color_008\]', 'plug'),
    (r'^\[Color_004\]', 'intake'),
    (r'^(\[Color_005\]|Blinds_Roman_Hobbled)', 'magneto'),
    (r'^(\[Color_007\]|Color_C16|Default 150:150:150)', 'engine'),
]

# The nodes that are inside out, their faces wound, and their normals turned, inward: most are SketchUp's
# mirrored copies, the right half's wings, crosses, struts and undercarriage legs, and the rest the
# propeller, the left tyre, wheel cover and wires, and pieces of the engine and the cockpit. They were
# found once, by casting rays at the model from 26 directions, 2 cm apart (in Blender, whose BVH does it
# quickly): each node that a ray met from behind at least 60% of the times it met it. Each is turned
# outward, its faces' corners in the other order and its normals reversed, which is the only change
# the conversion makes to a face.
INSIDE_OUT = (
    '<Beige>1.003', '<Beige>1.004', '<Beige>1.005', 'Color_000.003', 'Color_000.004', 'Color_000.005',
    'Color_005.005', 'Color_005.006', 'Color_005.007', 'Color_005.008', 'Color_005.009', 'Color_005.010',
    'Color_008.001', 'Color_008.007', 'Color_008.011', 'Color_008.012', 'Color_009.003', 'Color_009.004',
    'Color_009.005', 'Color_A03', 'Color_A03.005', 'Color_A03.006', 'Color_A03.007', 'Color_A03.008',
    'Wood_Bamboo_Dark', 'Wood_Bamboo_Dark.001', 'Wood_Bamboo_Dark.002', 'Wood_Bamboo_Dark.005',
    'Wood_Grain_Stain.001', 'Wood_Grain_Stain1', '[Color_000].001', '[Color_001].004', '[Color_001].005',
    '[Color_001].006', '[Color_001].007', '[Color_003].005', '[Color_003].007', '[Color_003].008',
    '[Color_003].013', '[Color_003].028', '[Color_004].005', '[Color_004].007', '[Color_004].009',
    '[Color_004].010', '[Color_004].011', '[Color_004].013', '[Color_004].016', '[Color_004].017',
    '[Color_006]', '[Color_008].001', '[Color_008].003', '[Color_008].006', '[Color_008].008',
    '[Color_008].011', '[Color_C21].001', '[Color_C21].003', '[Color_C21].005', '[Color_D13]',
    '[Color_E19]', '[Wood_ Floor].004', '[Wood_ Floor].005', '[Wood_ Floor].006', '[Wood_ Floor].007',
)

# Rods about the tail that end in the air, and the dots at their ends that float with them: the crossed pair
# above the starboard tail plane, two that stretch from nothing to a dot each, and a bare post ahead of the
# rudder that no wire runs to.
LOOSE = ('[Color_000].001', '[Color_000].002', 'Color_008.006', 'Color_008.007', 'Color_008.008',
         'Wood_Bamboo_Dark.004', 'Wood_Bamboo_Dark.005', 'Wood_Bamboo_Dark.006')
# The front cabane's vees, and the side each stands on (+1 port). Each vee's three corners go to these, mirrored
# by its side (game axes, metres): its apex under the front spar, its longer leg's foot forward and its
# shorter's aft, on the fuselage's side.
FRONT_CABANE = {'Color_005.005': 1, 'Color_005.011': -1}
CABANE_APEX, CABANE_FORE, CABANE_AFT = (2.35, 0.40, 1.14), (2.75, 0.265, 0.43), (2.13, 0.325, 0.43)

# The rear cabane's crossed pair: the FBX places the second about 10 cm low and inboard, short of both the wing
# and the fuselage, though it is as long as its twin. It is the twin's mirror instead.
MIRRORED = {'Color_005.010': 'Color_005.004'}

# The fuselage's side and its decking meet along SEAM[1] high with their edges 2 to 3 mm apart, which shows
# the inside: the decking's edge there is lapped SEAM[2] down over the side.
SEAM = ('Color_A03.012', 0.5045, 0.006)

# The elevator's control wires, which the FBX lacks: its horns stand as bare posts beside the fuselage. Each
# runs from a horn's tip forward to where it enters the fuselage's side, a metre ahead of the tail (game
# axes, metres, the port side's; the starboard's mirrored): the horn's tip, the hole, and the wire's width.
CONTROL_WIRES = [((-2.954, 0.3255, 0.362), (-2.00, 0.248, 0.30)), ((-2.954, 0.3255, 0.178), (-2.00, 0.248, 0.16))]
CONTROL_WIRE = 0.003

# The parts, each the nodes it is made of.
PARTS = {
    'aileron-left': ('<Beige>1.001', 'Color_A03.002', 'Color_000.001', 'Color_009.001'),
    'aileron-right': ('<Beige>1.004', 'Color_A03.006', 'Color_000.004', 'Color_009.004'),
    'elevator': ('Color_A03.008', 'Color_A03.009', 'Wood_Grain_Stain1', 'Wood_Grain_Stain1.001'),
    'rudder': ('Color_A03.010', '[Color_000].003', '[Color_000].004', '[Color_009]', '[Color_009].001'),
}
PROPELLER = ('blade',)
SPINNER = ('boss', 'hub plate', 'bolt')
TRAVEL = {'elevator': 25, 'rudder': 25, 'aileron': 18}

# Ahead of this (game x, metres), the cockpit's front, the fuselage's covering is the aluminium panels
# about the engine.
COWL_X = 1.70

# Each role's skin and its class in the surfaces recipe (surfaces/halberstadt-d3.py), and how it is
# painted: a colour (sRGB), or a finish that PAINT works out per texel.
GREEN = (54, 64, 42)            # the camouflage's dark green
BROWN = (88, 54, 40)            # and its rust brown
SKY = (164, 182, 192)           # the undersides' pale sky blue
WHITE = (230, 228, 220)         # the crosses' fields
BLACK = (24, 24, 24)
WOOD = (92, 60, 36)             # varnished ash and spruce
STEEL = (96, 100, 96)           # painted steel tube
BARE = (128, 128, 126)          # bare steel fittings
ALUMINIUM = (156, 157, 154)

ROLE = {
    'upper wing': ('wings', 'ribbed', 'upper'),
    'upper wing under': ('wings', 'ribbed', SKY),
    'aileron': ('wings', 'ribbed', 'upper'),
    'aileron under': ('wings', 'ribbed', SKY),
    'lower wing': ('wings', 'ribbed', 'upper'),
    'lower wing under': ('wings', 'ribbed', SKY),
    'wing field': ('wings', 'ribbed', WHITE),
    'wing cross': ('wings', 'ribbed', BLACK),
    'elevator': ('fuselage', 'ribbed', 'upper'),
    'rudder': ('fuselage', 'ribbed', 'camouflage'),
    'field': ('fuselage', 'ribbed', WHITE),
    'cross': ('fuselage', 'ribbed', BLACK),
    'fuselage': ('fuselage', 'fabric', 'sides'),
    'decking': ('fuselage', 'fabric', 'sides'),
    # What is not cloth wears no skin: a shared wood or metal (woods.py, materials.py), or a paint of the
    # aircraft's own (PAINTS), each a tile laid along the part (lay_tiles).
    'cowl': ('cowl', None, None),
    'nose': ('cowl', None, None),
    'radiator': ('tube', None, None),
    # painted metal, in the camouflage's green as the nose: on the wings' skin it cost them a fifth of their texels
    'tank': ('cowl', None, None),
    'wire': ('aircraft/common/gunsteel', None, None),
    # the interplane struts were steel tube, as the cabane and the undercarriage (Gray and Thetford), not wood
    'strut': ('tube', None, None),
    'skid': ('aircraft/common/spruce', None, None),
    'strut band': ('tube', None, None),
    'strut end': ('tube', None, None),
    'cabane': ('tube', None, None),
    'undercarriage': ('tube', None, None),
    'axle': ('tube', None, None),
    'hub cap': ('tube', None, None),
    'tail strut': ('tube', None, None),
    'fitting': ('aircraft/common/casting', None, None),
    'horn': ('aircraft/common/casting', None, None),
    'wheel cover': ('cover', None, None),
    'tyre': ('aircraft/common/rubber', None, None),
    'wheel inside': ('aircraft/common/rubber', None, None),
    'radiator core': ('aircraft/common/radiator', None, None),
    'blade': ('propeller', 'prop', 'propeller'),
    'boss': ('propeller', 'prop', 'propeller'),
    'hub plate': ('aircraft/common/casting', None, None),
    'bolt': ('aircraft/common/casting', None, None),
    'cylinder': ('aircraft/common/enamel', None, None),
    'crankcase': ('aircraft/common/casting', None, None),
    'intake': ('aircraft/common/casting', None, None),
    'valve gear': ('aircraft/common/casting', None, None),
    'spring': ('aircraft/common/gunsteel', None, None),
    'plug': ('aircraft/common/gunsteel', None, None),
    'magneto': ('aircraft/common/enamel', None, None),
    'engine': ('aircraft/common/casting', None, None),
    'coolant pipe': ('aircraft/common/casting', None, None),
    'exhaust': ('exhaust', None, None),
    'gun': ('aircraft/common/gunsteel', None, None),
    'barrel': ('aircraft/common/enamel', None, None),
    'pump': ('aircraft/common/casting', None, None),
    'rim': ('cockpit', 'interior', (60, 44, 34)),
    'seat': ('cockpit', 'interior', 'wood'),
    'instrument': ('cockpit', 'fittings', 'instrument'),
    'dial': ('cockpit', 'gauge', (232, 228, 214)),
    'gun jacket': ('gun_jacket', None, None),
    'glass': ('dials', None, None),
}

# The aircraft's own paints, each an even coat with no relief: its colour, its specular colour and gloss, and
# its roughness and specularity (the shines are reflectances). Each picture covers a metre.
PAINTS = {
    # the steel tube of the struts, the cabane, the undercarriage and the tail's bracing, in a pale grey-green
    # paint: pale against the fuselage in the period photographs of D.III 129/16 and of the Jasta 5 machine, and
    # the pale green of the Halberstadt CL.IV's struts at the Udvar-Hazy Center
    'tube': ((98, 108, 94), 51.0, 150, (1.0, 2.5)),
    # the metal panels about the engine, the nose plate and the radiator's shell, painted: as dark as the
    # fuselage in the period photographs, and the CL.IV's nose is a dark blue-grey
    # the nose's panels were painted as the fuselage, not left bare (the period photographs of Jasta 4's D.IIIs):
    # the camouflage's green, and the livery althaus's brown
    'cowl': ((56, 66, 44), 62.9, 110, (1.0, 1.5)),
    'cowl-althaus': ((70, 62, 58), 62.9, 110, (1.0, 1.5)),       # the liveries recipe's BROWN
    # the nose's underside in the fuselage's sky blue, as the fuselage turns where it faces down: in the dark
    # green it went near black in shade (COWL_UNDER)
    'cowl-under': (SKY, 62.9, 110, (1.0, 1.5)),
    # the wheels' cloth covers, doped
    'cover': ((132, 124, 100), 41.3, 90, (1.0, 1.5)),
    # the exhaust's burnt steel
    'exhaust': ((66, 50, 42), 32.6, 80, (1.0, 1.5)),
}
PAINT_TILE = 1.0

# Below this height (game z, metres) a wing's face is the lower wing's, and wears the skin `lower`.
WING_SPLIT = 0.5

# Each skin's atlas: its size, its margin about each chart, in texels, and its classes, each of whose
# charts are packed into a band of rows of their own, in this order, at one scale for the skin. The
# bands are written to the clean skins' atlas.json, by which the surfaces recipe classes them.
SKINS = {
    'wings': dict(size=(2048, 2048), margin=6, classes=['ribbed']),
    'lower': dict(size=(2048, 2048), margin=6, classes=['ribbed']),
    'fuselage': dict(size=(2048, 2048), margin=4, classes=['fabric', 'ribbed']),
    'cockpit': dict(size=(512, 512), margin=3, classes=['fittings', 'interior', 'gauge']),
    'propeller': dict(size=(1024, 1024), margin=6, classes=['prop']),
}

# The instruments. The FBX has a glass disc over each, a black face behind it and a white needle, and nothing
# printed: no dial could be read. Each glass disc wears its instrument's face instead, drawn here, each in a
# quarter of one picture: the disc's node, what it measures, its scale's ends and step, its numbers' divisor,
# and where its needle stands. They are a German fighter's of 1916: a tachometer, an altimeter, and the
# pressures of the fuel tank's air and of the oil.
DIALS = [
    ('<Gray Glass>.003', 'U/min', 400, 1600, 200, 100, 1350),
    ('<Gray Glass>', 'km', 0, 5, 1, 1, 2.2),
    ('<Gray Glass>.001', 'Benzin', 0, 0.5, 0.1, 0.1, 0.27),
    ('<Gray Glass>.002', 'Oel', 0, 4, 1, 1, 2.6),
]
DIAL_SIZE = 256

# SketchUp's swatches that are laid by place, at a tile of the given metres.
SWATCHES = {'radiator': ('Diffuse Texture.010.jpg', 0.08), 'spring': ('Diffuse Texture.008.jpg', 0.025)}

# Where the pilot sits, aircraft.json's first seat. It is raised, as the D.II's and D.III's were, so that the
# pilot's head stands in the cut-out of the upper wing's centre section and he sits on the seat's pan.
SEAT = (1.55, 0.0, 0.195)
# The eye is 0.41 m aft of the seat, and 0.745 m above it, 0.12 m lower than the head's own: from the head's
# height the upper wing lay across the horizon and hid it, and the tachometer was the only dial in sight.
EYE = (1.14, 0.0, 0.94)

# ---------------------------------------------------------------------------------------------------
# The FBX

def dump(fbx, work):
    """Writes the scene as XML with `assimp dump`, and returns its path."""
    out = os.path.join(work, 'halberstadt-d3.assxml')
    subprocess.run(['assimp', 'dump', fbx, out, '-tri'], check=True, capture_output=True)
    return out


def read_floats(element, columns):
    return np.array(element.text.split(), float).reshape(-1, columns)


def read_scene(path):
    """Returns the scene's nodes as (name, P, N, UV), in the scene's space, P and N of shape (k, 3, 3)
    and UV of (k, 3, 2)."""
    scene = ET.parse(path).getroot().find('Scene')
    if scene is None:
        fail('%s has no Scene' % path)
    meshes = []
    for mesh in scene.find('MeshList'):
        faces = mesh.find('FaceList')
        if any(f.attrib['num'] != '3' for f in faces):
            fail('a mesh has a face that is not a triangle')
        corners = np.array(' '.join(f.text for f in faces).split(), int).reshape(-1, 3)
        for tag in ('Positions', 'Normals', 'TextureCoords'):
            if mesh.find(tag) is None:
                fail('a mesh has no ' + tag)
        meshes.append((read_floats(mesh.find('Positions'), 3)[corners], read_floats(mesh.find('Normals'), 3)[corners],
                       read_floats(mesh.find('TextureCoords'), 2)[corners]))
    nodes = []

    def walk(node, above):
        matrix = above @ np.array(node.find('Matrix4').text.split(), float).reshape(4, 4)
        refs = node.find('MeshRefs')
        name = node.attrib['name']
        for i in (int(r) for r in refs.text.split()) if refs is not None else ():
            p, n, uv = meshes[i]
            if np.linalg.det(matrix[:3, :3]) < 0:
                fail('node %s mirrors its mesh' % name)
            q = np.concatenate([p, np.ones(p.shape[:2] + (1,))], axis=2) @ matrix.T
            m = n @ np.linalg.inv(matrix[:3, :3])
            m /= np.maximum(np.linalg.norm(m, axis=2, keepdims=True), 1e-12)
            nodes.append((name, q[:, :, :3], m, uv))
        children = node.find('NodeList')
        for child in children.findall('Node') if children is not None else ():
            walk(child, matrix)

    walk(scene.find('Node'), np.eye(4))
    return nodes


def role_of(name):
    for pattern, role in ROLES:
        if re.search(pattern, name):
            return role
    fail('no role for node %s' % name)


def misoriented(p):
    """The faces of a node, p (k, 3, 3), wound against the faces they share edges with: within each piece
    of faces joined edge to edge, those whose winding the lesser part of its area has, so that every
    edge two faces share runs one way in each. SketchUp's rounded wingtips have a few of them."""
    k = len(p)
    _, vid = np.unique(np.round(p.reshape(-1, 3), 5), axis=0, return_inverse=True)
    vid = vid.reshape(k, 3)
    edges = collections.defaultdict(list)
    for f in range(k):
        for c in range(3):
            a, b = vid[f, c], vid[f, (c + 1) % 3]
            if a != b:
                edges[(min(a, b), max(a, b))].append((f, a < b))
    links = collections.defaultdict(list)
    for faces in edges.values():
        if len(faces) == 2:
            (f, d), (g, e) = faces
            links[f].append((g, d == e))       # the same direction: one of them is wound the other way
            links[g].append((f, d == e))
    area = np.linalg.norm(np.cross(p[:, 1] - p[:, 0], p[:, 2] - p[:, 0]), axis=1)
    parity = np.full(k, -1)
    out = np.zeros(k, bool)
    for seed in range(k):
        if parity[seed] >= 0:
            continue
        parity[seed] = 0
        piece, stack = [seed], [seed]
        while stack:
            f = stack.pop()
            for g, odd in links[f]:
                want = parity[f] ^ int(odd)
                if parity[g] < 0:
                    parity[g] = want
                    piece.append(g)
                    stack.append(g)
        piece = np.array(piece)
        odd = parity[piece] == 1
        flip = odd if area[piece][odd].sum() <= area[piece][~odd].sum() else ~odd
        out[piece[flip]] = True
    return out


def thrust_pitch(nodes):
    """The pitch of the crankshaft, in radians, nose up: the slope of the line through the middles of
    the engine's three pairs of cylinders, which stand square to it."""
    mids = np.array([p.reshape(-1, 3).mean(0) for name, p, _, _ in nodes if role_of(name) == 'cylinder'])
    if len(mids) < 2:
        fail('the FBX has no cylinders to find the thrust line by')
    # the scene's axes: z toward the nose, y up
    slope = np.polyfit(mids[:, 2], mids[:, 1], 1)[0]
    return float(np.arctan(slope))


def to_game(nodes):
    """The scene's space as the game's, in flight attitude, about the centre of its bounds. The model
    stands on its wheels and its tail skid, its nose up as it was built; it is turned nose down by the
    pitch of its crankshaft, so that its thrust line is x. Returns the Tris."""
    pitch = thrust_pitch(nodes)
    c, s = np.cos(pitch), np.sin(pitch)
    turn = np.array([[c, 0, s], [0, 1, 0], [-s, 0, c]])

    def game(v):
        return np.stack([v[..., 2], v[..., 0], v[..., 1]], axis=-1) @ turn.T

    low = np.min([game(p).reshape(-1, 3).min(axis=0) for _, p, _, _ in nodes], axis=0)
    high = np.max([game(p).reshape(-1, 3).max(axis=0) for _, p, _, _ in nodes], axis=0)
    centre = (low + high) / 2
    print('turned %.2f degrees nose down, to its thrust line' % np.degrees(pitch))

    tris = []
    missing = (set(INSIDE_OUT) | set(LOOSE) | set(FRONT_CABANE)) - {name for name, _, _, _ in nodes}
    if missing:
        fail('no nodes %s to turn outward, leave out or move' % sorted(missing))
    turned_faces = 0
    for name, p, n, uv in nodes:
        # the bounds, and so the centre, were taken over every node, so that nothing else moves
        if name in LOOSE:
            continue
        if name in INSIDE_OUT:
            p, n, uv = p[:, [0, 2, 1]], -n[:, [0, 2, 1]], uv[:, [0, 2, 1]]
        wrong = misoriented(p)
        if wrong.any():
            p, n, uv = p.copy(), n.copy(), uv.copy()
            p[wrong], n[wrong], uv[wrong] = p[wrong][:, [0, 2, 1]], -n[wrong][:, [0, 2, 1]], uv[wrong][:, [0, 2, 1]]
            turned_faces += int(wrong.sum())
        q = (game(p) - centre) * CENTIMETRES
        m = game(n)
        role = role_of(name)
        if name in FRONT_CABANE:
            q, m = stand_vee(q, m, FRONT_CABANE[name])
        if name == SEAM[0]:
            at = (np.abs(q[..., 2] - SEAM[1]) < 0.001) & (np.abs(q[..., 1]) > 0.2)
            q = q - at[..., None] * np.array((0.0, 0.0, SEAM[2]))
        for k in range(len(q)):
            if role in ('fuselage', 'decking'):
                # the aluminium begins at a plane across the fuselage, not face by face
                for front, face in split_at(q[k], m[k], uv[k], COWL_X):
                    r = 'cowl' if front else role
                    tris.append(Tri(name, r, ROLE[r][0], *face))
            else:
                # the wings' cloth is two skins, the upper wing's and the lower's, each at half again the texels
                skin = ROLE[role][0]
                if skin == 'wings' and q[k][:, 2].mean() < WING_SPLIT:
                    skin = 'lower'
                tris.append(Tri(name, role, skin, q[k], m[k], uv[k]))
    for a, b in CONTROL_WIRES:
        for side in (1, -1):
            tris.extend(rod(np.array(a) * (1, side, 1), np.array(b) * (1, side, 1), CONTROL_WIRE))
    # The gun's barrel, which the FBX lacks: its jacket is an empty tube, and what showed through its slots was
    # the cowl behind it. A dark rod along the jacket's middle, two thirds of its width.
    jacket = np.array([t.p for t in tris if t.role == 'gun jacket']).reshape(-1, 3)
    lo, hi = jacket.min(0), jacket.max(0)
    mid = (lo + hi) / 2
    tris.extend(rod(np.array((lo[0] + 0.004, mid[1], mid[2])), np.array((hi[0] - 0.004, mid[1], mid[2])),
                    0.66 * (hi[2] - lo[2]), sides=10, node='barrel', role='barrel'))
    for name, twin in MIRRORED.items():
        flip = np.array((1.0, -1.0, 1.0))
        tris = [t for t in tris if t.node != name] + [
            Tri(name, t.role, t.material, t.p[[0, 2, 1]] * flip, t.n[[0, 2, 1]] * flip, t.uv[[0, 2, 1]])
            for t in tris if t.node == twin]
    print('turned outward %d nodes, and %d faces wound against their neighbours; left out %d loose nodes; '
          'stood %d vees as the front cabane' % (len(INSIDE_OUT), turned_faces, len(LOOSE), len(FRONT_CABANE)))
    return tris


# The roles whose facets are shaded as one round surface: SketchUp's tubes and the propeller come with a normal
# to each facet, so a strut shows its sides and the boss its triangles.
SMOOTH = ('strut', 'strut band', 'strut end', 'cabane', 'undercarriage', 'axle', 'tail strut', 'blade', 'boss',
          'exhaust', 'coolant pipe', 'tyre', 'skid', 'cowl', 'nose', 'decking',
          # the wheel covers' cones of thin triangles, which drew as a fan
          'wheel cover',
          # the wings' leading edges are long thin facets, which drew as bands along the span
          'upper wing', 'upper wing under', 'aileron', 'aileron under', 'lower wing', 'lower wing under',
          'elevator', 'rudder')
SMOOTH_ANGLE = 50.0


# The nose's faces that face down by more than this (the mean of their corners' normals, after smooth()) take
# the paint cowl-under, as the fuselage's sides turn sky blue at -0.55 in paint().
COWL_UNDER = -0.55


def under_cowl(tris):
    """The Tris with the cowl's and the nose plate's downward faces in the paint cowl-under."""
    out = [t._replace(material='cowl-under') if t.role in ('cowl', 'nose') and t.n[:, 2].mean() < COWL_UNDER else t
           for t in tris]
    print('painted %d of the nose\'s faces sky blue beneath' % sum(t.material == 'cowl-under' for t in out))
    return out


def smooth(tris):
    """The Tris with the normals of the SMOOTH roles made afresh: at each corner, the mean, by area, of the
    faces of its node that meet there and face within SMOOTH_ANGLE of its own face."""
    by_node = collections.defaultdict(list)
    for k, t in enumerate(tris):
        if t.role in SMOOTH:
            by_node[t.node].append(k)
    out = list(tris)
    limit = np.cos(np.radians(SMOOTH_ANGLE))
    for ks in by_node.values():
        p = np.array([tris[k].p for k in ks])
        g = np.cross(p[:, 1] - p[:, 0], p[:, 2] - p[:, 0])                  # area-weighted face normals
        unit = g / np.maximum(np.linalg.norm(g, axis=1, keepdims=True), 1e-12)
        _, vid = np.unique(np.round(p.reshape(-1, 3), 4), axis=0, return_inverse=True)
        vid = vid.reshape(-1, 3)
        at = collections.defaultdict(list)
        for f in range(len(ks)):
            for c in range(3):
                at[vid[f, c]].append(f)
        for f, k in enumerate(ks):
            n = np.zeros((3, 3))
            for c in range(3):
                near = np.array(at[vid[f, c]])
                near = near[unit[near] @ unit[f] > limit]
                m = g[near].sum(0)
                n[c] = m / max(np.linalg.norm(m), 1e-12) if len(near) else unit[f]
            out[k] = tris[k]._replace(n=n)
    print('smoothed the normals of %d faces in %d nodes' % (sum(len(v) for v in by_node.values()), len(by_node)))
    return out


# A wheel's parts that turn with its tyre: SketchUp drew each cover and hub cap a couple of millimetres off its
# tyre's middle, which shows as a wobble when the wheel rolls.
WHEEL_PARTS = ('wheel cover', 'hub cap')


def centre_wheels(tris):
    """The Tris with each wheel's cover and hub cap moved, across the axle, onto the middle of its tyre."""
    def middle(ks):
        q = np.array([tris[k].p for k in ks]).reshape(-1, 3)
        return (q.min(0) + q.max(0)) / 2

    nodes = collections.defaultdict(list)
    for k, t in enumerate(tris):
        if t.role == 'tyre' or t.role in WHEEL_PARTS:
            nodes[(t.role, t.node, bool(t.p[:, 1].mean() > 0))].append(k)
    out = list(tris)
    for (role, node, left), ks in sorted(nodes.items()):
        if role == 'tyre':
            continue
        tyre = [k for (r, _, side), v in nodes.items() if r == 'tyre' and side == left for k in v]
        shift = middle(tyre) - middle(ks)
        shift[1] = 0.0
        if np.linalg.norm(shift) > 0.01:
            fail('%s %s is %.1f mm from its tyre: not a wheel\'s part' % (role, node, 1000 * np.linalg.norm(shift)))
        for k in ks:
            out[k] = tris[k]._replace(p=tris[k].p + shift)
        print('moved %s %s %.1f mm onto its tyre' % (role, node, 1000 * np.linalg.norm(shift)))
    # A cover has a hole for the tyre's valve, and the FBX has nothing inside the wheel: one saw the sky
    # through it. A dark disc at each wheel's middle, a little smaller than its covers, both ways round.
    for left in (False, True):
        tyre = [k for (r, _, side), v in nodes.items() if r == 'tyre' and side == left for k in v]
        cover = [k for (r, _, side), v in nodes.items() if r == 'wheel cover' and side == left for k in v]
        if not tyre or not cover:
            fail('a wheel without a tyre or a cover')
        c = middle(tyre)
        q = np.array([tris[k].p for k in cover]).reshape(-1, 3)
        radius = 0.96 * np.ptp(q[:, 0]) / 2
        ring = [c + radius * np.array((np.cos(a), 0.0, np.sin(a))) for a in np.arange(24) * 2 * np.pi / 24]
        for k in range(24):
            a, b = ring[k], ring[(k + 1) % 24]
            for face, normal in ((np.array([c, a, b]), (0.0, -1.0, 0.0)), (np.array([c, b, a]), (0.0, 1.0, 0.0))):
                if np.cross(face[1] - face[0], face[2] - face[0]) @ np.array(normal) < 0:
                    face = face[[0, 2, 1]]
                out.append(Tri('wheel inside %s' % ('left' if left else 'right'), 'wheel inside',
                               ROLE['wheel inside'][0], face, np.array([normal] * 3), np.zeros((3, 2))))
    return out


def rod(a, b, width, sides=4, node='control wire', role='wire'):
    """A rod from a to b, a prism of `sides` sides `width` across, as Tris of a role: a wire by default."""
    along = (b - a) / np.linalg.norm(b - a)
    u = np.cross(along, (0.0, 0.0, 1.0))
    u /= np.linalg.norm(u)
    v = np.cross(along, u)
    ring = [(u * np.cos(t) + v * np.sin(t)) for t in np.arange(sides) * 2 * np.pi / sides]
    out = []
    for k in range(sides):
        n0, n1 = ring[k], ring[(k + 1) % sides]
        p0, p1, p2, p3 = a + n0 * width / 2, a + n1 * width / 2, b + n1 * width / 2, b + n0 * width / 2
        for face, normals in (((p0, p1, p2), (n0, n1, n1)), ((p0, p2, p3), (n0, n1, n0))):
            face, normals = np.array(face), np.array(normals)
            if np.cross(face[1] - face[0], face[2] - face[0]) @ (n0 + n1) < 0:
                face, normals = face[[0, 2, 1]], normals[[0, 2, 1]]
            out.append(Tri(node, role, ROLE[role][0], face, normals, np.zeros((3, 2))))
    return out


def stand_vee(p, n, side):
    """A vee strut, p and n (k, 3, 3), moved whole so that its three corners come to the front cabane's on
    its side: its apex, its corner farthest forward, to CABANE_APEX, and of the others the farther from it
    to CABANE_FORE and the nearer to CABANE_AFT."""
    v = np.unique(p.reshape(-1, 3).round(5), axis=0)
    d = np.linalg.norm(v[:, None] - v[None], axis=2)
    i, j = np.unravel_index(d.argmax(), d.shape)
    along = (v[j] - v[i]) / d[i, j]
    off = np.linalg.norm((v - v[i]) - ((v - v[i]) @ along)[:, None] * along, axis=1)
    corners = [v[np.linalg.norm(v - c, axis=1) < 0.04].mean(0) for c in (v[i], v[j], v[off.argmax()])]
    apex = max(corners, key=lambda c: c[0])
    feet = sorted((c for c in corners if c is not apex), key=lambda c: -np.linalg.norm(c - apex))
    source = np.array([apex, *feet])
    target = np.array([CABANE_APEX, CABANE_FORE, CABANE_AFT]) * (1, side, 1)
    a, b = source - source.mean(0), target - target.mean(0)
    u, _, vt = np.linalg.svd(a.T @ b)
    turn = vt.T @ np.diag((1, 1, np.sign(np.linalg.det(vt.T @ u.T)))) @ u.T
    moved = (p - source.mean(0)) @ turn.T + target.mean(0)
    miss = np.linalg.norm((source - source.mean(0)) @ turn.T + target.mean(0) - target, axis=1)
    if miss.max() > 0.03:
        fail('a vee misses its place in the front cabane by %.0f mm' % (miss.max() * 1000))
    return moved, n @ turn.T


def split_at(p, n, uv, x):
    """A face cut by the plane at x: its pieces, each (ahead of x, (p, n, uv)), in its winding."""
    d = p[:, 0] - x
    if (d <= 0).all() or (d >= 0).all():
        return [(bool(d.mean() > 0), (p, n, uv))]
    out = []
    for keep in (1, -1):
        poly = []
        for a in range(3):
            b = (a + 1) % 3
            if keep * d[a] >= 0:
                poly.append((p[a], n[a], uv[a]))
            if d[a] * d[b] < 0:
                t = d[a] / (d[a] - d[b])
                poly.append(tuple(c[a] + (c[b] - c[a]) * t for c in (p, n, uv)))
        for k in range(1, len(poly) - 1):
            face = tuple(np.array([poly[0][c], poly[k][c], poly[k + 1][c]]) for c in range(3))
            if np.linalg.norm(np.cross(face[0][1] - face[0][0], face[0][2] - face[0][0])) > 1e-10:
                out.append((keep > 0, face))
    return out


# ---------------------------------------------------------------------------------------------------
# Hinges

def hinges(parts):
    """Each part's cfg fields, from its measured hinge line."""
    cfg = []
    for name, side in (('aileron-left', 1), ('aileron-right', -1)):
        # The hinge is the line through the leading edge of the aileron's straight span: the foremost
        # x of its points, in bands of its span, from its inboard end to before its tip.
        p = points(parts[name])
        span = np.abs(p[:, 1])
        inboard, outboard = span.min() + 0.05, span.max() - 0.25
        ys, xs = [], []
        for y0 in np.arange(inboard, outboard, 0.1):
            band = p[(span >= y0) & (span < y0 + 0.1)]
            if len(band):
                ys.append(side * (y0 + 0.05))
                xs.append(band[:, 0].max())
        slope, offset = np.polyfit(ys, xs, 1)
        y = side * (inboard + outboard) / 2
        front = p[(span >= inboard) & (span < outboard) & (p[:, 0] > p[:, 0].max() - 0.04)]
        pivot = (slope * y + offset, y, float(np.median(front[:, 2])))
        axis = np.array([slope, 1.0, 0.0])
        sign = 1 if side < 0 else -1
        cfg.append((name, 'aileron', pivot, axis / np.linalg.norm(axis),
                    [(-1, -sign * TRAVEL['aileron']), (1, sign * TRAVEL['aileron'])]))

    # The balanced elevator's halves pivot across, through their control horns.
    horns = points([t for t in parts['elevator'] if t.role == 'horn'])
    e = points([t for t in parts['elevator'] if t.role == 'elevator'])
    x = float((horns[:, 0].min() + horns[:, 0].max()) / 2)
    cfg.append(('elevator', 'elevator', (x, 0.0, float((e[:, 2].min() + e[:, 2].max()) / 2)),
                np.array([0.0, 1.0, 0.0]), [(-1, -TRAVEL['elevator']), (1, TRAVEL['elevator'])]))

    # The rudder, which has no fin, turns about its leading edge: the foremost x of its points, in bands
    # of its height, along the straight edge between its rounded ends.
    r = points(parts['rudder'])
    low, high = r[:, 2].min() + 0.12, r[:, 2].max() - 0.12
    zs, xs = [], []
    for z0 in np.arange(low, high, 0.05):
        band = r[(r[:, 2] >= z0) & (r[:, 2] < z0 + 0.05)]
        if len(band):
            zs.append(z0 + 0.025)
            xs.append(band[:, 0].max())
    slope, offset = np.polyfit(zs, xs, 1)
    z = (low + high) / 2
    axis = np.array([slope, 0.0, 1.0])
    cfg.append(('rudder', 'rudder', (slope * z + offset, 0.0, z), axis / np.linalg.norm(axis),
                [(-1, -TRAVEL['rudder']), (1, TRAVEL['rudder'])]))
    return cfg


# ---------------------------------------------------------------------------------------------------
# Paint

# The blades' run out from the hub, set by laminations() for blade_place(): the hub, and the unit vector along
# them in (y, z).
BLADES = {}


def laminations(blades, hub):
    """Measures the blades, for their laminations: the hub, and which way they run out from it in (y, z)."""
    q = points(blades) - hub
    d = np.linalg.eigh(q[:, 1:].T @ q[:, 1:])[1][:, -1]
    BLADES.update(hub=hub, way=d)


def blade_place(p):
    """Places (n, 3) as (how far out along the blades, how far across the laminations): across the blades and
    along the shaft together, so that the stripes cross the twisted blade from root to tip without a break."""
    q = p - BLADES['hub']
    d = BLADES['way']
    along = q[:, 1] * d[0] + q[:, 2] * d[1]
    return along, -q[:, 1] * d[1] + q[:, 2] * d[0] + q[:, 0]


def flatten_slivers(tris, uv):
    """A thin piece, a strut of the FBX's many narrow facets, comes out striped: a facet narrower than the
    texels it lies on samples its neighbours' charts. Where its role is one flat colour, a piece whose area is
    mostly such facets takes one texel of that colour, from the middle of the widest face that wears it."""
    p = np.array([t.p for t in tris])
    edges = np.linalg.norm(p - np.roll(p, -1, axis=1), axis=2)
    area = np.linalg.norm(np.cross(p[:, 1] - p[:, 0], p[:, 2] - p[:, 0]), axis=1) / 2
    width = 2 * area / np.maximum(edges.max(axis=1), 1e-9)
    # the width in texels: each face's scale, from its own area in the skin and on the model
    size = np.array([SKINS[t.material]['size'][0] if t.material in SKINS else 0 for t in tris])
    a, b = uv[:, 1] - uv[:, 0], uv[:, 2] - uv[:, 0]
    texels = np.abs(a[:, 0] * b[:, 1] - a[:, 1] * b[:, 0]) / 2 * size ** 2
    across = width * np.sqrt(texels / np.maximum(area, 1e-12))
    colours = collections.defaultdict(list)
    for k, t in enumerate(tris):
        finish = ROLE[t.role][2]
        if isinstance(finish, tuple) and t.material in SKINS:
            colours[t.material, finish].append(k)
    names = sorted({t.node for t in tris})
    piece = components(p, np.array([names.index(t.node) for t in tris]))
    moved = 0
    for at in colours.values():
        at = np.array(at)
        best = at[across[at].argmax()]
        for one in np.unique(piece[at]):
            mine = at[piece[at] == one]
            if area[mine][across[mine] < 3].sum() > 0.5 * area[mine].sum():
                uv[mine[mine != best]] = np.tile(uv[best].mean(0), (3, 1))
                moved += len(mine)
    print('%d facets of thin pieces of flat colours take one texel' % moved)


# ---------------------------------------------------------------------------------------------------
# Dials

def lay_dials(tris, uv):
    """Texture coordinates for the instruments' discs: each fills its quarter of the dials' picture, upright as
    the pilot sees it, his right to its right."""
    for i, (node, *_) in enumerate(DIALS):
        at = [k for k, t in enumerate(tris) if t.node == node]
        if not at:
            fail('no instrument %s' % node)
        q = np.array([tris[k].p for k in at])
        n = np.cross(q[:, 1] - q[:, 0], q[:, 2] - q[:, 0]).sum(0)
        n /= np.linalg.norm(n)
        right = np.array((0.0, -1.0, 0.0))
        right -= n * (n @ right)
        right /= np.linalg.norm(right)
        up = np.cross(n, right)
        pts = q.reshape(-1, 3)
        middle = (pts.min(0) + pts.max(0)) / 2
        a, b = (pts - middle) @ right, (pts - middle) @ up
        radius = max(np.abs(a).max(), np.abs(b).max())
        col, row = i % 2, i // 2
        for k in at:
            c = tris[k].p - middle
            uv[k] = np.stack([(col + 0.5 + (c @ right) / (2 * radius)) / 2, (row + 0.5 + (c @ up) / (2 * radius)) / 2], -1)


def write_dials(out):
    """The dials' picture and its maps: each a cream face with its scale, its numbers, its name and its needle,
    under glass."""
    from PIL import ImageDraw, ImageFont
    scale = 4                                                               # drawn large, and reduced
    size = DIAL_SIZE * scale
    img = Image.new('RGB', (2 * size, 2 * size), (16, 16, 16))
    draw = ImageDraw.Draw(img)
    for i, (node, name, low, high, step, divisor, value) in enumerate(DIALS):
        cx, cy = (i % 2 + 0.5) * size, (1 - i // 2 + 0.5) * size
        r = 0.47 * size
        draw.ellipse((cx - r, cy - r, cx + r, cy + r), fill=(206, 200, 178), outline=(24, 24, 24), width=6 * scale)
        angle = lambda v: np.radians(-225 + 270 * (v - low) / (high - low))  # from lower left round to lower right
        font = ImageFont.load_default(size=int(0.17 * size))
        small = ImageFont.load_default(size=int(0.10 * size))
        ticks = int(round((high - low) / step))
        for j in range(ticks * 5 + 1):
            t = angle(low + j * step / 5)
            major = j % 5 == 0
            inner = r * (0.76 if major else 0.84)
            draw.line((cx + np.cos(t) * inner, cy + np.sin(t) * inner, cx + np.cos(t) * r * 0.92, cy + np.sin(t) * r * 0.92),
                      fill=(20, 20, 20), width=(4 if major else 2) * scale)
            if major:
                text = '%g' % round((low + j // 5 * step) / divisor, 3)
                draw.text((cx + np.cos(t) * r * 0.58, cy + np.sin(t) * r * 0.58), text, fill=(20, 20, 20), font=font,
                          anchor='mm')
        draw.text((cx, cy + r * 0.55), name, fill=(20, 20, 20), font=small, anchor='mm')
        t = angle(value)
        draw.line((cx - np.cos(t) * r * 0.18, cy - np.sin(t) * r * 0.18, cx + np.cos(t) * r * 0.8, cy + np.sin(t) * r * 0.8),
                  fill=(12, 12, 12), width=5 * scale)
        draw.ellipse((cx - r * 0.07, cy - r * 0.07, cx + r * 0.07, cy + r * 0.07), fill=(12, 12, 12))
    img = img.resize((2 * DIAL_SIZE, 2 * DIAL_SIZE), Image.LANCZOS)
    rgb = np.asarray(img, float)
    shape = rgb.shape[:2]
    # the shine is a reflectance (carries the finish's old gain of 2)
    write_material(out, 'aircraft/%s/' % NAME, 'dials', rgb, np.zeros(shape), np.full(shape, 27.9), 235, (0.0, 4.0))


# ---------------------------------------------------------------------------------------------------
# Tiles

def tile_of(material):
    """The metres that one repeat of a tiled material's picture covers, along and across."""
    if material.startswith(('aircraft/common/spruce', 'aircraft/common/pine')):
        return (woods.TILE_CM / 100.0,) * 2
    if material.startswith('aircraft/common/'):
        return materials.FINISH[material.split('/')[1]][1]
    return (COWL_TILE, COWL_TILE) if material.startswith('cowl') else (PAINT_TILE, PAINT_TILE)


def lay_tiles(tris, uv):
    """Texture coordinates on the tiled materials, the shared woods and metals and the aircraft's own paints. A
    long piece, a strut, a pipe or a wire, is wrapped about its length, the picture's u along it, so that a
    wood's grain runs along the strut and no seam of slope shows from facet to facet; any other is laid flat
    across each face, u toward the nose."""
    for material in sorted({t.material for t in tris if t.material in PAINTS or '/' in t.material}):       # not the dials
        at = np.array([k for k, t in enumerate(tris) if t.material == material])
        p = np.array([tris[k].p for k in at])
        names = sorted({tris[k].node for k in at})
        piece = components(p, np.array([names.index(tris[k].node) for k in at]))
        tile = np.array(tile_of(material))
        wrapped = 0
        for label in np.unique(piece):
            mine = piece == label
            q = p[mine].reshape(-1, 3)
            middle = q.mean(0)
            axes = np.linalg.svd(q - middle, full_matrices=False)[2]
            extent = np.ptp((q - middle) @ axes.T, axis=0)
            if extent[0] > 3 * extent[1] and extent[1] < 0.2:
                round_ = max(np.hypot((q - middle) @ axes[1], (q - middle) @ axes[2]).mean(), 1e-4)
                for k, corners in zip(at[mine], p[mine]):
                    c = corners - middle
                    phi = np.arctan2(c @ axes[2], c @ axes[1])
                    if np.ptp(phi) > np.pi:
                        phi[phi < 0] += 2 * np.pi
                    uv[k] = np.stack([c @ axes[0], phi * round_], -1) / tile
                wrapped += int(mine.sum())
            else:
                for k, corners in zip(at[mine], p[mine]):
                    n = np.abs(np.cross(corners[1] - corners[0], corners[2] - corners[0]))
                    i, j = [a for a in range(3) if a != int(np.argmax(n))]
                    uv[k] = corners[:, [i, j]] / tile
        print('%s: %d faces, %d of them wrapped about their pieces' % (material, len(at), wrapped))


def write_paints(out):
    """The aircraft's own paints: each an even coat, faintly clouded, flat, with a soft sheen."""
    size = 256
    for name, (colour, shine, gloss, finish) in sorted(PAINTS.items()):
        if name.startswith('cowl'):
            write_cowl(out, name, colour, shine, gloss, finish)
            continue
        cloud = noise((size, size), 40, 392 + len(name))
        rgb = np.array(colour, float)[None, None] * (1 + 0.015 * cloud[..., None])
        write_material(out, 'aircraft/%s/' % NAME, name, rgb, np.zeros((size, size)), shine * (1 + 0.03 * cloud), gloss,
                       finish)


# The cowl's panels. Its picture covers COWL_TILE metres each way and is laid flat across each face by the
# face's place (lay_tiles), so a line drawn at a place in it lies at that place on the cowl: the panels' seams
# at these stations along the nose and at this height on its sides (game x and z, metres), with a fastener
# every FASTENER metres along them, as the period photographs show the D.II's and D.III's nose.
COWL_TILE = 2.0
COWL_SEAMS_X, COWL_SEAM_Z, FASTENER = (2.10, 2.62, 3.12), 0.40, 0.11


def write_cowl(out, name, colour, shine, gloss, finish):
    size = 1024
    cloud = noise((size, size), 60, 399)
    row, col = np.mgrid[0:size, 0:size] + 0.5
    x, z = col / size * COWL_TILE, (1 - row / size) * COWL_TILE         # the places, each modulo the tile
    texel = COWL_TILE / size

    def off(place, at):
        d = np.abs(place - at % COWL_TILE)
        return np.minimum(d, COWL_TILE - d)

    seam = np.zeros((size, size))
    dots = np.zeros((size, size))
    for at in COWL_SEAMS_X:
        d = off(x, at)
        seam = np.maximum(seam, np.clip(1.5 - d / texel, 0, 1))
        along = np.abs((z + FASTENER / 2) % FASTENER - FASTENER / 2)
        dots = np.maximum(dots, np.clip(2.5 - np.hypot(off(x, at + 0.018), along) / texel, 0, 1))
    d = off(z, COWL_SEAM_Z)
    seam = np.maximum(seam, np.clip(1.5 - d / texel, 0, 1))
    along = np.abs((x + FASTENER / 2) % FASTENER - FASTENER / 2)
    dots = np.maximum(dots, np.clip(2.5 - np.hypot(off(z, COWL_SEAM_Z - 0.018), along) / texel, 0, 1))
    rgb = np.array(colour, float)[None, None] * ((1 + 0.015 * cloud) * (1 - 0.45 * seam) * (1 + 0.25 * dots))[..., None]
    height = -1.2 * seam + 0.8 * dots
    write_material(out, 'aircraft/%s/' % NAME, name, rgb, height, shine * (1 + 0.03 * cloud) * (1 - 0.5 * seam), gloss,
                   finish)


# ---------------------------------------------------------------------------------------------------
# The gun's jacket

# Its slots: so many about the tube, each pitch long, in rows staggered, and the swatch's texels of one
# column and two rows.
SLOTS, SLOT_PITCH, SWATCH = 8, 0.032, (96, 256)


def wrap_jacket(tris):
    """Texture coordinates for the jacket's faces, wrapped about its tube: u a turn to SLOTS, v a slot pitch
    to half; its end rings lie on a solid part of the swatch."""
    at = [k for k, t in enumerate(tris) if t.material == 'gun_jacket']
    q = points([tris[k] for k in at])
    middle = (q.min(0) + q.max(0)) / 2
    out = {}
    for k in at:
        p = tris[k].p - middle
        g = np.cross(tris[k].p[1] - tris[k].p[0], tris[k].p[2] - tris[k].p[0])
        if abs(g[0]) > 0.7 * np.linalg.norm(g):
            out[k] = np.tile((0.02, 0.02), (3, 1))          # an end ring: solid metal
            continue
        phi = np.arctan2(p[:, 2], p[:, 1])
        if np.ptp(phi) > np.pi:
            phi[phi < 0] += 2 * np.pi
        out[k] = np.stack([phi / (2 * np.pi) * SLOTS, (tris[k].p[:, 0] - q[:, 0].min()) / (2 * SLOT_PITCH)], 1)
    return out


def jacket_swatch():
    """The jacket's swatch (h, w, 4), its normal map and its specular map: gunmetal, in lines of slots along the
    barrel, each slot three times as long as it is wide, a line staggered by half a pitch from the next, as an
    lMG 08's. The steel is a neutral mid grey, far lighter than the barrel behind it and darker about each slot's
    lip, so that the slots read as holes even in the upper wing's shade; a blue in it reads navy there."""
    w, h = SWATCH
    y, x = np.mgrid[0:h, 0:w] + 0.5
    # the slots' centres, the second line's split across the swatch's edges so that it tiles
    far = np.full((h, w), np.inf)
    for cx, cy in ((w / 2, h / 4), (0, 3 * h / 4), (w, 3 * h / 4)):
        dx, dy = np.abs(x - cx) / (0.21 * w), np.abs(y - cy) / (0.19 * h)
        # a slot with round ends: a stadium, not an oval
        far = np.minimum(far, np.hypot(dx, np.maximum(dy - 0.55, 0) / 0.45))
    hole = far < 1.0
    lip = np.clip(1.0 - np.abs(far - 1.2) / 0.2, 0, 1)
    shade = 0.94 + 0.12 * lattice_noise(np.stack([x / w * 3, y / h * 6, x * 0], 1).reshape(-1, 3), 0.5, 415).reshape(h, w)
    rgb = np.array((88, 89, 92), float)[None, None] * shade[..., None] - lip[..., None] * np.array((30, 30, 30), float)
    # a hole's own colour is the barrel's dark: far off, where the engine's smaller copies of the picture average a
    # slot with the steel about it and cut nothing, the slot still reads as a dark hole
    rgb[hole] = (14, 14, 15)
    rgba = np.dstack([np.clip(rgb, 0, 255), np.where(hole, 0, 255)]).astype(np.uint8)
    height = lip * 1.5
    dx = np.roll(height, -1, 1) - np.roll(height, 1, 1)
    dy = np.roll(height, -1, 0) - np.roll(height, 1, 0)
    nrm = np.dstack([-dx / 2, -dy / 2, np.ones_like(height)])
    nrm /= np.linalg.norm(nrm, axis=2, keepdims=True)
    spec = np.dstack([np.full((h, w, 3), 70.0) * shade[..., None], np.full((h, w), 180.0)]).astype(np.uint8)
    return rgba, ((nrm * 0.5 + 0.5) * 255).round().astype(np.uint8), spec

def camouflage(p):
    """The sprayed camouflage of the places p: dark green and rust brown in blotches of about a
    metre, their edges soft over a few centimetres."""
    t = lattice_noise(p, 0.85, 1916) + 0.45 * lattice_noise(p, 0.33, 392) + 0.15 * lattice_noise(p, 0.11, 421)
    k = np.clip((t - 0.80) / 0.06 + 0.5, 0, 1)
    k = k * k * (3 - 2 * k)
    return np.array(GREEN, float) * (1 - k[:, None]) + np.array(BROWN, float) * k[:, None]


def swatch(textures, name, tile, uv):
    img = np.asarray(Image.open(os.path.join(textures, name)).convert('RGB'), float)
    h, w = img.shape[:2]
    x = ((uv[:, 0] / tile) % 1.0 * w).astype(int) % w
    y = ((uv[:, 1] / tile) % 1.0 * h).astype(int) % h
    return img[y, x]


# The ribs' spacing along the span, the surfaces recipe's, and the half-width of a rib's shade.
RIB_SPACING, UNDER_RIB = 0.30, 0.012


def paint(role, p, n, uv, textures):
    """The colour (n, 3) of the texels of a role at places p, facing n, at chart places uv (metres)."""
    finish = ROLE[role][2]
    if isinstance(finish, tuple):
        colour = np.array(finish, float)[None].repeat(len(p), 0) * mottle(p, 0.06)[:, None]
        if role.endswith(' under'):
            # the ribs show through a wing's pale underside as lines of shade (the period photographs): one
            # at each rib of the surfaces recipe, UNDER_RIB metres wide
            off = np.abs((np.abs(p[:, 1]) + RIB_SPACING / 2) % RIB_SPACING - RIB_SPACING / 2)
            colour *= (1 - 0.10 * np.exp(-(off / UNDER_RIB) ** 2))[:, None]
        return colour
    if finish == 'camouflage':
        return camouflage(p) * mottle(p, 0.05)[:, None]
    if finish in ('upper', 'sides'):
        # Camouflaged where it faces up or out, sky blue where it faces down.
        edge = -0.5 if finish == 'upper' else -0.55
        k = np.clip((n[:, 2] - edge) / 0.12 + 0.5, 0, 1)
        out = camouflage(p) * k[:, None] + np.array(SKY, float) * (1 - k[:, None])
        return out * mottle(p, 0.05)[:, None]
    if finish == 'wood':
        # Varnished wood: its streaks along the chart's length, which runs along the part.
        streak = lattice_noise(np.stack([uv[:, 0] * 0.08, uv[:, 1] * 6.0, p[:, 2] * 0], 1), 0.2, 11)
        return np.array(WOOD, float)[None] * (0.88 + 0.24 * streak)[:, None]
    if finish == 'propeller':
        # Laminated walnut and mahogany, in plies along the blade: by each texel's place across the chord, so
        # that the stripes run on unbroken where the blade twists and the charts meet.
        along, across = blade_place(p)
        # seven or so plies across a blade, each 30 mm, close in colour, their edges softened over 2 mm so that
        # they do not step by the texel (the Halberstadt CL.IV's propeller at the Udvar-Hazy Center)
        ply = np.clip(np.sin(np.pi * across / 0.030) * 0.030 / np.pi / 0.002 + 0.5, 0, 1)[:, None]
        streak = lattice_noise(np.stack([along * 0.1, across * 4.0, across * 0], 1), 0.2, 13)[:, None]
        base = np.array((98, 64, 34), float) * (1 - ply) + np.array((110, 73, 39), float) * ply
        return base * (0.9 + 0.2 * streak)
    if finish in SWATCHES:
        name, tile = SWATCHES[finish]
        return swatch(textures, name, tile, uv)
    if finish == 'instrument':
        return np.array((40, 40, 40), float)[None].repeat(len(p), 0)
    fail('no finish %s' % finish)


# ---------------------------------------------------------------------------------------------------

def main():
    ap = argparse.ArgumentParser(description=__doc__.split('\n\n')[0])
    ap.add_argument('fbx')
    ap.add_argument('textures')
    ap.add_argument('out')
    ap.add_argument('--work', default=os.path.join(DATA, 'build', 'aircraft', NAME + '.work'))
    ap.add_argument('--src', default=os.path.join(DATA, 'src', 'aces', 'aircraft', NAME))
    args = ap.parse_args()
    textures = os.path.join(args.textures, 'txt') if os.path.isdir(os.path.join(args.textures, 'txt')) else args.textures

    os.makedirs(args.work, exist_ok=True)
    os.makedirs(args.out, exist_ok=True)
    os.makedirs(args.src, exist_ok=True)
    if not os.path.exists(acjson.aircraft_json(args.out)):
        fail('%s has no aircraft.json to write the parts into' % args.out)

    tris = under_cowl(smooth(centre_wheels(to_game(read_scene(dump(args.fbx, args.work))))))
    print('read %d triangles in %d nodes' % (len(tris), len({t.node for t in tris})))

    # The propeller, about its hub, which its laminations are measured from.
    blades = [k for k, t in enumerate(tris) if t.role in PROPELLER]
    spun = [k for k, t in enumerate(tris) if t.role in SPINNER]
    if not blades:
        fail('the FBX has no propeller')
    bp = points([tris[k] for k in blades])
    hub = np.round((bp.min(0) + bp.max(0)) / 2, 5)
    # the shaft is the middle of the round boss and plate, which acaxes.py holds them to
    sp = points([tris[k] for k in spun])
    hub[1:] = np.round((sp.min(0) + sp.max(0)) / 2, 5)[1:]
    radius = float(np.max(np.linalg.norm(bp[:, 1:] - hub[1:], axis=1)))
    laminations([tris[k] for k in blades], hub)

    # The UVs: each skin's own, the jacket's wrapped about it, and the dials' each a quarter of their picture.
    uv = np.zeros((len(tris), 3, 2))
    layout = {}
    for skin in SKINS:
        idx = [k for k, t in enumerate(tris) if t.material == skin]
        sub = [tris[k] for k in idx]
        u, px, scale, bands = atlas(sub, skin, SKINS[skin], lambda t: ROLE[t.role][1])
        layout[skin] = {c: list(b) for c, b in bands.items()}
        uv[idx] = u
        # the chart places in metres, for what is laid along a part
        uvm = px / scale
        img, used = bake(sub, px, uvm, SKINS[skin]['size'], lambda role, p, n, uv: paint(role, p, n, uv, textures))
        save_jpeg(img, os.path.join(args.src, skin + '.jpg'))
        save_jpeg(img, os.path.join(args.out, skin + '.jpg'))
        print('wrote %s: %dx%d, %.0f%% of it used' % (skin, img.shape[1], img.shape[0], 100 * used.mean()))
    with open(os.path.join(args.src, 'atlas.json'), 'w') as f:
        json.dump(layout, f, indent=1, sort_keys=True)
        f.write('\n')
    for k, wrapped in wrap_jacket(tris).items():
        uv[k] = wrapped
    lay_tiles(tris, uv)
    lay_dials(tris, uv)
    flatten_slivers(tris, uv)

    parts = {name: [tris[k] for k, t in enumerate(tris) if t.node in nodes] for name, nodes in PARTS.items()}
    for name, ts in parts.items():
        if not ts:
            fail('no faces for part %s' % name)
    cfg = hinges(parts)
    lifted = {k for k, t in enumerate(tris) if any(t.node in nodes for nodes in PARTS.values())}
    airframe = [k for k in range(len(tris)) if k not in lifted and k not in blades and k not in spun]

    files = []
    source = os.path.basename(args.fbx)

    def emit(file, ks, origin, what):
        path = os.path.join(args.out, file)
        write_obj(path, NAME, [tris[k] for k in ks], uv[ks], origin, '%s of %s by scripts/aces/aircraft/%s/convert.py%s' % (
            what, source, NAME, ', its hub at the origin' if np.any(origin) else ''))
        files.append((path, origin))

    emit(NAME + '.obj', airframe, np.zeros(3), NAME + ', less its control surfaces')
    for name in PARTS:
        emit(name + '.obj', [k for k in lifted if tris[k].node in PARTS[name]], np.zeros(3), name)
    emit('propeller.obj', blades, hub, 'the propeller')
    emit('propeller-hub.obj', spun, hub, "the propeller's boss, plate and bolts")
    prove(tris, files)

    acjson.write_flat(acjson.aircraft_json(args.out), part_list(cfg))
    for name, driver, pivot, axis, table in cfg:
        print('part %s: pivot %s axis %s' % (name, ' '.join(fmt(x) for x in pivot), ' '.join(fmt(x) for x in axis)))

    # The materials: each skin's (acsurfaces.py and acdetail.py write their maps and values), the
    # jacket's and the dials'.
    for skin in SKINS:
        write_mat(args.out, skin, ['diffusemap aircraft/%s/%s' % (NAME, skin), 'roughness 1',
                                   'specularity 1'])
    write_paints(args.out)
    jacket, relief, shine = jacket_swatch()
    Image.fromarray(jacket).save(os.path.join(args.out, 'gun_jacket.png'), optimize=True)
    Image.fromarray(relief).save(os.path.join(args.out, 'gun_jacket_norm.png'), optimize=True)
    Image.fromarray(shine).save(os.path.join(args.out, 'gun_jacket_spec.png'), optimize=True)
    write_mat(args.out, 'gun_jacket', ['diffusemap aircraft/%s/gun_jacket' % NAME,
                                       'normalmap aircraft/%s/gun_jacket_norm' % NAME, 'roughness 1',
                                       'specularity 2', 'surface "alpha_test"'])
    write_dials(args.out)

    open(os.path.join(args.out, 'model.cfg'), 'w').write(
        '{\n"type" "eye"\n"origin" "%s"\n}\n{\n"type" "internal"\n"face" "dials"\n}\n' % ' '.join(fmt(x) for x in EYE))

    print('propeller hub (game x y z): %s, radius %.3f' % (' '.join(fmt(x) for x in hub), radius))
    print('pilot seat (game x y z), aircraft.json\'s first: { "origin": [%s] }' % ', '.join(fmt(x) for x in SEAT))
    low, high = points(tris).min(axis=0), points(tris).max(axis=0)
    print('bounds (game x y z) min %.3f %.3f %.3f max %.3f %.3f %.3f' % (*low, *high))


if __name__ == '__main__':
    main()
