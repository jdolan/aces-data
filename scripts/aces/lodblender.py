"""One distant version of a model that is not an aircraft, by Blender's Decimate (Collapse) (#1367).

    blender -b -P lodblender.py -- <model.obj> <out.obj> <triangles>

The full model is imported, decimated to about <triangles> with its materials kept apart (so that a skin replaces them as
it does on the full one), the vertex shades (the baked occlusion) are made again from the full model's nearest vertices, which
keeps them as the file has them (Blender reads them as sRGB and writes them as they are), and the result is written with its
normals and UVs. Called by lodmodels.py. Needs numpy, which Blender has.
"""
import glob
import os
import re
import sys

import bpy
import numpy as np
from mathutils import kdtree

args = sys.argv[sys.argv.index('--') + 1:]
src, out, target = args[:3]
target = int(target)
prune = float(args[3]) if len(args) > 3 else 0.0      # a piece of the model smaller than this in every direction goes whole


def shade_arrays(me):
    n = len(me.vertices)
    P = np.empty(n * 3)
    me.vertices.foreach_get('co', P)
    N = np.empty(n * 3)
    me.vertex_normals.foreach_get('vector', N)
    C = np.ones(n)
    if len(me.color_attributes):
        a = me.color_attributes[0]
        if a.domain == 'POINT':
            c = np.empty(n * 4)
            a.data.foreach_get('color', c)
            C = c.reshape(-1, 4)[:, 0]
            C = np.where(C <= 0.0031308, C * 12.92, 1.055 * np.power(np.maximum(C, 1e-9), 1 / 2.4) - 0.055)
    return P.reshape(-1, 3), N.reshape(-1, 3), C


bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.wm.obj_import(filepath=src, forward_axis='Y', up_axis='Z')
obj = bpy.context.selected_objects[0]
for slot in obj.material_slots:
    base = re.sub(r'\.\d{3}$', '', slot.material.name)
    if base != slot.material.name and base in bpy.data.materials:
        slot.material = bpy.data.materials[base]
me = obj.data
me.calc_loop_triangles()
tris = len(me.loop_triangles)
ref = shade_arrays(me)

if prune > 0:
    # the pieces are found by the faces that share a place; a nut or a bracket under a pixel is no part of the picture
    me.calc_loop_triangles()
    pos = np.empty(len(me.vertices) * 3)
    me.vertices.foreach_get('co', pos)
    pos = pos.reshape(-1, 3)
    key = {}
    parent = list(range(len(pos)))

    def find(x):
        while parent[x] != x:
            parent[x] = parent[parent[x]]
            x = parent[x]
        return x
    for i, p in enumerate(np.round(pos / 0.0005).astype(np.int64)):
        k = tuple(p)
        if k in key:
            parent[find(i)] = find(key[k])
        else:
            key[k] = i
    for poly in me.polygons:
        vs = list(poly.vertices)
        for v in vs[1:]:
            parent[find(v)] = find(vs[0])
    lo, hi = {}, {}
    for i, p in enumerate(pos):
        r = find(i)
        lo[r] = np.minimum(lo[r], p) if r in lo else p.copy()
        hi[r] = np.maximum(hi[r], p) if r in hi else p.copy()
    small = {r for r in lo if float(np.linalg.norm(hi[r] - lo[r])) < prune}
    import bmesh
    bm = bmesh.new()
    bm.from_mesh(me)
    bm.faces.ensure_lookup_table()
    gone = [f for f in bm.faces if find(f.verts[0].index) in small]
    bmesh.ops.delete(bm, geom=gone, context='FACES')
    bm.to_mesh(me)
    bm.free()
    me.calc_loop_triangles()
bpy.context.view_layer.objects.active = obj
for _ in range(3):
    me.calc_loop_triangles()
    now = len(me.loop_triangles)
    if now <= 1.2 * target:
        break
    m = obj.modifiers.new('d', 'DECIMATE')
    m.decimate_type = 'COLLAPSE'
    m.ratio = min(1.0, target / max(1, now))
    m.use_collapse_triangulate = True
    m.delimit = {'MATERIAL'}
    bpy.ops.object.modifier_apply(modifier=m.name)
    me = obj.data

# the shades again, from the full model
me = obj.data
P, N, C = ref
tree = kdtree.KDTree(len(P))
for i, p in enumerate(P):
    tree.insert(p, i)
tree.balance()
Q, QN, _ = shade_arrays(me)
fallback = float(np.percentile(C, 75))
shade = np.empty(len(Q))
for i in range(len(Q)):
    near = tree.find_n(Q[i], 24)
    pick = [idx for _, idx, _ in near if float(N[idx] @ QN[i]) > 0.5][:8]
    shade[i] = float(np.median(C[pick])) if pick else fallback
for a in list(me.color_attributes):
    me.color_attributes.remove(a)
att = me.color_attributes.new('Color', 'FLOAT_COLOR', 'POINT')
col = np.repeat(shade[:, None], 4, axis=1)
col[:, 3] = 1.0
att.data.foreach_set('color', col.reshape(-1))
me.color_attributes.active_color = att

bpy.ops.object.select_all(action='DESELECT')
obj.select_set(True)
bpy.ops.wm.obj_export(filepath=out, forward_axis='Y', up_axis='Z', export_selected_objects=True, apply_modifiers=True,
                      export_uv=True, export_normals=True, export_colors=True, export_materials=True,
                      export_triangulated_mesh=True, export_smooth_groups=False)
for f in glob.glob(out[:-4] + '.mtl'):
    os.remove(f)
lines = [l for l in open(out) if not l.startswith('mtllib')]
open(out, 'w').writelines(lines)
n = sum(len(l.split()) - 3 for l in lines if l.startswith('f '))
print('LODBLENDER %s %d -> %d' % (os.path.basename(out), tris, n), flush=True)
