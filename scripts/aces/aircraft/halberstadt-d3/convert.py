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
import argparse, collections, importlib.util, json, os, re, subprocess, sys
import numpy as np
import xml.etree.ElementTree as ET
from PIL import Image
from scipy import ndimage
from scipy.sparse import coo_matrix
from scipy.sparse.csgraph import connected_components

HERE = os.path.dirname(os.path.abspath(__file__))
SCRIPTS = os.path.dirname(os.path.dirname(HERE))                    # scripts/aces
DATA = os.path.dirname(os.path.dirname(SCRIPTS))                    # this aces-data checkout

spec = importlib.util.spec_from_file_location('acjson', os.path.join(SCRIPTS, 'acjson.py'))
acjson = importlib.util.module_from_spec(spec)
spec.loader.exec_module(acjson)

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
# A piece of a role smaller than this, across its bounds in metres, is one chart.
SMALL = 0.05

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

Tri = collections.namedtuple('Tri', 'node role material p n uv')


def fail(msg):
    sys.exit('convert: ' + msg)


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

def points(tris):
    return np.array([t.p for t in tris]).reshape(-1, 3)


def fmt(x):
    s = '%.4f' % x
    s = s.rstrip('0').rstrip('.')
    return '0' if s in ('-0', '') else s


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


def part_list(cfg):
    """The parts, flattened, as acjson.py has them."""
    num = lambda x: acjson.Number(fmt(x))
    return [{'name': name, 'model': name + '.obj', 'driver': driver, 'pivot': [num(x) for x in pivot],
             'axis': [num(x) for x in axis], 'travel': [[num(d), num(a)] for d, a in table], 'parent': None}
            for name, driver, pivot, axis, table in cfg]


# ---------------------------------------------------------------------------------------------------
# Charts: each skin's UVs

# The six axes a face may face most, and the texture's two axes on the plane across each, (a, b) with
# a x b along the axis, so that no chart is mirrored.
AXES = np.array([[1, 0, 0], [-1, 0, 0], [0, 1, 0], [0, -1, 0], [0, 0, 1], [0, 0, -1]], float)
BASES = {0: ((0, 1, 0), (0, 0, 1)), 1: ((0, -1, 0), (0, 0, 1)), 2: ((-1, 0, 0), (0, 0, 1)),
         3: ((1, 0, 0), (0, 0, 1)), 4: ((1, 0, 0), (0, 1, 0)), 5: ((1, 0, 0), (0, -1, 0))}


def face_normals(P):
    n = np.cross(P[:, 1] - P[:, 0], P[:, 2] - P[:, 0])
    return n / np.maximum(np.linalg.norm(n, axis=1, keepdims=True), 1e-15)


def components(P, groups):
    """A label for each face: faces of a group joined through a shared corner share one."""
    nf = len(P)
    keys, inv = np.unique(np.round(P.reshape(-1, 3), 5), axis=0, return_inverse=True)
    inv = inv.reshape(-1)
    # Corners are told apart by their group too, so that faces of two groups never join.
    gk = groups.repeat(3) * (len(keys) + 1) + inv
    _, vid = np.unique(gk, return_inverse=True)
    rows = np.repeat(np.arange(nf), 3)
    graph = coo_matrix((np.ones(3 * nf), (rows, nf + vid)), shape=(nf + vid.max() + 1,) * 2)
    return connected_components(graph, directed=False)[1][:nf]


def raster_count(uv, scale):
    """How many of the triangles cover each texel of a grid at `scale` texels a metre: to find a
    chart that overlaps itself."""
    lo = uv.reshape(-1, 2).min(0)
    t = (uv - lo) * scale
    w, h = int(np.ceil(t[..., 0].max())) + 1, int(np.ceil(t[..., 1].max())) + 1
    if w * h > 4e6:
        return None
    count = np.zeros((h, w), np.int16)
    for tri in t:
        xs, ys, _ = barycentric_cover(tri, w, h)
        count[ys, xs] += 1
    return count


