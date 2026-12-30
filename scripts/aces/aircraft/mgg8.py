#!/usr/bin/env python3
"""
Converts one of mgg8's Sketchfab aircraft (a .glb) to the files aces expects of an aircraft: the airframe
as <name>.obj, its ailerons, elevator and rudder as parts of their own with their parts in aircraft.json,
its propeller and its spinner as propeller.obj and propeller-hub.obj, a .mat for each material, its clean
skins, and a model.cfg. It keeps ac2obj.py's OBJ conventions. Nothing is decimated or left out.

The models are alike. Their paint is a few planar textures, one to each side of the wings and the
fuselage, with faint normal maps that mark the ribs, seams and lacing; everything else, the markings too,
takes one colour of a palette. An aircraft's spec.py, <name>/spec.py, says what each colour is (its
role), and where its observer's gun, cockpit and crew are. Which pieces of the painted surfaces are
ailerons, elevator and rudder follows from their shapes and places.

Each skin is given UVs of its own, every texel one place on the model (acatlas.py), and painted for its
place: the source's paint, sampled, with its seams drawn in, or the colour its palette gives the face.
So the weathering (acdetail.py) and the ribs (acsurfaces.py) lie where they belong, on the markings as on
the paint about them. The flat colours of the engine, the guns and the small metal fittings each take a
texture of one colour.

They are posed standing on their wheels and skids, and are levelled to fly (spec.PITCH).

Usage: python3 -I mgg8.py NAME OUT [--src DIR]
  NAME    the aircraft, which has NAME/spec.py beside this script
  OUT     target/aces/models/aircraft/NAME, whose aircraft.json must exist
  --src   where the clean skins go (src/aces/aircraft/NAME of this checkout)
The download is $ACES_SOURCES/<spec.SOURCE> (default ~/Coding/aces-sources).
Needs numpy, scipy and Pillow.
"""
import argparse, collections, importlib.util, io, json, os, struct, sys
import numpy as np
from PIL import Image
from scipy import ndimage
from scipy.sparse import coo_matrix
from scipy.sparse.csgraph import connected_components

HERE = os.path.dirname(os.path.abspath(__file__))
SCRIPTS = os.path.dirname(HERE)                                     # scripts/aces
DATA = os.path.dirname(os.path.dirname(SCRIPTS))                    # this aces-data checkout
SOURCES = os.path.expanduser(os.environ.get('ACES_SOURCES', '~/Coding/aces-sources'))

sys.path.insert(0, SCRIPTS)
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..', '..', 'tools', 'aircraftfu', 'convert'))
import acjson
from acatlas import Tri, atlas, bake, fail, fmt, mottle, part_list, points, prove, save_jpeg, write_mat, write_obj

# ---------------------------------------------------------------------------------------------------
# What each role is: its skin, its class in the surfaces recipe, and its finish. 'paint' samples the
# source's paint; 'colour' takes the palette's colour; 'dial' draws an instrument's face.

ROLE = {
    'wing':          ('wings', 'ribbed', 'paint'),
    'wing mark':     ('wings', 'ribbed', 'colour'),
    'tail':          ('tail', 'ribbed', 'paint'),
    'tail mark':     ('tail', 'ribbed', 'colour'),
    'fuselage':      ('fuselage', 'fabric', 'paint'),
    'cowl':          ('fuselage', 'metal', 'paint'),
    'fuselage mark': ('fuselage', 'fabric', 'colour'),
    'spinner':       ('fuselage', 'metal', 'colour'),
    'cowl colour':   ('fuselage', 'metal', 'colour'),               # a cowl of the palette's colour
    'strut':         ('fittings', 'strut', 'colour'),
    'tyre':          ('fittings', 'tyre', 'colour'),
    'leather':       ('fittings', 'leather', 'colour'),
    'interior':      ('fittings', 'interior', 'colour'),
    'tub':           ('fittings', 'interior', 'colour'),            # a cockpit's inside, repainted (spec.PAINT)
    'radiator':      ('fittings', 'metal', 'colour'),
    'dial':          ('dials', 'gauge', 'dial'),
    'blade':         ('propeller', 'prop', 'colour'),
    'iron':          ('iron', 'fittings', 'colour'),
    'alloy':         ('alloy', 'fittings', 'colour'),
    'brass':         ('brass', 'fittings', 'colour'),
    'exhaust':       ('exhaust', 'fittings', 'colour'),
    'gunmetal':      ('gun', 'gunmetal', 'colour'),
    'observer gun':  ('parabellum', 'gunmetal', 'colour'),
    'glass':         ('glass', None, None),
}

# Each skin's atlas: its size, its margin about each chart, in texels, and its classes, each of whose
# charts are packed into a band of rows of their own (acatlas.atlas); or, a skin of one colour, `point`.
SKINS = {
    'wings': dict(size=(2048, 2048), margin=6),
    'fuselage': dict(size=(2048, 2048), margin=4),
    'tail': dict(size=(1024, 1024), margin=4),
    'fittings': dict(size=(2048, 2048), margin=3),
    'propeller': dict(size=(512, 512), margin=4),
    'dials': dict(size=(256, 256), margin=3),
    'parabellum': dict(size=(512, 512), margin=3),
    'iron': dict(size=(16, 16), margin=0, point=True),
    'alloy': dict(size=(16, 16), margin=0, point=True),
    'brass': dict(size=(16, 16), margin=0, point=True),
    'exhaust': dict(size=(16, 16), margin=0, point=True),
    'gun': dict(size=(16, 16), margin=0, point=True),
}
TRAVEL = {'elevator': 25, 'rudder': 25, 'aileron': 18}
# The source's seams, ribs and lacing, where its normal map tilts, are drawn into the paint this much darker.
SEAMS = 0.16
# The source paints a pale tape down each rib, a line a texel or two wide: how much of it is kept, 1 all of it
# and 0 none. On dark fabric in the sun the whole of it reads as white stripes. A spec's TAPES sets its own; and a
# spec's SKINS, a skin's atlas where it wants another than SKINS', as dict(wings=dict(size=(4096, 4096), margin=12)).
TAPES = 1.0
TAPE_WIDTH = 5              # texels of the source's paint: a pale line narrower than this is a tape
TAPE_OVER = (10.0, 22.0)    # how much paler than the fabric about it a line is, from none of a tape to all of one

# ---------------------------------------------------------------------------------------------------
# The source

