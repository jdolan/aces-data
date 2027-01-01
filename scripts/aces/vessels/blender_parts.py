"""Shared by tug_bl.py and barge_bl.py, which run inside Blender: what a river vessel's model is cut, decimated, given
a material and a box-projected set of texture coordinates, and written as an OBJ in the game's axes, by.

A part is a Blender object; `rules` says, of each, what becomes of it. The OBJ has its faces grouped by `usemtl
vehicles/<vessel>/<material>`. Texture coordinates are a box projection at real scale (`tile` metres to a texture),
from the axis that a face's normal is nearest to, so that planks and plates run the way that they are laid.
"""
import bmesh, bpy, math, mathutils
import numpy as np


def load(path):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.ops.import_scene.gltf(filepath=path)
    return [o for o in bpy.context.scene.objects if o.type == 'MESH']


def bounds(obj):
    pts = np.array([tuple(obj.matrix_world @ mathutils.Vector(c)) for c in obj.bound_box])
    return pts.min(0), pts.max(0)


def weld(obj, distance=1e-4, angle=35.0):
    """Merges the points that a glTF's import split at its seams, so that a decimation can collapse across them, and makes
    the mesh smooth but for the edges that turn more than `angle` degrees."""
    bm = bmesh.new()
    bm.from_mesh(obj.data)
    bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=distance)
    limit = math.radians(angle)
    for f in bm.faces:
        f.smooth = True
    for e in bm.edges:
        if len(e.link_faces) == 2 and e.calc_face_angle(0.0) > limit:
            e.smooth = False
    bm.to_mesh(obj.data)
    bm.free()


def world_mesh(obj, ratio=1.0):
    """The object's triangles in world space after a collapse decimation of `ratio`: points, and triangles of point indices,
    and the normal at each corner as an array of three per triangle."""
    bpy.context.view_layer.objects.active = obj
    weld(obj)
    if ratio < 1.0:
        mod = obj.modifiers.new('d', 'DECIMATE')
        mod.decimate_type = 'COLLAPSE'
        mod.ratio = ratio
        mod.use_collapse_triangulate = True
    dg = bpy.context.evaluated_depsgraph_get()
    ev = obj.evaluated_get(dg)
    mesh = ev.to_mesh()
    mesh.calc_loop_triangles()
    m = np.array(obj.matrix_world)
    n = np.linalg.inv(m[:3, :3]).T
    co = np.array([tuple(v.co) for v in mesh.vertices]).reshape(-1, 3)
    co = co @ m[:3, :3].T + m[:3, 3]
    tris = np.array([t.vertices for t in mesh.loop_triangles]).reshape(-1, 3)
    cn = np.array([tuple(c.vector) for c in mesh.corner_normals]).reshape(-1, 3)
    loops = np.array([t.loops for t in mesh.loop_triangles]).reshape(-1, 3)
    normals = cn[loops] @ n.T
    normals /= np.linalg.norm(normals, axis=2, keepdims=True) + 1e-12
    if np.linalg.det(m[:3, :3]) < 0:
        tris = tris[:, ::-1]
        normals = normals[:, ::-1]
    ev.to_mesh_clear()
    if ratio < 1.0:
        obj.modifiers.remove(mod)
    return co, tris, normals


def box_uv(p, face_normal, tile):
    """Texture coordinates for a triangle's three points (3 by 3), by the axis of its flat normal: the side's picture
    runs along x and up z, the end's along y and up z, the top's along x and y. `tile` metres to a whole picture."""
    a = np.abs(face_normal)
    if a[1] >= a[0] and a[1] >= a[2]:
        uv = np.column_stack([p[:, 0], -p[:, 2]])         # a side, seen from the left or the right (the picture's rows run down)
    elif a[0] >= a[2]:
        uv = np.column_stack([p[:, 1], -p[:, 2]])         # an end
    else:
        uv = np.column_stack([p[:, 0], p[:, 1]])          # a top or a bottom
    return uv / tile


