"""
The part of acdecimate.py that Blender runs:

    blender --background --factory-startup --python acdecimate_bl.py -- IN.npz OUT.npz

Collapses the edges of a mesh of triangles as far as leaves it within a limit of where it was. IN holds the
vertexes' positions `co`, the triangles `tris` by vertex, each triangle corner's paint coordinates `uv`, the `limit`
and the distance to `clean` by, in the units of `co`, and `seams`, which vertexes are held because the paint has a
seam at them or another material meets them. OUT holds `co`, `tris` and `uv` of the result; for each of its triangle
corners the old triangle that lies there and faces as it does, `source`, and the place on it, `at`; how far each new
triangle's paint slipped, `slip`; and how far the surface came, `away`: the old corners from the new surface at 99
and 99.9 in a hundred and at most, and the new corners from the old surface at most.
"""
import sys
import bmesh
import bpy
import numpy as np
from mathutils import Vector
from mathutils.bvhtree import BVHTree
from mathutils.kdtree import KDTree

STEPS = 7                # how many times the strength is halved toward the limit, in each round
ROUNDS = 30              # how many times the places that went beyond are held, and the strength sought again
IDLE = 3                 # the rounds that may gain nothing before the search ends
PROBE = 0.9              # a round looks for the places that go beyond the limit at this much of the strength found
SPENT = 0.02             # and ends if more of the surface than this goes beyond: it is all at its limit
ABOUT = 6                # a place that went beyond is held with what lies within this many limits of it, or 3 mm

given = sys.argv[sys.argv.index('--') + 1:]
d = np.load(given[0])
co, tris, uv, limit, clean = d['co'], d['tris'], d['uv'], float(d['limit']), float(d['clean'])

mesh = bpy.data.meshes.new('skin')
mesh.from_pydata(co.tolist(), [], tris.tolist())
mesh.uv_layers.new(name='paint').data.foreach_set('uv', uv.reshape(-1).astype(np.float32))
mesh.update()
thing = bpy.data.objects.new('skin', mesh)
bpy.context.collection.objects.link(thing)

# First the slivers go. The points that all but touch are made one, and the edges that short and the faces of no
# area are dissolved: a third of a wing's fabric was triangles lower than a millimetre, which Blender's collapse
# stumbles on. Then what is held is told: the vertexes of a rim as it now is, so that no surface parts from its
# neighbour and no lip leaves its hinge, and those the caller holds
bm = bmesh.new()
bm.from_mesh(mesh)
seam = bm.verts.layers.float.new('seam')
for vertex, held in zip(bm.verts, d['seams']):
    vertex[seam] = 1.0 if held else 0.0
bmesh.ops.remove_doubles(bm, verts=bm.verts[:], dist=clean)
bmesh.ops.dissolve_degenerate(bm, edges=bm.edges[:], dist=clean)
bmesh.ops.triangulate(bm, faces=[face for face in bm.faces if len(face.verts) > 3])
bm.verts.ensure_lookup_table()
holds = np.array([vertex[seam] > 0.5 or any(edge.is_boundary for edge in vertex.link_edges) for vertex in bm.verts], bool)
bm.to_mesh(mesh)
bm.free()
mesh.update()

modifier = thing.modifiers.new('thin', 'DECIMATE')
modifier.decimate_type = 'COLLAPSE'
modifier.use_collapse_triangulate = True
free = thing.vertex_groups.new(name='free')


def hold():
    """Tells Blender which vertexes are held: in the group they weigh nothing, and the rest 1."""
    free.add(np.nonzero(~holds)[0].tolist(), 1.0, 'REPLACE')
    free.add(np.nonzero(holds)[0].tolist(), 0.0, 'REPLACE')
    modifier.vertex_group = 'free'


hold()
old = BVHTree.FromPolygons(co.tolist(), tris.tolist())
normal = np.cross(co[tris[:, 1]] - co[tris[:, 0]], co[tris[:, 2]] - co[tris[:, 0]])
normal /= np.maximum(np.linalg.norm(normal, axis=1, keepdims=True), 1e-30)
# where the old surface is: the corners of its triangles that have some height. A sliver shows nothing, and its
# corners may stand off the surface that the eye sees
longest = np.linalg.norm(co[tris] - co[tris[:, [1, 2, 0]]], axis=2).max(axis=1)
height = np.linalg.norm(np.cross(co[tris[:, 1]] - co[tris[:, 0]], co[tris[:, 2]] - co[tris[:, 0]]), axis=1) / np.maximum(longest, 1e-12)
solid = height > max(clean, 0.00005)
points = [Vector(p) for p in co[np.unique(tris[solid] if solid.any() else tris)].tolist()]


def attempt(ratio):
    """The mesh at the ratio, and how far it has come from where it was: the old corners from the new surface, which
    is where a wide new triangle spans a hollow or cuts a ridge, and the new corners from the old surface."""
    modifier.ratio = ratio
    graph = bpy.context.evaluated_depsgraph_get()
    graph.update()
    made = thing.evaluated_get(graph)
    m = made.to_mesh()
    m.calc_loop_triangles()
    n = len(m.loop_triangles)
    loops, vertexes = np.zeros(n * 3, np.int32), np.zeros(n * 3, np.int32)
    m.loop_triangles.foreach_get('loops', loops)
    m.loop_triangles.foreach_get('vertices', vertexes)
    co2 = np.zeros(len(m.vertices) * 3, np.float32)
    m.vertices.foreach_get('co', co2)
    uv2 = np.zeros(len(m.loops) * 2, np.float32)
    m.uv_layers[0].data.foreach_get('uv', uv2)
    co2, tris2 = co2.reshape(-1, 3).astype(np.float64), vertexes.reshape(-1, 3)
    uv2 = uv2.reshape(-1, 2)[loops].reshape(-1, 3, 2).astype(np.float64)
    made.to_mesh_clear()
    if not n:
        return (co2, tris2, uv2), np.full(len(points), np.inf), np.array([np.inf])
    new = BVHTree.FromPolygons(co2.tolist(), tris2.tolist())
    away = np.array([new.find_nearest(p)[3] for p in points])
    far = np.array([old.find_nearest(Vector(p))[3] for p in co2[np.unique(tris2)].tolist()])
    return (co2, tris2, uv2), away, far