def barycentric_cover(t, w, h):
    """The texels (x, y) of a w by h grid whose centres the triangle t (3, 2), in texels, covers, and
    their barycentric weights."""
    x0, y0 = np.floor(t.min(0)).astype(int)
    x1, y1 = np.ceil(t.max(0)).astype(int)
    x0, y0, x1, y1 = max(x0, 0), max(y0, 0), min(x1, w - 1), min(y1, h - 1)
    if x1 < x0 or y1 < y0:
        return np.zeros(0, int), np.zeros(0, int), np.zeros((0, 3))
    xs, ys = np.meshgrid(np.arange(x0, x1 + 1), np.arange(y0, y1 + 1))
    px, py = xs.ravel() + 0.5, ys.ravel() + 0.5
    (ax, ay), (bx, by), (cx, cy) = t
    d = (by - cy) * (ax - cx) + (cx - bx) * (ay - cy)
    if abs(d) < 1e-12:
        return np.zeros(0, int), np.zeros(0, int), np.zeros((0, 3))
    l0 = ((by - cy) * (px - cx) + (cx - bx) * (py - cy)) / d
    l1 = ((cy - ay) * (px - cx) + (ax - cx) * (py - cy)) / d
    l2 = 1 - l0 - l1
    eps = -1e-6
    k = (l0 >= eps) & (l1 >= eps) & (l2 >= eps)
    return xs.ravel()[k], ys.ravel()[k], np.stack([l0[k], l1[k], l2[k]], 1)


class Chart:
    def __init__(self, faces, uv):
        self.faces = faces          # indices into the skin's triangles
        self.uv = uv                # (k, 3, 2) in metres, turned along its longest extent
        lo, hi = uv.reshape(-1, 2).min(0), uv.reshape(-1, 2).max(0)
        self.lo, self.extent = lo, hi - lo


def make_charts(P, groups):
    """The charts of a set of triangles, P (k, 3, 3) in metres: by group (its role and node), by the
    axis each face faces most, and by the faces joined through shared corners. A piece smaller than
    SMALL is one chart, along the axis it shows most of itself to, as a bolt or a spark plug is: what
    overlaps in it is too small to tell apart."""
    n = face_normals(P)
    area = np.linalg.norm(np.cross(P[:, 1] - P[:, 0], P[:, 2] - P[:, 0]), axis=1) / 2
    axis = np.argmax(n @ AXES.T, axis=1)
    piece = components(P, groups)
    small = np.zeros(len(P), bool)
    charts = []
    for lab in np.unique(piece):
        faces = np.nonzero(piece == lab)[0]
        q = P[faces].reshape(-1, 3)
        if np.linalg.norm(np.ptp(q, 0)) < SMALL:
            shown = np.abs(n[faces] * area[faces, None]).sum(0)
            ax = int(np.argmax(shown)) * 2
            charts.append(Chart(faces, turned(project(P, faces, ax))))
            small[faces] = True
    label = components(P, groups * 6 + axis)
    for lab in np.unique(label[~small]):
        faces = np.nonzero((label == lab) & ~small)[0]
        charts.extend(chart_of(P, faces, int(axis[faces[0]])))
    return charts


def project(P, faces, ax):
    a, b = (np.array(v, float) for v in BASES[ax])
    q = P[faces]
    return np.stack([q @ a, q @ b], axis=-1)


def turned(uv):
    """The chart turned, not mirrored, so that its longest extent runs along u."""
    pts = uv.reshape(-1, 2)
    c = pts - pts.mean(0)
    if len(pts) >= 3 and np.ptp(c, 0).max() > 1e-6:
        _, _, vt = np.linalg.svd(c, full_matrices=False)
        d = vt[0]
        rot = np.array([[d[0], d[1]], [-d[1], d[0]]])
        uv = (uv - pts.mean(0)) @ rot.T
    return uv


def chart_of(P, faces, ax):
    """The chart of the faces; or, where it overlaps itself, as a skin and the lining beneath it do, the
    charts of its layers: cut at the widest gap in the depth of its faces along the axis (or at their
    middle, where none is wide), each side's joined faces charted again."""
    uv = turned(project(P, faces, ax))
    count = raster_count(uv, 400.0)
    if len(faces) == 1 or count is None or (count > 1).sum() <= max(2, 0.002 * (count > 0).sum()):
        return [Chart(faces, uv)]
    depth = P[faces].mean(1) @ AXES[ax]
    order = np.argsort(depth, kind='stable')
    gaps = np.diff(depth[order])
    k = int(np.argmax(gaps)) + 1 if gaps.max() > 0.005 else len(faces) // 2
    out = []
    for side in (order[:k], order[k:]):
        sub = faces[side]
        label = components(P[sub], np.zeros(len(sub), int))
        for lab in np.unique(label):
            out.extend(chart_of(P, sub[label == lab], ax))
    return out


