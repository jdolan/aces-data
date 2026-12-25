"""
Converts the Nieuport 28, a 3ds Max FBX with colour and specular maps, to the files aces expects of an
aircraft: the airframe as nieuport-28.obj, the propeller as propeller.obj and the Gnome rotary that
turns with it as propeller-hub.obj, the control surfaces as parts of their own with their parts in
aircraft.json, a .mat with its textures for each material, and a model.cfg. It borrows fbx2obj.py's
reader and writer, which it points at this aircraft (NAME and MATERIALS), and keeps their OBJ
conventions, which are ac2obj.py's; it proves what it writes by its text (prove()).

The FBX is in centimetres, y up, nose toward -z, and its +x is the right wing, so the game's x (toward
the nose), y (toward the left wing) and z (up) are -z, -x and y: a rotation, not a mirror, and a
triangle's winding is kept. The origin is the centre of the bounds of everything converted, the
propeller included, as ac2obj.py has it. Nothing is decimated, merged, moved or left out but the
scene's backdrop (Background, 700 triangles, a studio sweep under the aircraft, 200 m across) and
its five meshes of lines (89 lines, in Fusulage, Fuselage_Inside, Motor, Gear and Elevator), which
have no area to draw, and which assimp's triangulated dump leaves out; the cameras, the lights and the
bones that swing the rudder's cables are not meshes.

The model's own pivots are kept. Its ailerons, elevator, rudder and propeller are nodes of their
own, each with its pivot where it turns, so each part's pivot is its node's: the ailerons
(on the lower wing alone, as the Nieuport 28's were) turn about the line of their pivot's own x axis,
the elevator about y and the rudder about z, through theirs, and the propeller and the rotary spin
about x through the propeller's. The horns that turn with the elevator and the rudder, which the FBX
nests in them (Elevator_hook, Rudder_hooks), go with them; the rudder's cables (Rudder_control_L and
_R, which the FBX swings by bones) stay in the airframe, as acparts.py leaves cables. The directions are
acparts.py's: stick aft raises the elevator's trailing edge, stick right raises the right aileron's
and lowers the left's, and the right pedal swings the rudder's trailing edge to the right.

The materials. The FBX's V-Ray materials name only their bump maps, which are the specular maps, so
each material's maps are named here, from the textures folder (N28_C1, the 94th Aero Squadron's
livery): the colour map is the diffusemap, the specular map the specularmap, and the normalmap is
made from the specular map as the author's bump: its relief less a 4-texel blur of itself, so that the
fine detail (rivets, seams, grain, scratches) stands and the broad tone does not, confined to the
texels that the material's faces use, as acmaterials.py confines its own. The Vickers guns have only a
specular map, Vickers_Spec, a grey map of the guns' steel, so their diffusemap is that map darkened
to blued steel (VICKERS_DARKEN), as is the steel of the ammunition chutes from Ammo_Delivery_Spec;
their copper is Ammo_Delivery_Diff. The wooden grips (Wood_p) take TUTASH.JPG, the "varnished wood
(diffuse)" that the FBX embeds and that assimp does not tie to the material, repeated as their texture
coordinates, which run from -129 to -117, repeat it; it has no specular or bump map. Maps above --size
are resized to it, by Lanczos.

The glass. The windscreen (Frontal_glass, Glas2) takes its colour and its alpha from the fuselage's
colour map, whose texels under it are a grimy pane, about half opaque: those texels are cropped
into a texture of its own, screen_glass, and its texture coordinates are moved onto the crop, as
xp2obj.py does the Pfalz's. The instruments' glasses (Cockpit_Glass, Glas) are the FBX's opacity, 10
per cent, of a pale pane. Both are blended (surface "blend_100") with a glint, as ac2obj.py writes glass.

The pilot is the shared pilot model, target/aces/players/pilot, whose origin is its seat. SEAT is
where it sits, on the seat's cushion, which is printed, for the first of the "seats" of aircraft.json:
nothing of the pilot is written. EYE, model.cfg's eye, is the pilot model's eyes, there.

The parts are written afresh, as acparts.py writes them, into the "parts" of OUT/aircraft.json, and
nothing else in it is touched (acjson.py): the wheels and the wings and tail, which acwheels.py and
acbreak.py lift, are in the airframe again, so run those after it (convert.sh does).

Usage: python3 -I scripts/aces/aircraft/nieuport-28/convert.py FBX TEXTURES OUT [options]
  FBX        Nieuport_28_FBX2017.FBX
  TEXTURES   the download's tex folder
  OUT        target/aces/models/aircraft/nieuport-28
  --work DIR      a scratch directory for assimp's XML
  --size N        the largest texture, in pixels (default 2048)
Needs assimp, numpy, scipy and Pillow.
"""
import argparse, collections, importlib.util, os, sys
import numpy as np
import xml.etree.ElementTree as ET
from PIL import Image, ImageDraw
from scipy import ndimage

