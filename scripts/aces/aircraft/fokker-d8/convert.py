#!/usr/bin/env python3
"""
Converts the Fokker D.VIII, Jonpupu's "Fokker D8" (Sketchfab, exported from Blender), to the files aces
expects of an aircraft: the airframe as fokker-d8.obj, its ailerons, elevator and rudder as parts of
their own with their parts in aircraft.json, its propeller as propeller.obj and the rotary engine that
turns with it as propeller-hub.obj, a .mat for each material, its clean skins, and a model.cfg. It
keeps ac2obj.py's OBJ conventions (see there). Nothing is decimated or left out.

The model has no paint and no cockpit. ROLES says what each of its objects is, by its name, and ROLE
how each is painted: the factory finish of the E.V's of August 1918, the fuselage and tail in five-colour
printed fabric, the cowling and upper decking olive, the plywood wing streaked dark green over pale blue
(the wing's finish is disputed), and straight-armed crosses. Each skin is given UVs of its own, every
texel one place on the model (acatlas.py), and painted for its place. The liveries are painted over
these clean skins by acdetail.py, from scripts/aces/liveries/fokker-d8.py.

The cockpit is the Fokker Dr.I's, FlightGear's, taken out of the shipped fokker-dr1.obj: its tube frame,
floor, walls, seat, controls and instruments, which suit the D.VIII, built on the same kind of welded
steel fuselage. The D.VIII's fuselage is a single skin, so about the cockpit it is lined with a copy of
itself facing inward.

The model is y up, nose toward +z, +x the left wing, its centre line at x = 0.61, and a little small:
SCALE brings its span to 8.26 m (published 8.34) and its length to 5.94 m (published 5.86).

Usage: python3 -I convert.py ZIP OUT [--src DIR]
  ZIP       the download, aces-sources' fokker-d8/fokker-d8.zip, which holds a zip that holds the OBJ
  OUT       target/aces/models/aircraft/fokker-d8, whose aircraft.json must exist
  --src     where the clean skins go (src/aces/aircraft/fokker-d8 of this checkout)
Needs numpy, scipy and Pillow.
"""
import argparse, collections, io, json, os, re, shutil, sys, zipfile
import numpy as np
from PIL import Image

HERE = os.path.dirname(os.path.abspath(__file__))
SCRIPTS = os.path.dirname(os.path.dirname(HERE))                    # scripts/aces
DATA = os.path.dirname(os.path.dirname(SCRIPTS))                    # this aces-data checkout

sys.path.insert(0, SCRIPTS)
import acjson
from acatlas import (Tri, atlas, bake, components, fail, fmt, lattice_noise, mottle, part_list, points, prove,
                     save_jpeg, write_mat, write_obj)

NAME = 'fokker-d8'
SCALE = 1.07
CENTRE_LINE = 0.61              # the model's, in its own x

# ---------------------------------------------------------------------------------------------------
# What each object is: the first pattern that its name matches. Every object must match one.

ROLES = [
    (r'^wings$', 'wing'),
    (r'^(Plane\.008|Cube\.027)$', 'wing fitting'),
    (r'^flapper(\.003)?$', 'aileron'),
    (r'^Plane\.002$', 'tailplane'),
    (r'^Plane\.003$', 'elevator'),
    (r'^ruder\.001$', 'rudder'),
    (r'^ruder$', 'fin'),
    (r'^(Cube\.033|Cylinder\.026)$', 'rudder horn'),
    (r'^ok$', 'fuselage'),                                          # and the cowling and the decking: see to_game
    (r'^ok\.001$', 'firewall'),
    (r'^motor$', 'crankcase'),
    (r'^Cylinder\.028$', 'cylinder'),
    (r'^propeller$', 'blade'),
    (r'^Cylinder\.037$', 'spinner'),
    (r'^rad$', 'wheel cover'),                                      # and the tyres: see tyres
    (r'^achse$', 'axle wing'),
    (r'^Cylinder$', 'axle'),
    (r'^stützen', 'strut'),
    (r'^ring$', 'rim'),
    (r'^Cylinder\.027$', 'skid'),
    (r'^(mg$|hänger|klakker|Cylinder\.0(40|41|44|45|54)$|Cube\.028$)', 'gun'),
    (r'^(Plane\.00[567]|wings\.00[23]|Circle\.00[23])$', 'fitting'),                # the bracing wires and the small fittings
]

# Each role's skin, its class in the surfaces recipe (surfaces/fokker-d8.py), and how it is painted: a
# colour (sRGB), or a finish that `paint` works out per texel.
OLIVE = (80, 86, 56)            # the cowling's, the decking's and the struts'
STRUT = (68, 74, 54)
FITTING = (92, 94, 92)
IRON = (56, 54, 52)             # the cylinders
ALLOY = (132, 130, 124)         # the crankcase
GUNMETAL = (74, 76, 82)
LEATHER = (86, 52, 34)
TYRE = (44, 42, 40)