def pack(charts, scale, width, margin):
    """Packs the charts at `scale` texels a metre into a band `width` wide, on shelves, each chart on the
    first shelf that has room for it, the tallest first: returns each chart's (x, y, turned), y from
    the band's top, and the band's height, or (None, None) if a chart is too long for it even turned."""
    sizes = [(int(np.ceil(c.extent[0] * scale)) + 1 + 2 * margin, int(np.ceil(c.extent[1] * scale)) + 1 + 2 * margin)
             for c in charts]
    order = sorted(range(len(charts)), key=lambda i: (-(sizes[i][0] if sizes[i][0] > width else sizes[i][1]),
                                                      -sizes[i][0]))
    shelves = []                    # [top, height, used width]
    height = 0
    out = [None] * len(charts)
    for i in order:
        w, h = sizes[i]
        turn = w > width
        if turn:
            w, h = h, w
            if w > width:
                return None, None
        for shelf in shelves:
            if shelf[1] >= h and shelf[2] + w <= width:
                out[i] = (shelf[2], shelf[0], turn)
                shelf[2] += w
                break
        else:
            shelves.append([height, h, w])
            out[i] = (0, height, turn)
            height += h
    return out, height


def atlas(tris, skin):
    """Gives a skin's triangles UVs of their own, at one scale for the skin, each class's charts in a
    band of rows of its own: returns (UV (k, 3, 2) in OBJ's convention, the pixel coordinates (k, 3, 2),
    the scale, in texels a metre, and each class's band as (x0, y0, x1, y1))."""
    spec = SKINS[skin]
    W, H = spec['size']
    m = spec['margin']
    P = np.array([t.p for t in tris])
    cls = np.array([ROLE[t.role][1] for t in tris])
    keys = sorted({(t.role, t.node) for t in tris})
    gid = {k: i for i, k in enumerate(keys)}
    groups = np.array([gid[(t.role, t.node)] for t in tris])
    classes = spec['classes']
    if set(cls) != set(classes):
        fail("%s: its faces' classes are %s, its bands %s" % (skin, sorted(set(cls)), classes))
    if spec.get('point'):
        px = np.full((len(tris), 3, 2), (W / 2.0, H / 2.0))
        print('%s: %d faces at its middle' % (skin, len(tris)))
        return np.stack([px[..., 0] / W, 1.0 - px[..., 1] / H], -1), px, 1.0, {classes[0]: (0, 0, W, H)}
    idx = {c: np.nonzero(cls == c)[0] for c in classes}
    charts = {c: make_charts(P[idx[c]], groups[idx[c]]) for c in classes}
    area = sum(ch.extent[0] * ch.extent[1] for c in classes for ch in charts[c])

    def layout(s):
        out, top = {}, 0
        for c in classes:
            placed, height = pack(charts[c], s, W, m)
            if placed is None:
                return None
            height = int(np.ceil(height / 8.0) * 8)
            out[c] = (placed, top, height)
            top += height
        return out if top <= H else None

    lo, hi, best = 1.0, np.sqrt(W * H / max(area, 1e-9)), None
    for _ in range(32):
        s = (lo + hi) / 2
        placed = layout(s)
        if placed is None:
            hi = s
        else:
            lo, best = s, (s, placed)
    if best is None:
        fail('%s: its charts do not fit' % skin)
    s, placed = best
    px = np.zeros((len(tris), 3, 2))
    bands = {}
    for n, c in enumerate(classes):
        where, top, height = placed[c]
        bottom = H if n == len(classes) - 1 else top + height
        bands[c] = (0, top, W, bottom)
        for ch, (x, y, turn) in zip(charts[c], where):
            uv = ch.uv
            if turn:
                uv = np.stack([uv[..., 1], -uv[..., 0]], -1)
            lo2 = uv.reshape(-1, 2).min(0)
            ext = uv.reshape(-1, 2).max(0) - lo2
            u = x + m + 0.5 + (uv[..., 0] - lo2[0]) * s
            v = top + y + m + 0.5 + (lo2[1] + ext[1] - uv[..., 1]) * s
            px[idx[c][ch.faces]] = np.stack([u, v], -1)
        print('%s: %s, %d faces in %d charts, rows %d-%d' % (skin, c, len(idx[c]), len(charts[c]), top, bottom))
    print('%s: %.0f texels a metre' % (skin, s))
    uv = np.stack([px[..., 0] / W, 1.0 - px[..., 1] / H], -1)
    return uv, px, s, bands


# ---------------------------------------------------------------------------------------------------
# Paint

