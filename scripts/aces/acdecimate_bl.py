"""
The part of acdecimate.py that Blender runs:

    blender --background --factory-startup --python acdecimate_bl.py -- IN.npz OUT.npz

Collapses the edges of a mesh of triangles as far as leaves it within a limit of where it was. IN holds the
vertexes' positions `co`, the triangles `tris` by vertex, each triangle corner's paint coordinates `uv`, the `limit`
and the distance to `clean` by, in the units of `co`, `seams`, which vertexes are held because the paint has a
seam at them or another material meets them, `tear`, how far a vertex's corners differ in their paint at a seam,
and `slide`, how far the paint may slip along the surface. OUT holds `co`, `tris` and `uv` of the result; for each of its triangle
corners the old triangle that lies there and faces as it does, `source`, and the place on it, `at`; how far each new
triangle's paint slipped, in the picture, `slip`, and along the surface, `slid`; how far the surface came, `away`:
the old corners from the new surface at 99
and 99.9 in a hundred and at most, and the new corners from the old surface at most; and `lost`, how much of the old
surface, by area, has no new triangle by it that faces its way.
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
PAINTS = 24              # how many times the places where the paint slipped too far are held, and the strength sought again
WELDS = 6                # how many times the points that all but touch are made one

given = sys.argv[sys.argv.index('--') + 1:]
d = np.load(given[0])
co, tris, uv, limit, clean, tear = d['co'], d['tris'], d['uv'], float(d['limit']), float(d['clean']), float(d['tear'])
slide = float(d['slide'])

mesh = bpy.data.meshes.new('skin')
mesh.from_pydata(co.tolist(), [], tris.tolist())
mesh.uv_layers.new(name='paint').data.foreach_set('uv', uv.reshape(-1).astype(np.float32))
mesh.update()
thing = bpy.data.objects.new('skin', mesh)
bpy.context.collection.objects.link(thing)



def weld(bm, seam, near):
    """Makes one of the vertexes that all but touch and whose faces look the same way: a held one stays where it is,
    and what it takes in is held. Blender's own remove_doubles asks nothing of the faces. A fabric's twin, the sheet
    drawn behind it for whoever looks from inside, lies upon it point for point, and of the two it makes one sheet
    that faces either way: half a wing is then seen through from outside."""
    bm.normal_update()
    verts = bm.verts[:]
    tree = KDTree(len(verts))
    for index, vertex in enumerate(verts):
        tree.insert(vertex.co, index)
    tree.balance()
    target, taken = {}, np.zeros(len(verts), bool)
    for index in sorted(range(len(verts)), key=lambda i: verts[i][seam] < 0.5):
        if taken[index]:
            continue
        taken[index] = True
        vertex = verts[index]
        for _, other, _ in tree.find_range(vertex.co, near):
            if not taken[other] and verts[other].normal.dot(vertex.normal) > 0:
                target[verts[other]] = vertex
                taken[other] = True
                if verts[other][seam] > 0.5:
                    vertex[seam] = 1.0
    bmesh.ops.weld_verts(bm, targetmap=target)
    return len(target)


# First the slivers go: a third of a wing's fabric was triangles lower than a millimetre, which Blender's collapse
# stumbles on. The points that all but touch are made one, again while any are: one that others were made one with
# takes no part in the same pass. Each corner keeps the paint it had. Blender's dissolve_degenerate, which did this
# before, gives a corner the paint between its two ends': where two layers lie upon one another, each painted from
# its own place in the picture, that is a place between the two, and a triangle 3 m long was drawn across it.
# Then what is held is told, of the mesh as it now is
bm = bmesh.new()
bm.from_mesh(mesh)
seam = bm.verts.layers.float.new('seam')
for vertex, held in zip(bm.verts, d['seams']):
    vertex[seam] = 1.0 if held else 0.0
for _ in range(WELDS):
    if not weld(bm, seam, clean):
        break
bm.verts.ensure_lookup_table()
paint = bm.loops.layers.uv.active
fixed = KDTree(int(d['seams'].sum()))
for index, p in enumerate(co[d['seams']].tolist()):
    fixed.insert(p, index)
fixed.balance()


def held(vertex):
    """Whether a vertex stays where it is: one on a rim, so that no surface parts from its neighbour and no lip
    leaves its hinge; one where the caller held one; and one whose corners differ in their paint. The paint has a
    seam there, and a collapse across it draws the picture between the seam's two places over the triangle. The
    cleaning makes such seams anew, wherever it joins two sheets that were painted apart."""
    if any(edge.is_boundary for edge in vertex.link_edges):
        return True
    if d['seams'].any() and fixed.find(vertex.co)[2] <= clean:
        return True
    worn = [loop[paint].uv for loop in vertex.link_loops]
    return bool(worn) and max(max(uv[k] for uv in worn) - min(uv[k] for uv in worn) for k in (0, 1)) > tear


holds = np.array([held(vertex) for vertex in bm.verts], bool)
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
# how much surface a unit of the picture covers, by each old triangle: the picture's units are not the surface's
room = np.linalg.norm(np.cross(co[tris[:, 1]] - co[tris[:, 0]], co[tris[:, 2]] - co[tris[:, 0]]), axis=1) / 2
across, down = uv[:, 1] - uv[:, 0], uv[:, 2] - uv[:, 0]
worn = np.abs(across[:, 0] * down[:, 1] - across[:, 1] * down[:, 0]) / 2
painted = (worn > 1e-12) & (room > 1e-12)
scale = np.sqrt(room[painted] / worn[painted])
scale = np.where(painted, np.sqrt(room / np.maximum(worn, 1e-30)), np.median(scale) if len(scale) else 0.0)


def facing(co2, tris2):
    """The way each triangle faces."""
    across = np.cross(co2[tris2[:, 1]] - co2[tris2[:, 0]], co2[tris2[:, 2]] - co2[tris2[:, 0]])
    return across / np.maximum(np.linalg.norm(across, axis=1, keepdims=True), 1e-30)


def slipped(co2, tris2, uv2):
    """How far the paint of each new triangle slipped: at its middle, the least between its paint there and the paint
    of an old triangle that lay there and faced as it does, in the picture's units and in metres along the surface.
    Layers lie upon one another in places, each in its own paint. The distance that a try is kept within asks
    nothing of the paint: a wing's underside is flat, and one triangle 3 m long lies within a millimetre of it, drawn
    across every place where the fabric's mapping turns."""
    normal2 = facing(co2, tris2)
    slip, slid = np.zeros(len(tris2)), np.zeros(len(tris2))
    middle = co2[tris2].mean(axis=1)
    paint = uv2.mean(axis=1)
    for t in range(len(tris2)):
        p = Vector(middle[t].tolist())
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
            off = float(np.linalg.norm(was - paint[t]))
            if off < nearest:
                nearest, slip[t], slid[t] = off, off, off * scale[index]
    return slip, slid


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