ROLE = {
    'wing': ('wings', 'plywood', 'wing'),
    'wing fitting': ('wings', 'plywood', 'wing'),
    'aileron': ('wings', 'ribbed', 'wing'),
    'fuselage': ('fuselage', 'fabric', 'lozenge'),
    'cowl': ('fuselage', 'metal', OLIVE),
    'decking': ('fuselage', 'fabric', OLIVE),
    'firewall': ('fuselage', 'metal', OLIVE),
    'lining': ('fuselage', 'interior', 'lining'),
    'strut': ('fuselage', 'strut', STRUT),
    'axle wing': ('fuselage', 'strut', OLIVE),
    'axle': ('fuselage', 'fittings', FITTING),
    'fitting': ('fuselage', 'fittings', FITTING),
    'skid': ('fuselage', 'strut', 'wood'),
    'rim': ('fuselage', 'interior', LEATHER),
    'tyre': ('fuselage', 'tyre', TYRE),
    'wheel cover': ('fuselage', 'fabric', OLIVE),
    'tailplane': ('tail', 'ribbed', 'lozenge'),
    'elevator': ('tail', 'ribbed', 'lozenge'),
    'rudder horn': ('tail', 'ribbed', FITTING),
    'fin': ('tail', 'ribbed', 'lozenge'),
    'rudder': ('tail', 'ribbed', 'rudder'),
    'cylinder': ('iron', 'fittings', IRON),
    'crankcase': ('alloy', 'fittings', ALLOY),
    'gun': ('gun', 'fittings', GUNMETAL),
    'blade': ('propeller', 'prop', 'propeller'),
    'spinner': ('propeller', 'fittings', ALLOY),
}

# Each skin's atlas: its size, its margin about each chart, in texels, and its classes, each of whose
# charts are packed into a band of rows of their own (see acatlas.atlas). The engine's and the guns'
# thousands of small faces each sample the middle of a texture of one colour: their shape is shaded by
# the engine and the ambient occlusion.
SKINS = {
    'wings': dict(size=(2048, 2048), margin=6, classes=['plywood', 'ribbed']),
    'fuselage': dict(size=(2048, 2048), margin=4, classes=['fabric', 'metal', 'strut', 'fittings', 'tyre', 'interior']),
    'tail': dict(size=(1024, 1024), margin=4, classes=['ribbed']),
    'propeller': dict(size=(1024, 1024), margin=6, classes=['prop', 'fittings']),
    'iron': dict(size=(16, 16), margin=0, classes=['fittings'], point=True),
    'alloy': dict(size=(16, 16), margin=0, classes=['fittings'], point=True),
    'gun': dict(size=(16, 16), margin=0, classes=['fittings'], point=True),
}

# The parts, each the roles or objects it is made of.
PARTS = {
    'aileron-left': ('flapper.003',),
    'aileron-right': ('flapper',),
    'elevator': ('Plane.003',),
    'rudder': ('ruder.001', 'Cube.033', 'Cylinder.026'),
}
PROPELLER = ('blade',)
SPINNER = ('crankcase', 'cylinder', 'spinner')                      # the rotary turns with its propeller
TRAVEL = {'elevator': 25, 'rudder': 25, 'aileron': 18}

# The cowling is ahead of this, and the upper decking, the fuselage's faces that look up, ahead of that
# (game x, metres, before centring).
COWL_X = -1.09
DECKING_X = -3.25
# The eye is this far above the cockpit's rim, just under the parasol wing, so that the pilot sees past
# it, above and below, and along his guns (over the wing, it hid all below the horizon), and this far
# behind the rim's middle, so that the thick edge of the wing's cut-out fills less of his view.
EYE_ABOVE_RIM = 0.20
EYE_BACK = 0.15
# Where the pilot sits from the eye: ahead of it and below it (aircraft.json's first seat).
SEAT = (0.30, 0.0, -0.76)

# The Dr.I's cockpit: what of fokker-dr1.obj lies in this box (game axes) and is not its rim, about its
# eye, and how much narrower it is made to fit. Its instruments stand higher than the box, above this
# aircraft's shallow coaming: of what is higher, only the small pieces are taken, wholly between
# DR1_HIGH and DR1_TOP, so that the frame's tubes do not cross the pilot's view, and they are lowered by
# DR1_LOWER and moved aft by DR1_AFT, to show in this aircraft's shorter opening. Of its skin (DR1_SKIN), too, only the small pieces are taken, the instruments' faces, their paint
# packed into a texture of their own (DIALS).
DR1 = 'fokker-dr1'
DR1_BOX = ((-0.2, -0.45, -0.75), (1.75, 0.45, 0.33))
DR1_SKIN, DR1_SKIP, DIALS, DIAL_SIZE = 'dr1', ('leather', 'dr1trans'), 'dials', 0.25
DR1_EYE_X, DR1_FLOOR, DR1_NARROW = 0.8, -0.53, 0.88
DR1_HIGH, DR1_TOP, DR1_LOWER, DR1_AFT = 0.22, 0.50, 0.16, 0.18

def role_of(name):
    for pattern, role in ROLES:
        if re.search(pattern, name):
            return role
    fail('no role for object %s' % name)


