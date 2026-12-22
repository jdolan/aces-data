#!/usr/bin/env python3
"""
Writes the pilot model, target/aces/players/pilot, from JohnyxTR's "Pilot - World War 1" (Sketchfab, CC BY
4.0; docs/players-pilot.txt), seated by its own rig, in place of FlightGear's ww1_pilot_old, which
pilots.py used to write.

Usage: python3 scripts/aces/pilot_figure.py [SOURCE]
  SOURCE  the downloaded model: source/Pilot_Yeferson_1-8.fbx and textures/ (default: SOURCES/pilot, the
          aces-sources folder, ~/Coding/aces-sources or $ACES_SOURCES)
It runs Blender ($BLENDER, or /Applications/Blender.app) headless on this same file to pose and write the
meshes, and then, with numpy and Pillow (quetoo's tools' virtual environment), the textures, the
materials and the skin; then acmaterials.py on players/pilot, which keeps the authored normal maps, caps
the textures at 2048 and stores them as JPEGs. Render the icon afterwards with pilot_icon.py.

The figure. The FBX is a Mixamo rig of 49 bones, standing, and eight meshes, about 11,200 triangles,
each skinned to it. It is posed seated, from its rest pose: the spine leans back RECLINE degrees and the
neck and the head turn its eyes level again; each leg and each arm is set by two-bone inverse kinematics,
its knee or its elbow bent toward a pole, the ankles to the rudder bar (FEET), the right wrist to the
stick and the left to the throttle (HANDS, from each shoulder, for the figure's arms are short); the feet
are raised ANKLE degrees from horizontal, toes forward, and each finger's three joints curl CURL degrees.
The posed meshes, with the rig applied, are what is written: nothing is decimated or left out.

Its seat. Every aircraft's seats were fitted to ww1_pilot_old (pilots.py), whose origin is its seat and
whose eyes are EYE from it. This figure is placed so that its eyes, the middle of its eyeballs (the head
mesh's vertices mapped to the eye inset at the lower right of the face's texture), are there too, so
that no seat moves. It is slimmer than ww1_pilot_old, and its back is 0.1 m forward of that figure's:
its bounds lie within the old ones but for its toes, 0.03 m further forward, and its seat, 0.03 m lower.

Its parts, which the client game draws at the seat as a player model's: head.obj, the head and the
leather helmet; upper.obj, the coat, its pockets and belt, and the shirt and gloves; lower.obj, the
breeches and boots. Each is an OBJ in the game's axes (x forward, y left, z up, metres, about the seat),
written as ac2obj.py's are, `v X Z Y`, each face reversed to stay counter-clockwise in the file's
mirrored axes; normals are the rig's own, as Blender deforms them. Each material is a mesh of its part,
which default.skin dresses: h_face and h_helmet, u_jacket and u_shirt, l_legs, in players/pilot/face,
helmet, jacket, shirt and legs.

Its textures, by material: the FBX names none, so they are matched by their names (MATERIALS). The face's
and the helmet's are the two "head" maps: AlbedoHead2-0 is the face and AlbedoMapHead, despite its name,
the helmet. Each albedo, with its ambient occlusion multiplied in where it has one, is the diffusemap, its
islands spread outward over the texels no face uses (the helmet's and the legs' are transparent there),
so that the mipmaps do not bleed at the seams. The normal maps are OpenGL's, green up, as Sketchfab takes
them (a height field's map is integrable only one way round, and at coarse scales the helmet's, the
face's, the coat's and the legs' are so; the shirt's is undecided); Quetoo's OBJ loader negates v, so
green is inverted for the normalmap. The face's photograph is cold, a lavender that the game's light makes
a corpse's: its colour is balanced to a fair skin's (SKIN), its brightness kept.
"""
import json, math, os, subprocess, sys