# Then the paint. Where a triangle's paint has slipped further than it may, the vertexes by its middle are held, or
# the nearest one if none is by, and the strength is sought again: the triangle comes back in smaller ones, each
# nearer the paint that was there, until none slips too far or nothing more is found to hold
for _ in range(PAINTS):
    co2, tris2, uv2 = best[0]
    if not len(tris2):
        break
    slip, slid = slipped(co2, tris2, uv2)
    before = int(holds.sum())
    for middle in co2[tris2[slid > slide]].mean(axis=1).tolist():
        by = tree.find_range(middle, max(0.003, ABOUT * limit))
        for _, index, _ in by or [tree.find(middle)]:
            holds[index] = True
    if int(holds.sum()) == before:
        break
    hold()
    high, best = least()
    if best is None:
        high, best = 1.0, attempt(1.0)
(co2, tris2, uv2), away, far = best

# for each corner of each new triangle, the old triangle there that faces as the new one does: its normal and its
# grey are the corner's
normal2 = facing(co2, tris2)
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

slip, slid = slipped(co2, tris2, uv2)

# how much of the old surface is lost: the area of its triangles that have some height, and no new triangle by their
# middles that faces as they do. The distances above ask nothing of the faces: a sheet turned about is still there
area = np.linalg.norm(np.cross(co[tris[:, 1]] - co[tris[:, 0]], co[tris[:, 2]] - co[tris[:, 0]]), axis=1)
lost = 0.0
if len(tris2) and solid.any():
    new = BVHTree.FromPolygons(co2.tolist(), tris2.tolist())
    for t in np.nonzero(solid)[0]:
        found = new.find_nearest_range(Vector(co[tris[t]].mean(axis=0).tolist()), 3 * limit + 0.0002)
        if not any(normal2[f[2]] @ normal[t] > 0.2 for f in found):
            lost += area[t]
    lost /= area[solid].sum()

near = away[sound] if sound.any() else np.zeros(1)
np.savez(given[1], co=co2, tris=tris2, uv=uv2, source=source, at=at, slip=slip, slid=slid, lost=lost,
         away=np.array([np.percentile(near, 99), np.percentile(near, 99.9), near.max(), far.max()]))
