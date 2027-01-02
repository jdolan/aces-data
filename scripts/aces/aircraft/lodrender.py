"""Compare an aircraft's -lod and -lod2 models with the full model, as pictures (#1367). Run inside Blender:

    blender -b -P lodrender.py -- <aircraft> [<aircraft> ...]       (ACES_ROOT=<target/aces> to look elsewhere)

For each aircraft and each level the full model and the low one are drawn, in their default livery (the .mat's diffuse map of
each material), with no lighting and with back faces culled as the game does, from six sides (ahead, behind, left, right, above,
below) in an orthographic view that fits the aircraft's longest side in SPAN pixels. Per view it prints the silhouette's
area as a fraction of the full model's and the mean difference of colour over the pixels where either is drawn (0 to 255,
after a one-pixel blur, so that an edge off by a hair is not counted); lines `LODCHECK <aircraft> <level> <view> <area> <diff> <wrong>`, <wrong> being the share of those pixels that differ by over 80.
"""
import json
import math
import os
import re
import sys

import bpy
from mathutils import Vector

SPAN = int(os.environ.get('LODRENDER_SPAN', 400))
VIEWS = {'front': (1, 0, 0), 'rear': (-1, 0, 0), 'left': (0, 1, 0), 'right': (0, -1, 0), 'above': (0, 0, 1), 'below': (0, 0, -1)}
ROOT = os.environ.get('ACES_ROOT') or os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..', '..', 'target', 'aces')
MODELS = os.path.join(ROOT, 'models') + '/'
mats = {}


def material(name):
    if name in mats:
        return mats[name]
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    m.use_backface_culling = True
    b = m.node_tree.nodes['Principled BSDF']
    path = None
    mp = MODELS + name + '.mat'
    if os.path.exists(mp):
        mm = re.search(r'diffusemap\s+(\S+)', open(mp).read())
        if mm:
            for ext in ('.jpg', '.png'):
                if os.path.exists(MODELS + mm.group(1) + ext):
                    path = MODELS + mm.group(1) + ext
                    break
    if path:
        t = m.node_tree.nodes.new('ShaderNodeTexImage')
        t.image = bpy.data.images.load(path)
        m.node_tree.links.new(t.outputs['Color'], b.inputs['Base Color'])
    mats[name] = m
    return m


HUBS = {}      # the propellers' models are drawn round the origin; the game puts each at its hub


def hub_of(path):
    n = os.path.basename(path)[:-4]
    for s in ('-lod2', '-lod'):
        if n.endswith(s):
            n = n[:-len(s)]
    return HUBS.get(n)


def load(path):
    before = set(bpy.data.objects)
    bpy.ops.wm.obj_import(filepath=path, forward_axis='Y', up_axis='Z')
    objs = [o for o in bpy.data.objects if o not in before]
    for o in objs:
        if hub_of(path) is not None:
            o.location = hub_of(path)
        for slot in o.material_slots:
            slot.material = material(slot.material.name.split('.')[0] if slot.material else 'none')
    return objs


def parts_of(d, name):
    aj = json.loads(''.join(l for l in open(os.path.join(d, 'aircraft.json')) if not l.strip().startswith('//')))
    out = [name]
    noprop = SPAN < 400        # at the far level the propeller is a blurred disc: out of both pictures

    def walk(ps):
        for p in ps:
            out.append(p['model'][:-4])
            walk(p.get('parts', []))
    walk(aj.get('parts', []))
    HUBS.clear()
    for pr in ([] if noprop else aj.get('propellers', [])):
        HUBS[pr['model']] = HUBS[pr['model'] + '-hub'] = Vector(pr['hub'])
        out.append(pr['model'])
        if os.path.exists(os.path.join(d, pr['model'] + '-hub.obj')):
            out.append(pr['model'] + '-hub')
    return out


def setup():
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
    cam.data.clip_end = 1000
    scene.collection.objects.link(cam)
    scene.camera = cam
    return scene, cam


def shoot(scene, cam, objs, direction, extent, path):
    d = Vector(direction)
    cam.location = d * 100
    up = Vector((0, 0, 1)) if abs(d.z) < 0.5 else Vector((1, 0, 0))
    cam.rotation_euler = (-d).to_track_quat('-Z', 'Y').to_euler() if abs(d.z) < 0.5 else (-d).to_track_quat('-Z', 'X').to_euler()
    cam.data.ortho_scale = extent
    for o in bpy.data.objects:
        if o is not cam:
            o.hide_render = o not in objs
    scene.render.filepath = path
    bpy.ops.render.render(write_still=True)