HERE = os.path.dirname(os.path.abspath(__file__))
ACES = os.path.dirname(os.path.dirname(HERE))


def module(name):
    spec = importlib.util.spec_from_file_location(name, os.path.join(ACES, name + '.py'))
    m = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m)
    return m


fbx = module('fbx2obj')
acjson = fbx.acjson
acaxes = module('acaxes')

NAME = 'nieuport-28'
CENTIMETRES = 0.01
Image.MAX_IMAGE_PIXELS = None

# The game's axes from the FBX's: x = -z, y = -x, z = y.
AXES = np.array([[0, 0, -1], [-1, 0, 0], [0, 1, 0]], float)

# The FBX's materials, and ours: each of ours is a texture set, with its colour map, its specular map
# and its bump map, in TEXTURES. VICKERS_DARKEN of a specular map is a diffusemap of steel.
MATERIALS = {
    'Fusulage': 'fuselage', 'Fusulage_metal': 'fuselage',
    'Wings-Motor': 'wings', 'Engine': 'wings',
    'Front-gear': 'gear',
    'Cockpit': 'cockpit', 'Cockpit_Metall': 'cockpit',
    'Steel_MG': 'vickers',
    'Copper': 'ammo', 'Steel_01': 'chute',
    'Wood_p': 'wood',
    'Glas2': 'screen_glass',
    'Glas': 'glass',
}
TEXTURES = {
    'fuselage': ('Fuselage_Color.png', 'Fuselage_Specular.png', 'Fuselage_Specular.png'),
    'wings': ('Wings-Motor_Color.png', 'Wings-Motor_Specular.png', 'Wings-Motor_Specular.png'),
    'gear': ('Front_Gear_Color.png', 'Front_Gear_Specular.png', 'Front_Gear_Specular.png'),
    'cockpit': ('Cockpit_Color.png', 'Cockpit_Specular.png', 'Cockpit_Specular.png'),
    'vickers': (None, 'Vickers_Spec.jpg', 'Vickers_Spec.jpg'),
    'ammo': ('Ammo_Delivery_Diff.jpg', 'Ammo_Delivery_Spec.jpg', 'Ammo_Delivery_Bump.jpg'),
    'chute': (None, 'Ammo_Delivery_Spec.jpg', 'Ammo_Delivery_Bump.jpg'),
}
VICKERS_DARKEN = 0.55
WOOD = 'TUTASH.JPG'                     # Wood_p's varnished wood, which tiles
BUMP_BLUR, BUMP_STRENGTH = 4.0, 6.0     # the relief's high-pass, in texels, and its slope per unit
SCREEN = 'Fusulage'                     # the windscreen's texels are in the fuselage's colour map
GLASS_COLOUR, GLASS_ALPHA = (220, 235, 240), 0.1

LEFT_OUT = ('Background',)              # the studio's backdrop

# The nodes that are not the airframe: the propeller, and the rotary, which turns with it.
PROPELLER, HUB, SPINNER = ('Propeller',), 'Propeller_$AssimpFbx$_Translation', ('Motor',)

# The control surfaces: each part's nodes, its pivot's node, its driver and its axis, which is the
# pivot node's own x axis for the ailerons, and the game's y or z for the elevator and the rudder.
SURFACES = [
    ('aileron-left', ('Aileron_left',), 'Aileron_left_$AssimpFbx$_Rotation', 'aileron', None),
    ('aileron-right', ('Aileron_right',), 'Aileron_right_$AssimpFbx$_Rotation', 'aileron', None),
    ('elevator', ('Elevator', 'Elevator_hook'), 'Elevator_$AssimpFbx$_Translation', 'elevator', (0, 1, 0)),
    ('rudder', ('Rudder', 'Rudder_hooks'), 'Rudder_$AssimpFbx$_Translation', 'rudder', (0, 0, 1)),
]
TRAVEL = {'aileron': 20, 'elevator': 22.5, 'rudder': 25}