COUNT = {'SCALAR': 1, 'VEC2': 2, 'VEC3': 3, 'VEC4': 4, 'MAT4': 16}
TYPE = {5120: np.int8, 5121: np.uint8, 5122: np.int16, 5123: np.uint16, 5125: np.uint32, 5126: np.float32}


class Glb:
    """A .glb: its JSON, its triangles in the game's axes (x nose, y left, z up, metres) and its images."""

    def __init__(self, path):
        data = open(path, 'rb').read()
        off, self.js, self.binary = 12, None, b''
        while off < len(data):
            n, kind = struct.unpack_from('<II', data, off)
            chunk = data[off + 8:off + 8 + n]
            if kind == 0x4E4F534A:
                self.js = json.loads(chunk)
            elif kind == 0x004E4942:
                self.binary = chunk
            off += 8 + n

    def accessor(self, i):
        a = self.js['accessors'][i]
        v = self.js['bufferViews'][a['bufferView']]
        t, c = TYPE[a['componentType']], COUNT[a['type']]
        size = t().itemsize * c
        stride = v.get('byteStride') or size
        raw = np.frombuffer(self.binary, np.uint8, stride * (a['count'] - 1) + size,
                            v.get('byteOffset', 0) + a.get('byteOffset', 0))
        rows = np.lib.stride_tricks.as_strided(raw, (a['count'], size), (stride, 1))
        return rows.copy().view(t).reshape(a['count'], c)

    def image(self, texture):
        v = self.js['bufferViews'][self.js['images'][self.js['textures'][texture]['source']]['bufferView']]
        data = self.binary[v.get('byteOffset', 0):v.get('byteOffset', 0) + v['byteLength']]
        return np.array(Image.open(io.BytesIO(data)).convert('RGB'))

    def meshes(self):
        """Each primitive: its material, positions, normals, UVs (glTF's, v down) and triangles."""
        axes = np.array([[0, 0, 1], [1, 0, 0], [0, 1, 0]], float)       # the model's z, x and y
        out = []

        def local(node):
            if 'matrix' in node:
                return np.array(node['matrix'], float).reshape(4, 4).T
            m = np.eye(4)
            x, y, z, w = node.get('rotation', (0, 0, 0, 1))
            r = np.array([[1 - 2 * (y * y + z * z), 2 * (x * y - z * w), 2 * (x * z + y * w)],
                          [2 * (x * y + z * w), 1 - 2 * (x * x + z * z), 2 * (y * z - x * w)],
                          [2 * (x * z - y * w), 2 * (y * z + x * w), 1 - 2 * (x * x + y * y)]])
            m[:3, :3] = r * np.array(node.get('scale', (1, 1, 1)))
            m[:3, 3] = node.get('translation', (0, 0, 0))
            return m

        def walk(i, parent):
            node = self.js['nodes'][i]
            m = parent @ local(node)
            for prim in self.js['meshes'][node['mesh']]['primitives'] if 'mesh' in node else ():
                if prim.get('mode', 4) != 4 or 'indices' not in prim:
                    fail('a primitive that is not a list of triangles')
                at = prim['attributes']
                p = (self.accessor(at['POSITION']) @ m[:3, :3].T + m[:3, 3]) @ axes.T
                n = self.accessor(at['NORMAL']) @ np.linalg.inv(m[:3, :3]) @ axes.T
                n /= np.maximum(np.linalg.norm(n, axis=1, keepdims=True), 1e-12)
                uv = self.accessor(at['TEXCOORD_0']).astype(float)
                idx = self.accessor(prim['indices']).astype(int).reshape(-1, 3)
                if np.linalg.det(m[:3, :3]) < 0:
                    idx = idx[:, [0, 2, 1]]
                out.append((prim['material'], p, n, uv, idx))
            for c in node.get('children', []):
                walk(c, m)

        for root in self.js['scenes'][self.js.get('scene', 0)]['nodes']:
            walk(root, np.eye(4))
        return out


def read_source(glb):
    """Every triangle: its corners (k, 3, 3), normals, source UVs, label (a paint material's name, or a
    palette colour as #rrggbb), and the piece it is of: the faces of one label joined at their corners."""
    materials = glb.js['materials']
    P, N, U, label = [], [], [], []
    for mi, p, n, uv, idx in glb.meshes():
        m = materials[mi]
        P.append(p[idx])
        N.append(n[idx])
        U.append(uv[idx])
        if m['name'].startswith('Palette'):
            swatches = glb.image(m['pbrMetallicRoughness']['baseColorTexture']['index'])
            h, w = swatches.shape[:2]
            mid = uv[idx].mean(axis=1) % 1
            label += ['#%02x%02x%02x' % tuple(c) for c in swatches[(mid[:, 1] * h).astype(int), (mid[:, 0] * w).astype(int)]]
        else:
            label += [m['name']] * len(idx)
    P, N, U, label = np.concatenate(P), np.concatenate(N), np.concatenate(U), np.array(label)
    _, vertex = np.unique(np.round(P.reshape(-1, 3), 4), axis=0, return_inverse=True)
    _, kind = np.unique(label, return_inverse=True)
    _, ids = np.unique(kind.repeat(3) * (vertex.max() + 1) + vertex, return_inverse=True)
    ids = ids.reshape(-1, 3)
    n = ids.max() + 1
    rows = np.concatenate([ids[:, 0], ids[:, 1]])
    cols = np.concatenate([ids[:, 1], ids[:, 2]])
    _, comp = connected_components(coo_matrix((np.ones(len(rows)), (rows, cols)), shape=(n, n)), directed=False)
    return P, N, U, label, comp[ids[:, 0]]


def sample(image, uv):
    """An image's colour (n, 3) at glTF UVs, bilinear."""
    h, w = image.shape[:2]
    x, y = (uv[:, 0] % 1) * w - 0.5, (uv[:, 1] % 1) * h - 0.5
    x0, y0 = np.floor(x).astype(int), np.floor(y).astype(int)
    fx, fy = (x - x0)[:, None], (y - y0)[:, None]
    at = lambda i, j: image[j % h, i % w].astype(float)
    return ((at(x0, y0) * (1 - fx) + at(x0 + 1, y0) * fx) * (1 - fy)
            + (at(x0, y0 + 1) * (1 - fx) + at(x0 + 1, y0 + 1) * fx) * fy)


