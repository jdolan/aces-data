#!/usr/bin/env python3
"""
Converts the Fokker D.VIII, Jonpupu's "Fokker D8" (Sketchfab, exported from Blender), to the files aces
expects of an aircraft: the airframe as fokker-d8.obj, its ailerons, elevator and rudder as parts of
their own with their parts in aircraft.json, its propeller as propeller.obj and the rotary engine that
turns with it as propeller-hub.obj, a .mat for each material, its clean skins, and a model.cfg. It
keeps ac2obj.py's OBJ conventions (see there). Nothing is decimated, and nothing left out but the tub and the
seat that close off the model's cockpit under its rim.

The model has no paint and no cockpit. ROLES says what each of its objects is, by its name, and ROLE
how each is painted: the factory finish of the E.V's of August 1918, the fuselage and tail in five-colour
printed fabric, the cowling and upper decking olive, the plywood wing streaked dark green over pale blue
(the wing's finish is disputed), and straight-armed crosses. Each skin is given UVs of its own, every
texel one place on the model (acatlas.py), and painted for its place. The liveries are painted over
these clean skins by acdetail.py, from scripts/aces/liveries/fokker-d8.py.

The cockpit's seat, controls and instruments are the Fokker Dr.I's, FlightGear's, taken out of the shipped
fokker-dr1.obj and stood on this aircraft's floor. The floor, the firewall and the welded tubes about them are
built to this fuselage's own section. The D.VIII's fuselage is a single skin, so about the cockpit it is lined
with a copy of itself facing inward. No part of the cockpit may come out through the skin, which is checked.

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
from scipy.ndimage import gaussian_filter

HERE = os.path.dirname(os.path.abspath(__file__))
SCRIPTS = os.path.dirname(os.path.dirname(HERE))                    # scripts/aces
DATA = os.path.dirname(os.path.dirname(SCRIPTS))                    # this aces-data checkout

sys.path.insert(0, SCRIPTS)
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..', '..', '..', 'tools', 'aircraftfu', 'convert'))
import acjson
import woods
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
    'fuselage': ('fabric', 'fabric', 'lozenge'),
    'cowl': ('fuselage', 'metal', OLIVE),
    'decking': ('fuselage', 'fabric', OLIVE),
    'firewall': ('fuselage', 'metal', OLIVE),
    'lining': ('fuselage', 'interior', 'lining'),
    'strut': ('fuselage', 'strut', STRUT),
    'axle wing': ('fuselage', 'strut', OLIVE),
    'axle': ('fuselage', 'fittings', FITTING),
    'fitting': ('fuselage', 'fittings', FITTING),
    'skid': ('aircraft/common/spruce', 'strut', None),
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
    # the printed fabric has a skin of its own, so that its polygons' edges have the texels
    'fabric': dict(size=(2048, 2048), margin=4, classes=['fabric']),
    'tail': dict(size=(2048, 2048), margin=4, classes=['ribbed']),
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
# eye. Its instruments stand higher than the box: of what is higher, only the small pieces are taken, wholly
# between DR1_HIGH and DR1_TOP. Of its skin (DR1_SKIN), too, only the small pieces are taken, the instruments'
# faces, their paint packed into a texture of their own (DIALS). DR1_FLOOR is the height of its floor.
DR1 = 'fokker-dr1'
DR1_SHARED = {'aircraft/common/casting': 'dirtmap'}
DR1_BOX = ((-0.2, -0.45, -0.75), (1.75, 0.45, 0.33))
DR1_SKIN, DR1_SKIP, DIALS, DIAL_SIZE = 'dr1', ('leather', 'dr1trans'), 'dials', 0.25
DR1_EYE_X, DR1_FLOOR = 0.8, -0.13
DR1_HIGH, DR1_TOP = 0.22, 0.50
# A piece larger than this is of the Dr.I's own frame, floor or walls, and is left, but for those kept.
DR1_PART = 0.35
DR1_SIDE, DR1_INWARD = 0.25, 0.045
MODEL_SEAT = 'Circle.002'                                   # the model's own seat, too high
TUB = 0.34                                                  # the radius of the model's cockpit tub


def dr1_takes(material, lo, hi):
    """Whether a piece of the Dr.I's cockpit, of these bounds, is of its fittings, which this aircraft takes."""
    size, mid = hi - lo, (lo + hi) / 2
    if mid[2] > 0.3 and abs(mid[1]) > 0.1 and material == 'dirtmap_99cce6' and size.max() > 0.1:
        return False                                        # the ends of the frame's tubes about its coaming
    if size.max() <= DR1_PART:
        return True
    seat = material == 'wood1_808080'
    stick = size[1] < 0.05 and abs(mid[1]) < 0.03 and 1.0 < mid[0] < 1.2
    rudder_bar = size[1] > 0.5 and size[0] < 0.05 and size[2] < 0.05 and mid[2] < 0.0
    return seat or stick or rudder_bar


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