class Writer:
    def __init__(self, vessel, tile):
        self.vessel, self.tile = vessel, tile
        self.groups = {}

    def add(self, material, co, tris, normals, tile=None, uv_fixed=None):
        """Adds triangles to a material's group, in the game's axes already. `uv_fixed` are texture coordinates given for each
        point of a part that has its own, as a mark's quad has."""
        g = self.groups.setdefault(material, [])
        for k, t in enumerate(tris):
            p = co[t]
            fn = np.cross(p[1] - p[0], p[2] - p[0])
            ln = np.linalg.norm(fn)
            if ln < 1e-12:
                continue
            fn /= ln
            uv = uv_fixed[t] if uv_fixed is not None else box_uv(p, fn, tile or self.tile)
            g.append((p, uv, normals[k]))

    def write(self, path, header):
        v, vt, vn, body = {}, {}, {}, []

        def key(table, s):
            return table.setdefault(s, len(table) + 1)

        for material in sorted(self.groups):
            body.append('usemtl vehicles/%s/%s' % (self.vessel, material))
            for p, uv, nr in self.groups[material]:
                corner = []
                for k in (0, 2, 1):           # the winding that the game's OBJ loader wants: reversed, as vessel_glb.py writes it
                    # the OBJ's axes are x ahead, y up and z to the left: the game's y and z swapped; a picture's v runs up in it
                    a = key(v, '%.4f %.4f %.4f' % (p[k][0], p[k][2], p[k][1]))
                    b = key(vt, '%.5f %.5f' % (uv[k][0], -uv[k][1]))
                    c = key(vn, '%.4f %.4f %.4f' % (nr[k][0], nr[k][2], nr[k][1]))
                    corner.append('%d/%d/%d' % (a, b, c))
                body.append('f ' + ' '.join(corner))
        lines = ['# ' + header]
        lines += ['v ' + k for k in v] + ['vt ' + k for k in vt] + ['vn ' + k for k in vn] + body
        open(path, 'w').write('\n'.join(lines) + '\n')
        return sum(len(g) for g in self.groups.values())


def box(lo, hi):
    """A box's triangles with flat normals: points, triangles, and three normals to a triangle."""
    lo, hi = np.array(lo, float), np.array(hi, float)
    corners = np.array([[x, y, z] for z in (lo[2], hi[2]) for y in (lo[1], hi[1]) for x in (lo[0], hi[0])])
    # the faces as quads of corner indices, counter-clockwise seen from outside
    quads = [(0, 2, 3, 1, (0, 0, -1)), (4, 5, 7, 6, (0, 0, 1)), (0, 1, 5, 4, (0, -1, 0)), (2, 6, 7, 3, (0, 1, 0)),
             (0, 4, 6, 2, (-1, 0, 0)), (1, 3, 7, 5, (1, 0, 0))]
    tris, normals = [], []
    for a, b, c, d, n in quads:
        tris += [(a, b, c), (a, c, d)]
        normals += [[n] * 3] * 2
    return corners, np.array(tris), np.array(normals, float)


def cylinder(p0, p1, radius, sides=8, r1=None):
    """A tube from one point to another, smooth round it, with its ends closed flat. `r1` is the radius at p1, for a taper."""
    p0, p1 = np.array(p0, float), np.array(p1, float)
    axis = p1 - p0
    axis /= np.linalg.norm(axis)
    helper = np.array([1.0, 0, 0]) if abs(axis[0]) < 0.9 else np.array([0, 1.0, 0])
    u = np.cross(axis, helper); u /= np.linalg.norm(u)
    v = np.cross(axis, u)
    r1 = radius if r1 is None else r1
    ang = np.linspace(0, 2 * np.pi, sides, endpoint=False)
    ring = np.outer(np.cos(ang), u) + np.outer(np.sin(ang), v)
    pts = np.vstack([p0 + ring * radius, p1 + ring * r1, [p0], [p1]])
    nrm = np.vstack([ring, ring, [-axis], [axis]])
    tris, normals = [], []
    for i in range(sides):
        j = (i + 1) % sides
        tris += [(i, j, sides + j), (i, sides + j, sides + i)]
        normals += [[ring[i], ring[j], ring[j]], [ring[i], ring[j], ring[i]]]
        tris += [(2 * sides, j, i), (2 * sides + 1, sides + i, sides + j)]
        normals += [[-axis] * 3, [axis] * 3]
    return pts, np.array(tris), np.array(normals, float)