# Where the pilot sits, the first of aircraft.json's seats, in the airframe's coordinates, and the eye:
# the pilot model's eyes, 0.12 m ahead of its seat and 0.865 m above it. The seat is the cockpit's
# own: the pilot model's back against the seat's back (x 0.96), its seat on the leather cushion (whose
# top is at z 0.16) and its heels by the rudder bar's pads (x 1.9), which puts its eyes 10 cm over the
# windscreen and its head in the upper wing's cut-out, behind its trailing edge.
SEAT = (1.35, 0.0, 0.1)
EYE_ABOVE_SEAT = (-0.12, 0.0, 0.865)


def fail(msg):
    sys.exit('convert.py: ' + msg)


# ---------------------------------------------------------------------------------------------------
# The FBX

def frames(path):
    """Every node's matrix, composed down the node tree, by its name."""
    scene = ET.parse(path).getroot().find('Scene')
    out = {}

    def walk(node, above):
        m = above @ np.array(node.find('Matrix4').text.split(), float).reshape(4, 4)
        out[node.attrib['name']] = m
        children = node.find('NodeList')
        for child in children.findall('Node') if children is not None else ():
            walk(child, m)

    walk(scene.find('Node'), np.eye(4))
    return out


def to_game(nodes):
    """The scene's space as the game's, about the centre of its bounds: returns the Tris, and the
    function that takes a point of the scene to the game's."""
    kept = [n for n in nodes if n[0] not in LEFT_OUT]
    low = np.min([p.reshape(-1, 3).min(axis=0) for _, _, p, _, _ in kept], axis=0)
    high = np.max([p.reshape(-1, 3).max(axis=0) for _, _, p, _, _ in kept], axis=0)
    centre = (low + high) / 2

    def point(v):
        return (np.asarray(v) - centre) @ AXES.T * CENTIMETRES

    tris = []
    for name, material, p, n, uv in kept:
        if material not in MATERIALS:
            fail('material %s of node %s has no maps' % (material, name))
        q, m = point(p), n @ AXES.T
        for k in range(len(q)):
            tris.append(fbx.Tri(name, MATERIALS[material], q[k], m[k], uv[k]))
    return tris, point


def text(fmt, values):
    """A value as write_obj writes it, its negative zeroes made positive."""
    return (fmt % tuple(values)).replace('-0.00000', '0.00000')


def written(t, origin):
    """A triangle's key as fbx2obj.py's write_obj writes it into a file with that origin: its material,
    and the text of its three corners' v, vt and vn, in any order."""
    corners = []
    for k in range(3):
        p, n = t.p[k] - origin, t.n[k]
        corners.append((text('%.5f %.5f %.5f', (p[0], p[2], p[1])), text('%.5f %.5f', t.uv[k]),
                        text('%.5f %.5f %.5f', (n[0], n[2], n[1]))))
    return t.material, tuple(sorted(corners))


def read_back(path):
    """A file's triangles as keys of the text of its lines."""
    v, vt, vn, keys, material = [], [], [], [], None
    for line in open(path):
        key, _, rest = line.rstrip('\n').partition(' ')
        if key == 'v':
            v.append(rest)
        elif key == 'vt':
            vt.append(rest)
        elif key == 'vn':
            vn.append(rest)
        elif key == 'usemtl':
            material = rest.split('/')[-1]
        elif key == 'f':
            corners = [tuple(int(i) - 1 for i in c.split('/')) for c in rest.split()]
            keys.append((material, tuple(sorted((v[a], vt[b], vn[c]) for a, b, c in corners))))
    return keys


def prove(everything, files):
    """Fails unless the files are a partition of everything, every triangle in one file and none in two,
    and each file, read back, holds exactly the triangles given it, material for material and corner
    for corner, in the text that it was to be written in. fbx2obj.py's own proof compares numbers
    rounded to 1e-4, and pairs those that a rounding sets apart by searching them all, which, with
    most of this aircraft's 260,000 triangles set apart, did not finish in five minutes: text is
    compared exactly."""
    given = collections.Counter(id(t) for _, ts, _ in files for t in ts)
    if any(n > 1 for n in given.values()) or set(given) != {id(t) for t in everything}:
        fail('the files are not a partition of the triangles converted')
    for path, ts, origin in files:
        want = collections.Counter(written(t, origin) for t in ts)
        have = collections.Counter(read_back(path))
        if want != have:
            fail('%s does not hold what was given it: %d triangles missing, %d extra' % (
                path, sum((want - have).values()), sum((have - want).values())))
    print('proved: %d files hold all %d triangles converted, corner for corner and material for material, none twice'
          % (len(files), len(everything)))