def untaped(image, keep):
    """A paint with `keep` of its pale tapes: the lines narrower than TAPE_WIDTH that stand TAPE_OVER paler than the
    fabric about them. The fabric's own edges, fainter, stay as they are."""
    paint = image.astype(float)
    fabric = np.dstack([ndimage.grey_opening(paint[..., c], size=TAPE_WIDTH, mode='wrap') for c in range(3)])
    over = (paint - fabric).mean(-1)
    tape = np.clip((over - TAPE_OVER[0]) / (TAPE_OVER[1] - TAPE_OVER[0]), 0, 1)[..., None]
    return paint - (1 - keep) * tape * (paint - fabric)


def split(P, N, U, d):
    """A face cut where d, linear across it, is zero: the triangles of its part where d >= 0 and of its
    part where d <= 0, each [(positions, normals, UVs)], in its winding."""
    halves = []
    for keep in (1, -1):
        poly = []       # (position, normal, uv)
        for a in range(3):
            b = (a + 1) % 3
            if keep * d[a] >= 0:
                poly.append((P[a], N[a], U[a]))
            if d[a] * d[b] < 0:
                t = d[a] / (d[a] - d[b])
                poly.append(tuple(c[a] + (c[b] - c[a]) * t for c in (P, N, U)))
        halves.append([[np.array([poly[0][c], poly[m][c], poly[m + 1][c]]) for c in range(3)]
                       for m in range(1, len(poly) - 1)])
    return halves


def cut(P, N, U, label, piece, spec):
    """Cuts the control surfaces that the source has welded into their wings out of them, along the hinge:
    spec.CUTS, each (test(label, lo, hi) of the pieces, the hinge's x, the |y| outboard of which it lies).
    The faces that cross the hinge are split there, and those aft of it are pieces of their own. A fourth
    value is how far nose up the source stands, in degrees: the hinge's x is then the levelled aircraft's,
    for a hinge that the source's paint draws square to its wing, where the wing's rise would slant a cut
    made at one x of the source."""
    P, N, U, label, piece = list(P), list(N), list(U), list(label), list(piece)
    for test, x, outboard, *stands in getattr(spec, 'CUTS', ()):
        along = np.array((np.cos(np.radians(stands[0])), 0.0, np.sin(np.radians(stands[0]))) if stands else (1.0, 0.0, 0.0))
        q = np.array(P)
        k = np.array(piece)
        chosen = [j for j in np.unique(k) if test(label[int(np.nonzero(k == j)[0][0])], q[k == j].reshape(-1, 3).min(0),
                                                 q[k == j].reshape(-1, 3).max(0))]
        if not chosen:
            fail('no piece to cut at x %g' % x)
        for j in chosen:
            fresh = {side: max(piece) + n for n, side in ((1, 1), (2, -1))}
            for i in np.nonzero(k == j)[0]:
                v = np.array(P[i])
                if np.abs(v[:, 1]).min() < outboard - 0.005:
                    continue
                side = 1 if v[:, 1].mean() > 0 else -1
                d = v @ along - x
                if d.max() <= 1e-4:
                    piece[i] = fresh[side]
                elif d.min() < -1e-4:
                    ahead, aft = split(P[i], N[i], U[i], d)
                    faces = [(f, piece[i]) for f in ahead] + [(f, fresh[side]) for f in aft]
                    for face, to in faces[1:]:
                        P.append(face[0]), N.append(face[1]), U.append(face[2])
                        label.append(label[i]), piece.append(to)
                    (P[i], N[i], U[i]), piece[i] = faces[0]
    return np.array(P), np.array(N), np.array(U), np.array(label), np.array(piece)


def window(P, N, U, label, piece, spec):
    """Cuts spec.WINDOWS through the faces of their colours, each (colour, x from, x to, half the width,
    the walls' colour), in the source's frame: what of each face lies outside the window remains, and walls
    close the window's four sides between the skins above and below, so that no one sees into them."""
    P, N, U, label, piece = list(P), list(N), list(U), list(label), list(piece)
    gone = set()
    for colour, x0, x1, half, wall in getattr(spec, 'WINDOWS', ()):
        chosen = [i for i in range(len(P)) if label[i] == colour]
        if not chosen:
            fail('no face of %s to cut a window through' % colour)
        for i in chosen:
            left, out = [(P[i], N[i], U[i])], []
            for axis, sign, at in ((0, -1, x0), (0, 1, x1), (1, -1, -half), (1, 1, half)):
                within = []
                for face in left:
                    outside, rest = split(*face, sign * (face[0][:, axis] - at))
                    out += outside
                    within += rest
                left = within
            if not left:        # none of it lies in the window
                continue
            if not out:         # all of it does
                gone.add(i)
                continue
            P[i], N[i], U[i] = out[0]
            for face in out[1:]:
                P.append(face[0]), N.append(face[1]), U.append(face[2])
                label.append(label[i]), piece.append(piece[i])

        # the walls, each between the cut edges of the upper and lower skins along one side
        skins = [i for i in range(len(P)) if label[i] == colour and i not in gone]
        own = max(piece) + 1
        sides = ((0, x0, 1, -half, half, 1), (0, x1, 1, -half, half, -1),
                 (1, -half, 0, x0, x1, 1), (1, half, 0, x0, x1, -1))
        for axis, at, along, lo, hi, inward in sides:
            edges = []
            for way in (1, -1):
                q = np.array([v for i in skins if np.sign(np.mean(N[i][:, 2])) == way for v in P[i]
                              if abs(v[axis] - at) < 1e-5 and lo - 1e-5 <= v[along] <= hi + 1e-5])
                if len(q) < 2:
                    fail('the window at %g of axis %d has no edge to wall' % (at, axis))
                edges.append(q[np.argsort(q[:, along])])
            top, bottom = edges
            stations = np.unique(np.round(np.concatenate([top[:, along], bottom[:, along], (lo, hi)]), 4))
            corner = np.zeros((2, len(stations), 3))
            corner[..., axis], corner[..., along] = at, stations
            for k, edge in enumerate(edges):
                corner[k, :, 2] = np.interp(stations, edge[:, along], edge[:, 2])
            normal = np.zeros(3)
            normal[axis] = inward
            for j in range(len(stations) - 1):
                a, b, c, d = corner[0, j], corner[0, j + 1], corner[1, j + 1], corner[1, j]
                for p in ((a, b, c), (a, c, d)):
                    p = np.array(p)
                    g = np.cross(p[1] - p[0], p[2] - p[0])
                    if np.linalg.norm(g) < 1e-9:
                        continue
                    if g @ normal < 0:
                        p = p[[0, 2, 1]]
                    P.append(p), N.append(np.tile(normal, (3, 1))), U.append(np.zeros((3, 2)))
                    label.append(wall), piece.append(own)
    keep = [i for i in range(len(P)) if i not in gone]
    return tuple(np.array(a)[keep] for a in (P, N, U, label, piece))