# ---------------------------------------------------------------------------------------------------
# The OBJ

def read_source(path):
    """The download's OBJ: its faces as (object, corners), each corner (position, normal or None), with
    the positions and normals in the model's own space."""
    with zipfile.ZipFile(path) as outer:
        inner = [n for n in outer.namelist() if n.endswith('.zip')]
        if len(inner) != 1:
            fail('%s holds %d zips, not one' % (path, len(inner)))
        with zipfile.ZipFile(io.BytesIO(outer.read(inner[0]))) as z:
            objs = [n for n in z.namelist() if n.endswith('.obj')]
            if len(objs) != 1:
                fail('%s holds %d OBJs, not one' % (inner[0], len(objs)))
            text = z.read(objs[0]).decode('utf-8')
    v, vn, faces, name, material = [], [], [], None, None
    for line in text.split('\n'):
        a = line.split()
        if not a:
            continue
        if a[0] == 'v':
            v.append([float(x) for x in a[1:4]])
        elif a[0] == 'vn':
            vn.append([float(x) for x in a[1:4]])
        elif a[0] in ('o', 'g'):
            name = ' '.join(a[1:])
        elif a[0] == 'usemtl':
            material = ' '.join(a[1:])
        elif a[0] == 'f':
            corners = []
            for c in a[1:]:
                i = c.split('/')
                corners.append((int(i[0]) - 1, int(i[2]) - 1 if len(i) > 2 and i[2] else None))
            # the guns' faces are named by their material
            faces.append(('mg' if material == 'mg' and name != 'ring' else name, corners))
    return np.array(v), np.array(vn), faces


def triangulate(p):
    """The triangles of the polygon p (n, 3), as indices into it, by clipping ears in its own plane,
    which a fan does not do for a concave one."""
    n = len(p)
    if n == 3:
        return [(0, 1, 2)]
    normal = sum(np.cross(p[i], p[(i + 1) % n]) for i in range(n))
    length = np.linalg.norm(normal)
    if length < 1e-12:
        return [(0, i, i + 1) for i in range(1, n - 1)]
    normal = normal / length
    a = np.cross(normal, [1.0, 0, 0] if abs(normal[0]) < 0.9 else [0, 1.0, 0])
    a /= np.linalg.norm(a)
    q = np.stack([p @ a, p @ np.cross(normal, a)], 1)

    def cross(i, j, k):
        return (q[j, 0] - q[i, 0]) * (q[k, 1] - q[i, 1]) - (q[j, 1] - q[i, 1]) * (q[k, 0] - q[i, 0])

    left, out = list(range(n)), []
    while len(left) > 3:
        for at in range(len(left)):
            i, j, k = left[at - 1], left[at], left[(at + 1) % len(left)]
            if cross(i, j, k) <= 1e-12:
                continue
            if any(cross(i, j, m) > 0 and cross(j, k, m) > 0 and cross(k, i, m) > 0
                   for m in left if m not in (i, j, k)):
                continue
            out.append((i, j, k))
            left.pop(at)
            break
        else:
            # no ear: points in a line, as an n-gon's straight edge is; take the widest
            at = max(range(len(left)), key=lambda t: cross(left[t - 1], left[t], left[(t + 1) % len(left)]))
            out.append((left[at - 1], left[at], left[(at + 1) % len(left)]))
            left.pop(at)
    out.append(tuple(left))
    return out


def game(p):
    """The model's space as the game's (x toward the nose, y toward the left wing, z up, in metres),
    not yet centred."""
    return np.stack([p[..., 2], p[..., 0] - CENTRE_LINE, p[..., 1]], -1) * SCALE


def tyres(tris):
    """Names the tyres among the wheels' faces: the pieces of them that do not reach near the axle, as
    their covers, which are discs, do."""
    at = [k for k, t in enumerate(tris) if t.node == 'rad']
    p = np.array([tris[k].p for k in at])
    piece = components(p, np.zeros(len(at), int))
    low, high = p[..., 2].min(), p[..., 2].max()
    radius, z = (high - low) / 2, (high + low) / 2
    for label in np.unique(piece):
        q = p[piece == label].reshape(-1, 3)
        x = (q[:, 0].min() + q[:, 0].max()) / 2
        if np.hypot(q[:, 0] - x, q[:, 2] - z).min() > 0.5 * radius:
            for k in np.array(at)[piece == label]:
                tris[k] = tris[k]._replace(role='tyre', material=ROLE['tyre'][0])
    return tris