def direction(matrix, column):
    d = AXES @ matrix[:3, column]
    return d / np.linalg.norm(d)


# ---------------------------------------------------------------------------------------------------
# Parts

def surfaces(tris, nodes, point):
    """Splits the control surfaces from the tris: returns {part: tris} and each part's fields, from the
    model's own pivots."""
    by_node = collections.defaultdict(list)
    for t in tris:
        by_node[t.node].append(t)
    parts, cfg = {}, []
    for name, members, pivot_node, driver, axis in SURFACES:
        for m in members + (pivot_node,):
            if m not in nodes and m not in by_node:
                fail('the FBX has no node %s' % m)
        parts[name] = [t for m in members for t in by_node[m]]
        if not parts[name]:
            fail('the FBX\'s %s has no triangles' % name)
        frame = nodes[pivot_node]
        pivot = point(frame[:3, 3])
        if axis is None:
            axis = direction(frame, 0)
        axis = np.array(axis, float)
        if axis[1] < 0 or (axis[1] == 0 and axis[2] < 0):
            axis = -axis
        if driver == 'aileron':
            # A positive turn about +y raises the trailing edge. Stick right (+1) raises the right
            # aileron's and lowers the left's.
            sign = 1 if pivot[1] < 0 else -1
            table = [(-1, -sign * TRAVEL[driver]), (1, sign * TRAVEL[driver])]
        elif driver == 'elevator':
            # Stick aft (+1) raises the trailing edge, a positive turn about +y.
            table = [(-1, -TRAVEL[driver]), (1, TRAVEL[driver])]
        else:
            # The right pedal (+1) swings the trailing edge, which is aft, to the right (-y): a
            # positive turn about +z.
            table = [(-1, -TRAVEL[driver]), (1, TRAVEL[driver])]
        cfg.append((name, driver, tuple(float(x) for x in pivot), axis, table))
        p = fbx.points(parts[name])
        print('%s: %d triangles, pivot %s axis %s; its bounds %s to %s' % (
            name, len(parts[name]), np.round(pivot, 4), np.round(axis, 4), np.round(p.min(0), 3), np.round(p.max(0), 3)))
    return parts, cfg


# ---------------------------------------------------------------------------------------------------
# Textures

def load(path, size, mode):
    image = Image.open(path).convert(mode)
    if max(image.size) > size:
        image = image.resize((size, size), Image.LANCZOS)
    return image


def coverage(tris, size):
    """The texels that the triangles' texture coordinates cover, wrapped into the unit square."""
    image = Image.new('L', (size, size), 0)
    draw = ImageDraw.Draw(image)
    for t in tris:
        uv = np.array(t.uv, float)
        uv = uv - np.floor(uv.min(axis=0))
        draw.polygon([(u * size, (1 - v) * size) for u, v in uv], fill=255, outline=255)
    return np.asarray(image) > 0


def bump_normals(bump, mask):
    """A tangent-space normal map from a bump (height) map, in Quetoo's convention (red -dh/dcolumn,
    green -dh/drow, down the image), its relief confined to the mask: the texels outside it are
    filled from the nearest inside before the relief is measured, so that no step is made at an
    island's edge, and are left flat."""
    h = np.asarray(bump.convert('L'), np.float32) / 255.0
    if mask.any() and not mask.all():
        _, index = ndimage.distance_transform_edt(~mask, return_indices=True)
        h = h[index[0], index[1]]
    h = h - ndimage.gaussian_filter(h, BUMP_BLUR)
    dx = ndimage.sobel(h, axis=1) / 8.0
    dy = ndimage.sobel(h, axis=0) / 8.0
    n = np.stack([-BUMP_STRENGTH * dx, -BUMP_STRENGTH * dy, np.ones_like(h)], axis=-1)
    n[~mask] = (0, 0, 1)
    n /= np.linalg.norm(n, axis=-1, keepdims=True)
    tilt = np.degrees(np.arccos(np.clip(n[..., 2][mask], -1, 1)))
    return Image.fromarray(np.clip((n + 1) * 127.5 + 0.5, 0, 255).astype(np.uint8)), tilt


def write_mat(out, name, lines):
    open('%s/%s.mat' % (out, name), 'w').write('{\n' + ''.join('\t%s\n' % s for s in lines) + '}\n')