HERE = os.path.dirname(os.path.abspath(__file__))
DATA = os.path.dirname(os.path.dirname(HERE))
PLAYER = DATA + '/target/aces/players/pilot'
SOURCES = os.path.expanduser(os.environ.get('ACES_SOURCES', '~/Coding/aces-sources'))
FBX = 'source/Pilot_Yeferson_1-8.fbx'
BLENDER = os.environ.get('BLENDER', '/Applications/Blender.app/Contents/MacOS/Blender')

# The pose, in the game's axes (x forward, y left, z up, metres) about the seat.
EYE = (-0.15, 0.0, 0.77)
RECLINE = 20.0
HANDS = {'Right': (0.36, 0.12, -0.24), 'Left': (0.32, 0.04, -0.14)}      # wrists, from each shoulder
ELBOWS = {'Right': (0.05, -0.45, 0.15), 'Left': (0.0, 0.50, 0.20)}       # poles
FEET = {'Right': (0.52, -0.14, 0.02), 'Left': (0.52, 0.14, 0.02)}        # ankles
KNEES = {'Right': (0.80, -0.20, 0.50), 'Left': (0.80, 0.20, 0.50)}       # poles
ANKLE = 35.0
CURL = 50.0

# Each of the FBX's meshes: the part it is written to, and its mesh (OBJ usemtl) there.
MESHES = {
    'Low_Head_Yeferson': ('head', 'h_face'),
    'Mesh_Heltmet': ('head', 'h_helmet'),
    'Mesh_Jaket': ('upper', 'u_jacket'),
    'Mesh_Jaket_Bolsillos': ('upper', 'u_jacket'),
    'Mesh_Jaket_Correa': ('upper', 'u_jacket'),
    'Mesh_Shirt-Guantes': ('upper', 'u_shirt'),
    'Mesh_Legs_Boots': ('lower', 'l_legs'),
    'Mesh_Legs_Pants': ('lower', 'l_legs'),
}
PARTS = ('head', 'upper', 'lower')

# Each material of the skin: its mesh, and its textures in SOURCE/textures: albedo, normal map, occlusion.
MATERIALS = {
    'face': ('h_face', 'AlbedoHead2-0.tga.png', 'Head_NormalMap.tga.png', None),
    'helmet': ('h_helmet', 'AlbedoMapHead.png', 'HeadNormalMap.png', None),
    'jacket': ('u_jacket', 'Jaket_AlbedoMap1-1.tga.png', 'Jaket_NormalMap.tga.png', 'Base_AmbientOcc_Jaket.tga.png'),
    'shirt': ('u_shirt', 'ShirtGuantes_AlbedoMap1-1.tga.png', 'ShirtGuantes_NormalMap.tga.png', 'Base_AmbientOcc_ShirtGuantes.tga.png'),
    'legs': ('l_legs', 'Legs_AlbedoMap1_3.tga.png', 'Legs_NormalMap.tga.png', 'Base_AmbientOcc_Legs.tga.png'),
}
# The texels an island is spread over, outward from its edge.
SPREAD = 32
# The face's skin, balanced to these ratios of red and of blue to green, its brightness kept: its photograph
# is cold, a lavender (red 1.15 and blue 1.08 of green, on average), which the game's light makes a corpse's.
SKIN = (1.28, 0.82)