def line(P, N, U, label, piece, role, spec):
    """A cabin's inside: the source's walls have one face, outward, so that from within they are not
    there. spec.LINING, (lo, hi), lines the painted fuselage within that box with faces turned in."""
    if not hasattr(spec, 'LINING'):
        return P, N, U, label, piece, role
    lo, hi = np.array(spec.LINING, float)
    wall = np.array([not s.startswith('#') for s in label]) & (role == 'fuselage')
    at = np.nonzero(wall & np.all((P >= lo) & (P <= hi), axis=(1, 2)))[0]
    turned = [0, 2, 1]
    inside = P[at][:, turned] - 0.008 * N[at][:, turned]
    _, ks = np.unique(piece[at], return_inverse=True)
    return (np.concatenate([P, inside]), np.concatenate([N, -N[at][:, turned]]),
            np.concatenate([U, U[at][:, turned]]), np.concatenate([label, np.full(len(at), spec.LINING_PAINT)]),
            np.concatenate([piece, piece.max() + 1 + ks]), np.concatenate([role, np.full(len(at), 'tub', object)]))


# ---------------------------------------------------------------------------------------------------
# Roles

def pieces(P, piece):
    for k in np.unique(piece):
        at = np.nonzero(piece == k)[0]
        q = P[at].reshape(-1, 3)
        yield at, q.min(0), q.max(0)


def surfaces(P, label, piece, spec):
    """The painted surfaces' pieces, sorted: each face's role among the paint ('wing', 'tail',
    'fuselage', 'cowl'), and the control surfaces, by name, as the faces of each. An aileron is a painted
    piece of a short chord that lies outboard on a wing; the elevator and rudder are the aftmost
    horizontal and upright pieces."""
    role = np.full(len(P), None, object)
    painted = np.array([not s.startswith('#') for s in label])
    found = [(at, lo, hi) for at, lo, hi in pieces(P, piece) if painted[at[0]]]
    half = max(hi[1] for _, _, hi in found)
    tail = [(at, lo, hi) for at, lo, hi in found if (lo[0] + hi[0]) / 2 < spec.TAIL_X]
    flat = [t for t in tail if t[2][2] - t[1][2] < 0.6 * (t[2][1] - t[1][1])]
    upright = [t for t in tail if t[2][1] - t[1][1] < 0.3]
    elevator = min(hi[0] for _, _, hi in flat)          # the aftmost flat piece's leading edge
    rudder = min(hi[0] for _, _, hi in upright)
    parts = collections.defaultdict(list)
    for at, lo, hi in found:
        mid, size = (lo + hi) / 2, hi - lo
        if mid[0] < spec.TAIL_X:
            role[at] = 'tail'
            if size[2] < 0.6 * size[1] and hi[0] < elevator + 0.05:
                parts['elevator'] += list(at)
            elif size[1] < 0.3 and hi[0] < rudder + 0.05:
                parts['rudder'] += list(at)
        elif abs(mid[1]) > 0.35 * half or size[1] > half:
            role[at] = 'wing'
            if abs(mid[1]) > 0.35 * half and size[0] < spec.AILERON_CHORD and size[1] < 0.7 * half:
                name = 'aileron-' + ('left' if mid[1] > 0 else 'right')
                parts[name + ('' if mid[2] > spec.UPPER_Z else '-2')] += list(at)
        else:
            role[at] = 'fuselage'
    cowl = (role == 'fuselage') & (P[..., 0].mean(axis=1) > spec.COWL_X)
    role[cowl] = 'cowl'
    for prefix, what in getattr(spec, 'PAINTED', {}).items():
        role[painted & np.array([s.startswith(prefix) for s in label])] = what
    if hasattr(spec, 'CONTROLS'):
        # named by the aircraft, piece by piece, where the rules of shape do not serve
        parts = collections.defaultdict(list)
        for at, lo, hi in found:
            name = spec.CONTROLS(label[at[0]], lo, hi)
            if name:
                parts[name] += list(at)
    return role, {k: np.array(v) for k, v in parts.items()}


def reached(o, d, tri, reach):
    """Which of the rays from o along d, each (n, 3), meet a triangle of tri (m, 3, 3) within reach."""
    out = np.zeros(len(o), bool)
    a, e1, e2 = tri[:, 0], tri[:, 1] - tri[:, 0], tri[:, 2] - tri[:, 0]
    for i in range(0, len(o), 256):
        oo, dd = o[i:i + 256, None], d[i:i + 256, None]
        h = np.cross(dd, e2[None])
        det = (e1[None] * h).sum(-1)
        ok = np.abs(det) > 1e-10
        f = ok / np.where(ok, det, 1.0)
        rel = oo - a[None]
        u = f * (rel * h).sum(-1)
        q = np.cross(rel, e1[None])
        v = f * (q * dd).sum(-1)
        t = f * (q * e2[None]).sum(-1)
        out[i:i + 256] = (ok & (u >= -1e-6) & (v >= -1e-6) & (u + v <= 1 + 1e-6) & (t > 0) & (t <= reach)).any(1)
    return out


def facing(P):
    """Each face's unit normal, by its winding."""
    n = np.cross(P[:, 1] - P[:, 0], P[:, 2] - P[:, 0])
    return n / np.maximum(np.linalg.norm(n, axis=1, keepdims=True), 1e-12)


def outward(P, N, U, role, piece):
    """Turns out, in place, the markings that the source winds into the surface they lie on, where the game,
    which draws no face from behind, shows none of them: of its roundels, most. A piece most of whose faces
    have the paint ahead of them, within 2 cm, and not behind, is turned, but for the faces that already
    look away from it."""
    marks = np.isin(role, ['wing mark', 'tail mark', 'fuselage mark'])
    paint = P[np.isin(role, ['wing', 'tail', 'fuselage', 'cowl'])]
    lo, hi = paint.min(1), paint.max(1)
    turned = 0
    for k in np.unique(piece[marks]):
        at = np.nonzero(marks & (piece == k))[0]
        q = P[at].reshape(-1, 3)
        near = paint[np.all((hi >= q.min(0) - 0.02) & (lo <= q.max(0) + 0.02), axis=1)]
        if not len(near):
            continue
        centre, out = P[at].mean(axis=1), facing(P[at])
        ahead, behind = reached(centre, out, near, 0.02), reached(centre, -out, near, 0.02)
        inward, away = ahead & ~behind, behind & ~ahead
        if inward.sum() > away.sum():
            at = at[~away]
            P[at], U[at], N[at] = P[at][:, [0, 2, 1]], U[at][:, [0, 2, 1]], -N[at][:, [0, 2, 1]]
            turned += len(at)
    print('turned %d faces of the markings out of their surfaces' % turned)


