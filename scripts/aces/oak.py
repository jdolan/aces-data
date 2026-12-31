#!/usr/bin/env python3
"""Make aces' real 3D oak, near, and its crossed-quads far version, from Dari's "Various Forest Assets Pack" (CC BY 4.0).

Run in Blender:  blender -b -P scripts/aces/oak.py -- [PACK.glb] [target/aces]

The pack's OakBark (Object_70) and OakBranchAtlas (Object_71) are joined, set on their trunk's foot, and scaled to one unit high,
as the other trees are, so that the game scales each to a height. The near model, oak1.obj, has two materials: the bark, opaque,
and the leaves, alpha-tested, whose textures are the pack's, shrunk to 2048 at the most. The far model, oak1-lod.obj, is the
crossed quads that the trees were, its picture rendered from the near model itself, from the side, flat in colour on a
transparent ground, at the tree's own width and height. The renderer picks it past the distance in model.cfg.

This is the summer's. The other seasons, and a rendered normal map for the far one, come later.
"""
import math
import os
import shutil
import sys

import bpy
from mathutils import Vector

ARGS = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else []
PACK = ARGS[0] if len(ARGS) > 0 else os.path.expanduser('~/Coding/aces-sources/forest-assets-pack/various_forest_assets_pack.glb')
ACES = ARGS[1] if len(ARGS) > 1 else os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..', 'target', 'aces')

NAME = 'oak1'
PARTS = ('Object_70', 'Object_71')       # OakBark, OakBranchAtlas
MATERIALS = {'OakBark': 'bark', 'OakBranchAtlas': 'leaf'}
TEXTURE_MAX = 2048
FAR_PIXELS = 1024                        # the far picture's width
LOD_DISTANCE = 120                       # metres, past which the renderer draws the far model


def save_image(image, path, size):
    image.scale(*size) if tuple(image.size) != tuple(size) else None
    image.filepath_raw = path
    image.file_format = 'PNG'
    image.save()


def texture(material, kind):
    for node in material.node_tree.nodes:
        if node.type == 'TEX_IMAGE' and node.image and (node.label == kind or node.name.startswith(kind) or True):
            pass
    nodes = [n for n in material.node_tree.nodes if n.type == 'TEX_IMAGE' and n.image]
    normal = [n for n in nodes if n.label == 'NORMAL MAP' or 'normal' in n.name.lower()]
    diffuse = [n for n in nodes if n not in normal]
    return (diffuse[0].image if diffuse else None), (normal[0].image if normal else None)


def write_obj(path, header, positions, uvs, normals, groups):
    """groups: a list of (material name, [(v, vt, vn) * 3 per triangle])."""
    with open(path, 'w') as f:
        f.write(header + '\n')
        for u, v in uvs:
            f.write('vt %.6f %.6f\n' % (u, v))
        for p in positions:
            f.write('v %.6f %.6f %.6f\n' % p)
        for n in normals:
            f.write('vn %.6f %.6f %.6f\n' % n)
        for name, tris in groups:
            f.write('usemtl %s\n' % name)
            for tri in tris:
                f.write('f ' + ' '.join('%d/%d/%d' % (v + 1, vt + 1, vn + 1) for v, vt, vn in tri) + '\n')