def blender_main(fbx, out):
    """In Blender: poses the figure and writes its parts to out; prints its report as one JSON line."""
    import bpy
    from mathutils import Matrix, Vector

    def to_world(g):
        return Vector((g[1], -g[0], g[2]))

    def to_game(w):
        return Vector((-w.y, w.x, w.z))

    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.ops.import_scene.fbx(filepath=fbx)
    arm = next(o for o in bpy.data.objects if o.type == 'ARMATURE')
    if arm.animation_data:
        arm.animation_data.action = None
    for pb in arm.pose.bones:
        pb.matrix_basis = Matrix.Identity(4)
    bpy.context.view_layer.update()
    bones = arm.pose.bones

    def world(name):
        return arm.matrix_world @ bones['mixamorig:' + name].matrix

    def head(name):
        return world(name).to_translation()

    def rotate_about(name, pivot, rot):
        m = Matrix.Translation(pivot) @ rot.to_4x4() @ Matrix.Translation(-pivot) @ world(name)
        bones['mixamorig:' + name].matrix = arm.matrix_world.inverted() @ m
        bpy.context.view_layer.update()

    def aim(name, point, direction):
        h = head(name)
        rotate_about(name, h, (point - h).normalized().rotation_difference(direction.normalized()).to_matrix())

    def two_bone(upper, lower, end, target, pole):
        a, b, c = head(upper), head(lower), head(end)
        l1, l2 = (b - a).length, (c - b).length
        d = min((target - a).length, (l1 + l2) * 0.999)
        ax = (target - a).normalized()
        side = (pole - a) - ax * (pole - a).dot(ax)
        side.normalize()
        x = (l1 * l1 - l2 * l2 + d * d) / (2 * d)
        joint = a + ax * x + side * math.sqrt(max(l1 * l1 - x * x, 0.0))
        aim(upper, b, joint - a)
        aim(lower, head(end), a + ax * d - head(lower))
        return (head(end) - target).length

    def eye():
        ob = bpy.data.objects['Low_Head_Yeferson']
        ev = ob.evaluated_get(bpy.context.evaluated_depsgraph_get())
        me = ev.to_mesh()
        uv = me.uv_layers.active.data
        index = {me.loops[k].vertex_index for p in me.polygons for k in p.loop_indices if uv[k].uv[0] > 0.85 and uv[k].uv[1] < 0.3}
        p = sum((ev.matrix_world @ me.vertices[i].co for i in index), Vector()) / len(index)
        ev.to_mesh_clear()
        return p

    # the torso leans back, and the neck and the head turn the eyes level again; the seat is then
    # where the eyes are EYE from
    rotate_about('Spine', head('Spine'), Matrix.Rotation(math.radians(-RECLINE), 3, 'X'))
    rotate_about('Neck', head('Neck'), Matrix.Rotation(math.radians(RECLINE / 2), 3, 'X'))
    rotate_about('Head', head('Head'), Matrix.Rotation(math.radians(RECLINE / 2), 3, 'X'))
    seat = eye() - to_world(EYE)

    misses = {}
    for s in ('Left', 'Right'):
        misses[s + ' leg'] = two_bone(s + 'UpLeg', s + 'Leg', s + 'Foot', seat + to_world(FEET[s]), seat + to_world(KNEES[s]))
        raised = to_world((math.cos(math.radians(ANKLE)), 0.0, 0.0)) + Vector((0, 0, math.sin(math.radians(ANKLE))))
        aim(s + 'Foot', head(s + 'ToeBase'), raised)
        misses[s + ' arm'] = two_bone(s + 'Arm', s + 'ForeArm', s + 'Hand', head(s + 'Arm') + to_world(HANDS[s]), seat + to_world(ELBOWS[s]))
        for finger in ('Index', 'Middle'):
            for k in (1, 2, 3):
                pb = bones['mixamorig:%sHand%s%d' % (s, finger, k)]
                pb.rotation_mode = 'XYZ'
                pb.rotation_euler.x += math.radians(CURL)
                bpy.context.view_layer.update()
    eye_seat = to_game(eye() - seat)

    # the posed meshes, by part and mesh, in the game's axes about the seat
    tris = {part: {} for part in PARTS}
    dg = bpy.context.evaluated_depsgraph_get()
    for ob in bpy.data.objects:
        if ob.type != 'MESH':
            continue
        if ob.name not in MESHES:
            raise SystemExit('pilot_figure: the FBX has a mesh %s that MESHES does not place' % ob.name)
        part, mesh = MESHES[ob.name]
        ev = ob.evaluated_get(dg)
        me = ev.to_mesh()
        me.calc_loop_triangles()
        m = ev.matrix_world
        nm = m.to_3x3().inverted().transposed()
        uv = me.uv_layers.active.data
        out_tris = tris[part].setdefault(mesh, [])
        for lt in me.loop_triangles:
            corners = []
            for k in lt.loops:
                p = to_game(m @ me.vertices[me.loops[k].vertex_index].co - seat)
                n = to_game((nm @ me.corner_normals[k].vector).normalized())
                corners.append((tuple(p), tuple(uv[k].uv), tuple(n)))
            out_tris.append(corners)
        ev.to_mesh_clear()

    names = {'head': 'head', 'upper': 'upper body', 'lower': 'lower body'}
    counts, low, high = {}, [1e9] * 3, [-1e9] * 3
    for part in PARTS:
        v, vt, vn, faces = {}, {}, {}, []
        for mesh in sorted(tris[part]):
            faces.append('usemtl ' + mesh)
            for t in tris[part][mesh]:
                corner = []
                for p, u, n in (t[0], t[2], t[1]):
                    for k in range(3):
                        low[k], high[k] = min(low[k], p[k]), max(high[k], p[k])
                    a = v.setdefault('%.5f %.5f %.5f' % (p[0], p[2], p[1]), len(v) + 1)
                    b = vt.setdefault('%.5f %.5f' % u, len(vt) + 1)
                    c = vn.setdefault('%.5f %.5f %.5f' % (n[0], n[2], n[1]), len(vn) + 1)
                    corner.append('%d/%d/%d' % (a, b, c))
                faces.append('f ' + ' '.join(corner))
            counts['%s %s' % (part, mesh)] = len(tris[part][mesh])
        text = ['# the pilot\'s %s, JohnyxTR\'s "Pilot - World War 1" seated, its seat at the origin, by scripts/aces/pilot_figure.py' % names[part]]
        text += ['v ' + k for k in v] + ['vt ' + k for k in vt] + ['vn ' + k for k in vn] + faces
        open('%s/%s.obj' % (out, part), 'w').write('\n'.join(s.replace('-0.00000', '0.00000') for s in text) + '\n')

    print('PILOT_FIGURE ' + json.dumps({'eye': list(eye_seat), 'misses': misses, 'triangles': counts, 'min': low, 'max': high}))