def covers(tri, p):
    """Which of the points p (n, 2) lie on any of the flat triangles tri (m, 3, 2)."""
    out = np.zeros(len(p), bool)
    a, e1, e2 = tri[:, 0], tri[:, 1] - tri[:, 0], tri[:, 2] - tri[:, 0]
    det = e1[:, 0] * e2[:, 1] - e1[:, 1] * e2[:, 0]
    ok = np.abs(det) > 1e-9
    a, e1, e2, det = a[ok], e1[ok], e2[ok], det[ok]
    for i in range(0, len(p), 256):
        rel = p[i:i + 256, None] - a[None]
        u = (rel[..., 0] * e2[:, 1] - rel[..., 1] * e2[:, 0]) / det
        v = (e1[:, 0] * rel[..., 1] - e1[:, 1] * rel[..., 0]) / det
        out[i:i + 256] = ((u >= -1e-6) & (v >= -1e-6) & (u + v <= 1 + 1e-6)).any(1)
    return out


def assign(P, N, U, label, piece, spec):
    """Each face's role, and the parts: the control surfaces with the markings that lie on them, and their
    painted faces alone, from which their hinges are found. The markings are turned outward, and cut at
    the hinges, so the faces, their normals, UVs, labels and pieces are returned anew."""
    # pieces that an aircraft leaves out, as a unit's markings (spec.REMOVE: tests of (colour, lo, hi, triangles))
    remove = getattr(spec, 'REMOVE', ())
    if remove:
        gone = np.zeros(len(P), bool)
        for at, lo, hi in pieces(P, piece):
            if label[at[0]].startswith('#') and any(test(label[at[0]], lo, hi, len(at)) for test in remove):
                gone[at] = True
        P, N, U, label, piece = (a[~gone] for a in (P, N, U, label, piece))
    role, skins = surfaces(P, label, piece, spec)

    for at, lo, hi in pieces(P, piece):
        colour = label[at[0]]
        if not colour.startswith('#'):
            continue
        mid = (lo + hi) / 2
        what = next((r for r, test in spec.PLACES if test(colour, lo, hi, len(at))), None) or spec.COLOURS.get(colour)
        if what is None:
            fail('no role for the colour %s (a piece at %.2f %.2f %.2f, %d triangles)' % (colour, *mid, len(at)))
        if what == 'marking':
            what = ('tail mark' if mid[0] < spec.TAIL_X else
                    'wing mark' if abs(mid[1]) > spec.WING_Y else 'fuselage mark')
        role[at] = what
    outward(P, N, U, role, piece)

    # The markings on a control surface move with it: those lying as it does, flat or upright, within its
    # bounds, aft of its hinge or on a horn that stands ahead of it. A marking across the hinge is cut there.
    P, N, U, label, piece, role = list(P), list(N), list(U), list(label), list(piece), list(role)
    parts = dict(skins)
    for name, faces in skins.items():
        painted = np.array([P[i] for i in faces])
        lo, hi = painted.reshape(-1, 3).min(0), painted.reshape(-1, 3).max(0)
        upright = name.startswith('rudder')
        along = 2 if upright else 1
        slope, offset = hinge(painted.reshape(-1, 3), name.split('-')[0])
        reach = np.array((0.02, 0.06, 0.02) if upright else (0.02, 0.02, 0.12))

        def lying():
            """The markings' faces that lie on this surface's side of their piece's bounds."""
            q = np.array(P)
            marks = np.nonzero(np.isin(role, ['wing mark', 'tail mark']))[0]
            flat = np.abs(facing(q[marks])[:, 1 if upright else 2]) > 0.6
            return marks[flat]

        for i in lying():
            v = P[i]
            if np.any(v.max(0) < lo - reach) or np.any(v.min(0) > hi + reach):
                continue
            d = v[:, 0] - (slope * v[:, along] + offset)
            if d.max() > 1e-4 and d.min() < -1e-4:
                halves = split(P[i], N[i], U[i], d)
                cuts = halves[0] + halves[1]
                for face in cuts[1:]:
                    P.append(face[0]), N.append(face[1]), U.append(face[2])
                    label.append(label[i]), piece.append(piece[i]), role.append(role[i])
                P[i], N[i], U[i] = cuts[0]
        marks = lying()
        centre = np.array([P[i].mean(0) for i in marks])
        within = np.all((centre >= lo - reach) & (centre <= hi + reach), axis=1)
        marks, centre = marks[within], centre[within]
        aft = centre[:, 0] <= slope * centre[:, along] + offset
        on = marks[aft | covers(painted[..., (0, along)], centre[:, (0, along)])]
        parts[name] = np.concatenate([faces, on])
    claimed = np.concatenate(list(parts.values()))
    if len(claimed) != len(np.unique(claimed)):
        fail('a face is claimed by two control surfaces')
    return (np.array(P), np.array(N), np.array(U), np.array(label), np.array(piece), np.array(role, object),
            parts, skins)


# ---------------------------------------------------------------------------------------------------
# Hinges

def hinge_line(p, along, forward=0):
    """The hinge of a control surface, from its front edge: the line that the foremost points of the most of its
    bands along `along` lie on, to 3 cm, which its balances, standing proud of it, do not."""
    s = p[:, along]
    at, front = [], []
    for s0 in np.arange(s.min(), s.max(), 0.1):
        band = p[(s >= s0) & (s < s0 + 0.1)]
        if len(band):
            at.append(s0 + 0.05)
            front.append(band[:, forward].max())
    at, front = np.array(at), np.array(front)
    best = np.abs(front - np.median(front)) < 0.03
    for i in range(len(at)):
        for j in range(i + 1, len(at)):
            slope = (front[j] - front[i]) / (at[j] - at[i])
            near = np.abs(front - front[i] - slope * (at - at[i])) < 0.03
            if near.sum() > best.sum():
                best = near
    slope, offset = np.polyfit(at[best], front[best], 1) if best.sum() > 1 else (0.0, np.median(front))
    return float(slope), float(offset), float((s.min() + s.max()) / 2)


def hinge(p, driver):
    """The slope and offset of a control surface's hinge, from its painted corners p: x at its height, for
    the rudder, or along its span; the elevator's is square across."""
    slope, offset, mid = hinge_line(p, 2 if driver == 'rudder' else 1)
    return (0.0, offset + slope * mid) if driver == 'elevator' else (slope, offset)