# The package painted a seam down the upper wing's centre, where the two halves' charts meet on one column of the
# sheet: a dark line with a pale one beside it, and a groove. Each of these columns of the 2048 sheet takes the texels
# of its mirror beyond the seam, in the rows that the upper wing's centre takes.
SEAM_ROWS = (326, 581)
SEAM_COLUMNS = {1021: 1020, 1022: 1019, 1023: 1018, 1024: 1029, 1025: 1028, 1026: 1027}


def heal(image):
    """The wings' picture without the seam down its middle."""
    was = np.array(image)
    a, k = was.copy(), was.shape[1] // 2048
    rows = slice(SEAM_ROWS[0] * k, SEAM_ROWS[1] * k)
    for column, beyond in SEAM_COLUMNS.items():
        a[rows, column * k:(column + 1) * k] = was[rows, beyond * k:(beyond + 1) * k]
    return Image.fromarray(a, image.mode)


def textures(source, out, tris, size):
    used = collections.defaultdict(list)
    for t in tris:
        used[t.material].append(t)
    for name in sorted(used):
        path = '%s/%s' % (out, name)
        if name in ('screen_glass', 'glass', 'wood'):
            continue
        colour, specular, bump = TEXTURES[name]
        spec = load('%s/%s' % (source, specular), size, 'RGB')
        if colour:
            diffuse = load('%s/%s' % (source, colour), size, 'RGB')
        else:
            diffuse = Image.fromarray(np.clip(np.asarray(spec, np.float32) * VICKERS_DARKEN + 0.5, 0, 255).astype(np.uint8))
        height = load('%s/%s' % (source, bump), diffuse.size[0], 'RGB')
        if name == 'wings':
            diffuse, spec, height = heal(diffuse), heal(spec), heal(height)
        normals, tilt = bump_normals(height, coverage(used[name], diffuse.size[0]))
        diffuse.save(path + '.png', optimize=True)
        spec.save(path + '_spec.png', optimize=True)
        normals.save(path + '_norm.png', optimize=True)
        write_mat(out, name, ['diffusemap aircraft/%s/%s' % (NAME, name), 'normalmap aircraft/%s/%s_norm' % (NAME, name),
                              'specularmap aircraft/%s/%s_spec' % (NAME, name), 'roughness 1', 'hardness 1', 'specularity 1'])
        print('wrote %s: %dx%d, from %s, %s and %s; its relief tilts %.2f degrees on average' % (
            name, diffuse.size[0], diffuse.size[1], colour or specular, specular, bump, tilt.mean()))

    if 'wood' in used:
        Image.open('%s/%s' % (source, WOOD)).convert('RGB').save('%s/wood.png' % out, optimize=True)
        write_mat(out, 'wood', ['diffusemap aircraft/%s/wood' % NAME, 'roughness 1', 'hardness 1', 'specularity 1'])
        print('wrote wood: %s, tiled' % WOOD)
    if 'glass' in used:
        Image.new('RGBA', (16, 16), GLASS_COLOUR + (round(GLASS_ALPHA * 255),)).save('%s/glass.png' % out)
        write_mat(out, 'glass', ['diffusemap aircraft/%s/glass' % NAME, 'roughness 0', 'hardness 3.0', 'specularity 6.0',
                                 'surface "blend_100"', '{', '\tenvmap sky', '}'])
        print('wrote glass: a blended pane')


def screen(tris, source):
    """Moves the windscreen's texture coordinates onto a crop of the fuselage's colour map, the texels
    that it covers, and returns the crop."""
    image = Image.open('%s/%s' % (source, TEXTURES['fuselage'][0])).convert('RGBA')
    w, h = image.size
    mine = [t for t in tris if t.material == 'screen_glass']
    uv = np.array([t.uv for t in mine]).reshape(-1, 2)
    (u0, v0), (u1, v1) = uv.min(axis=0), uv.max(axis=0)
    x0, x1 = int(np.floor(u0 * w)) - 1, int(np.ceil(u1 * w)) + 1
    y0, y1 = int(np.floor((1 - v1) * h)) - 1, int(np.ceil((1 - v0) * h)) + 1
    crop = image.crop((x0, y0, x1, y1))
    u0, u1, v0, v1 = x0 / w, x1 / w, 1 - y1 / h, 1 - y0 / h
    moved = []
    for t in tris:
        if t.material == 'screen_glass':
            uv = (t.uv - (u0, v0)) / (u1 - u0, v1 - v0)
            t = t._replace(uv=uv)
        moved.append(t)
    return moved, crop