def open_cockpit(tris, x, floor):
    """The tris less what the model closes its cockpit off with, under the rim: a tub, its wall TUB from the
    rim's middle and its floor a third of a metre above the belly, painted as the outer fabric; and a seat
    above where the pilot sits. The coaming's lip, above the tub, is kept."""
    out = []
    for t in tris:
        c = t.p.mean(0)
        g = np.cross(t.p[1] - t.p[0], t.p[2] - t.p[0])
        g /= np.linalg.norm(g)
        radius = np.hypot(t.p[:, 0] - x, t.p[:, 1])
        tub = False
        if t.node == 'ok' and floor + 0.2 < c[2] < floor + 0.86:
            wall = (radius.min() > TUB - 0.012 and radius.max() < TUB + 0.015 and t.p[:, 2].min() > floor + 0.28
                    and g[0] * (c[0] - x) + g[1] * c[1] < 0)
            bottom = radius.max() < TUB + 0.015 and abs(g[2]) > 0.9 and c[2] < floor + 0.4
            tub = wall or bottom
        if not tub and t.node != MODEL_SEAT:
            out.append(t)
    print('left out %d faces of the model\'s tub and seat' % (len(tris) - len(out)))
    return out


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
    """The Dr.I's fittings, moved to this cockpit: their faces as Tris, their materials' names kept, and their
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
            # The Dr.I's own materials by their bare names, which copy_materials() copies here. Its fittings that
            # its polishing moved to a shared material come back to the material they wore (DR1_SHARED): here
            # they are the cockpit's, drawn from within alone (model.cfg's "face"), which a shared material,
            # worn by the engine too, can't be. What it borrows of another aircraft (its Spandaus) is left.
            if a[1].startswith('aircraft/%s/' % DR1):
                material = a[1].split('/')[-1]
            elif a[1].startswith('aircraft/'):
                material = None
            elif a[1] in DR1_SHARED:
                material = DR1_SHARED[a[1]]
            else:
                fail('%s wears %s, which DR1_SHARED does not name' % (DR1, a[1]))
        elif a[0] == 'f' and material is not None and material not in DR1_SKIP:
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
        inside = [f for f in at if not ((f[1] < DR1_BOX[0]).any() or (f[1] > top).any())]
        if not inside:
            continue
        taken = np.concatenate([f[1] for f in inside])
        if not dr1_takes(at[0][0], taken.min(0), taken.max(0)):
            continue
        # what stands at the Dr.I's sides, whose fuselage is wider low down, comes in
        side = (taken.min(0)[1] + taken.max(0)[1]) / 2
        inward = -np.sign(side) * DR1_INWARD if abs(side) > DR1_SIDE else 0.0
        for material, p, n, uv in inside:
            p = p + (x - DR1_EYE_X, inward, floor + 0.03 - DR1_FLOOR)
            out.append(Tri('cockpit', 'cockpit', DIALS if material == DR1_SKIN else material, p, n, uv))
    if not out:
        fail('%s has nothing in the cockpit\'s box' % DR1)
    print('took %d faces of the Dr.I\'s cockpit, %d of them its dials' % (
        len(out), sum(t.material == DIALS for t in out)))
    return out


# This cockpit's own structure, about the middle of the rim (x) and the floor: where its floor and firewall
# stand, its tubes' radius, how high the upper longerons run above the floor, and how far inside the skin all
# of it keeps.
AFT, FORE = 0.45, 0.65
TUBE, UPPER, INSIDE = 0.014, 0.56, 0.012
BOARD = 0.43                                                # the instrument board, ahead of the rim's middle
# What convert.sh borrows onto the board, which only the pilot sees (acborrow.py).
BORROWED = ['asi', 'tach', 'glass_ffffff']
FRAME = 'dirtmap_99cce6'                                    # the paint of the Dr.I's tubes


def section(skin, x):
    """Where the fuselage's skin crosses the plane at x: segments, (n, 2, 2) of (y, z)."""
    out = []
    for p in skin:
        d = p[:, 0] - x
        cut = [p[i] + (p[j] - p[i]) * (d[i] / (d[i] - d[j])) for i, j in ((0, 1), (1, 2), (2, 0)) if d[i] * d[j] < 0]
        if len(cut) == 2:
            out.append((cut[0][1:], cut[1][1:]))
    return np.array(out)