def hinges(P, skins):
    """Each part's (name, driver, pivot, axis, travel), from the foremost edge of its painted faces: a
    marking cut or claimed with it stands nowhere ahead of them."""
    cfg = []
    for name in sorted(skins):
        p = P[skins[name]].reshape(-1, 3)
        driver = name.split('-')[0]
        t = TRAVEL[driver]
        slope, offset = hinge(p, driver)
        if driver == 'rudder':
            z = float((p[:, 2].min() + p[:, 2].max()) / 2)
            pivot = (slope * z + offset, float(p[:, 1].mean()), z)
            axis, travel = np.array([slope, 0.0, 1.0]), [(-1, -t), (1, t)]
        else:
            y = 0.0 if driver == 'elevator' else float((p[:, 1].min() + p[:, 1].max()) / 2)
            pivot = (slope * y + offset, y, float(np.median(p[:, 2])))
            axis = np.array([slope, 1.0, 0.0])
            sign = 1 if 'right' in name else -1
            travel = [(-1, -sign * t), (1, sign * t)] if driver == 'aileron' else [(-1, -t), (1, t)]
        cfg.append((name, driver, pivot, axis / np.linalg.norm(axis), travel))
    return cfg


# ---------------------------------------------------------------------------------------------------
# The observer's gun

def guns(P, role, piece, spec):
    """The observers' guns, by name, as the faces of each: a spec with more than one, its GUNS, tells them
    apart by where their pieces are."""
    which = getattr(spec, 'GUNS', [('observer', lambda mid: True)])
    out = collections.defaultdict(list)
    for at, lo, hi in pieces(P, piece):
        if role[at[0]] == 'observer gun':
            out[next(name for name, test in which if test((lo + hi) / 2))] += list(at)
    return {name: np.array(faces) for name, faces in out.items()}


def level(P, N, faces, stock, name, spec):
    """Turns an observer's gun, stowed tilted, level and pointing ahead about its middle, in place, for
    acweapon.py to lift; returns where his hand grips it. Its muzzle is at the far end from its stock."""
    p = P[faces].reshape(-1, 3)
    middle = p.mean(0)
    _, _, axes = np.linalg.svd(p - middle, full_matrices=False)
    d = axes[0] if axes[0] @ (middle - P[stock].reshape(-1, 3).mean(0)) > 0 else -axes[0]
    if d[0] < 0:        # stowed aft: turned about first
        turn = np.array([-1.0, -1.0, 1.0])
        P[faces] = (P[faces] - middle) * turn + middle
        N[faces] = N[faces] * turn
        d = d * turn
    # turned about the axis square to the barrel and the nose, through the angle between them
    ahead = np.array([1.0, 0.0, 0.0])
    k = np.cross(d, ahead)
    s, c = np.linalg.norm(k), float(d @ ahead)
    k = k / max(s, 1e-12)
    K = np.array([[0, -k[2], k[1]], [k[2], 0, -k[0]], [-k[1], k[0], 0]])
    R = np.eye(3) + s * K + (1 - c) * (K @ K)
    P[faces] = (P[faces] - middle) @ R.T + middle
    N[faces] = N[faces] @ R.T
    p = P[faces].reshape(-1, 3)
    front = p[p[:, 0] > p[:, 0].max() - 0.05]
    grip = (p[:, 0].min() + spec.GRIP[0], front[:, 1].mean(), front[:, 2].mean() + spec.GRIP[1])
    print('%s gun: levelled from %.0f degrees' % (name, np.degrees(np.arccos(np.clip(c, -1, 1)))))
    return np.array(grip), p.min(0), p.max(0)


# ---------------------------------------------------------------------------------------------------
# The propellers

def propellers(P, piece, spinning):
    """Each propeller's (suffix, faces): the pieces of blades and spinners whose middles lie within 2.5 m
    of one another, seen from above. Its suffix is its side, '-left', '-right' or none amidships, and
    '-rear' behind another on that side; in that order, the foremost first."""
    spinning = np.array(spinning)
    ks = np.unique(piece[spinning])
    middle = np.array([P[spinning[piece[spinning] == k]].reshape(-1, 3).mean(0)[:2] for k in ks])
    near = np.linalg.norm(middle[:, None] - middle[None], axis=2) < 2.5
    _, group = connected_components(coo_matrix(near), directed=False)
    found = []
    for g in np.unique(group):
        x, y = middle[group == g].mean(0)
        found.append((float(x), 1 if y > 0.5 else -1 if y < -0.5 else 0,
                      [int(k) for k in spinning[np.isin(piece[spinning], ks[group == g])]]))
    out = []
    for x, side, faces in found:
        ahead = sum(1 for x2, side2, _ in found if side2 == side and x2 > x)
        out.append((ahead, -side, {1: '-left', -1: '-right', 0: ''}[side] + ('-rear' if ahead else ''), faces))
    return [(suffix, faces) for _, _, suffix, faces in sorted(out, key=lambda o: o[:2])]


# ---------------------------------------------------------------------------------------------------
# A panel for a cockpit that has none

def panel(spec):
    """A wooden board across the cockpit, at spec.PANEL, with three dials on its face to the pilot: its
    faces' corners, normals, labels, pieces (from 0) and roles."""
    x, y, z = spec.PANEL
    P, N, label, piece, role = [], [], [], [], []

    def quad(corners, normal, colour, what, k):
        for i, j, m in ((0, 1, 2), (0, 2, 3)):
            P.append([corners[i], corners[j], corners[m]])
            N.append([normal] * 3)
            label.append(colour)
            piece.append(k)
            role.append(what)

    half, tall, deep = 0.21, 0.075, 0.01
    lo, hi = np.array((x - deep, y - half, z - tall)), np.array((x + deep, y + half, z + tall))
    for axis in range(3):
        for side in (0, 1):
            u, v = (axis + 1) % 3, (axis + 2) % 3
            corner = lambda a, b: np.where(np.arange(3) == axis, (lo, hi)[side][axis],
                                           np.where(np.arange(3) == u, (lo, hi)[a][u], (lo, hi)[b][v]))
            order = ((0, 0), (1, 0), (1, 1), (0, 1)) if side else ((0, 0), (0, 1), (1, 1), (1, 0))
            normal = np.where(np.arange(3) == axis, 1.0 if side else -1.0, 0.0)
            quad([corner(a, b) for a, b in order], normal, '#6b4526', 'interior', 0)
    for k, (across, up, r) in enumerate(((0.0, 0.005, 0.042), (0.125, 0.0, 0.03), (-0.125, 0.0, 0.03))):
        middle = np.array((x - deep - 0.003, y + across, z + up))
        rim = [middle + (0, r * np.cos(a), r * np.sin(a)) for a in np.linspace(0, 2 * np.pi, 25)]
        for a, b in zip(rim, rim[1:]):
            P.append([middle, b, a])
            N.append([(-1.0, 0.0, 0.0)] * 3)
            label.append('#dfd9c2')
            piece.append(1 + k)
            role.append('dial')
    return (np.array(P), np.array(N), np.array(label), np.array(piece), np.array(role, object))


