#!/usr/bin/env python3
"""Make aces' real 3D trees, near, and their crossed-quads far versions, from Dari's "Various Forest Assets Pack" (CC BY 4.0).

Run in Blender:  blender -b -P scripts/aces/oak.py -- [PACK.glb] [target/aces] [species ...]

With no species, all of SPECIES are made. A species is a pair of the pack's meshes, a trunk and limbs (bark) and the leaf cards
(a picture of leaves, alpha-tested), set on the trunk's foot and scaled to one unit high, as the other trees are, so that the game
scales each to a height. The near model, <name>.obj, has two materials, the bark, opaque, and the leaves, whose textures are the
pack's, shrunk. The bark is thinned to BARK triangles, and the leaf cards to LEAF at the most, the innermost first and every other
one, which the outer ones hide. The leaves' picture is padded where the cards' UVs leave it, and turned to the species' colour, in
each season; its cards' normals point out of the crown's middle, a little up, and its normal map is flat.

The far model, <name>-lod.obj, is three crossed quads, its picture rendered from the near model itself, from the side, flat in
colour on a transparent ground, at the tree's own width and height. The renderer picks it past the distance in model.cfg.

A species' variants are the same trees, turned and stretched, which share its textures: a folder of their own with the two models.
Their old pictures and models are replaced.
"""
import math
import os
import shutil
import sys

import bpy
import numpy as np
from mathutils import Matrix, Vector