def to_game(v, vn, faces):
    """The model's Tris, in the game's axes, not yet centred."""
    tris, turned_faces = [], 0
    for name, corners in faces:
        role = role_of(name)
        p = game(v[[i for i, _ in corners]])
        for ids in triangulate(p):
            q = p[list(ids)]
            g = np.cross(q[1] - q[0], q[2] - q[0])
            if np.linalg.norm(g) < 1e-10:
                continue
            g = g / np.linalg.norm(g)
            n = []
            for k in ids:
                j = corners[k][1]
                m = g if j is None else np.array([vn[j][2], vn[j][0], vn[j][1]])
                n.append(m / max(np.linalg.norm(m), 1e-9))
            n = np.array(n)
            order = [0, 1, 2]
            # the winding is taken from the normals, which are the author's lighting
            if g @ n.sum(0) < 0:
                order = [0, 2, 1]
                g = -g
                turned_faces += 1
            q, n = q[order], n[order]
            r = role
            centre = q.mean(0)
            if role == 'fuselage':
                if centre[0] > COWL_X:
                    r = 'cowl'
                elif centre[0] > DECKING_X and g[2] > 0.55:
                    r = 'decking'
            tris.append(Tri(name, r, ROLE[r][0], q, n, np.zeros((3, 2))))
    print('read %d triangles of %d faces, %d wound against their normals and turned over' % (
        len(tris), len(faces), turned_faces))
    return tyres(tris)


# ---------------------------------------------------------------------------------------------------
# The cockpit

def cockpit_frame(tris):
    """Where the cockpit is, of the model's own: the middle of its rim, the rim's height, and the floor
    beneath it."""
    rim = points([t for t in tris if t.node == 'ring'])
    x = float((rim[:, 0].min() + rim[:, 0].max()) / 2)
    skin = points([t for t in tris if t.node == 'ok'])
    below = skin[np.abs(skin[:, 0] - x) < 0.35]
    return x, float(rim[:, 2].max()), float(below[:, 2].min())


def lining(tris, x):
    """The inside of the fuselage about the cockpit: each outward face of it again, facing inward, 4 mm
    inside."""
    fuselage = [t for t in tris if t.node == 'ok']
    axis = points(fuselage)
    axis = (axis[:, 2].min() + axis[:, 2].max()) / 2
    out = []
    for t in fuselage:
        c = t.p.mean(0)
        g = np.cross(t.p[1] - t.p[0], t.p[2] - t.p[0])
        g /= np.linalg.norm(g)
        if not x - 0.8 < c[0] < x + 1.3 or g @ (0, c[1], c[2] - axis) <= 0:
            continue
        p = (t.p - 0.004 * t.n)[[0, 2, 1]]
        out.append(Tri('lining', 'lining', ROLE['lining'][0], p, -t.n[[0, 2, 1]], np.zeros((3, 2))))
    print('lined the cockpit with %d faces' % len(out))
    return out


def dr1_cockpit(models, x, floor):
    """The Dr.I's cockpit, moved to this one: its faces as Tris, their materials' names kept, and their
    own UVs. Its eye comes to the middle of the rim, and its floor 3 cm above this floor."""
    v, vt, vn, faces, material = [], [], [], [], None
    for line in open(os.path.join(models, DR1, DR1 + '.obj'), encoding='utf-8'):
        a = line.split()
        if not a:
            continue
        if a[0] == 'v':
            X, Z, Y = map(float, a[1:4])
            v.append((X, Y, Z))
        elif a[0] == 'vt':
            vt.append((float(a[1]), float(a[2])))
        elif a[0] == 'vn':
            X, Z, Y = map(float, a[1:4])
            vn.append((X, Y, Z))
        elif a[0] == 'usemtl':
            material = a[1].split('/')[-1]
        elif a[0] == 'f' and material not in DR1_SKIP:
            # the file's faces are reversed, as write_obj writes them
            c = [tuple(int(i) - 1 for i in s.split('/')) for s in a[1:]]
            c = [c[0], c[2], c[1]]
            faces.append((material, np.array([v[i] for i, _, _ in c]), np.array([vn[k] for _, _, k in c]),
                          np.array([vt[j] for _, j, _ in c])))
    # the pieces: faces joined at their corners, a material's apart from another's
    materials = sorted({f[0] for f in faces})
    piece = components(np.array([f[1] for f in faces]), np.array([materials.index(f[0]) for f in faces]))
    out = []
    for label in np.unique(piece):
        at = [faces[k] for k in np.nonzero(piece == label)[0]]
        q = np.concatenate([f[1] for f in at])
        small = np.linalg.norm(q.max(0) - q.min(0)) < DIAL_SIZE
        if at[0][0] == DR1_SKIN and not small:
            continue
        high = small and q[:, 2].min() > DR1_HIGH and q[:, 2].max() < DR1_TOP
        top = (DR1_BOX[1][0], DR1_BOX[1][1], DR1_TOP if high else DR1_BOX[1][2])
        for material, p, n, uv in at:
            if (p < DR1_BOX[0]).any() or (p > top).any():
                continue
            moved = (DR1_AFT, 0, DR1_LOWER) if high else (0, 0, 0)
            p = (p - moved) * (1, DR1_NARROW, 1) + (x - DR1_EYE_X, 0, floor + 0.03 - DR1_FLOOR)
            n = n / (1, DR1_NARROW, 1)
            n /= np.linalg.norm(n, axis=1, keepdims=True)
            out.append(Tri('cockpit', 'cockpit', DIALS if material == DR1_SKIN else material, p, n, uv))
    if not out:
        fail('%s has nothing in the cockpit\'s box' % DR1)
    print('took %d faces of the Dr.I\'s cockpit, %d of them its dials' % (
        len(out), sum(t.material == DIALS for t in out)))
    return out