def lattice_noise(p, cell, seed):
    """Smooth value noise of the places p (n, 3), on a lattice `cell` metres apart."""
    rng = np.random.RandomState(seed)
    table = rng.rand(32, 32, 32)
    q = p / cell + 100.0
    i = np.floor(q).astype(int)
    f = q - i
    f = f * f * (3 - 2 * f)
    out = np.zeros(len(p))
    for dx in (0, 1):
        for dy in (0, 1):
            for dz in (0, 1):
                w = (f[:, 0] if dx else 1 - f[:, 0]) * (f[:, 1] if dy else 1 - f[:, 1]) * (f[:, 2] if dz else 1 - f[:, 2])
                out += w * table[(i[:, 0] + dx) % 32, (i[:, 1] + dy) % 32, (i[:, 2] + dz) % 32]
    return out


def camouflage(p):
    """The sprayed camouflage of the places p: dark green and rust brown in blotches of about a
    metre, their edges soft over a few centimetres."""
    t = lattice_noise(p, 0.85, 1916) + 0.45 * lattice_noise(p, 0.33, 392) + 0.15 * lattice_noise(p, 0.11, 421)
    k = np.clip((t - 0.80) / 0.06 + 0.5, 0, 1)
    k = k * k * (3 - 2 * k)
    return np.array(GREEN, float) * (1 - k[:, None]) + np.array(BROWN, float) * k[:, None]


def mottle(p, amount, cell=0.05, seed=7):
    """A faint unevenness of the paint, so that no colour is flat."""
    return 1.0 + amount * (lattice_noise(p, cell, seed) - 0.5)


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


def bake(tris, px, uvm, skin, textures):
    """Each texel of the skin painted for the place, facing and role of the face that covers it, and
    the texels no face covers given the colour of the nearest that one does."""
    W, H = SKINS[skin]['size']
    out = np.zeros((H, W, 3), np.float32)
    used = np.zeros((H, W), bool)
    by_role = collections.defaultdict(lambda: [[], [], [], [], []])
    for k, t in enumerate(tris):
        xs, ys, bary = barycentric_cover(px[k], W, H)
        if not len(xs):
            # a sliver no texel centre falls in: its nearest texel
            c = px[k].mean(0)
            xs, ys = np.array([min(int(c[0]), W - 1)]), np.array([min(int(c[1]), H - 1)])
            bary = np.array([[1 / 3, 1 / 3, 1 / 3]])
        nrm = t.n
        geo = face_normals(t.p[None])[0]
        if (nrm @ geo).mean() < 0:
            nrm = -nrm
        acc = by_role[t.role]
        acc[0].append(xs)
        acc[1].append(ys)
        acc[2].append(bary @ t.p)
        acc[3].append(bary @ nrm)
        acc[4].append(bary @ uvm[k])
    for role, (xs, ys, p, n, uv) in by_role.items():
        xs, ys = np.concatenate(xs), np.concatenate(ys)
        n = np.concatenate(n)
        n /= np.maximum(np.linalg.norm(n, axis=1, keepdims=True), 1e-9)
        out[ys, xs] = paint(role, np.concatenate(p), n, np.concatenate(uv), textures)
        used[ys, xs] = True
    _, (iy, ix) = ndimage.distance_transform_edt(~used, return_indices=True)
    out = out[iy, ix]
    return np.clip(out, 0, 255).astype(np.uint8), used


# ---------------------------------------------------------------------------------------------------
# OBJ

def write_obj(path, tris, uv, origin, comment):
    """Writes tris as ac2obj.py does, each material's faces under one usemtl: `v X Z Y`, faces reversed
    to stay counter-clockwise in the file's own mirrored coordinates, with the origin subtracted."""
    v, vt, vn, faces = {}, {}, {}, []
    by_material = collections.defaultdict(list)
    for k, t in enumerate(tris):
        by_material[t.material].append(k)
    for material in sorted(by_material):
        faces.append('usemtl aircraft/%s/%s' % (NAME, material))
        for k in by_material[material]:
            t = tris[k]
            corner = []
            for c in (0, 2, 1):
                p, n = t.p[c] - origin, t.n[c]
                a = v.setdefault('%.5f %.5f %.5f' % (p[0], p[2], p[1]), len(v) + 1)
                b = vt.setdefault('%.6f %.6f' % tuple(uv[k][c]), len(vt) + 1)
                d = vn.setdefault('%.5f %.5f %.5f' % (n[0], n[2], n[1]), len(vn) + 1)
                corner.append('%d/%d/%d' % (a, b, d))
            faces.append('f ' + ' '.join(corner))
    text = ['# ' + comment] + ['v ' + k for k in v] + ['vt ' + k for k in vt] + ['vn ' + k for k in vn] + faces
    open(path, 'w').write('\n'.join(s.replace('-0.00000', '0.00000') for s in text) + '\n')
    print('wrote %s: %d triangles (%s)' % (os.path.basename(path), len(tris), ', '.join(
        '%s %d' % (m, len(k)) for m, k in sorted(by_material.items()))))


