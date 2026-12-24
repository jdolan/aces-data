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
centimetres, y up, nose toward +z, with +x the left wing, as the D.VII's is. Nothing is decimated,
merged or left out: every triangle is written, and every file is read back and proved to hold, with
the others, each triangle converted, corner for corner.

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
as PAINT says for its place, its facing and its role. The gun's perforated jacket keeps its own UVs,
which are sound, and its diamond-mesh texture, alpha-tested; the instruments' glass is a blended pane.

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
import acjson
from acatlas import (Tri, atlas, bake, face_normals, fail, fmt, lattice_noise, mottle, part_list, points, prove,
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
    (r'^\[Color_003\]\.02[67]$', 'radiator'),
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
GREEN = (66, 76, 48)            # the camouflage's dark green
BROWN = (110, 74, 48)           # and its rust brown
SKY = (178, 196, 206)           # the undersides' pale sky blue
WHITE = (230, 228, 220)         # the crosses' fields
BLACK = (24, 24, 24)
WOOD = (150, 98, 54)            # varnished ash and spruce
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
    'cowl': ('fuselage', 'metal', ALUMINIUM),
    'nose': ('fuselage', 'metal', (160, 160, 156)),
    'wire': ('wires', 'fittings', (62, 64, 66)),
    'strut': ('fuselage', 'strut', 'wood'),
    'strut band': ('fuselage', 'fittings', (196, 196, 190)),
    'strut end': ('fuselage', 'fittings', BARE),
    'cabane': ('fuselage', 'fittings', STEEL),
    'undercarriage': ('fuselage', 'fittings', STEEL),
    'axle': ('fuselage', 'fittings', (70, 70, 70)),
    'hub cap': ('fuselage', 'fittings', (70, 70, 70)),
    'tail strut': ('fuselage', 'fittings', STEEL),
    'fitting': ('fuselage', 'fittings', BARE),
    'wheel cover': ('fuselage', 'fabric', (192, 178, 142)),
    'tyre': ('fuselage', 'tyre', (54, 54, 52)),
    'skid': ('fuselage', 'strut', 'wood'),
    'horn': ('fuselage', 'fittings', BARE),
    'radiator core': ('fuselage', 'metal', 'radiator'),
    'radiator': ('fuselage', 'metal', (150, 138, 112)),
    'blade': ('propeller', 'prop', 'propeller'),
    'boss': ('propeller', 'prop', 'propeller'),
    'hub plate': ('propeller', 'fittings', ALUMINIUM),
    'bolt': ('propeller', 'fittings', BARE),
    'cylinder': ('engine', 'fins', (50, 50, 52)),
    'crankcase': ('engine', 'alloy', (150, 148, 142)),
    'intake': ('engine', 'alloy', (172, 172, 166)),
    'valve gear': ('engine', 'fittings', (150, 150, 148)),
    'spring': ('engine', 'fittings', 'spring'),
    'plug': ('engine', 'fittings', (44, 44, 44)),
    'magneto': ('engine', 'fittings', (40, 40, 42)),
    'engine': ('engine', 'fittings', (88, 90, 90)),
    'coolant pipe': ('engine', 'brass', (150, 118, 76)),
    'exhaust': ('engine', 'pipe', (92, 80, 70)),
    'gun': ('engine', 'gunmetal', (46, 48, 52)),
    'pump': ('engine', 'fittings', (150, 150, 146)),
    'rim': ('engine', 'interior', (60, 44, 34)),
    'seat': ('engine', 'interior', 'wood'),
    'instrument': ('engine', 'fittings', 'instrument'),
    'dial': ('engine', 'gauge', (232, 228, 214)),
    'gun jacket': ('gun_jacket', None, None),
    'glass': ('glass', None, None),
}

# Each skin's atlas: its size, its margin about each chart, in texels, and its classes, each of whose
# charts are packed into a band of rows of their own, in this order, at one scale for the skin. The
# bands are written to the clean skins' atlas.json, by which the surfaces recipe classes them.
SKINS = {
    'wings': dict(size=(2048, 2048), margin=6, classes=['ribbed']),
    'fuselage': dict(size=(2048, 2048), margin=4, classes=['fabric', 'ribbed', 'metal', 'strut', 'fittings', 'tyre']),
    'engine': dict(size=(2048, 2048), margin=3, classes=['fins', 'alloy', 'fittings', 'brass', 'gunmetal', 'pipe',
                                                          'interior', 'gauge']),
    'propeller': dict(size=(1024, 1024), margin=6, classes=['prop', 'fittings']),
    # The wires, a few millimetres across and metres long, all sample the middle of a texture of one
    # colour, as acdetail.py's plain skins are.
    'wires': dict(size=(16, 16), margin=0, classes=['fittings'], point=True),
}