def crop_dials(models, out, cockpit):
    """Cuts the instruments' faces out of the Dr.I's skin into a texture of their own, each face's patch
    merged with those it overlaps and the patches packed in rows, and moves their UVs into it; returns
    the cockpit so."""
    skin = open(os.path.join(models, DR1, DR1_SKIN + '.mat')).read()
    name = re.search(r'diffusemap\s+aircraft/%s/([\w-]+)' % DR1, skin).group(1)
    image = Image.open(os.path.join(models, DR1, name + '.jpg')).convert('RGB')
    w, h = image.size
    at = [k for k, t in enumerate(cockpit) if t.material == DIALS]
    # each face's patch in the image's pixels, whose rows run down as an OBJ's v runs up
    px = [np.stack([cockpit[k].uv[:, 0] * w, (1 - cockpit[k].uv[:, 1]) * h], -1) for k in at]
    patches = []                    # [left, top, right, bottom, faces]
    for i, q in enumerate(px):
        box = [*np.floor(q.min(0) - 4).astype(int), *np.ceil(q.max(0) + 4).astype(int), [i]]
        merged = True
        while merged:
            merged = False
            for other in patches:
                if box[0] < other[2] and other[0] < box[2] and box[1] < other[3] and other[1] < box[3]:
                    box = [min(box[0], other[0]), min(box[1], other[1]), max(box[2], other[2]),
                           max(box[3], other[3]), box[4] + other[4]]
                    patches.remove(other)
                    merged = True
                    break
        patches.append(box)
    width = max(1024, max(p[2] - p[0] for p in patches))
    x = y = row = 0
    places = []
    for p in sorted(patches, key=lambda p: (p[1] - p[3], p[0], p[1])):
        if x + p[2] - p[0] > width:
            x, y, row = 0, y + row, 0
        places.append((p, x, y))
        x, row = x + p[2] - p[0], max(row, p[3] - p[1])
    sheet = Image.new('RGB', (width, y + row))
    uv = {}
    for p, x, y in places:
        sheet.paste(image.crop(p[:4]), (x, y))
        for i in p[4]:
            to = px[i] - p[:2] + (x, y)
            uv[at[i]] = np.stack([to[:, 0] / width, 1 - to[:, 1] / sheet.height], -1)
    save_jpeg(np.array(sheet), os.path.join(out, DIALS + '.jpg'))
    write_mat(out, DIALS, ['diffusemap aircraft/%s/%s' % (NAME, DIALS), 'roughness 0', 'hardness 2', 'specularity 2'])
    return [t._replace(uv=uv[k]) if k in uv else t for k, t in enumerate(cockpit)]


def copy_materials(models, out, names):
    """Copies the Dr.I's materials, each .mat rewritten for this aircraft, with the maps it names."""
    for name in names:
        text = open(os.path.join(models, DR1, name + '.mat')).read()
        maps = set(re.findall(r'aircraft/%s/([\w-]+)' % DR1, text)) | {name}
        for stem in maps:
            for file in os.listdir(os.path.join(models, DR1)):
                base, ext = os.path.splitext(file)
                if ext in ('.jpg', '.png') and base in (stem, stem + '_norm', stem + '_spec'):
                    shutil.copyfile(os.path.join(models, DR1, file), os.path.join(out, file))
        open(os.path.join(out, name + '.mat'), 'w').write(text.replace('aircraft/%s/' % DR1, 'aircraft/%s/' % NAME))


# ---------------------------------------------------------------------------------------------------
# Paint

# The five colours of the printed fabric, above; below, each is paler.
LOZENGE = np.array([(88, 82, 104), (84, 100, 88), (74, 88, 112), (116, 106, 82), (118, 94, 98)], float)
PALE = np.array((182, 188, 186), float)
WHITE = np.array((228, 224, 214), float)
BLACK = np.array((26, 24, 24), float)
WING = np.array((72, 80, 56), float)
WING_BROWN = np.array((92, 74, 52), float)
WING_UNDER = np.array((142, 160, 170), float)
CELL = 0.17                     # the printed fabric's polygons, in metres

# Where the crosses are, in the centred axes, set by `marks` from the model.
MARKS = {}


def scramble(i, j, k):
    """A number in [0, 1) of each lattice cell (i, j), the same every time."""
    h = (i * 374761393 + j * 668265263 + k * 1274126177) & 0x7fffffff
    h = ((h ^ (h >> 13)) * 1103515245) & 0x7fffffff
    return (h >> 8) % 4096 / 4096.0