def read_obj(path, origin=(0, 0, 0)):
    """An OBJ's triangles as (material, P (3, 3), N (3, 3)) in the game's frame, moved by origin."""
    v, vn, tris, material = [], [], [], None
    for line in open(path):
        key, _, rest = line.rstrip('\n').partition(' ')
        if key == 'v':
            x, z, y = (float(a) for a in rest.split())
            v.append(np.array([x, y, z]) + origin)
        elif key == 'vn':
            x, z, y = (float(a) for a in rest.split())
            vn.append(np.array([x, y, z]))
        elif key == 'usemtl':
            material = rest.split('/')[-1]
        elif key == 'f':
            c = [tuple(int(i) - 1 for i in s.split('/')) for s in rest.split()]
            c = [c[0], c[2], c[1]]
            tris.append((material, np.array([v[a] for a, _, _ in c]), np.array([vn[n] for _, _, n in c])))
    return tris


def tri_key(material, p, n):
    """A triangle's identity: its material and its corners, in any order, to 1e-4."""
    return (material, tuple(sorted(tuple(np.round(np.concatenate([p[k], n[k]]) * 1e4).astype(int)) for k in range(3))))


def prove(everything, files):
    """Fails unless the files, read back, hold exactly the triangles of everything, each material's
    and corner's, to 1e-4 (a propeller's, moved back by its hub, to within a rounding of the file's)."""
    want = collections.Counter(tri_key(t.material, t.p, t.n) for t in everything)
    have = collections.Counter()
    for path, origin in files:
        have.update(tri_key(m, p, n) for m, p, n in read_obj(path, origin))
    missing, extra = want - have, have - want
    if missing or extra:
        loose = []
        for k in list(missing.elements()):
            hit = next((e for e in extra.elements() if k[0] == e[0] and all(
                any(max(abs(x - y) for x, y in zip(p, q)) <= 2 for q in e[1]) for p in k[1])), None)
            if hit is None:
                loose.append(k)
            else:
                extra[hit] -= 1
                if extra[hit] <= 0:
                    del extra[hit]
        if loose or +extra:
            fail('the files do not hold what was converted: %d triangles missing, %d extra' % (
                len(loose), sum((+extra).values())))
    print('proved: %d files hold all %d triangles converted, corner for corner and material for material, '
          'none twice' % (len(files), len(everything)))


# ---------------------------------------------------------------------------------------------------
# Materials

def write_mat(out, name, body):
    open(os.path.join(out, name + '.mat'), 'w').write('{\n%s}\n' % ''.join('\t%s\n' % line for line in body))


def save_jpeg(img, path):
    Image.fromarray(img).save(path, quality=95, subsampling=0, optimize=True)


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
        u, px, scale, bands = atlas(sub, skin)
        layout[skin] = {c: list(b) for c, b in bands.items()}
        uv[idx] = u
        # the chart places in metres, for what is laid along a part
        uvm = px / scale
        img, used = bake(sub, px, uvm, skin, textures)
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
        write_obj(path, [tris[k] for k in ks], uv[ks], origin, '%s of %s by scripts/aces/aircraft/%s/convert.py%s' % (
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
                                  'specularity 6.0', 'surface "blend_100"'])

    open(os.path.join(args.out, 'model.cfg'), 'w').write(
        '{\n"type" "eye"\n"origin" "%s"\n}\n{\n"type" "internal"\n"face" "glass"\n}\n' % ' '.join(fmt(x) for x in EYE))

    print('propeller hub (game x y z): %s, radius %.3f' % (' '.join(fmt(x) for x in hub), radius))
    print('pilot seat (game x y z), aircraft.json\'s first: { "origin": [%s] }' % ', '.join(fmt(x) for x in SEAT))
    low, high = points(tris).min(axis=0), points(tris).max(axis=0)
    print('bounds (game x y z) min %.3f %.3f %.3f max %.3f %.3f %.3f' % (*low, *high))


if __name__ == '__main__':
    main()