def reach(segments, origin, way):
    """How far from origin (y, z) along the unit vector way the farthest of the segments lies; -1 for none."""
    a, b = segments[:, 0] - origin, segments[:, 1] - segments[:, 0]
    den = way[0] * b[:, 1] - way[1] * b[:, 0]
    ok = np.abs(den) > 1e-12
    t = (a[ok, 0] * b[ok, 1] - a[ok, 1] * b[ok, 0]) / den[ok]
    u = (a[ok, 0] * way[1] - a[ok, 1] * way[0]) / den[ok]
    hit = t[(u >= -1e-6) & (u <= 1 + 1e-6) & (t > 0)]
    return float(hit.max()) if len(hit) else -1.0


def half_width(skin, x, z):
    """The fuselage's half width inside at x and height z, the narrower side's."""
    s = section(skin, x)
    w = min(reach(s, (0.0, z), (1.0, 0.0)), reach(s, (0.0, z), (-1.0, 0.0)))
    if w < 0:
        fail('no fuselage at x %.2f z %.2f' % (x, z))
    return w


def face(material, p, n, uv):
    """A Tri of the cockpit, wound to face along n."""
    p, uv = np.array(p, float), np.array(uv, float)
    n = np.tile(np.array(n, float), (3, 1)) if np.ndim(n) == 1 else np.array(n, float)
    if np.cross(p[1] - p[0], p[2] - p[0]) @ n.sum(0) < 0:
        p, n, uv = p[[0, 2, 1]], n[[0, 2, 1]], uv[[0, 2, 1]]
    return Tri('cockpit', 'cockpit', material, p, n, uv)


def tube(a, b, sides=8):
    """A tube of the frame from a to b."""
    a, b = np.array(a, float), np.array(b, float)
    along = (b - a) / np.linalg.norm(b - a)
    side = np.cross(along, (0, 0, 1) if abs(along[2]) < 0.9 else (1, 0, 0))
    side /= np.linalg.norm(side)
    other = np.cross(along, side)
    ring = [side * np.cos(t) + other * np.sin(t) for t in np.linspace(0, 2 * np.pi, sides + 1)]
    out = []
    for k in range(sides):
        p = [a + TUBE * ring[k], a + TUBE * ring[k + 1], b + TUBE * ring[k + 1], b + TUBE * ring[k]]
        n = [ring[k], ring[k + 1], ring[k + 1], ring[k]]
        uv = [(0, k / sides), (0, (k + 1) / sides), (1, (k + 1) / sides), (1, k / sides)]
        for i, j, m in ((0, 1, 2), (0, 2, 3)):
            out.append(face(FRAME, [p[i], p[j], p[m]], [n[i], n[j], n[m]], [uv[i], uv[j], uv[m]]))
    return out