def lozenge(u, v):
    """The colour of the printed fabric at (u, v), metres: irregular six-sided patches of five colours."""
    row = CELL * 0.85
    j0 = np.floor(v / row).astype(np.int64)
    best, colour = np.full(len(u), np.inf), np.zeros(len(u), np.int64)
    for dj in (-1, 0, 1):
        j = j0 + dj
        shift = (j % 2) * 0.5
        i0 = np.floor(u / CELL - shift).astype(np.int64)
        for di in (-1, 0, 1):
            i = i0 + di
            su = (i + 0.5 + shift + 0.45 * (scramble(i, j, 1) - 0.5)) * CELL
            sv = (j + 0.5 + 0.45 * (scramble(i, j, 2) - 0.5)) * row
            d = (u - su) ** 2 + (v - sv) ** 2
            near = d < best
            best = np.where(near, d, best)
            colour = np.where(near, (i * 2 + j * 3 + np.floor_divide(j, 2)) % 5, colour)
    return LOZENGE[colour]


def box(u, v, a, b):
    """The distance outside (negative inside) the rectangle of half sides a and b."""
    du, dv = np.abs(u) - a, np.abs(v) - b
    return np.hypot(np.maximum(du, 0), np.maximum(dv, 0)) + np.minimum(np.maximum(du, dv), 0)


def cross(rgb, u, v, size, border=True):
    """Lays a straight-armed cross of 1918 over rgb at (u, v) from its middle: black, edged white."""
    half, arm = size / 2, size * 0.125
    for grow, colour in (((size * 0.07), WHITE),) * border + ((0.0, BLACK),):
        d = np.minimum(box(u, v, half + grow, arm + grow), box(u, v, arm + grow, half + grow))
        k = np.clip(0.5 - d / 0.006, 0, 1)[:, None]
        rgb = rgb * (1 - k) + colour * k
    return rgb


def marks(tris):
    """Finds where each cross lies: on each wing, on each side of the fuselage and on the rudder."""
    wing = points([t for t in tris if t.node == 'wings'])
    half = np.abs(wing[:, 1]).max()
    y = half * 0.70
    at = wing[np.abs(np.abs(wing[:, 1]) - y) < 0.2]
    MARKS['wing'] = (float((at[:, 0].min() + at[:, 0].max()) / 2), float(y), 0.92)
    # midway between the cockpit and the tailplane, on the flat of the side
    side = [t for t in tris if t.node == 'ok' and abs(np.cross(t.p[1] - t.p[0], t.p[2] - t.p[0])[1]) >
            0.8 * np.linalg.norm(np.cross(t.p[1] - t.p[0], t.p[2] - t.p[0]))]
    plane = points([t for t in tris if t.node == 'Plane.002'])
    rim = points([t for t in tris if t.node == 'ring'])
    x = float((plane[:, 0].max() + rim[:, 0].min()) / 2)
    flat = points(side)
    flat = flat[np.abs(flat[:, 0] - x) < 0.5]
    skin = points([t for t in tris if t.node == 'ok'])
    near = skin[np.abs(skin[:, 0] - x) < 0.35]
    MARKS['fuselage'] = (x, float((near[:, 2].min() + near[:, 2].max()) / 2), 0.46)
    print('fuselage cross at x %.2f z %.2f (the side there from %.2f to %.2f)' % (
        x, MARKS['fuselage'][1], near[:, 2].min(), near[:, 2].max()))
    rudder = points([t for t in tris if t.node == 'ruder.001'])
    lo, hi = rudder.min(0), rudder.max(0)
    MARKS['rudder'] = (float(lo[0] + 0.45 * (hi[0] - lo[0])), float((lo[2] + hi[2]) / 2), 0.42)


def paint(role, p, n, uv):
    """The colour (n, 3) of the texels of a role at places p, facing n, at chart places uv (metres)."""
    finish = ROLE[role][2]
    if isinstance(finish, tuple):
        return np.array(finish, float)[None].repeat(len(p), 0) * mottle(p, 0.08)[:, None]
    under = np.clip((-n[:, 2] - 0.35) / 0.2, 0, 1)[:, None]
    if finish == 'wing':
        # Streaked by brush along the chord: dark green with browner drags above, pale blue below.
        streak = lattice_noise(p * (0.6, 11.0, 4.0), 1.0, 1918)
        drag = 0.45 * np.clip((lattice_noise(p * (1.1, 5.0, 2.0), 1.0, 157) - 0.55) / 0.3, 0, 1)[:, None]
        above = (WING * (1 - drag) + WING_BROWN * drag) * (0.74 + 0.52 * streak)[:, None]
        below = WING_UNDER * mottle(p, 0.08, 0.09)[:, None]
        rgb = above * (1 - under) + below * under
        x, y, size = MARKS['wing']
        for side in (-1, 1):
            rgb = cross(rgb, p[:, 1] - side * y, p[:, 0] - x, size)
        return rgb
    if finish == 'lozenge':
        side = np.abs(n[:, 1]) > np.abs(n[:, 2])
        u = np.where(side, p[:, 0], p[:, 1])
        v = np.where(side, p[:, 2], p[:, 0])
        rgb = lozenge(u, v)
        rgb = rgb * (1 - 0.45 * under) + PALE * 0.45 * under
        rgb = rgb * mottle(p, 0.08, 0.03)[:, None]
        if role == 'fuselage':
            x, z, size = MARKS['fuselage']
            on = (np.abs(n[:, 1]) > 0.45)[:, None]
            rgb = np.where(on, cross(rgb, p[:, 0] - x, p[:, 2] - z, size), rgb)
        return rgb
    if finish == 'rudder':
        x, z, size = MARKS['rudder']
        rgb = WHITE[None].repeat(len(p), 0) * mottle(p, 0.05)[:, None]
        return cross(rgb, p[:, 0] - x, p[:, 2] - z, size, border=False)
    if finish == 'lining':
        # The fabric seen from within, and the fuselage's steel tubes' shadows: dull and brown.
        return np.array((104, 88, 66), float)[None] * mottle(p, 0.16, 0.04)[:, None]
    if finish == 'wood':
        streak = lattice_noise(np.stack([uv[:, 0] * 0.08, uv[:, 1] * 6.0, p[:, 2] * 0], 1), 0.2, 11)
        return np.array((140, 94, 54), float)[None] * (0.88 + 0.24 * streak)[:, None]
    if finish == 'propeller':
        # Laminated walnut and mahogany, in plies along the blade.
        ply = (np.floor(uv[:, 1] / 0.012) % 2)[:, None]
        streak = lattice_noise(np.stack([uv[:, 0] * 0.1, uv[:, 1] * 4.0, p[:, 2] * 0], 1), 0.2, 13)[:, None]
        base = np.array((112, 66, 36), float) * (1 - ply) + np.array((138, 86, 46), float) * ply
        return base * (0.9 + 0.2 * streak)
    fail('no finish %s' % finish)