ARGS = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else []
PACK = next((a for a in ARGS if a.endswith('.glb')), os.path.expanduser('~/Coding/aces-sources/forest-assets-pack/various_forest_assets_pack.glb'))
ACES = next((a for a in ARGS if os.path.isdir(a)), os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..', 'target', 'aces'))
ONLY = [a for a in ARGS if not a.endswith('.glb') and not os.path.isdir(a)]

FAR_PIXELS = 1024                        # the far picture's width
LOD_DISTANCE = 60                        # metres, past which the renderer draws the far model
LEAF_LIFT = 0.25                         # how far the leaf cards' normals lean up from straight out of the crown's middle
BARE = None                              # a season without leaves

# What each species is made of. `parts`: the pack's trunk and its leaf cards. `bark`, `leaf`: the triangles of each that are kept,
# at the most. `texture`: the textures' size, bark and leaves. `seasons`: the leaves' mean colour in each, which the old crossed-quads
# trees had; the first is the summer's, which the pictures are turned from. `variants`: name, yaw in degrees, widening along x and z.
SPECIES = {
    'oak1': dict(parts=('Object_70', 'Object_71'), bark=800, leaf=1000, texture=(2048, 2048),
                 seasons={'summer': (74, 91, 40), 'autumn': (124, 82, 31), 'spring': (81, 107, 42), 'winter': BARE},
                 variants=[('oak2', 70, 1.10, 1.00), ('oak3', 200, 0.92, 1.00), ('oak4', 310, 1.00, 1.12)]),
    'elm1': dict(parts=('Object_67', 'Object_68'), bark=500, leaf=1000, texture=(1024, 2048),
                 mono=0.7, seasons={'summer': (62, 76, 30), 'autumn': (126, 101, 28), 'spring': (70, 88, 34), 'winter': BARE},
                 variants=[('elm2', 150, 1.08, 0.95)]),
    'beech1': dict(parts=('Object_10', 'Object_11'), fruit=True, bark=400, leaf=1100, texture=(1024, 2048),
                   seasons={'summer': (54, 63, 23), 'autumn': (137, 73, 22), 'spring': (56, 74, 24), 'winter': BARE},
                   variants=[('beech2', 120, 1.06, 1.00), ('beech3', 240, 0.94, 1.06)]),
    'apple1': dict(parts=('Object_4', 'Object_5'), bark=500, leaf=1000, texture=(1024, 1024),
                   seasons={'summer': (45, 54, 21), 'autumn': (150, 114, 30), 'spring': (73, 83, 50), 'winter': BARE},
                   variants=[]),
}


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


def prepare_leaf(material, uvs, green, size, mono=0.0, fruit=False):
    """Turns the leaf picture to a mean colour, and pads it with transparent texels out to where its cards' UVs reach, which is
    beyond its edges: a card's corner that leaves the picture otherwise takes the texels of the opposite edge, or the edge's, and
    stands out as a dark triangle. Where it is transparent the colour is the leaves' green, so that the filtered edge is not dark.
    The picture is then shrunk to `size` at the most. Returns it, and the UVs of the cards in it."""
    diffuse, _ = texture(material, 'leaf')
    w, h = diffuse.size
    px = np.array(diffuse.pixels[:], dtype=np.float32).reshape(h, w, 4)

    opaque = px[..., 3] > 0.5
    if fruit:
        # the fruit in the picture, red against the leaves, is painted over as leaf, by its brightness
        red = opaque & (px[..., 0] > px[..., 1] * 1.25)
        leafy = opaque & ~red
        tone = px[..., :3][leafy].mean(axis=0)
        lum = px[..., :3].mean(axis=2, keepdims=True) / px[..., :3][leafy].mean()
        px[..., :3] = np.where(red[..., None], tone * np.minimum(lum, 0.9), px[..., :3])
    # the winter's picture: the twigs of the atlas, which are what is left of it that is not leaf, in bark's grey brown, and a pixel
    # thicker, so that the mipmaps a distant tree is drawn from still hold them
    ratio = 0.88 * px[..., 1][opaque].mean() / px[..., 0][opaque].mean()
    stem = opaque & (px[..., 1] < px[..., 0] * ratio) & (px[..., 0] < px[..., 1] * 2.0 + 0.1)
    fat = stem.copy()
    for dy, dx in ((1, 0), (-1, 0), (0, 1), (0, -1)):
        fat |= np.roll(np.roll(stem, dy, axis=0), dx, axis=1)
    twigs = np.zeros_like(px)
    twigs[..., :3] = (0.235, 0.19, 0.15)
    twigs[..., 3] = np.where(fat, 1.0, 0.0)
    mean = px[..., :3][opaque].mean(axis=0)
    green = np.array(green, dtype=np.float32) / 255.0
    gained = px[..., :3] * (green / mean)
    if mono:
        # a picture with flowers or fruit in it is turned toward one hue, by its brightness, so that they do not turn blue
        lum = px[..., :3].mean(axis=2, keepdims=True) / px[..., :3][opaque].mean()
        gained = gained * (1.0 - mono) + green * lum * mono
    px[..., :3] = np.clip(gained, 0.0, 1.0)
    px[~opaque & (px[..., 3] < 0.02), :3] = green

    lo = np.minimum(uvs.min(axis=0), 0.0)
    hi = np.maximum(uvs.max(axis=0), 1.0)
    cw, ch = int(round((hi[0] - lo[0]) * w)), int(round((hi[1] - lo[1]) * h))
    canvas = np.zeros((ch, cw, 4), dtype=np.float32)
    canvas[..., :3] = green
    x0, y0 = int(round(-lo[0] * w)), int(round(-lo[1] * h))
    canvas[y0:y0 + h, x0:x0 + w] = px
    bare = np.zeros_like(canvas)
    bare[..., :3] = twigs[0, 0, :3]
    bare[y0:y0 + h, x0:x0 + w] = twigs

    image = bpy.data.images.new('leaf-padded', cw, ch, alpha=True)
    image.colorspace_settings.name = 'sRGB'
    image.pixels.foreach_set(canvas.ravel())
    k = min(1.0, size / max(cw, ch))
    twig_image = bpy.data.images.new('twigs', cw, ch, alpha=True)
    twig_image.pixels.foreach_set(bare.ravel())
    if k < 1.0:
        image.scale(max(1, int(cw * k)), max(1, int(ch * k)))
        twig_image.scale(max(1, int(cw * k)), max(1, int(ch * k)))
    image['bare'] = np.array(twig_image.pixels[:], dtype=np.float32).tolist()
    image.pack()
    for node in material.node_tree.nodes:
        if node.type == 'TEX_IMAGE' and node.image == diffuse:
            node.image = image

    # the UVs in the padded picture, which the canvas's size makes of the pack's
    return image, (uvs - lo) / (hi - lo)


def flat_normal_map(path):
    image = bpy.data.images.new('flat', 4, 4, alpha=False)
    image.pixels.foreach_set(np.tile(np.array([0.5, 0.5, 1.0, 1.0], dtype=np.float32), 16))
    image.filepath_raw = path
    image.file_format = 'PNG'
    image.save()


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


VIEWS = [(x, y, z) for x in (-1, 0, 1) for y in (-1, 0, 1) for z in (-1, 0, 1) if (x, y, z) != (0, 0, 0)]
CULL_VISIBLE = float(os.environ.get('CULL', 0.6))                      # a card is kept if, from some side, this much of its leaf is not behind other leaf


def hidden_cards(mesh, uv, alpha, share, grid=420):
    """The leaf cards that the others hide: each card's leaf pixels (where the picture is opaque) are drawn, from each of 26
    sides, nearest card first, and a card is kept if from some side `share` of its leaf is not behind the leaf of nearer ones.
    A card that no side sees is drawn for nothing, over, and under, others. Returns the indices of the cards to drop."""
    mesh.calc_loop_triangles()
    tris = list(mesh.loop_triangles)
    co = np.array([v.co[:] for v in mesh.vertices], dtype=np.float64)
    h, w = alpha.shape
    seen = np.zeros(len(tris))
    lo, hi = co.min(axis=0), co.max(axis=0)
    centre, size = (lo + hi) / 2.0, float((hi - lo).max())
    for view in VIEWS:
        d = np.array(view, dtype=np.float64)
        d /= np.linalg.norm(d)
        # the picture plane's axes
        u_axis = np.cross(d, [0.0, 0.0, 1.0] if abs(d[2]) < 0.9 else [1.0, 0.0, 0.0])
        u_axis /= np.linalg.norm(u_axis)
        v_axis = np.cross(d, u_axis)
        pts = (co - centre) / size
        scr = np.stack([pts @ u_axis, pts @ v_axis], axis=1) * (grid - 2) * 0.5 + grid / 2.0
        depth = pts @ d
        order = sorted(range(len(tris)), key=lambda i: depth[list(tris[i].vertices)].mean())
        covered = np.zeros((grid, grid), dtype=bool)
        for i in order:
            t = tris[i]
            p = scr[list(t.vertices)]
            x0, x1 = int(max(0, p[:, 0].min())), int(min(grid - 1, p[:, 0].max()) + 1)
            y0, y1 = int(max(0, p[:, 1].min())), int(min(grid - 1, p[:, 1].max()) + 1)
            if x1 <= x0 or y1 <= y0:
                continue
            gx, gy = np.meshgrid(np.arange(x0, x1 + 1) + 0.5, np.arange(y0, y1 + 1) + 0.5)
            (ax, ay), (bx, by), (cx, cy) = p
            den = (by - cy) * (ax - cx) + (cx - bx) * (ay - cy)
            if abs(den) < 1e-9:
                continue
            l1 = ((by - cy) * (gx - cx) + (cx - bx) * (gy - cy)) / den
            l2 = ((cy - ay) * (gx - cx) + (ax - cx) * (gy - cy)) / den
            l3 = 1.0 - l1 - l2
            inside = (l1 >= 0) & (l2 >= 0) & (l3 >= 0)
            if not inside.any():
                continue
            c = [uv[l] for l in t.loops]
            tu = l1 * c[0][0] + l2 * c[1][0] + l3 * c[2][0]
            tv = l1 * c[0][1] + l2 * c[1][1] + l3 * c[2][1]
            leaf = inside & alpha[np.clip(((1.0 - tv) * h).astype(int), 0, h - 1), np.clip((tu * w).astype(int), 0, w - 1)]
            total = leaf.sum()
            if total == 0:
                continue
            window = covered[y0:y1 + 1, x0:x1 + 1]
            fresh = leaf & ~window
            seen[i] = max(seen[i], fresh.sum() / float(total))
            window |= leaf
    return {i for i, v in enumerate(seen) if v < share}


def thin_leaves(mesh, crown, limit, dropped):
    """Of the cards that stay, drops those beyond `limit` triangles: every other one, from the middle of the crown out."""
    keep = [i for i in range(len(mesh.polygons)) if i not in dropped]
    if len(keep) <= limit:
        return dropped
    order = sorted(keep, key=lambda i: (mesh.polygons[i].center - crown).length)
    drop = len(keep) - limit
    inner = order[:min(2 * drop, int(len(order) * 0.8))]
    step = max(1, len(inner) // max(drop, 1))
    return dropped | set(inner[::step][:drop])


def delete_cards(mesh, cards):
    import bmesh
    bm = bmesh.new()
    bm.from_mesh(mesh)
    bm.faces.ensure_lookup_table()
    bmesh.ops.delete(bm, geom=[bm.faces[i] for i in sorted(cards)], context='FACES')
    bm.to_mesh(mesh)
    bm.free()


def thin_bark(obj, limit, material):
    count = len(obj.data.polygons)
    if count <= limit:
        return
    mod = obj.modifiers.new('thin', 'DECIMATE')
    mod.ratio = limit / float(count)
    mesh = bpy.data.meshes.new_from_object(obj.evaluated_get(bpy.context.evaluated_depsgraph_get()))
    mesh.materials.append(material)
    obj.modifiers.remove(mod)
    obj.data = mesh


TOP_PIXELS = 512                         # the picture of the crown from above, beneath the side picture in the same texture
DOME = 0.08                              # how far the card from above rises at its middle, in its width


def top_card(width, centre, height):
    """The card from above: a square of the crown's width, horizontal at its widest, raised a little at its middle into a dome of
    eight triangles, so that it does not show as a plate when seen across the crown. Returns its vertices, with UVs in the square
    of its picture, 0 to 1."""
    h = width / 2.0
    ring = [(-h, -h), (0.0, -h), (h, -h), (h, 0.0), (h, h), (0.0, h), (-h, h), (-h, 0.0)]
    pts = [(0.0, 0.0)] + ring
    pos = [(centre[0] + x, height + DOME * width * (1.0 - max(abs(x), abs(z)) / h), centre[1] + z) for x, z in pts]
    uv = [(x / width + 0.5, -z / width + 0.5) for x, z in pts]
    fan = [(0, 1 + k, 1 + (k + 1) % 8) for k in range(8)]
    return pos, uv, fan


def write_far(out, name, material, width, centre, yaw, widen, side, card=None, turn=None):
    """Three quads through the middle, 60 degrees apart, both windings, as the trees were, at the tree's width, and a card from
    above. `side` is the share of the picture's height that the side picture takes, from the top; `card` is the card's vertices
    from top_card, turned and stretched by `turn`, for a variant."""
    r = width / 2.0 * widen
    v0 = 1.0 - side
    pos, uv, nrm, tris = [], [(0.0, v0), (1.0, v0), (1.0, 1.0), (0.0, 1.0)], [], []
    out_n = 1.0 / math.sqrt(1.0 + LEAF_LIFT * LEAF_LIFT)
    for k in range(3):
        a = math.radians(60.0 * k + yaw)
        dx, dz = math.cos(a) * r, math.sin(a) * r
        first = len(pos)
        pos += [(centre[0] - dx, 0.0, centre[1] - dz), (centre[0] + dx, 0.0, centre[1] + dz),
                (centre[0] + dx, 1.0, centre[1] + dz), (centre[0] - dx, 1.0, centre[1] - dz)]
        # the crown is lit from every side: normals out from the trunk, tilted up
        for sx in (-1.0, 1.0, 1.0, -1.0):
            nrm.append((sx * math.cos(a) * out_n, LEAF_LIFT * out_n, sx * math.sin(a) * out_n))
        i = first
        tris += [[(i, 0, i), (i + 1, 1, i + 1), (i + 2, 2, i + 2)], [(i, 0, i), (i + 2, 2, i + 2), (i + 3, 3, i + 3)],
                 [(i, 0, i), (i + 2, 2, i + 2), (i + 1, 1, i + 1)], [(i, 0, i), (i + 3, 3, i + 3), (i + 2, 2, i + 2)]]
    sides = len(pos)
    if card is not None:
        cpos, cuv, fan = card
        move = turn or (lambda x, z: (x, z))
        cx, cz = move(cpos[0][0], cpos[0][2])
        first, first_uv = len(pos), len(uv)
        for (x, y, z), (u, v) in zip(cpos, cuv):
            x, z = move(x, z)
            pos.append((x, y, z))
            # in the atlas: the picture's left half, in the rows beneath the side picture
            uv.append((u * 0.5, v * (1.0 - side)))
            # up and outward from the middle of the crown, as the side cards are lit, and straight up at its middle
            dx, dz = x - cx, z - cz
            length = math.hypot(dx, dz)
            share = min(1.0, length / (width / 2.0 * widen)) if length > 0.0 else 0.0
            nx, nz = (dx / length * share, dz / length * share) if length > 0.0 else (0.0, 0.0)
            ny = max(LEAF_LIFT, 1.0 - share)
            n = math.sqrt(nx * nx + ny * ny + nz * nz)
            nrm.append((nx / n, ny / n, nz / n))
        for a, b, c in fan:
            ia, ib, ic = first + a, first + b, first + c
            ta, tb, tc = first_uv + a, first_uv + b, first_uv + c
            # facing up, and facing down, from either side of the crown
            tris.append([(ia, ta, ia), (ic, tc, ic), (ib, tb, ib)])
            tris.append([(ia, ta, ia), (ib, tb, ib), (ic, tc, ic)])
    write_obj(os.path.join(out, name + '-lod.obj'),
              '# a tree, far: three crossed quads and a card from above, of a picture of the near tree, by scripts/aces/oak.py',
              pos, uv, nrm, [(material, tris)])
    return pos[:sides]


def check_far(name, far, xs, zs):
    """The far version stands where the near one does: the crossed cards' common axis is within 5% of the near tree's width of
    its middle, and their width is within 5% of its width."""
    width = max(max(xs) - min(xs), max(zs) - min(zs))
    fx, fz = [p[0] for p in far], [p[2] for p in far]
    axis = ((max(fx) + min(fx)) / 2.0, (max(fz) + min(fz)) / 2.0)
    middle = ((max(xs) + min(xs)) / 2.0, (max(zs) + min(zs)) / 2.0)
    far_width = max(max(fx) - min(fx), max(fz) - min(fz))
    if abs(far_width - width) > 0.05 * width or abs(axis[0] - middle[0]) > 0.05 * width or abs(axis[1] - middle[1]) > 0.05 * width:
        raise SystemExit('%s: far width %.3f at %.3f %.3f, near %.3f at %.3f %.3f' % (name, far_width, axis[0], axis[1], width, middle[0], middle[1]))


def clean(out):
    """Empties a species' folder of what it had."""
    os.makedirs(out, exist_ok=True)
    for f in os.listdir(out):
        os.remove(os.path.join(out, f))


def make(name, spec):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.ops.import_scene.gltf(filepath=PACK)

    # the pack holds every tree; only the species' two meshes are kept
    for o in list(bpy.data.objects):
        if o.name not in spec['parts']:
            bpy.data.objects.remove(o, do_unlink=True)
    bark, leaf = [bpy.data.objects[n] for n in spec['parts']]
    parts = [bark, leaf]
    # the glb places each mesh by a node of its own, which Blender forgets at its next update: the places are put into the
    # meshes now, once, so that every vertex is where it stands in the pack, and the objects stay at the origin
    for o in parts:
        o.data.transform(o.matrix_world)
        o.matrix_world = Matrix.Identity(4)
    bark_material, leaf_material = bark.material_slots[0].material, leaf.material_slots[0].material

    # the trunk's foot and the whole's height, before anything is thinned
    wbark = [bark.matrix_world @ v.co for v in bark.data.vertices]
    wleaf = [leaf.matrix_world @ v.co for v in leaf.data.vertices]
    low = min(v.z for v in wbark)
    top = max(v.z for v in wbark + wleaf)
    # the trunk's foot is where its lowest part is, not the middle of the limbs' reach
    base = [v for v in wbark if v.z < low + 0.02 * (top - low)]
    foot = Vector((sum(v.x for v in base) / len(base), sum(v.y for v in base) / len(base), low))
    height = top - foot.z
    scale = 1.0 / height
    reach = [((v.x - foot.x) * (1.0 / height), (v.y - foot.y) * (1.0 / height)) for v in wbark + wleaf]
    crown = Vector(np.mean([[v.x, v.y, v.z] for v in wleaf], axis=0))
    print('TREE %s: height %.2f m' % (name, height))

    thin_bark(bark, spec['bark'], bark_material)

    # the leaf cards' UVs reach beyond the picture: it is padded, and they are set in the padded one
    leaf_uv = np.array([d.uv[:] for d in leaf.data.uv_layers.active.data], dtype=np.float32)
    seasons = spec['seasons']
    summer = np.array(seasons['summer'], dtype=np.float32)
    padded, leaf_uv = prepare_leaf(leaf_material, leaf_uv, seasons['summer'], spec['texture'][1], spec.get('mono', 0.0), spec.get('fruit', False))

    # the leaf cards that no side of the tree sees, and any beyond the species' limit
    alpha = np.array(padded.pixels[:], dtype=np.float32).reshape(padded.size[1], padded.size[0], 4)[..., 3] > 0.5
    total = len(leaf.data.polygons)
    dropped = hidden_cards(leaf.data, leaf_uv, alpha, CULL_VISIBLE)
    hidden = len(dropped)
    dropped = thin_leaves(leaf.data, crown, spec['leaf'], dropped)
    print('TREE %s: leaf cards %d, hidden %d, thinned %d' % (name, total, hidden, len(dropped) - hidden))

    positions, uvs, normals, groups = [], [], [], []
    names = {}
    for o, key in ((bark, 'bark'), (leaf, 'leaf')):
        mesh = o.data
        mesh.calc_loop_triangles()
        normal_of = (lambda l: mesh.corner_normals[l].vector) if hasattr(mesh, 'corner_normals') else (lambda l: mesh.loops[l].normal)
        uv_layer = mesh.uv_layers.active.data
        tris = []
        m3 = o.matrix_world.to_3x3().inverted().transposed()
        for t in mesh.loop_triangles:
            if key == 'leaf' and t.index in dropped:
                continue
            tri = []
            for loop, vert in zip(t.loops, t.vertices):
                p = o.matrix_world @ mesh.vertices[vert].co
                q = (p - foot) * scale
                # Blender's Z up to the OBJ's Y up
                positions.append((q.x, q.z, -q.y))
                if key == 'leaf':
                    uv = leaf_uv[loop]
                    uvs.append((float(uv[0]), float(uv[1])))
                    # foliage is lit as a whole crown: straight out from its middle, a little up
                    n = ((p - crown).normalized() + Vector((0, 0, LEAF_LIFT))).normalized()
                else:
                    uv = uv_layer[loop].uv
                    uvs.append((uv.x, uv.y))
                    n = (m3 @ Vector(normal_of(loop))).normalized()
                normals.append((n.x, n.z, -n.y))
                tri.append((len(positions) - 1, len(uvs) - 1, len(normals) - 1))
            tris.append(tri)
        groups.append(('mapobjects/trees/%s/%s-%s' % (name, name, key), tris))
        names[key] = bark_material if key == 'bark' else leaf_material

    # the foot is the origin, or the tree is planted off its place
    lowest = min(p[1] for p in positions)
    feet = [p for p in positions if p[1] < lowest + 0.02]
    fx, fz = sum(p[0] for p in feet) / len(feet), sum(p[2] for p in feet) / len(feet)
    if abs(fx) > 0.02 or abs(fz) > 0.02:
        raise SystemExit('%s stands %.3f %.3f off its origin' % (name, fx, fz))
    print('TREE %s: foot %.4f %.4f' % (name, fx, fz))
    # the tree is whole: its width is what the pack's vertices say, to 3%, whatever has been thinned
    expect = max(max(r[0] for r in reach) - min(r[0] for r in reach), max(r[1] for r in reach) - min(r[1] for r in reach))
    got = max(max(p[0] for p in positions) - min(p[0] for p in positions), max(p[2] for p in positions) - min(p[2] for p in positions))
    if abs(got - expect) > 0.03 * expect:
        raise SystemExit('%s is %.3f wide, and the pack says %.3f' % (name, got, expect))

    delete_cards(leaf.data, dropped)
    print('TREE %s: bark %d, leaf %d triangles' % (name, len(bark.data.polygons), len(leaf.data.polygons)))

    out = os.path.join(ACES, 'models', 'mapobjects', 'trees', name)
    clean(out)

    write_obj(os.path.join(out, name + '.obj'),
              "# a tree, near: %s and %s from Dari's Various Forest Assets Pack (CC BY 4.0), by scripts/aces/oak.py" % tuple(spec['parts']),
              positions, uvs, normals, groups)

    # the textures; the leaves' normal map is flat, for the crown to be lit by its vertices'
    diffuse, normal = texture(bark_material, 'bark')
    for image, suffix in ((diffuse, ''), (normal, '_norm')):
        if image is not None:
            w, h = image.size
            k = min(1.0, spec['texture'][0] / max(w, h))
            save_image(image, os.path.join(out, '%s-bark%s.png' % (name, suffix)), (max(1, int(w * k)), max(1, int(h * k))))
    flat_normal_map(os.path.join(out, '%s-leaf_norm.png' % name))

    for key, extra in (('bark', ('roughness 0.8\n\thardness 0.2\n\tspecularity 0.1\n')),
                       ('leaf', ('roughness 0.3\n\thardness 0\n\tspecularity 0.163265\n\tsurface "alpha_test"\n\talpha_test 0.5\n'))):
        with open(os.path.join(out, '%s-%s.mat' % (name, key)), 'w') as f:
            f.write('{\n\tdiffusemap mapobjects/trees/%s/%s-%s\n\t%s}\n' % (name, name, key, extra))
    with open(os.path.join(out, 'model.cfg'), 'w') as f:
        f.write('{\n"type" "lod"\n"distance" "%d"\n}\n' % LOD_DISTANCE)

    # the far model: a picture of the near one from the side, at its width and height
    xs = [p[0] for p in positions]
    zs = [p[2] for p in positions]
    width = max(max(xs) - min(xs), max(zs) - min(zs))
    centre = ((max(xs) + min(xs)) / 2.0, (max(zs) + min(zs)) / 2.0)
    # the height at which the crown is widest, where the card from above lies
    best, widest = -1.0, 0.5
    for k in range(10, 95, 3):
        y = k / 100.0
        band = [p for p in positions if abs(p[1] - y) < 0.04]
        if len(band) > 8:
            reach = max(max(p[0] for p in band) - min(p[0] for p in band), max(p[2] for p in band) - min(p[2] for p in band))
            if reach > best:
                best, widest = reach, y
    far_w = FAR_PIXELS
    far_h = int(round(FAR_PIXELS / width))
    print('TREE %s: width %.3f of its height, far picture %d x %d' % (name, width, far_w, far_h))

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
    # from the side, along Blender's y, which is the OBJ's -z; the picture is centred on the tree's middle
    cam.location = (foot.x + centre[0] / scale, foot.y - 100, foot.z + height / 2.0)
    cam.rotation_euler = (math.radians(90), 0, 0)

    # from straight above, over the same middle, as wide as the crown
    top_data = bpy.data.cameras.new('top')
    top_data.type = 'ORTHO'
    top_data.ortho_scale = width * height
    top_data.clip_end = 1000
    top = bpy.data.objects.new('top', top_data)
    scene.collection.objects.link(top)
    top.location = (foot.x + centre[0] / scale, foot.y - centre[1] / scale, foot.z + height + 10.0)
    top.rotation_euler = (0, 0, 0)
    side_rows = far_h
    rows = side_rows + TOP_PIXELS
    share = side_rows / float(rows)

    def render_atlas(path):
        # the side picture and the one from above, in one texture: the side one at the top, the other beneath it, to the left
        pictures = []
        for camera, size in ((cam, (far_w, far_h)), (top, (TOP_PIXELS, TOP_PIXELS))):
            scene.camera = camera
            scene.render.resolution_x, scene.render.resolution_y = size
            scene.render.filepath = path + '.part.png'
            bpy.ops.render.render(write_still=True)
            image = bpy.data.images.load(path + '.part.png')
            pictures.append(np.array(image.pixels[:], dtype=np.float32).reshape(size[1], size[0], 4))
            bpy.data.images.remove(image)
        os.remove(path + '.part.png')
        atlas = np.zeros((rows, far_w, 4), dtype=np.float32)
        atlas[TOP_PIXELS:, :, :] = pictures[0]
        atlas[:TOP_PIXELS, :TOP_PIXELS, :] = pictures[1]
        image = bpy.data.images.new('atlas', far_w, rows, alpha=True)
        image.pixels.foreach_set(atlas.ravel())
        image.filepath_raw = path
        image.file_format = 'PNG'
        image.save()
        bpy.data.images.remove(image)

    # the seasons: the leaves of each turned to its colour, near and far; the bare ones are the twigs of the atlas, near and far
    base = np.array(padded.pixels[:], dtype=np.float32).reshape(padded.size[1], padded.size[0], 4)
    padded_bare = np.array(padded['bare'], dtype=np.float32).reshape(base.shape)
    for season, colour in seasons.items():
        px = base.copy()
        if colour is BARE:
            px = padded_bare.copy()
        else:
            px[..., :3] = np.clip(px[..., :3] * (np.array(colour, dtype=np.float32) / summer), 0.0, 1.0)
        padded.pixels.foreach_set(px.ravel())
        suffix = '' if season == 'summer' else '-' + season
        padded.filepath_raw = os.path.join(out, '%s-leaf%s.png' % (name, suffix))
        padded.file_format = 'PNG'
        padded.save()
        render_atlas(os.path.join(out, '%s-lod%s.png' % (name, suffix)))

    near_box = (min(xs), max(xs), min(zs), max(zs))
    lod_material = 'mapobjects/trees/%s/%s-lod' % (name, name)
    card = top_card(width, centre, widest)
    check_far(name, write_far(out, name, lod_material, width, centre, 0.0, 1.0, share, card), xs, zs)
    if not os.path.exists(os.path.join(out, name + '-lod_norm.png')):
        flat_normal_map(os.path.join(out, name + '-lod_norm.png'))
    with open(os.path.join(out, name + '-lod.mat'), 'w') as f:
        f.write('{\n\tdiffusemap %s\n\troughness 0.3\n\thardness 0\n\tspecularity 0.163265\n'
                '\tsurface "alpha_test"\n\talpha_test 0.5\n}\n' % lod_material)

    # the variants: the same near and far models, turned and stretched, in folders of their own, with the species' textures
    for variant, yaw, sx, sz in spec['variants']:
        vout = os.path.join(ACES, 'models', 'mapobjects', 'trees', variant)
        clean(vout)
        c, sn = math.cos(math.radians(yaw)), math.sin(math.radians(yaw))
        turn = lambda x, z: (x * c + z * sn, -x * sn + z * c)
        vpos = []
        for x, y, z in positions:
            x, z = turn(x * sx, z * sz)
            vpos.append((x, y, z))
        vnor = []
        for x, y, z in normals:
            x, z = turn(x / sx, z / sz)
            length = math.sqrt(x * x + y * y + z * z) or 1.0
            vnor.append((x / length, y / length, z / length))
        write_obj(os.path.join(vout, variant + '.obj'),
                  '# a tree, near: %s turned %g degrees and widened %g by %g, with its textures, by scripts/aces/oak.py' % (name, yaw, sx, sz),
                  vpos, uvs, vnor, groups)
        vxs = [p[0] for p in vpos]
        vzs = [p[2] for p in vpos]
        vwidth = max(max(vxs) - min(vxs), max(vzs) - min(vzs))
        vcentre = ((max(vxs) + min(vxs)) / 2.0, (max(vzs) + min(vzs)) / 2.0)
        # the card from above is the species' own, put where the variant's near tree is
        vturn = lambda x, z: turn(x * sx, z * sz)
        check_far(variant, write_far(vout, variant, 'mapobjects/trees/%s/%s-lod' % (name, name), vwidth, vcentre, yaw, 1.0, share,
                                     (card[0], card[1], card[2]), vturn), vxs, vzs)
        with open(os.path.join(vout, 'model.cfg'), 'w') as f:
            f.write('{\n"type" "lod"\n"distance" "%d"\n}\n' % LOD_DISTANCE)
        print('TREE %s: variant %s, width %.3f' % (name, variant, vwidth))


for species in (ONLY or list(SPECIES)):
    make(species, SPECIES[species])
