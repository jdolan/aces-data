"""The distant versions of a model against the full one, as pictures (#1367). Run inside Blender:

    blender -b -P lodmodelrender.py -- <folder under target/aces/models> <model> <out dir> [<pixels>]

Draws <model>.obj, <model>-lod.obj and <model>-lod2.obj of the folder (those that exist) with each material's diffuse
map, unlit, back faces culled as the game does, in an orthographic view from the side, a three-quarter view and above, each
fitting the model's longest side into <pixels> (400). Writes <out>/<model>-<view>-<tag>.png, and prints per view
`LODMODEL <model> <tag> <view> <area> <diff>`: the silhouette's area as a fraction of the full model's, and the mean colour
difference over the pixels either draws (0 to 255, after a one-pixel blur).
"""
import math
import os
import re
import sys

import bpy
import numpy as np
from mathutils import Quaternion, Vector

folder, model, out = sys.argv[sys.argv.index('--') + 1:][:3]
rest = sys.argv[sys.argv.index('--') + 1:][3:]
SPAN = int(rest[0]) if rest else 400
ROOT = os.environ.get('ACES_ROOT') or os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..', 'target', 'aces')
MODELS = os.path.join(ROOT, 'models') + '/'
VIEWS = {'side': (0, 0, 1), 'three': (1, 0.8, 1), 'above': (0, 1, 0)}      # the models' up is +y; the side view's camera is turned about its axis
mats = {}


def material(name):
    if name in mats:
        return mats[name]
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    m.use_backface_culling = True
    b = m.node_tree.nodes['Principled BSDF']
    mp = MODELS + name + '.mat'
    if os.path.exists(mp):
        mm = re.search(r'diffusemap\s+(\S+)', open(mp).read())
        if mm:
            for ext in ('.jpg', '.png'):
                for base in (MODELS, ROOT + '/textures/'):
                    if os.path.exists(base + mm.group(1) + ext):
                        t = m.node_tree.nodes.new('ShaderNodeTexImage')
                        t.image = bpy.data.images.load(base + mm.group(1) + ext)
                        m.node_tree.links.new(t.outputs['Color'], b.inputs['Base Color'])
                        break
    mats[name] = m
    return m


def load(path):
    before = set(bpy.data.objects)
    bpy.ops.wm.obj_import(filepath=path, forward_axis='Y', up_axis='Z')
    objs = [o for o in bpy.data.objects if o not in before]
    for o in objs:
        for slot in o.material_slots:
            slot.material = material(re.sub(r'\.\d{3}$', '', slot.material.name) if slot.material else 'none')
    return objs


bpy.ops.wm.read_factory_settings(use_empty=True)
scene = bpy.context.scene
scene.render.engine = 'BLENDER_WORKBENCH'
sh = scene.display.shading
sh.light = 'FLAT'
sh.color_type = 'TEXTURE'
sh.show_backface_culling = True
scene.render.film_transparent = True
scene.render.resolution_x = scene.render.resolution_y = SPAN
scene.render.image_settings.file_format = 'PNG'
scene.render.image_settings.color_mode = 'RGBA'
scene.view_settings.view_transform = 'Standard'
cam = bpy.data.objects.new('cam', bpy.data.cameras.new('cam'))
cam.data.type = 'ORTHO'
cam.data.clip_end = 2000
scene.collection.objects.link(cam)
scene.camera = cam

d = MODELS + folder
sets = {}
for tag, suffix in (('full', ''), ('lod', '-lod'), ('lod2', '-lod2')):
    p = '%s/%s%s.obj' % (d, model, suffix)
    if not os.path.exists(p) and suffix:
        p = '%s/%s.obj' % (d, suffix[1:])          # a folder whose versions are named lod, lod2
    if os.path.exists(p):
        sets[tag] = load(p)
os.makedirs(out, exist_ok=True)
lo, hi = Vector((1e9,) * 3), Vector((-1e9,) * 3)
for o in sets['full']:
    for c in o.bound_box:
        w = o.matrix_world @ Vector(c)
        lo, hi = Vector(map(min, lo, w)), Vector(map(max, hi, w))
mid, size = (lo + hi) / 2, hi - lo
extent = max(size) * 1.05
for o in bpy.data.objects:
    if o is not cam:
        o.location = -mid
for view, dv in VIEWS.items():
    v = Vector(dv).normalized()
    cam.location = v * 500
    q = (-v).to_track_quat('-Z', 'Y' if abs(v.y) < 0.9 else 'X')
    if abs(v.y) < 0.9:
        q = q @ Quaternion((0, 0, 1), math.pi)          # the models' up is turned to -y by the importer
    cam.rotation_euler = q.to_euler()
    cam.data.ortho_scale = extent
    imgs = {}
    for tag, objs in sets.items():
        for o in bpy.data.objects:
            if o is not cam:
                o.hide_render = o not in objs
        path = '%s/%s-%s-%s.png' % (out, model, view, tag)
        scene.render.filepath = path
        bpy.ops.render.render(write_still=True)
        img = bpy.data.images.load(path)
        imgs[tag] = np.array(img.pixels[:], np.float32).reshape(img.size[1], img.size[0], 4)
        bpy.data.images.remove(img)

    def flat(im):
        rgb = im[..., :3] * im[..., 3:4]
        k = np.array([1, 2, 1], np.float32) / 4
        for ax in (0, 1):
            rgb = sum(w * np.roll(rgb, s, axis=ax) for w, s in zip(k, (-1, 0, 1)))
        return rgb * 255
    a = imgs['full'][..., 3] > 0.5
    for tag in sets:
        if tag == 'full':
            continue
        b = imgs[tag][..., 3] > 0.5
        union = a | b
        diff = float(np.abs(flat(imgs['full']) - flat(imgs[tag])).mean(axis=2)[union].mean()) if union.any() else 0.0
        print('LODMODEL %s %s %s %.3f %.1f' % (model, tag, view, b.sum() / max(1, a.sum()), diff), flush=True)