# The instruments' glass: a pane of one colour, blended, as fbx2obj.py writes it.
GLASS_COLOUR, GLASS_ALPHA = (220, 235, 240), 0.3
# The gun's jacket: SketchUp's diamond mesh, whose UVs are sound, alpha-tested.
JACKET = 'Diffuse Texture.006.png'
# SketchUp's swatches that are laid by place, at a tile of the given metres.
SWATCHES = {'radiator': ('Diffuse Texture.010.jpg', 0.08), 'spring': ('Diffuse Texture.008.jpg', 0.025)}

# Where the pilot sits (aircraft.json's first seat) and the eye, which is 0.41 m aft of the seat and
# 0.865 m above it, as the other aircraft's are. The seat is raised, as the D.II's and D.III's were, so
# that the pilot's head stands in the cut-out of the upper wing's centre section, his eyes about level
# with the wing, and he sits on the seat's pan.
EYE = (1.14, 0.0, 1.06)
SEAT = (EYE[0] + 0.41, EYE[1], EYE[2] - 0.865)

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
    missing = set(INSIDE_OUT) - {name for name, _, _, _ in nodes}
    if missing:
        fail('no nodes %s to turn outward' % sorted(missing))
    turned_faces = 0
    for name, p, n, uv in nodes:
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
        for k in range(len(q)):
            r = role
            if role in ('fuselage', 'decking') and q[k][:, 0].mean() > COWL_X:
                r = 'cowl'
            tris.append(Tri(name, r, ROLE[r][0], q[k], m[k], uv[k]))
    print('turned outward %d nodes, and %d faces wound against their neighbours' % (len(INSIDE_OUT), turned_faces))
    return tris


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


def paint(role, p, n, uv, textures):
    """The colour (n, 3) of the texels of a role at places p, facing n, at chart places uv (metres)."""
    finish = ROLE[role][2]
    if isinstance(finish, tuple):
        return np.array(finish, float)[None].repeat(len(p), 0) * mottle(p, 0.06)[:, None]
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
        # Laminated walnut and mahogany, in plies along the blade.
        ply = (np.floor(uv[:, 1] / 0.012) % 2)[:, None]
        streak = lattice_noise(np.stack([uv[:, 0] * 0.1, uv[:, 1] * 4.0, p[:, 2] * 0], 1), 0.2, 13)[:, None]
        base = np.array((112, 66, 36), float) * (1 - ply) + np.array((138, 86, 46), float) * ply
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

    tris = to_game(read_scene(dump(args.fbx, args.work)))
    print('read %d triangles in %d nodes' % (len(tris), len({t.node for t in tris})))

    # The UVs: each skin's own, the jacket's as SketchUp laid them, and the glass's none to speak of.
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
    for k, t in enumerate(tris):
        if t.material == 'gun_jacket':
            uv[k] = t.uv

    # The propeller and what turns with it, about its hub.
    blades = [k for k, t in enumerate(tris) if t.role in PROPELLER]
    spun = [k for k, t in enumerate(tris) if t.role in SPINNER]
    if not blades:
        fail('the FBX has no propeller')
    bp = points([tris[k] for k in blades])
    hub = np.round((bp.min(0) + bp.max(0)) / 2, 5)
    hub[1] = 0.0
    radius = float(np.max(np.linalg.norm(bp[:, 1:] - hub[1:], axis=1)))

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
    # jacket's and the glass's.
    for skin in SKINS:
        write_mat(args.out, skin, ['diffusemap aircraft/%s/%s' % (NAME, skin), 'roughness 1', 'hardness 1',
                                   'specularity 1'])
    jacket = np.asarray(Image.open(os.path.join(textures, JACKET)).convert('RGBA'))
    Image.fromarray(jacket).save(os.path.join(args.out, 'gun_jacket.png'), optimize=True)
    write_mat(args.out, 'gun_jacket', ['diffusemap aircraft/%s/gun_jacket' % NAME, 'hardness 1.5', 'specularity 2',
                                       'surface "alpha_test"'])
    Image.new('RGBA', (16, 16), GLASS_COLOUR + (round(GLASS_ALPHA * 255),)).save(os.path.join(args.out, 'glass.png'))
    write_mat(args.out, 'glass', ['diffusemap aircraft/%s/glass' % NAME, 'roughness 0', 'hardness 3.0',
                                  'specularity 6.0', 'surface "blend_100"', '{', '\tenvmap sky', '}'])

    open(os.path.join(args.out, 'model.cfg'), 'w').write(
        '{\n"type" "eye"\n"origin" "%s"\n}\n{\n"type" "internal"\n"face" "glass"\n}\n' % ' '.join(fmt(x) for x in EYE))

    print('propeller hub (game x y z): %s, radius %.3f' % (' '.join(fmt(x) for x in hub), radius))
    print('pilot seat (game x y z), aircraft.json\'s first: { "origin": [%s] }' % ', '.join(fmt(x) for x in SEAT))
    low, high = points(tris).min(axis=0), points(tris).max(axis=0)
    print('bounds (game x y z) min %.3f %.3f %.3f max %.3f %.3f %.3f' % (*low, *high))


if __name__ == '__main__':
    main()