def structure(tris, x, floor):
    """The floor, the firewall and the frame's tubes, built to this fuselage's section."""
    skin = [t.p for t in tris if t.node == 'ok']
    out, deck, low, high = [], floor + 0.02, floor + 0.02 + TUBE, floor + UPPER
    aft, fore = x - AFT, x + FORE
    tile = woods.TILE_CM / 100.0

    # the floor, its grain fore and aft
    stations = np.linspace(aft, fore, 9)
    for a, b in zip(stations, stations[1:]):
        wa, wb = half_width(skin, a, deck) - INSIDE, half_width(skin, b, deck) - INSIDE
        p = [(a, -wa, deck), (b, -wb, deck), (b, wb, deck), (a, wa, deck)]
        uv = [(q[0] / tile, q[1] / tile) for q in p]
        for i, j, m in ((0, 1, 2), (0, 2, 3)):
            out.append(face('aircraft/common/pine', [p[i], p[j], p[m]], (0, 0, 1), [uv[i], uv[j], uv[m]]))

    # the firewall, a sheet of aluminium upright behind the engine, to the section's shape
    s = section(skin, fore)
    middle = np.array((0.0, floor + 0.4))
    edge = []
    for t in np.linspace(0, 2 * np.pi, 49):
        way = np.array((np.cos(t), np.sin(t)))
        r = reach(s, middle, way)
        if r < 0:
            fail('the fuselage\'s section at x %.2f is open' % fore)
        q = middle + way * (r - INSIDE)
        edge.append((fore, q[0], max(q[1], deck)))
    centre = (fore, middle[0], middle[1])
    for a, b in zip(edge, edge[1:]):
        out.append(face('brushed_alloy', [centre, a, b], (-1, 0, 0), [(q[1] / 0.5, q[2] / 0.5) for q in (centre, a, b)]))

    # the frame: four longerons, three frames of uprights and crosspieces, and a brace in each side's bay
    def corner(at, side, z):
        return (at, side * (half_width(skin, at, z) - INSIDE - TUBE), z)

    frames = (aft, x + 0.12, fore - TUBE)
    for side in (1, -1):
        for z in (low, high):
            run = np.linspace(aft, fore - TUBE, 6)
            for a, b in zip(run, run[1:]):
                out += tube(corner(a, side, z), corner(b, side, z))
        for at in frames:
            out += tube(corner(at, side, low), corner(at, side, high))
        out += tube(corner(frames[1], side, low), corner(frames[2], side, high))
    for at in (frames[0], frames[2]):
        for z in (low, high):
            out += tube(corner(at, 1, z), corner(at, -1, z))
    # the instrument board, hung on a crosspiece under the decking; convert.sh stands the dials on it
    at = x + BOARD
    out += tube(corner(at, 1, high), corner(at, -1, high))
    p = [(at - TUBE, side, up) for side, up in ((-0.15, floor + 0.44), (0.15, floor + 0.44), (0.15, floor + 0.62),
                                                 (-0.15, floor + 0.62))]
    uv = [(q[1] / tile, q[2] / tile) for q in p]
    for i, j, m in ((0, 1, 2), (0, 2, 3)):
        out.append(face('aircraft/common/pine', [p[i], p[j], p[m]], (-1, 0, 0), [uv[i], uv[j], uv[m]]))
    return out


def outside(tris, cockpit):
    """The cockpit's corners that come out through the fuselage's skin, sideways or below: (material, corner)."""
    skin = [t.p for t in tris if t.node == 'ok']
    sections, out, seen = {}, [], set()
    for t in cockpit:
        for q in t.p:
            key = tuple(np.round(q, 3))
            if key in seen:
                continue
            seen.add(key)
            s = sections.setdefault(round(float(q[0]), 2), section(skin, round(float(q[0]), 2) + 1e-4))
            if any(reach(s, q[1:], way) < 0 for way in ((1.0, 0.0), (-1.0, 0.0), (0.0, -1.0))):
                out.append((t.material, key))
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
    write_mat(out, DIALS, ['diffusemap aircraft/%s/%s' % (NAME, DIALS), 'roughness 0', 'specularity 2'])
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

# The five colours of the printed fabric, above; below, each is paler. Dark and muted, well apart in tone, as Old
# Rhinebeck's reproduction and the photograph of E.V 138/18 show them (aces-sources photos/fokker-d8).
LOZENGE = np.array([(66, 62, 84), (72, 84, 64), (56, 76, 92), (116, 104, 72), (98, 78, 88)], float)
PALE = np.array((182, 188, 186), float)
WHITE = np.array((228, 224, 214), float)
BLACK = np.array((26, 24, 24), float)
WING = np.array((72, 80, 56), float)
WING_BROWN = np.array((92, 74, 52), float)
# Pale blue under the wing: Jay's choice (24 Dec 2026), though the reproductions and the photograph of E.V 138/18
# show the stain below as above. It stays, whatever a photograph says.
WING_UNDER = np.array((142, 160, 170), float)
CELL = 0.125                    # the printed fabric's polygons, in metres across; they are 1.7 times as long
BOLT = 1.35                     # the width of a bolt of the fabric