# the old corners that the mesh lies by before any collapse: the rest were left by the slivers that went
sound = attempt(1.0)[1] <= limit


def within(away, far):
    """Whether a try stays within the limit: all but one old corner in a thousand, and none by three times it."""
    near = away[sound]
    return (not len(near) or (np.percentile(near, 99.9) <= limit and near.max() <= 3 * limit)) and far.max() <= 3 * limit


def least():
    """The least ratio that stays within the limit, and the mesh at it: 1 changes nothing."""
    low, high, best = 0.0, 1.0, None
    for _ in range(STEPS):
        middle = (low + high) / 2
        got = attempt(middle)
        if within(got[1], got[2]):
            high, best = middle, got
        else:
            low = middle
    return high, best


# Blender takes first what costs it least, and a narrow strip costs it little and is gone at once, far beyond the
# limit: one strength for the whole mesh stops at its weakest place. So, in rounds, where a stronger try goes beyond
# the limit the vertexes there are held, and the strength is sought again, until holding more gains nothing
base = np.zeros(len(mesh.vertices) * 3, np.float32)
mesh.vertices.foreach_get('co', base)
tree = KDTree(len(base) // 3)
for index, p in enumerate(base.reshape(-1, 3).tolist()):
    tree.insert(p, index)
tree.balance()
high, best = least()
count = len(best[0][1]) if best else len(tris)
idle = 0
for _ in range(ROUNDS):
    (co3, tris3, _), away3, far3 = attempt(high * PROBE)
    wrong = [p for p, a, s in zip(points, away3, sound) if a > limit and s]
    wrong += [Vector(p) for p in co3[np.unique(tris3)][far3 > limit].tolist()] if len(tris3) else []
    if len(wrong) > max(SPENT * len(points), 400):
        break
    before = int(holds.sum())
    for p in wrong:
        for _, index, _ in tree.find_range(p, max(0.003, ABOUT * limit)):
            holds[index] = True
    if int(holds.sum()) == before:
        break
    hold()
    high2, best2 = least()
    if best2 is None:
        break
    count2 = len(best2[0][1])
    if count2 < count:
        idle = 0 if count - count2 > 0.003 * count else idle + 1
        high, best, count = high2, best2, count2
    else:
        high, idle = high2, idle + 1
    if idle >= IDLE:
        break
if best is None:
    high, best = 1.0, attempt(1.0)
(co2, tris2, uv2), away, far = best

# for each corner of each new triangle, the old triangle there that faces as the new one does: its normal and its
# grey are the corner's
normal2 = np.cross(co2[tris2[:, 1]] - co2[tris2[:, 0]], co2[tris2[:, 2]] - co2[tris2[:, 0]])
normal2 /= np.maximum(np.linalg.norm(normal2, axis=1, keepdims=True), 1e-30)
source = np.zeros((len(tris2), 3), np.int64)
at = np.zeros((len(tris2), 3, 3))
for t in range(len(tris2)):
    for k in range(3):
        p = Vector(co2[tris2[t, k]].tolist())
        place, _, index, apart = old.find_nearest(p)
        if normal[index] @ normal2[t] < 0.2:                    # its twin, or a neighbour round a corner: look wider
            found = old.find_nearest_range(p, max(apart * 1.5, apart + 0.0005))
            if found:
                score = [normal[f[2]] @ normal2[t] - f[3] / max(limit, 1e-9) * 0.1 for f in found]
                place, _, index, apart = found[int(np.argmax(score))]
        source[t, k] = index
        at[t, k] = place

# how far the paint slipped: at the middle of each new triangle, the least between its paint there and the paint of
# an old triangle that lay there and faced as it does. Layers lie upon one another in places, each in its own paint
slip = np.zeros(len(tris2))
for t in range(len(tris2)):
    p = Vector(co2[tris2[t]].mean(axis=0).tolist())
    apart = old.find_nearest(p)[3]
    nearest = np.inf
    for place, _, index, _ in old.find_nearest_range(p, apart + 0.0003):
        if normal[index] @ normal2[t] < 0.2:
            continue
        a0, b0, c0 = co[tris[index]]
        ab, ac, ap = b0 - a0, c0 - a0, np.array(place) - a0
        d00, d01, d11, d20, d21 = ab @ ab, ab @ ac, ac @ ac, ap @ ab, ap @ ac
        det = max(d00 * d11 - d01 * d01, 1e-30)
        v, w = (d11 * d20 - d01 * d21) / det, (d00 * d21 - d01 * d20) / det
        was = uv[index, 0] * (1 - v - w) + uv[index, 1] * v + uv[index, 2] * w
        nearest = min(nearest, float(np.linalg.norm(was - uv2[t].mean(axis=0))))
    slip[t] = nearest if np.isfinite(nearest) else 0.0

near = away[sound] if sound.any() else np.zeros(1)
np.savez(given[1], co=co2, tris=tris2, uv=uv2, source=source, at=at, slip=slip,
         away=np.array([np.percentile(near, 99), np.percentile(near, 99.9), near.max(), far.max()]))