# ---------------------------------------------------------------------------------------------------

def main():
    ap = argparse.ArgumentParser(description=__doc__.split('\n\n')[0])
    ap.add_argument('fbx')
    ap.add_argument('textures')
    ap.add_argument('out')
    ap.add_argument('--work', default='/tmp/nieuport-28')
    ap.add_argument('--size', type=int, default=2048)
    args = ap.parse_args()

    fbx.NAME = NAME
    fbx.MATERIALS = {m: (m, None, None) for m in set(MATERIALS.values())}

    os.makedirs(args.work, exist_ok=True)
    os.makedirs(args.out, exist_ok=True)
    xml = fbx.dump(args.fbx, args.work)
    tris, point = to_game(fbx.read_scene(xml))
    nodes = frames(xml)
    print('read %d triangles in %d nodes, %d materials' % (len(tris), len({t.node for t in tris}), len({t.material for t in tris})))

    tris, crop = screen(tris, args.textures)

    blades = [t for t in tris if t.node in PROPELLER]
    if not blades:
        fail('the FBX has no propeller')
    hub = np.round(point(nodes[HUB][:3, 3]), 5)
    if abs(hub[1]) > 0.002:
        fail('the propeller is not on the centre line: %s' % hub)
    hub[1] = 0.0

    # the rotary and the propeller turn about the line through the centres of the rotary's round parts, and not through
    # the FBX node's pivot, which is up to two millimetres from it, so that the hub does not wobble as it turns
    spun = [t for t in tris if t.node in SPINNER]
    verts = np.array([t.p[k] for t in spun for k in range(3)])
    centres = []
    for m in acaxes.meshes(verts, [[3 * i, 3 * i + 1, 3 * i + 2] for i in range(len(spun))]):
        found = acaxes.round_mesh(m[:, 1:3])
        if found:
            centres.append(found[0])
    if centres:
        hub[1], hub[2] = np.round(np.mean(centres, axis=0), 5)

    parts, cfg = surfaces(tris, nodes, point)
    lifted = {id(t) for ts in parts.values() for t in ts}
    airframe = [t for t in tris if t.node not in PROPELLER + SPINNER and id(t) not in lifted]

    files = []
    out = args.out
    source = os.path.basename(args.fbx)

    def emit(file, ts, origin, what):
        fbx.write_obj('%s/%s' % (out, file), ts, origin, '%s of %s by scripts/aces/aircraft/%s/convert.py%s' % (
            what, source, NAME, ', its hub at the origin' if np.any(origin) else ''))
        files.append(('%s/%s' % (out, file), ts, origin))

    emit(NAME + '.obj', airframe, np.zeros(3), NAME + ', less its control surfaces')
    for name, ts in parts.items():
        emit(name + '.obj', ts, np.zeros(3), name)
    emit('propeller.obj', blades, hub, 'the propeller')
    emit('propeller-hub.obj', spun, hub, 'the Gnome rotary, which turns with the propeller')
    prove(tris, files)
    print('propeller hub in %s.obj (game x y z): %.3f %.3f %.3f' % (NAME, *hub))

    acjson.write_flat(acjson.aircraft_json(out), fbx.part_list(cfg))
    eye = np.array(SEAT) + EYE_ABOVE_SEAT
    open(out + '/model.cfg', 'w').write('{\n"type" "eye"\n"origin" "%s"\n}\n' % ' '.join(fbx.fmt(x) for x in eye))

    textures(args.textures, out, tris, args.size)
    crop.save('%s/screen_glass.png' % out, optimize=True)
    write_mat(out, 'screen_glass', ['diffusemap aircraft/%s/screen_glass' % NAME, 'roughness 0', 'hardness 3.0',
                                    'specularity 6.0', 'surface "blend_100"', '{', '\tenvmap sky', '}'])
    print('wrote screen_glass: %dx%d, cropped from %s, blended' % (crop.size + (TEXTURES['fuselage'][0],)))

    print('pilot seat (game x y z, in the airframe), aircraft.json\'s first: { "origin": [%s] }' % ', '.join(fbx.fmt(x) for x in SEAT))
    low, high = fbx.points(tris).min(axis=0), fbx.points(tris).max(axis=0)
    print('bounds (game x y z) min %.3f %.3f %.3f max %.3f %.3f %.3f' % (*low, *high))


if __name__ == '__main__':
    main()