# Where the crosses are, in the centred axes, set by `marks` from the model.
MARKS = {}


def scramble(i, j, k):
    """A number in [0, 1) of each lattice cell (i, j), the same every time."""
    h = (i * 374761393 + j * 668265263 + k * 1274126177) & 0x7fffffff
    h = ((h ^ (h >> 13)) * 1103515245) & 0x7fffffff
    return (h >> 8) % 4096 / 4096.0


def lozenge(u, v):
    """The colour of the printed fabric at (u, v), metres: irregular six-sided patches of five colours, longer
    along v than they are wide, and leaning. It is laid in bolts BOLT wide along u, each printed from its own
    start, so that the pattern breaks at a join, which shows as a narrow darker line where the cloth overlaps
    (the Pfalz D.III's fabric, aircraft/pfalz-d3/skin.py, is drawn so)."""
    bolt = np.floor(u / BOLT).astype(np.int64)
    join = np.abs(u - np.round(u / BOLT) * BOLT)
    start = np.array([scramble(b, 7, 5) for b in range(int(bolt.min()), int(bolt.max()) + 1)])[bolt - int(bolt.min())]
    v = v + start * CELL * 5
    u = u + 0.3 * v + start * CELL * 3
    row = CELL * 1.7
    j0 = np.floor(v / row).astype(np.int64)
    best, colour = np.full(len(u), np.inf), np.zeros(len(u), np.int64)
    for dj in (-1, 0, 1):
        j = j0 + dj
        shift = (j % 2) * 0.5
        i0 = np.floor(u / CELL - shift).astype(np.int64)
        for di in (-1, 0, 1):
            i = i0 + di
            su = (i + 0.5 + shift + 0.6 * (scramble(i, j, 1) - 0.5)) * CELL
            sv = (j + 0.5 + 0.6 * (scramble(i, j, 2) - 0.5)) * row
            d = (u - su) ** 2 + (v - sv) ** 2
            near = d < best
            best = np.where(near, d, best)
            colour = np.where(near, (i * 2 + j * 3 + np.floor_divide(j, 2) + (scramble(i, j, 3) < 0.2) + bolt) % 5,
                              colour)
    return LOZENGE[colour] * (1 - 0.1 * np.clip(1 - join / 0.012, 0, 1))[:, None]


def box(u, v, a, b):
    """The distance outside (negative inside) the rectangle of half sides a and b."""
    du, dv = np.abs(u) - a, np.abs(v) - b
    return np.hypot(np.maximum(du, 0), np.maximum(dv, 0)) + np.minimum(np.maximum(du, dv), 0)


def cross(rgb, u, v, size, border=True):
    """Lays a straight-armed cross of 1918 over rgb at (u, v) from its middle: black, edged white."""
    half, arm = size / 2, size * 0.085                  # narrow arms, as E.V 138/18's
    for grow, colour in (((size * 0.035), WHITE),) * border + ((0.0, BLACK),):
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
    # the side's whole depth, as on E.V 138/18
    MARKS['fuselage'] = (x, float((near[:, 2].min() + near[:, 2].max()) / 2),
                         float(0.94 * (near[:, 2].max() - near[:, 2].min())))
    print('fuselage cross at x %.2f z %.2f (the side there from %.2f to %.2f)' % (
        x, MARKS['fuselage'][1], near[:, 2].min(), near[:, 2].max()))
    rudder = points([t for t in tris if t.node == 'ruder.001'])
    lo, hi = rudder.min(0), rudder.max(0)
    # the rudder's whole depth, as the fuselage's is the side's
    MARKS['rudder'] = (float(lo[0] + 0.45 * (hi[0] - lo[0])), float((lo[2] + hi[2]) / 2), float(0.86 * (hi[2] - lo[2])))