def spread(rgb, valid, texels):
    """Spreads the colours of the valid texels outward over the rest, a texel a pass, each taking the mean of
    its valid neighbours, for texels passes; what is still beyond takes the mean of all that is valid."""
    import numpy as np
    rgb, valid = rgb.astype(np.float32), valid.copy()
    for _ in range(texels):
        if valid.all():
            break
        total = np.zeros_like(rgb)
        count = np.zeros(valid.shape, np.float32)
        for dy, dx in ((-1, 0), (1, 0), (0, -1), (0, 1), (-1, -1), (-1, 1), (1, -1), (1, 1)):
            shifted = np.roll(np.roll(valid, dy, 0), dx, 1)
            total += np.roll(np.roll(rgb * valid[..., None], dy, 0), dx, 1)
            count += shifted
        grow = ~valid & (count > 0)
        rgb[grow] = total[grow] / count[grow][:, None]
        valid = valid | grow
    rgb[~valid] = rgb[valid].mean(axis=0)
    return rgb


def balance(rgb, valid, ratios):
    """Scales the colour channels so that the skin's mean (the bright texels, not the hair) has the ratios of red
    and of blue to green given, and the same luminance."""
    import numpy as np
    weights = np.array([0.2126, 0.7152, 0.0722])
    lum = rgb @ weights
    m = rgb[valid & (lum > 110) & (rgb.min(axis=2) < 250)].mean(axis=0)
    gains = np.array([ratios[0] * m[1] / m[0], 1.0, ratios[1] * m[1] / m[2]])
    gains *= (m @ weights) / ((m * gains) @ weights)
    print('players/pilot: the face\'s skin, mean %s, balanced by %s' % (np.round(m, 1), np.round(gains, 3)))
    return rgb * gains