# ---------------------------------------------------------------------------------------------------
# Hinges

def hinges(parts):
    """Each part's cfg fields, from its measured hinge line."""
    cfg = []
    for name, side in (('aileron-left', 1), ('aileron-right', -1)):
        # The hinge is the line through the leading edge of the aileron's straight span: the foremost
        # x of its points, in bands of its span, from its inboard end to before its balance.
        p = points(parts[name])
        span = np.abs(p[:, 1])
        inboard, outboard = span.min() + 0.05, span.max() - 0.3
        ys, xs = [], []
        for y0 in np.arange(inboard, outboard, 0.1):
            band = p[(span >= y0) & (span < y0 + 0.1)]
            if len(band):
                ys.append(side * (y0 + 0.05))
                xs.append(band[:, 0].max())
        slope, offset = np.polyfit(ys, xs, 1) if len(set(ys)) > 1 else (0.0, float(np.median(xs)))
        y = side * (inboard + outboard) / 2
        pivot = (slope * y + offset, y, float((p[:, 2].min() + p[:, 2].max()) / 2))
        axis = np.array([slope, 1.0, 0.0])
        sign = 1 if side < 0 else -1
        cfg.append((name, 'aileron', pivot, axis / np.linalg.norm(axis),
                    [(-1, -sign * TRAVEL['aileron']), (1, sign * TRAVEL['aileron'])]))
    return cfg


def tail_hinges(parts, tris):
    """The elevator turns about the tailplane's trailing edge, and the rudder about its post, where its
    horn stands."""
    plane = points([t for t in tris if t.node == 'Plane.002'])
    e = points(parts['elevator'])
    horn = points([t for t in parts['rudder'] if t.node != 'ruder.001'])
    r = points(parts['rudder'])
    return [('elevator', 'elevator', (float(plane[:, 0].min()), 0.0, float((e[:, 2].min() + e[:, 2].max()) / 2)),
             np.array([0.0, 1.0, 0.0]), [(-1, -TRAVEL['elevator']), (1, TRAVEL['elevator'])]),
            ('rudder', 'rudder', (float((horn[:, 0].min() + horn[:, 0].max()) / 2), 0.0,
                                  float((r[:, 2].min() + r[:, 2].max()) / 2)),
             np.array([0.0, 0.0, 1.0]), [(-1, -TRAVEL['rudder']), (1, TRAVEL['rudder'])])]


# ---------------------------------------------------------------------------------------------------