# ---------------------------------------------------------------------------------------------------

def load_spec(name):
    spec = importlib.util.spec_from_file_location('spec', os.path.join(HERE, name, 'spec.py'))
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def main():
    ap = argparse.ArgumentParser(description=__doc__.split('\n\n')[0])
    ap.add_argument('name')
    ap.add_argument('out')
    ap.add_argument('--src')
    args = ap.parse_args()
    name, out = args.name, args.out
    src = args.src or os.path.join(DATA, 'src', 'aces', 'aircraft', name)
    spec = load_spec(name)
    os.makedirs(out, exist_ok=True)
    os.makedirs(src, exist_ok=True)
    if not os.path.exists(acjson.aircraft_json(out)):
        fail('%s has no aircraft.json to write the parts into' % out)

    glb = Glb(os.path.join(SOURCES, spec.SOURCE))
    P, N, U, label, piece = cut(*read_source(glb), spec)
    P, N, U, label, piece = window(P, N, U, label, piece, spec)
    # faces that lie in the very plane of others, to flicker against them, stand proud of them (spec.PROUD)
    for shade, proud in getattr(spec, 'PROUD', {}).items():
        P[label == shade] += proud * N[label == shade]
    P, N, U, label, piece, role, parts, skins = assign(P, N, U, label, piece, spec)
    P, N, U, label, piece, role = line(P, N, U, label, piece, role, spec)
    # the model stands on its wheels and skid, nose up: levelled, its thrust line along x
    c, s = np.cos(np.radians(spec.PITCH)), np.sin(np.radians(spec.PITCH))
    R = np.array([[c, 0, s], [0, 1, 0], [-s, 0, c]])
    P, N = P @ R.T, N @ R.T
    P[role == 'dial'] += (getattr(spec, 'DIAL_PROUD', 0.0), 0.0, 0.0)
    grips = {}
    for gun, faces in guns(P, role, piece, spec).items():
        stock = faces[np.isin(label[faces], spec.STOCKS)]
        grips[gun] = level(P, N, faces, stock, gun, spec)

    if hasattr(spec, 'PANEL'):
        q, n, names, ks, what = panel(spec)
        P, N, U = np.concatenate([P, q]), np.concatenate([N, n]), np.concatenate([U, np.zeros((len(q), 3, 2))])
        label, role = np.concatenate([label, names]), np.concatenate([role, what])
        piece = np.concatenate([piece, piece.max() + 1 + ks])

    centre = np.round((P.reshape(-1, 3).min(0) + P.reshape(-1, 3).max(0)) / 2, 4)
    # to 0.1 mm, so that what is written reads back exactly (acatlas.prove compares to 0.1 mm)
    P, N = np.round(P - centre, 4), np.round(N, 4)

    # each face a Tri: its node the role's skin, so that acatlas charts its pieces apart; its uv the source's
    keys = ['%s %d' % (r, k) for r, k in zip(role, piece)]
    tris = [Tri(keys[i], role[i], ROLE[role[i]][0], P[i], N[i], U[i]) for i in range(len(P))]

    # the paint, sampled, its seams drawn in; and the colour of each piece of one colour
    tapes = getattr(spec, 'TAPES', TAPES)
    paint_of, seams_of = {}, {}
    for m in glb.js['materials']:
        if not m['name'].startswith('Palette'):
            paint_of[m['name']] = glb.image(m['pbrMetallicRoughness']['baseColorTexture']['index'])
            if tapes != 1.0:
                paint_of[m['name']] = untaped(paint_of[m['name']], tapes)
            if 'normalTexture' in m:
                seams_of[m['name']] = glb.image(m['normalTexture']['index'])
    dials = {}
    for k in np.unique(piece[role == 'dial']):
        q = P[piece == k].reshape(-1, 3)
        dials[k] = ((q.min(0) + q.max(0)) / 2, (q[:, 1].max() - q[:, 1].min()) / 2)

    # each face's palette colour, or the one that its aircraft paints its role
    shown = label.copy()
    for what, to in getattr(spec, 'PAINT', {}).items():
        shown[role == what] = to
    # the top of what the source paints a colour that it should not be (spec.REPAINT); its underside keeps it
    for of, to in getattr(spec, 'REPAINT', {}).items():
        shown[(label == of) & (N[..., 2].mean(-1) > 0)] = to
    colour = np.array([[int(s[k:k + 2], 16) for k in (1, 3, 5)] if s.startswith('#') else (0, 0, 0)
                       for s in shown], float)

    def texels(how, p, n, at):
        """The colour of texels of a finish at places p, with `at` their faces' source UVs and, third, which
        face each is."""
        face = np.rint(at[:, 2]).astype(int)
        if how == 'colour':
            return colour[face] * mottle(p, 0.08)[:, None]
        if how.startswith('dial '):
            return dial(p, *dials[int(how[5:])], int(how[5:]))
        rgb = sample(paint_of[how], at[:, :2])
        if how in seams_of:
            tilt = sample(seams_of[how], at[:, :2])[:, :2] - 128
            rgb = rgb * (1 - SEAMS * np.clip(np.hypot(*tilt.T) / 8, 0, 1))[:, None]
        return rgb * mottle(p, 0.06)[:, None]

    def finish(i):
        """How face i is painted: the name of the paint it samples, its palette's colour, or a dial's face."""
        kind = ROLE[role[i]][2]
        return label[i] if kind == 'paint' else 'dial %d' % piece[i] if kind == 'dial' else 'colour'

    # The UVs, each skin's own, and its paint: each texel's colour from its face's source. acatlas.bake
    # paints by role, so each face's role to it is its finish.
    uv = np.zeros((len(tris), 3, 2))
    layout = {}
    for skin, how in SKINS.items():
        how = dict(how, **getattr(spec, 'SKINS', {}).get(skin, {}))
        idx = [k for k, t in enumerate(tris) if t.material == skin]
        if not idx:
            continue
        sub = [tris[k] for k in idx]
        classes = sorted({ROLE[t.role][1] for t in sub})
        u, px, scale, bands = atlas(sub, skin, dict(how, classes=classes), lambda t: ROLE[t.role][1])
        layout[skin] = {c: list(b) for c, b in bands.items()}
        uv[idx] = u
        baked = [t._replace(role=finish(i)) for t, i in zip(sub, idx)]
        at = np.array([np.column_stack([t.uv, (i, i, i)]) for t, i in zip(sub, idx)])
        img, used = bake(baked, px, at, how['size'], texels)
        save_jpeg(img, os.path.join(src, skin + '.jpg'))
        save_jpeg(img, os.path.join(out, skin + '.jpg'))
        print('wrote %s: %dx%d, %.0f%% of it used' % (skin, img.shape[1], img.shape[0], 100 * used.mean()))
    with open(os.path.join(src, 'atlas.json'), 'w') as f:
        json.dump(layout, f, indent=1, sort_keys=True)
        f.write('\n')
    glass = [k for k, t in enumerate(tris) if t.material == 'glass']
    uv[glass] = 0.5

    # the parts, and each propeller and its spinner about their hub
    spinning = [k for k, t in enumerate(tris) if t.role in ('blade', 'spinner')]
    props = []          # (file, its blades, its spinner, its hub, its radius)
    for suffix, mine in propellers(P, piece, spinning):
        blades = [k for k in mine if tris[k].role == 'blade']
        spun = [k for k in mine if tris[k].role == 'spinner']
        bp = points([tris[k] for k in blades])
        hub = np.round((bp.min(0) + bp.max(0)) / 2, 4)
        if suffix in ('', '-rear'):
            hub[1] = 0.0
        props.append(('propeller' + suffix, blades, spun, hub, float(np.max(np.linalg.norm(bp[:, 1:] - hub[1:], axis=1)))))
    cfg = hinges(P, skins)
    lifted = set(np.concatenate(list(parts.values())).tolist())
    airframe = [k for k in range(len(tris)) if k not in lifted and k not in set(spinning)]

    files = []

    def emit(file, ks, origin, what):
        path = os.path.join(out, file)
        write_obj(path, name, [tris[k] for k in ks], uv[ks], origin, '%s of mgg8\'s %s by scripts/aces/aircraft/mgg8.py%s' % (
            what, spec.TITLE, ', its hub at the origin' if np.any(origin) else ''))
        files.append((path, origin))

    emit(name + '.obj', airframe, np.zeros(3), 'The %s, less its control surfaces,' % spec.TITLE)
    for part in sorted(parts):
        emit(part + '.obj', sorted(parts[part].tolist()), np.zeros(3), part)
    for file, blades, spun, hub, radius in props:
        emit(file + '.obj', blades, hub, 'the propeller')
        if spun:
            emit(file + '-hub.obj', spun, hub, 'the spinner')
    prove(tris, files)
    acjson.write_flat(acjson.aircraft_json(out), part_list(cfg))
    for part, driver, pivot, axis, table in cfg:
        print('part %s: pivot %s axis %s' % (part, ' '.join(fmt(v) for v in pivot), ' '.join(fmt(v) for v in axis)))

    # the materials: each skin's (acsurfaces.py and acdetail.py write their maps and values), and glass
    used = sorted({t.material for t in tris} - {'glass'})
    for skin in used:
        write_mat(out, skin, ['diffusemap aircraft/%s/%s' % (name, skin), 'roughness 1', 'hardness 1', 'specularity 1'])
    if glass:
        Image.new('RGBA', (16, 16), spec.GLASS).save(os.path.join(out, 'glass.png'))
        write_mat(out, 'glass', ['diffusemap aircraft/%s/glass' % name, 'roughness 0', 'hardness 3',
                                 'specularity 6', 'surface "blend_100"', '{', '\tenvmap sky', '}'])

    eye = np.round(np.array(spec.EYE) - centre, 3) + 0.0
    open(os.path.join(out, 'model.cfg'), 'w').write(
        '{\n"type" "eye"\n"origin" "%s"\n}\n' % ' '.join(fmt(v) for v in eye))

    # what aircraft.json takes from the model
    print('centre (source): %s' % centre)
    print('eye %s' % eye)
    for what, at in spec.SEATS:
        print('seat, %s: [%s]' % (what, ', '.join(fmt(v) for v in np.array(at) - centre)))
    for file, blades, spun, hub, radius in props:
        print('%s hub [%s], radius %.3f' % (file, ', '.join(fmt(v) for v in hub), radius))
    for gun, (grip, lo, hi) in grips.items():
        print('%s gun, for acweapon.py: anchor (%s), box (%s)' % (
            gun, ', '.join('%.3f' % v for v in grip - centre),
            ', '.join(str(tuple(np.round(b - centre + s * 0.01, 3).tolist())) for b, s in ((lo, -1), (hi, 1)))))
    low, high = P.reshape(-1, 3).min(0), P.reshape(-1, 3).max(0)
    print('bounds min %.3f %.3f %.3f max %.3f %.3f %.3f' % (*low, *high))
    for r in sorted(set(role)):
        q = P[role == r].reshape(-1, 3)
        print('%-14s %6d  min %6.2f %6.2f %6.2f  max %6.2f %6.2f %6.2f' % (r, (role == r).sum(), *q.min(0), *q.max(0)))


def dial(p, middle, radius, seed):
    """An instrument's face at the places p: white, black ticks round it, a needle and a dark bezel."""
    u, v = p[:, 1] - middle[1], p[:, 2] - middle[2]
    r = np.hypot(u, v) / radius
    a = np.arctan2(-u, v)                                       # clockwise from the top, seen from behind
    rgb = np.array((214, 208, 190), float)[None].repeat(len(p), 0)
    tick = (np.abs((a / (np.pi / 6) + 0.5) % 1 - 0.5) < 0.07) & (r > 0.58) & (r < 0.8)
    needle = np.array([-2.0, -0.6, 0.9])[seed % 3]
    along = np.cos(a - needle) * r
    across = np.abs(np.sin(a - needle)) * r
    hand = (along > -0.15) & (along < 0.7) & (across < 0.05)
    rgb[tick | hand | (r < 0.1)] = (24, 22, 20)
    rgb[r > 0.84] = (38, 32, 24)
    return rgb


if __name__ == '__main__':
    main()