def main():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.ops.import_scene.gltf(filepath=PACK)

    # the pack holds every tree; only the oak's two meshes are kept
    for o in list(bpy.data.objects):
        if o.name not in PARTS:
            bpy.data.objects.remove(o, do_unlink=True)
    parts = [bpy.data.objects[n] for n in PARTS]
    depsgraph = bpy.context.evaluated_depsgraph_get()

    # world positions of every vertex, to find the trunk's foot and the whole's height
    world = {}
    for o in parts:
        world[o.name] = [o.matrix_world @ v.co for v in o.data.vertices]
    allv = [v for vs in world.values() for v in vs]
    bark = world[PARTS[0]]
    foot = Vector((sum(v.x for v in bark) / len(bark), sum(v.y for v in bark) / len(bark), min(v.z for v in bark)))
    top = max(v.z for v in allv)
    height = top - foot.z
    scale = 1.0 / height
    print('OAK height %.2f m, %d vertices' % (height, len(allv)))

    positions, uvs, normals, groups = [], [], [], []
    names = {}
    for o in parts:
        mesh = o.data
        mat = o.material_slots[0].material
        key = MATERIALS[mat.name]
        mesh.calc_loop_triangles()
        normal_of = (lambda l: mesh.corner_normals[l].vector) if hasattr(mesh, 'corner_normals') else (lambda l: mesh.loops[l].normal)
        uv_layer = mesh.uv_layers.active.data
        tris = []
        m3 = o.matrix_world.to_3x3().inverted().transposed()
        for t in mesh.loop_triangles:
            tri = []
            for loop, vert in zip(t.loops, t.vertices):
                p = o.matrix_world @ mesh.vertices[vert].co
                q = (p - foot) * scale
                # Blender's Z up to the OBJ's Y up
                positions.append((q.x, q.z, -q.y))
                uv = uv_layer[loop].uv
                uvs.append((uv.x, uv.y))
                n = (m3 @ Vector(normal_of(loop))).normalized()
                normals.append((n.x, n.z, -n.y))
                tri.append((len(positions) - 1, len(uvs) - 1, len(normals) - 1))
            tris.append(tri)
        groups.append(('mapobjects/trees/%s/%s-%s' % (NAME, NAME, key), tris))
        names[key] = mat

    out = os.path.join(ACES, 'models', 'mapobjects', 'trees', NAME)
    os.makedirs(out, exist_ok=True)

    write_obj(os.path.join(out, NAME + '.obj'),
              '# an oak, near: OakBark and OakBranchAtlas from Dari\'s Various Forest Assets Pack (CC BY 4.0), by scripts/aces/oak.py',
              positions, uvs, normals, groups)

    # the textures, shrunk to 2048 at the most
    for key, mat in names.items():
        diffuse, normal = texture(mat, key)
        for image, suffix in ((diffuse, ''), (normal, '_norm')):
            if image is None:
                continue
            w, h = image.size
            k = min(1.0, TEXTURE_MAX / max(w, h))
            save_image(image, os.path.join(out, '%s-%s%s.png' % (NAME, key, suffix)), (max(1, int(w * k)), max(1, int(h * k))))

    for key, extra in (('bark', ('roughness 0.8\n\thardness 0.2\n\tspecularity 0.1\n')),
                       ('leaf', ('roughness 0.3\n\thardness 0\n\tspecularity 0.163265\n\tsurface "alpha_test"\n\talpha_test 0.5\n'))):
        with open(os.path.join(out, '%s-%s.mat' % (NAME, key)), 'w') as f:
            f.write('{\n\tdiffusemap mapobjects/trees/%s/%s-%s\n\t%s}\n' % (NAME, NAME, key, extra))

    with open(os.path.join(out, 'model.cfg'), 'w') as f:
        f.write('{\n"type" "lod"\n"distance" "%d"\n}\n' % LOD_DISTANCE)

    # the far model: a picture of the near one from the side, at its width and height
    xs = [(v.x - foot.x) * scale for v in allv]
    ys = [(v.y - foot.y) * scale for v in allv]
    width = max(max(xs) - min(xs), max(ys) - min(ys))
    middle = Vector(((max(xs) + min(xs)) / 2.0 / scale + foot.x, (max(ys) + min(ys)) / 2.0 / scale + foot.y, 0))
    far_w = FAR_PIXELS
    far_h = int(round(FAR_PIXELS / width))
    print('OAK width %.3f of its height, far picture %d x %d' % (width, far_w, far_h))

    scene = bpy.context.scene
    scene.render.engine = 'BLENDER_EEVEE'
    scene.eevee.taa_render_samples = 16
    scene.render.resolution_x, scene.render.resolution_y = far_w, far_h
    scene.render.film_transparent = True
    scene.render.image_settings.file_format = 'PNG'
    scene.render.image_settings.color_mode = 'RGBA'
    scene.view_settings.view_transform = 'Standard'

    # flat colour: each material is its picture, unlit, cut out by its alpha, where it has any
    for key, mat in names.items():
        diffuse, _ = texture(mat, key)
        mat.use_nodes = True
        tree = mat.node_tree
        tree.nodes.clear()
        tex = tree.nodes.new('ShaderNodeTexImage')
        tex.image = diffuse
        emit = tree.nodes.new('ShaderNodeEmission')
        out_node = tree.nodes.new('ShaderNodeOutputMaterial')
        tree.links.new(tex.outputs['Color'], emit.inputs['Color'])
        if key == 'leaf':
            clear = tree.nodes.new('ShaderNodeBsdfTransparent')
            mix = tree.nodes.new('ShaderNodeMixShader')
            tree.links.new(tex.outputs['Alpha'], mix.inputs['Fac'])
            tree.links.new(clear.outputs['BSDF'], mix.inputs[1])
            tree.links.new(emit.outputs['Emission'], mix.inputs[2])
            tree.links.new(mix.outputs['Shader'], out_node.inputs['Surface'])
            mat.surface_render_method = 'BLENDED'
        else:
            tree.links.new(emit.outputs['Emission'], out_node.inputs['Surface'])

    cam_data = bpy.data.cameras.new('far')
    cam_data.type = 'ORTHO'
    cam_data.ortho_scale = max(width, 1.0) * height
    cam_data.clip_end = 1000
    cam = bpy.data.objects.new('far', cam_data)
    scene.collection.objects.link(cam)
    scene.camera = cam
    cam.location = (middle.x, middle.y - 100, foot.z + height / 2.0)
    cam.rotation_euler = (math.radians(90), 0, 0)

    scene.render.filepath = os.path.join(out, NAME + '-lod.png')
    bpy.ops.render.render(write_still=True)

    # three quads through the trunk, 60 degrees apart, both windings, as the trees were, at the tree's width
    r = width / 2.0
    pos, uv, nrm, tris = [], [(0.0, 0.0), (1.0, 0.0), (1.0, 1.0), (0.0, 1.0)], [], []
    for k in range(3):
        a = math.radians(60.0 * k)
        dx, dz = math.cos(a) * r, math.sin(a) * r
        base = len(pos)
        pos += [(-dx, 0.0, -dz), (dx, 0.0, dz), (dx, 1.0, dz), (-dx, 1.0, -dz)]
        nx, nz = -math.sin(a), math.cos(a)
        # the crown is lit from every side: normals out from the trunk, tilted up
        for sx in (-1.0, 1.0, 1.0, -1.0):
            nrm.append((sx * math.cos(a) * 0.8, 0.6, sx * math.sin(a) * 0.8))
        i = base
        tris += [[(i, 0, i), (i + 1, 1, i + 1), (i + 2, 2, i + 2)], [(i, 0, i), (i + 2, 2, i + 2), (i + 3, 3, i + 3)],
                 [(i, 0, i), (i + 2, 2, i + 2), (i + 1, 1, i + 1)], [(i, 0, i), (i + 3, 3, i + 3), (i + 2, 2, i + 2)]]
    write_obj(os.path.join(out, NAME + '-lod.obj'),
              '# an oak, far: three crossed quads of a picture of the near oak, by scripts/aces/oak.py',
              pos, uv, nrm, [('mapobjects/trees/%s/%s-lod' % (NAME, NAME), tris)])

    # the old crossed-quads oak's normal map, until the far one has its own rendered
    shutil.copy(os.path.join(out, NAME + '_norm.png'), os.path.join(out, NAME + '-lod_norm.png'))

    with open(os.path.join(out, NAME + '-lod.mat'), 'w') as f:
        f.write('{\n\tdiffusemap mapobjects/trees/%s/%s-lod\n\troughness 0.3\n\thardness 0\n\tspecularity 0.163265\n'
                '\tsurface "alpha_test"\n\talpha_test 0.5\n}\n' % (NAME, NAME))


main()