def main():
    ap = argparse.ArgumentParser(description=__doc__.split('\n\n')[0])
    ap.add_argument('zip')
    ap.add_argument('out')
    ap.add_argument('--src', default=os.path.join(DATA, 'src', 'aces', 'aircraft', NAME))
    args = ap.parse_args()
    models = os.path.join(DATA, 'target', 'aces', 'models', 'aircraft')

    os.makedirs(args.out, exist_ok=True)
    os.makedirs(args.src, exist_ok=True)
    if not os.path.exists(acjson.aircraft_json(args.out)):
        fail('%s has no aircraft.json to write the parts into' % args.out)

    tris = to_game(*read_source(args.zip))
    x, rim, floor = cockpit_frame(tris)
    tris += lining(tris, x)
    cockpit = crop_dials(models, args.out, dr1_cockpit(models, x, floor))

    everything = points(tris + cockpit)
    centre = np.round((everything.min(0) + everything.max(0)) / 2, 4)
    tris = [t._replace(p=t.p - centre) for t in tris]
    cockpit = [t._replace(p=t.p - centre) for t in cockpit]
    eye = np.round(np.array((x - EYE_BACK, 0.0, rim + EYE_ABOVE_RIM)) - centre, 3) + 0.0      # as the viewer writes it
    marks(tris)

    # The UVs, each skin's own, and its paint.
    uv = np.zeros((len(tris), 3, 2))
    layout = {}
    for skin, spec in SKINS.items():
        idx = [k for k, t in enumerate(tris) if t.material == skin]
        sub = [tris[k] for k in idx]
        u, px, scale, bands = atlas(sub, skin, spec, lambda t: ROLE[t.role][1])
        layout[skin] = {c: list(b) for c, b in bands.items()}
        uv[idx] = u
        img, used = bake(sub, px, px / scale, spec['size'], paint)
        save_jpeg(img, os.path.join(args.src, skin + '.jpg'))
        save_jpeg(img, os.path.join(args.out, skin + '.jpg'))
        print('wrote %s: %dx%d, %.0f%% of it used' % (skin, img.shape[1], img.shape[0], 100 * used.mean()))
    with open(os.path.join(args.src, 'atlas.json'), 'w') as f:
        json.dump(layout, f, indent=1, sort_keys=True)
        f.write('\n')

    tris += cockpit
    uv = np.concatenate([uv, np.array([t.uv for t in cockpit])])

    # The propeller and what turns with it, about its hub.
    blades = [k for k, t in enumerate(tris) if t.role in PROPELLER]
    spun = [k for k, t in enumerate(tris) if t.role in SPINNER]
    bp = points([tris[k] for k in blades])
    hub = np.round((bp.min(0) + bp.max(0)) / 2, 5)
    hub[1] = 0.0
    radius = float(np.max(np.linalg.norm(bp[:, 1:] - hub[1:], axis=1)))

    parts = {name: [t for t in tris if t.node in nodes] for name, nodes in PARTS.items()}
    for name, ts in parts.items():
        if not ts:
            fail('no faces for part %s' % name)
    cfg = hinges(parts) + tail_hinges(parts, tris)
    lifted = {k for k, t in enumerate(tris) if any(t.node in nodes for nodes in PARTS.values())}
    airframe = [k for k in range(len(tris)) if k not in lifted and k not in blades and k not in spun]

    files = []

    def emit(file, ks, origin, what):
        path = os.path.join(args.out, file)
        write_obj(path, NAME, [tris[k] for k in ks], uv[ks], origin, '%s of Jonpupu\'s Fokker D8 by scripts/aces/aircraft/%s/convert.py%s' % (
            what, NAME, ', its hub at the origin' if np.any(origin) else ''))
        files.append((path, origin))

    emit(NAME + '.obj', airframe, np.zeros(3), NAME + ', less its control surfaces')
    for name in PARTS:
        emit(name + '.obj', [k for k in lifted if tris[k].node in PARTS[name]], np.zeros(3), name)
    emit('propeller.obj', blades, hub, 'the propeller')
    emit('propeller-hub.obj', spun, hub, 'the rotary engine')
    prove(tris, files)

    acjson.write_flat(acjson.aircraft_json(args.out), part_list(cfg))
    for name, driver, pivot, axis, table in cfg:
        print('part %s: pivot %s axis %s' % (name, ' '.join(fmt(v) for v in pivot), ' '.join(fmt(v) for v in axis)))

    # The materials: each skin's (acsurfaces.py and acdetail.py write their maps and values), and the
    # Dr.I's for the cockpit.
    for skin in SKINS:
        write_mat(args.out, skin, ['diffusemap aircraft/%s/%s' % (NAME, skin), 'roughness 1', 'hardness 1',
                                   'specularity 1'])
    borrowed = sorted({t.material for t in cockpit})
    copy_materials(models, args.out, [m for m in borrowed if m != DIALS])

    open(os.path.join(args.out, 'model.cfg'), 'w').write(
        '{\n"type" "eye"\n"origin" "%s"\n}\n{\n"type" "internal"\n%s}\n' % (
            ' '.join(fmt(v) for v in eye), ''.join('"face" "%s"\n' % m for m in borrowed)))

    seat = eye + SEAT
    print('propeller hub (game x y z): %s, radius %.3f' % (' '.join(fmt(v) for v in hub), radius))
    print('pilot seat (game x y z), aircraft.json\'s first: { "origin": [%s] }' % ', '.join(fmt(v) for v in seat))
    low, high = points(tris).min(axis=0), points(tris).max(axis=0)
    print('bounds (game x y z) min %.3f %.3f %.3f max %.3f %.3f %.3f' % (*low, *high))
    for what, names in (('wing', ('wings',)), ('fuselage', ('ok',)), ('tail', ('Plane.002', 'Plane.003')),
                        ('rudder', ('ruder.001',)), ('engine', ('motor', 'Cylinder.028')),
                        ('wheels', ('rad',)), ('skid', ('Cylinder.027',)), ('guns', ('mg',))):
        p = points([t for t in tris if t.node in names])
        print('%-8s min %.3f %.3f %.3f max %.3f %.3f %.3f' % (what, *p.min(0), *p.max(0)))


if __name__ == '__main__':
    main()