def paint(role, p, n, uv):
    """The colour (n, 3) of the texels of a role at places p, facing n, at chart places uv (metres)."""
    finish = ROLE[role][2]
    if isinstance(finish, tuple):
        # one even paint: at 0.08 the cowl was clouded in blotches
        return np.array(finish, float)[None].repeat(len(p), 0) * mottle(p, 0.025)[:, None]
    under = np.clip((-n[:, 2] - 0.35) / 0.2, 0, 1)[:, None]
    if finish == 'wing':
        # Streaked by brush along the chord: dark green with browner drags above; pale blue below, smooth and
        # clean, which is Jay's choice (see WING_UNDER).
        streak = lattice_noise(p * (0.6, 11.0, 4.0), 1.0, 1918)
        drag = 0.45 * np.clip((lattice_noise(p * (1.1, 5.0, 2.0), 1.0, 157) - 0.55) / 0.3, 0, 1)[:, None]
        above = (WING * (1 - drag) + WING_BROWN * drag) * (0.74 + 0.52 * streak)[:, None]
        below = WING_UNDER * mottle(p, 0.08, 0.05)[:, None]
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


def wrap_wood(tris, uv):
    """Texture coordinates on a shared wood, wrapped about each piece, its grain along its length."""
    at = [k for k, t in enumerate(tris) if t.material.startswith(('aircraft/common/spruce', 'aircraft/common/pine'))]
    p = np.array([tris[k].p for k in at])
    piece = components(p, np.zeros(len(at), int))
    tile = woods.TILE_CM / 100.0
    for label in np.unique(piece):
        mine = piece == label
        q = p[mine].reshape(-1, 3)
        middle = q.mean(0)
        axes = np.linalg.svd(q - middle)[2]
        round_ = np.hypot((q - middle) @ axes[1], (q - middle) @ axes[2]).mean()
        for k, corners in zip(np.array(at)[mine], p[mine]):
            c = corners - middle
            phi = np.arctan2(c @ axes[2], c @ axes[1])
            if np.ptp(phi) > np.pi:
                phi[phi < 0] += 2 * np.pi
            uv[k] = np.stack([c @ axes[0], phi * round_], -1) / tile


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
    tris = open_cockpit(tris, x, floor)
    tris += lining(tris, x)
    cockpit = crop_dials(models, args.out, dr1_cockpit(models, x, floor)) + structure(tris, x, floor)
    through = outside(tris, cockpit)
    if through:
        fail('%d corners of the cockpit come out through the skin: %s' % (len(through), ', '.join(
            '%s at %.2f %.2f %.2f' % (m, *q) for m, q in through[:8])))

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
        # Softened by a texel, within what is painted: the printed fabric's polygons and the crosses are drawn by
        # texel, and their slanted edges were stair-stepped close up.
        mask = (used if used.ndim == 2 else used[..., 0]).astype(float)
        soft = gaussian_filter(img.astype(float) * mask[..., None], (0.8, 0.8, 0)) / np.maximum(gaussian_filter(mask, 0.8), 1e-3)[..., None]
        img = np.where(mask[..., None] > 0, np.clip(soft, 0, 255), img).astype(img.dtype)
        save_jpeg(img, os.path.join(args.src, skin + '.jpg'))
        save_jpeg(img, os.path.join(args.out, skin + '.jpg'))
        print('wrote %s: %dx%d, %.0f%% of it used' % (skin, img.shape[1], img.shape[0], 100 * used.mean()))
    with open(os.path.join(args.src, 'atlas.json'), 'w') as f:
        json.dump(layout, f, indent=1, sort_keys=True)
        f.write('\n')

    wrap_wood(tris, uv)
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
    # parts are hidden from others by their material's name, so none of the cockpit's may be seen outside
    seen = {t.material.split('/')[-1] for t in tris[:len(tris) - len(cockpit)]}
    both = seen & {t.material.split('/')[-1] for t in cockpit}
    if both:
        fail('%s is both outside and in the cockpit' % ', '.join(sorted(both)))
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
        write_mat(args.out, skin, ['diffusemap aircraft/%s/%s' % (NAME, skin), 'roughness 1',
                                   'specularity 1'])
    borrowed = sorted({t.material for t in cockpit})
    copy_materials(models, args.out, [m for m in borrowed if m != DIALS and '/' not in m])

    open(os.path.join(args.out, 'model.cfg'), 'w').write(
        '{\n"type" "eye"\n"origin" "%s"\n}\n{\n"type" "internal"\n%s}\n' % (
            ' '.join(fmt(v) for v in eye), ''.join('"face" "%s"\n' % m for m in [m.split('/')[-1] for m in borrowed] + BORROWED)))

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