def readpng(path):
    import numpy as np
    img = bpy.data.images.load(path)
    px = np.array(img.pixels[:], np.float32).reshape(img.size[1], img.size[0], 4)
    bpy.data.images.remove(img)
    return px


def main():
    import numpy as np
    names = sys.argv[sys.argv.index('--') + 1:]
    tmp = os.environ.get('LODRENDER_TMP', '/tmp/lodrender')
    os.makedirs(tmp, exist_ok=True)
    for name in names:
        d = MODELS + 'aircraft/' + name
        scene, cam = setup()
        full = []
        for p in parts_of(d, name):
            if os.path.exists('%s/%s.obj' % (d, p)):
                full += load('%s/%s.obj' % (d, p))
        lows = {}
        for suffix in ('-lod', '-lod2'):
            objs = []
            for p in parts_of(d, name):
                if os.path.exists('%s/%s%s.obj' % (d, p, suffix)):
                    objs += load('%s/%s%s.obj' % (d, p, suffix))
            lows[suffix] = objs
        lo = Vector((1e9,) * 3)
        hi = Vector((-1e9,) * 3)
        for o in full:
            for c in o.bound_box:
                w = o.matrix_world @ Vector(c)
                lo = Vector(map(min, lo, w))
                hi = Vector(map(max, hi, w))
        size = hi - lo
        for view, dirv in VIEWS.items():
            axes = [i for i in range(3) if abs(dirv[i]) < 0.5]
            extent = max(size[axes[0]], size[axes[1]]) * 1.04
            mid = (lo + hi) / 2
            # the camera looks at the middle: shift every object instead of the camera, so the track is simple
            for o in bpy.data.objects:
                if o is not cam:
                    o.location = -mid
            imgs = {}
            for tag, objs in [('full', full)] + list(lows.items()):
                path = '%s/%s-%s-%s.png' % (tmp, name, view, tag)
                shoot(scene, cam, set(objs), dirv, extent, path)
                imgs[tag] = readpng(path)
            a = imgs['full'][..., 3] > 0.5
            for suffix in ('-lod', '-lod2'):
                if not lows[suffix]:
                    continue
                b = imgs[suffix][..., 3] > 0.5
                def flat(im):
                    rgb = im[..., :3] * im[..., 3:4]                   # over black
                    k = np.array([1, 2, 1], np.float32) / 4
                    for ax in (0, 1):
                        rgb = sum(w * np.roll(rgb, s, axis=ax) for w, s in zip(k, (-1, 0, 1)))
                    return rgb * 255
                ca, cb = flat(imgs['full']), flat(imgs[suffix])
                union = a | b
                diff = float(np.abs(ca - cb).mean(axis=2)[union].mean()) if union.any() else 0.0
                # and the share of those pixels that are plainly wrong (a piece gone, a mark smeared): over 80 of 255
                wrong = float((np.abs(ca - cb).mean(axis=2)[union] > 80).mean()) if union.any() else 0.0
                # and the worst 24 x 24 window of all, where a roundel gone to five corners shows though it is a tiny share
                d2 = np.abs(ca - cb).mean(axis=2)
                c = d2.cumsum(axis=0).cumsum(axis=1)
                k = 24
                win = (c[k:, k:] - c[:-k, k:] - c[k:, :-k] + c[:-k, :-k]) / (k * k)
                hot = float(win.max())
                print('LODCHECK %s %s %s %.4f %.2f %.4f %.1f' % (name, suffix, view, b.sum() / max(1, a.sum()), diff, wrong, hot), flush=True)
            if view == 'above':
                # one lit picture, the light on the surfaces' normals as the file gives them: a piece with its normals inward,
                # or down, is drawn dark, which the flat pictures above do not show
                scene.display.shading.light = 'STUDIO'
                lit = {}
                for tag, objs in [('full', full)] + list(lows.items()):
                    path = '%s/%s-lit-%s.png' % (tmp, name, tag)
                    shoot(scene, cam, set(objs), dirv, extent, path)
                    im = readpng(path)
                    m = im[..., 3] > 0.5
                    lit[tag] = float(im[..., :3][m].mean()) if m.any() else 0.0
                scene.display.shading.light = 'FLAT'
                for suffix in ('-lod', '-lod2'):
                    if lows[suffix]:
                        print('LODLIT %s %s %.4f' % (name, suffix, lit[suffix] / max(1e-6, lit['full'])), flush=True)


main()