def textures(source):
    """Writes each material's diffusemap and normalmap as PNGs, its .mat, and default.skin."""
    import numpy as np
    from PIL import Image
    tex = source + '/textures/'
    for name, (mesh, albedo, normal, occlusion) in MATERIALS.items():
        a = np.asarray(Image.open(tex + albedo).convert('RGBA')).astype(np.float32)
        rgb, valid = a[..., :3], a[..., 3] >= 128
        if occlusion:
            o = np.asarray(Image.open(tex + occlusion).convert('RGBA').resize(a.shape[1::-1], Image.LANCZOS)).astype(np.float32)
            ao = np.where(o[..., 3:] >= 128, o[..., :3].mean(axis=2, keepdims=True) / 255.0, 1.0)
            rgb = rgb * ao
        if name == 'face':
            rgb = balance(rgb, valid, SKIN)
        rgb = spread(rgb, valid, SPREAD)
        Image.fromarray(np.clip(rgb + 0.5, 0, 255).astype(np.uint8)).save('%s/%s.png' % (PLAYER, name))
        n = np.asarray(Image.open(tex + normal).convert('RGB')).copy()
        n[..., 1] = 255 - n[..., 1]
        Image.fromarray(n).save('%s/%s_norm.png' % (PLAYER, name))
        open('%s/%s.mat' % (PLAYER, name), 'w').write(
            '{\n\tdiffusemap players/pilot/%s\n\tnormalmap players/pilot/%s_norm\n}\n' % (name, name))
        print('players/pilot: %s, from %s%s and %s, green inverted' % (name, albedo, ' with ' + occlusion if occlusion else '', normal))
    open(PLAYER + '/default.skin', 'w').write(''.join('%s,players/pilot/%s\n' % (m[0], n) for n, m in MATERIALS.items()))


def main():
    source = os.path.abspath(sys.argv[1] if len(sys.argv) > 1 else SOURCES + '/pilot')
    fbx = source + '/' + FBX
    if not os.path.exists(fbx):
        sys.exit('pilot_figure: %s is not there' % fbx)
    run = subprocess.run([BLENDER, '-b', '--factory-startup', '--python', os.path.abspath(__file__), '--', fbx, PLAYER],
                         capture_output=True, text=True)
    report = [line for line in run.stdout.splitlines() if line.startswith('PILOT_FIGURE ')]
    if run.returncode or not report:
        sys.exit('pilot_figure: Blender failed\n' + run.stdout[-4000:] + run.stderr[-4000:])
    r = json.loads(report[0][len('PILOT_FIGURE '):])
    print('players/pilot: head.obj, upper.obj, lower.obj: %d triangles (%s)' % (
        sum(r['triangles'].values()), ', '.join('%s %d' % kv for kv in r['triangles'].items())))
    print('players/pilot: its eyes at %s from the seat; it spans %s to %s' % (
        ['%.3f' % c for c in r['eye']], ['%.3f' % c for c in r['min']], ['%.3f' % c for c in r['max']]))
    worst = max(r['misses'].values())
    if worst > 0.005:
        sys.exit('pilot_figure: a limb misses its target by %.3f m: %s' % (worst, r['misses']))
    for old in ('default.mat', 'default.jpg', 'default.png', 'acmaterials.json'):
        if os.path.exists(PLAYER + '/' + old):
            os.remove(PLAYER + '/' + old)
    textures(source)
    subprocess.run([sys.executable, HERE + '/acmaterials.py', '--authored', PLAYER], check=True)
    print('players/pilot: written; render its icon with pilot_icon.py')


if __name__ == '__main__':
    if '--' in sys.argv:
        blender_main(*sys.argv[sys.argv.index('--') + 1:][:2])
    else:
        main()
