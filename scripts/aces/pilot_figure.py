#!/usr/bin/env python3
"""
Writes the pilot model, target/aces/players/pilot, from JohnyxTR's "Pilot - World War 1" (Sketchfab, CC BY
4.0; docs/players-pilot.txt), posed and animated by its own rig, as a Quake 3 player model: three MD3s, hung
on each other's tags, and their animation.cfg, in place of FlightGear's ww1_pilot_old, which pilots.py used
to write.

Usage: python3 scripts/aces/pilot_figure.py [SOURCE]
  SOURCE  the downloaded model: source/Pilot_Yeferson_1-8.fbx and textures/ (default: SOURCES/pilot, the
          aces-sources folder, ~/Coding/aces-sources or $ACES_SOURCES). His goggles are read from
          SOURCES/goggles (GOGGLES): source/Goggles_final.fbx and textures/
It runs Blender ($BLENDER, or /Applications/Blender.app) headless on this same file to pose each frame and
write the MD3s, and then, with numpy and Pillow (quetoo's tools' virtual environment), the textures, the
materials and the skin; then acmaterials.py on players/pilot, which keeps the authored normal maps, caps
the textures at 2048 and stores them as JPEGs. Render the icon afterwards with pilot_icon.py.

The figure. The FBX is a Mixamo rig of 49 bones, standing, and eight meshes, about 11,200 triangles, each skinned to
it. It is posed seated, from its rest pose: the spine leans back RECLINE degrees and the neck and the head turn its
eyes level again; each leg and each arm is set by two-bone inverse kinematics, its knee or its elbow bent toward a
pole, the ankles to the rudder bar (FEET), the right wrist to the stick and the left to the throttle (HANDS, from
each shoulder, for the figure's arms are short); the feet are raised ANKLE degrees from horizontal, toes forward,
and each finger's three joints curl CURL degrees. The posed meshes, with the rig applied, are what is written:
nothing is decimated, and nothing is left out but the cornea before each eye, which its albedo leaves clear, and
which, drawn opaque, would hide the eye. Standing, as a gunner at a ring, his hips rise and move back and aside
(STAND_FORWARD, STAND_ASIDE), his soles on a floor STAND_FLOOR below the seat, so that the ring is about his chest;
he leans in (GUNNER_LEAN), and his hands hold a gun (GRIPS) whose trigger is at TAG_WEAPON, its stock at his right
shoulder. The upper body's tag_weapon is there too, which the client game hangs his gun on (acweapon.py); his chest
is turned right to it (GUNNER_BLADE), and his head back to face along it.

Its seat. Every aircraft's seats were fitted to ww1_pilot_old (pilots.py), whose origin is its seat and
whose eyes are EYE from it. This figure is placed so that its eyes, the middle of its eyeballs (the head
mesh's vertices mapped to the eye inset at the lower right of the face's texture), are there too, so
that no seat moves. It is slimmer than ww1_pilot_old, and its back is 0.1 m forward of that figure's:
its bounds lie within the old ones but for its toes, 0.03 m further forward, and its seat, 0.03 m lower.

Its parts, which the client game hangs together as a player model's: lower.md3, the breeches and boots
and the coat's skirt, at the seat; upper.md3, the rest of the coat, its pockets and belt, and the shirt and
gloves, on the lower's tag_torso, at the hips; head.md3, the head and the leather helmet, on the upper's
tag_head, at the neck. A triangle is the lower body's if a corner of it is weighted to a leg's bones, or all
three are the hips'; the head's meshes are the head's; the rest are the upper body's. Each tag is its bone's
turn from its rest, at its head, so that a part is written in its rest's axes about its tag. Each is in the
game's axes (x forward, y left, z up), SCALE units to the metre for the 16-bit positions' sake, which
model.cfg's world scale undoes; each face keeps the winding the OBJs had, and normals are the rig's own, as
Blender deforms them. Each surface is a material of its part, named for the part, which default.skin
dresses: h_face and h_helmet, u_jacket and u_shirt, l_jacket and l_legs, in players/pilot/face, helmet,
jacket, shirt and legs.

Its goggles, Jayie's "Aviation Goggles Revised" (Sketchfab, CC BY 4.0), are two surfaces of the head's, so
that they turn and slump with it: h_goggles, their frame and strap, and h_glass, their lenses, the faces
that the source's albedo leaves clear, which are blended as the aircraft's glass is (GLASS). They are scaled
to his face (GOGGLES_SCALE), the lenses put before his eyes (GOGGLES_AT), and the strap, which was made for a
narrower head, drawn out about the leather helmet (goggles_surfaces). The frame and strap shine as their
roughness and metalness have them (goggles_spec).

Its sequences, animation.cfg's, are Quake 3's 25, in their order, overloaded for a crewman (SEQUENCES), and
each frame is posed by pose_frame. The legs sit (LEGS_IDLECR, a crouch's, closer to sitting than standing
is), or stand at a ring (LEGS_IDLE), and twitch on the rudder bar or shift their weight. The torso is at
ease at the controls (TORSO_STAND1), or at the ready at a gun, scanning (TORSO_STAND2); the pilot's guns
shake him (TORSO_ATTACK1) and a gunner's recoil shakes him (TORSO_ATTACK2); he looks over his left shoulder
(TORSO_DROP) and then his right (TORSO_RAISE), and waves (TORSO_GESTURE). Dead, he slumps forward over the
stick (BOTH_DEATH1) or to his side (BOTH_DEATH2), or, standing, falls into his seat (BOTH_DEATH3), and each
BOTH_DEADn is its last frame. A standing gunner steps about as he turns to his target (LEGS_TURN). The rest
of the legs' sequences, which aces never plays, are each one frame of the seated legs. The head has one frame,
at ease: its turns are its tag's.

Its textures, by material: the FBX names none, so they are matched by their names (MATERIALS). The face's and the
helmet's are the two "head" maps: AlbedoHead2-0 is the face and AlbedoMapHead, despite its name, the helmet. Each
albedo, with its ambient occlusion multiplied in where it has one, is the diffusemap, its islands spread outward
over the texels no face uses (the helmet's and the legs' are transparent there), so that the mipmaps do not bleed at
the seams. The normal maps are OpenGL's, green up, as Sketchfab takes them (a height field's map is integrable only
one way round, and at coarse scales the helmet's, the face's, the coat's and the legs' are so; the shirt's is
undecided); an MD3's t is 1 - v, as Quetoo's OBJ loader negates v, so green is inverted for the normalmap. The
face's photograph is cold, a lavender that the game's light makes a corpse's: its colour is balanced to a fair
skin's (SKIN), its brightness kept, and the eyes, an inset of their own (EYE_INSET), are left white.

A player colours his pilot: the helmet the leather helmet, the shirt the flying coat, and the pants the
breeches; the gloves, boots, belt and face stay as they are. Their tintmaps, <texture>_tint.png, and the
.mat colours that leave an untinted pilot as the textures paint him, are built by quetoo's tintfu from
pilot_tint.json, which this script does not run: build them again after it, or after a texture changes:

  cd quetoo/src/tools
  .venv/bin/python3 tintfu.py --data aces-data/target/aces --model pilot build --recipe aces-data/scripts/aces/pilot_tint.json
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
# The goggles: their model, in SOURCES; the middle of their lenses in their own frame, in the game's axes;
# their size on this head; and where the middle of their lenses goes, from the head's tag, before his eyes,
# whose fronts are 0.088 forward of it and 0.092 above it.
GOGGLES = '/goggles'
GOGGLES_LENS = (0.088, 0.0, 1.723)
GOGGLES_SCALE = 0.88
GOGGLES_AT = (0.102, 0.0, 0.095)
# The head's upright axis, from its tag, forward; the strap's clearance of the helmet; and the angle from
# the front, in degrees, at which the frame, rigid, gives way to the strap, drawn about the head, and over
# how many more.
GOGGLES_AXIS = 0.008
GOGGLES_CLEAR = 0.0015
GOGGLES_WRAP = (42.0, 25.0)
# The lenses' glass, in sRGB and alpha: faintly cool, and clear.
GLASS = (190, 205, 215, 40)
# The face's eyes, an inset of its albedo: left, top, right and bottom, as parts of its size.
EYE_INSET = (0.86, 0.74, 0.97, 0.84)

# The texels an island is spread over, outward from its edge.
SPREAD = 32
# The face's skin, balanced to these ratios of red and of blue to green, its brightness kept: its photograph
# is cold, a lavender (red 1.15 and blue 1.08 of green, on average), which the game's light makes a corpse's.
SKIN = (1.28, 0.82)

# The MD3s' units: a metre is SCALE of them, and model.cfg scales the model back by 1 / SCALE. An MD3 stores
# a position in steps of 1/64 of its unit, which would be 1.6 cm in metres.
SCALE = 64

# Where a standing crewman stands, about the seat: his hips forward of a seated man's by STAND_FORWARD, so behind
# them, as a gunner stands to have his gun's stock at his shoulder, and left of them by STAND_ASIDE, his
# knees bent STAND_BEND, and his ankles (FEET_STANDING) on the floor, STAND_FLOOR below the seat, so that a seat's
# origin is its seat, whether its crewman sits or stands. A gunner stands at his ring with it about his chest and
# his gun at his shoulder: each mount's muzzle is 0.56 to 0.68 m above its gunner's seat, and his hands, so, at 0.65.
STAND_FORWARD = -0.08
STAND_ASIDE = 0.08
STAND_BEND = 0.03
STAND_FLOOR = 0.50
FEET_STANDING = {'Right': (0.12, -0.13), 'Left': (-0.06, 0.13)}
KNEES_STANDING = {'Right': (0.60, -0.15, 0.50), 'Left': (0.60, 0.15, 0.50)}

# A gunner's wrists at his gun, from TAG_WEAPON, and his elbows' poles from the torso's pivot: the right hand
# on its pistol grip, and the left under its receiver, behind its post. A hand hangs a few centimetres below its
# wrist.
GRIPS = {'Right': (-0.08, -0.04, 0.04), 'Left': (0.085, 0.06, 0.045)}
GUNNER_ELBOWS = {'Right': (0.10, -0.50, 0.10), 'Left': (0.10, 0.50, 0.10)}
GUNNER_LEAN = -5.0
GUNNER_BLADE = -25.0                          # his chest turned right, his right shoulder back to the stock

# Where a standing gunner holds his gun's trigger, about the seat: the upper body's tag_weapon is there, and
# follows his right hand, level and facing as he does. acweapon.py's guns are modelled from it.
TAG_WEAPON = (0.15, 0.0, 0.58)

# The sequences, in the order of Quetoo's EntityAnimation, as animation.cfg lists them: each its name, the parts
# it moves (both, the torso or the legs), its frames, its frames per second, and whether it loops.
SEQUENCES = (
    ('BOTH_DEATH1', 'both', 10, 10, False),
    ('BOTH_DEAD1', 'both', 1, 10, False),
    ('BOTH_DEATH2', 'both', 10, 10, False),
    ('BOTH_DEAD2', 'both', 1, 10, False),
    ('BOTH_DEATH3', 'both', 12, 10, False),
    ('BOTH_DEAD3', 'both', 1, 10, False),
    ('TORSO_GESTURE', 'torso', 25, 10, False),
    ('TORSO_ATTACK1', 'torso', 4, 15, False),
    ('TORSO_ATTACK2', 'torso', 4, 15, True),
    ('TORSO_DROP', 'torso', 12, 10, False),
    ('TORSO_RAISE', 'torso', 12, 10, False),
    ('TORSO_STAND1', 'torso', 20, 5, True),
    ('TORSO_STAND2', 'torso', 20, 5, True),
    ('LEGS_WALKCR', 'legs', 1, 10, False),
    ('LEGS_WALK', 'legs', 1, 10, False),
    ('LEGS_RUN', 'legs', 1, 10, False),
    ('LEGS_BACK', 'legs', 1, 10, False),
    ('LEGS_SWIM', 'legs', 1, 10, False),
    ('LEGS_JUMP1', 'legs', 1, 10, False),
    ('LEGS_LAND1', 'legs', 1, 10, False),
    ('LEGS_JUMP2', 'legs', 1, 10, False),
    ('LEGS_LAND2', 'legs', 1, 10, False),
    ('LEGS_IDLE', 'legs', 20, 5, True),
    ('LEGS_IDLECR', 'legs', 10, 5, True),
    ('LEGS_TURN', 'legs', 8, 10, True),
)


def pose_frame(name, i, n, base):
    """The pose of frame i of n of the sequence named: a dict of the pose's values (see blender_main), from the
    seated pilot's (base['pilot']) or the standing gunner's (base['gunner'])."""
    pilot, gunner = base['pilot'], base['gunner']
    phase = 2 * math.pi * i / n
    t = i / (n - 1) if n > 1 else 0.0

    def key(frames):
        """The pose between keyframes, (t, pose) in order of t, eased."""
        for (t0, p0), (t1, p1) in zip(frames, frames[1:]):
            if t <= t1:
                s = (t - t0) / (t1 - t0) if t1 > t0 else 1.0
                s = s * s * (3 - 2 * s)
                return {k: mix(p0[k], p1[k], s) for k in p0}
        return dict(frames[-1][1])

    def mix(a, b, s):
        if isinstance(a, (tuple, list)):
            return tuple(mix(x, y, s) for x, y in zip(a, b))
        return a + (b - a) * s

    def lap(p, right, left):
        q = dict(p)
        q['right'], q['left'] = right, left
        return q

    def to(p, **changes):
        q = dict(p)
        q.update(changes)
        return q

    if name in ('BOTH_DEATH1', 'BOTH_DEAD1'):
        mid = to(pilot, lean=4.0, head=(0.0, 20.0, 0.0), curl=30.0, curl_left=30.0)
        end = to(lap(pilot, base['lap']['Right'], base['lap']['Left']), lean=-30.0, head=(-5.0, 45.0, 10.0), curl=15.0, curl_left=15.0,
                 knees=base['knees_spread'])
        mid['knees'] = mix(pilot['knees'], end['knees'], 0.4)
        return key([(0.0, pilot), (0.35, mid), (1.0, end)]) if name == 'BOTH_DEATH1' else end
    if name in ('BOTH_DEATH2', 'BOTH_DEAD2'):
        end = to(lap(pilot, base['lap']['Right'], base['hang']['Left']), lean=10.0, side=28.0, head=(10.0, 20.0, 30.0),
                 curl=15.0, curl_left=15.0, knees=base['knees_spread'])
        return key([(0.0, pilot), (1.0, end)]) if name == 'BOTH_DEATH2' else end
    if name in ('BOTH_DEATH3', 'BOTH_DEAD3'):
        mid = to(gunner, stand=0.6, lean=-15.0, head=(0.0, 25.0, 0.0))
        # his feet stay on the floor where he stood, so that they do not go out through a short nose
        end = to(lap(gunner, base['lap']['Right'], base['lap']['Left']), stand=0.0, lean=-35.0, head=(0.0, 50.0, -10.0),
                 curl=15.0, curl_left=15.0, right_elbow=pilot['right_elbow'], left_elbow=pilot['left_elbow'])
        return key([(0.0, gunner), (0.4, mid), (1.0, end)]) if name == 'BOTH_DEATH3' else end
    if name == 'TORSO_GESTURE':
        up = to(pilot, left=base['wave'], left_elbow=base['wave_elbow'], head=(30.0, -5.0, 0.0), curl_left=0.0)
        out = to(up, left=tuple(a + b for a, b in zip(base['wave'], (0.0, 0.08, 0.0))))
        back = to(up, left=tuple(a + b for a, b in zip(base['wave'], (0.0, -0.06, 0.0))))
        return key([(0.0, pilot), (0.25, up), (0.38, out), (0.5, back), (0.62, out), (0.74, back), (0.86, up), (1.0, pilot)])
    if name == 'TORSO_ATTACK1':
        # the pilot's guns, which the common game's firing plays: his shoulders shake with them a little
        k = math.sin(math.pi * t)
        return to(pilot, lean=RECLINE + 1.0 * k, head=(0.0, -1.5 * k, 0.0))
    if name == 'TORSO_ATTACK2':
        # a gunner's, which the client game plays while his gun fires: its recoil shakes him
        k = (1 - math.cos(phase)) / 2
        right = tuple(a + b * k for a, b in zip(gunner['right'], (-0.02, 0.0, 0.01)))
        left = tuple(a + b * k for a, b in zip(gunner['left'], (-0.02, 0.0, 0.01)))
        return to(gunner, lean=GUNNER_LEAN + 2.0 * k, right=right, left=left)
    if name in ('TORSO_DROP', 'TORSO_RAISE'):
        side = 1.0 if name == 'TORSO_DROP' else -1.0
        look = to(pilot, twist=30.0 * side, lean=RECLINE - 5.0, head=(70.0 * side, -5.0, 0.0))
        return key([(0.0, pilot), (0.4, look), (0.65, look), (1.0, pilot)])
    if name == 'TORSO_STAND1':
        return to(pilot, lean=RECLINE + 1.0 * math.sin(phase), head=(6.0 * math.sin(phase + 1.0), 2.0 * math.sin(2 * phase), 0.0))
    if name == 'TORSO_STAND2':
        return to(gunner, lean=GUNNER_LEAN + 1.0 * math.sin(phase),
                  head=(20.0 * math.sin(phase) - GUNNER_BLADE, 3.0 + 2.0 * math.sin(2 * phase), 0.0))
    if name == 'LEGS_IDLE':
        return to(gunner, hips=(0.0, 0.01 * math.sin(phase), 0.005 * math.sin(2 * phase)))
    if name == 'LEGS_IDLECR':
        twitch = 0.012 * math.sin(phase)
        (rx, ry, rz), (lx, ly, lz) = pilot['feet']
        return to(pilot, feet=((rx + twitch, ry, rz), (lx - twitch, ly, lz)))
    if name == 'LEGS_TURN':
        lift = 0.04 * math.sin(phase)
        (rx, ry, rz), (lx, ly, lz) = gunner['feet']
        return to(gunner, feet=((rx, ry, rz + max(0.0, lift)), (lx, ly, lz + max(0.0, -lift))))
    return pilot


def blender_main(fbx, out):
    """In Blender: poses the figure frame by frame, writes its parts to out as MD3s, with animation.cfg and
    model.cfg, and prints its report as one JSON line."""
    import bpy
    from mathutils import Matrix, Vector

    C = Matrix(((0.0, -1.0, 0.0), (1.0, 0.0, 0.0), (0.0, 0.0, 1.0)))  # Blender's axes to the game's

    def to_world(g):
        return Vector((g[1], -g[0], g[2]))

    def to_game(w):
        return Vector((-w.y, w.x, w.z))

    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.ops.import_scene.fbx(filepath=fbx)
    arm = next(o for o in bpy.data.objects if o.type == 'ARMATURE')
    if arm.animation_data:
        arm.animation_data.action = None
    bones = arm.pose.bones

    def reset():
        for pb in bones:
            pb.matrix_basis = Matrix.Identity(4)
        bpy.context.view_layer.update()

    def world(name):
        return arm.matrix_world @ bones['mixamorig:' + name].matrix

    def head(name):
        return world(name).to_translation()

    def set_world(name, m):
        bones['mixamorig:' + name].matrix = arm.matrix_world.inverted() @ m
        bpy.context.view_layer.update()

    def rotate_about(name, pivot, rot):
        set_world(name, Matrix.Translation(pivot) @ rot.to_4x4() @ Matrix.Translation(-pivot) @ world(name))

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

    def pitch(deg):
        return Matrix.Rotation(math.radians(deg), 3, 'X')

    def yaw(deg):
        return Matrix.Rotation(math.radians(deg), 3, 'Z')

    def roll(deg):
        return Matrix.Rotation(math.radians(deg), 3, Vector((0.0, -1.0, 0.0)))

    def torso(p):
        """The torso, neck and head as the pose has them, the legs and arms at rest."""
        if p['stand'] or any(p['hips']):
            offset = to_world(tuple(p['stand'] * s + h for s, h in zip(stand_hips, p['hips'])))
            set_world('Hips', Matrix.Translation(offset) @ world('Hips'))
        rotate_about('Spine', head('Spine'), roll(p['side']) @ pitch(-p['lean']))
        for name in ('Spine1', 'Spine2'):
            rotate_about(name, head(name), yaw(p['twist'] / 2))
        rotate_about('Neck', head('Neck'), pitch(p['lean'] / 2))
        h = head('Head')
        rotate_about('Head', h, pitch(p['lean'] / 2))
        rotate_about('Head', h, yaw(p['head'][0]) @ pitch(p['head'][1]) @ roll(p['head'][2]))

    def pose(p):
        """Poses the figure: the torso, then the legs and arms by two-bone IK; returns each limb's miss."""
        reset()
        torso(p)
        pivot = head('Spine')
        misses = {}
        for k, s in enumerate(('Right', 'Left')):
            misses[s + ' leg'] = two_bone(s + 'UpLeg', s + 'Leg', s + 'Foot', seat + to_world(p['feet'][k]), seat + to_world(p['knees'][k]))
            ankle = math.radians(p['ankle'])
            raised = to_world((math.cos(ankle), 0.0, 0.0)) + Vector((0, 0, math.sin(ankle)))
            aim(s + 'Foot', head(s + 'ToeBase'), raised)
            hand, elbow = p[s.lower()], p[s.lower() + '_elbow']
            misses[s + ' arm'] = two_bone(s + 'Arm', s + 'ForeArm', s + 'Hand', pivot + to_world(hand), pivot + to_world(elbow))
            curl = p['curl_left'] if s == 'Left' else p['curl']
            for finger in ('Index', 'Middle'):
                for j in (1, 2, 3):
                    pb = bones['mixamorig:%sHand%s%d' % (s, finger, j)]
                    pb.rotation_mode = 'XYZ'
                    pb.rotation_euler.x += math.radians(curl)
                    bpy.context.view_layer.update()
        return misses

    reset()
    rest = {name: world(name).to_3x3() for name in ('Hips', 'Head')}
    sole = min((ob.matrix_world @ v.co).z for ob in bpy.data.objects if ob.name == 'Mesh_Legs_Boots' for v in ob.data.vertices)

    # the seat: where the seated pilot's eyes are EYE from, his torso leaning RECLINE and his head level
    stand_hips = (0.0, 0.0, 0.0)
    seated = {'stand': 0.0, 'hips': (0.0, 0.0, 0.0), 'lean': RECLINE, 'side': 0.0, 'twist': 0.0, 'head': (0.0, 0.0, 0.0)}
    torso(seated)
    seat = eye() - to_world(EYE)
    pivot = to_game(head('Spine') - seat)
    shoulder = {s: to_game(head(s + 'Arm') - seat) for s in ('Right', 'Left')}

    # standing, the hips rise by as much as the seat is above the soles at rest, less the knees' bend, from the floor
    stand_hips = (STAND_FORWARD, STAND_ASIDE, seat.z - sole - STAND_BEND - STAND_FLOOR)
    ankle_height = min(head('RightFoot').z, head('LeftFoot').z) - sole

    def from_pivot(g, at=pivot):
        return tuple(g[k] - at[k] for k in range(3))

    def at_shoulder(s, g):
        return from_pivot(tuple(shoulder[s][k] + g[k] for k in range(3)))

    pilot = dict(seated, right=at_shoulder('Right', HANDS['Right']), left=at_shoulder('Left', HANDS['Left']),
                 right_elbow=from_pivot(ELBOWS['Right']), left_elbow=from_pivot(ELBOWS['Left']),
                 feet=(FEET['Right'], FEET['Left']), knees=(KNEES['Right'], KNEES['Left']), ankle=ANKLE, curl=CURL, curl_left=CURL)
    standing_pivot = tuple(pivot[k] + stand_hips[k] for k in range(3))
    sx = standing_pivot[0]
    def at_gun(s):
        return from_pivot(tuple(TAG_WEAPON[k] + GRIPS[s][k] for k in range(3)), standing_pivot)

    gunner = dict(pilot, stand=1.0, lean=GUNNER_LEAN, twist=GUNNER_BLADE, head=(-GUNNER_BLADE, 0.0, 0.0),
                  right=at_gun('Right'), left=at_gun('Left'),
                  right_elbow=GUNNER_ELBOWS['Right'], left_elbow=GUNNER_ELBOWS['Left'],
                  feet=tuple((sx + FEET_STANDING[s][0], STAND_ASIDE + FEET_STANDING[s][1], ankle_height - STAND_FLOOR)
                             for s in ('Right', 'Left')),
                  knees=(KNEES_STANDING['Right'], KNEES_STANDING['Left']), ankle=0.0, curl=CURL)
    base = {
        'pilot': pilot, 'gunner': gunner,
        'lap': {'Right': from_pivot((0.30, -0.12, 0.28)), 'Left': from_pivot((0.28, 0.13, 0.26))},
        'hang': {'Left': from_pivot((0.02, 0.30, 0.20))},
        'knees_spread': ((0.75, -0.40, 0.45), (0.75, 0.40, 0.45)),
        'wave': at_shoulder('Left', (0.12, 0.22, 0.36)),
        'wave_elbow': from_pivot((0.10, 0.55, 0.20)),
    }

    # the canonical pose is the shipped figure's: its eyes and its limbs' misses are checked
    misses = pose(gunner)
    grip = Vector(TAG_WEAPON) - to_game(head('RightHand') - seat)
    misses = pose(pilot)
    eye_seat = to_game(eye() - seat)

    # each mesh's triangles, by part: the head's meshes are the head; a triangle of the rest is the legs' if a
    # corner is weighted to a leg, or all three are the hips'; and the torso's otherwise
    LEG = ('UpLeg', 'Leg', 'Foot', 'ToeBase', 'Toe_End')
    meshes = [ob for ob in bpy.data.objects if ob.type == 'MESH']
    topology = {}
    for ob in meshes:
        if ob.name not in MESHES:
            raise SystemExit('pilot_figure: the FBX has a mesh %s that MESHES does not place' % ob.name)
        groups = {g.index: g.name.replace('mixamorig:', '') for g in ob.vertex_groups}
        legged, hips = [], []
        for v in ob.data.vertices:
            ws = sorted(((g.weight, groups[g.group]) for g in v.groups), reverse=True)
            legged.append(any(w > 0.05 and n.endswith(LEG) for w, n in ws))
            hips.append(bool(ws) and ws[0][1] == 'Hips')
        topology[ob.name] = (legged, hips)

    def evaluated():
        """Each mesh's evaluated vertices and corner normals, in the game's axes about the seat, and its
        triangles' loops."""
        dg = bpy.context.evaluated_depsgraph_get()
        result = {}
        for ob in meshes:
            ev = ob.evaluated_get(dg)
            me = ev.to_mesh()
            me.calc_loop_triangles()
            m = ev.matrix_world
            nm = m.to_3x3().inverted().transposed()
            positions = [to_game(m @ v.co - seat) for v in me.vertices]
            normals = [to_game((nm @ cn.vector).normalized()) for cn in me.corner_normals]
            uv = me.uv_layers.active.data
            loops = [(me.loops[k].vertex_index, tuple(uv[k].uv)) for k in range(len(me.loops))]
            triangles = [tuple(lt.loops) for lt in me.loop_triangles]
            ev.to_mesh_clear()
            result[ob.name] = (positions, normals, loops, triangles)
        return result

    # the MD3s' vertices: by part and surface, each a mesh's vertex at a uv with one normal, as the canonical pose
    # has it; each triangle's corners in the order the OBJs had them (the engine's)
    canon = evaluated()
    surfaces = {'head': {}, 'upper': {}, 'lower': {}}
    face_alpha = alpha_of(os.path.dirname(os.path.dirname(fbx)) + '/textures/' + MATERIALS['face'][1])
    for ob in meshes:
        part, mesh = MESHES[ob.name]
        positions, normals, loops, triangles = canon[ob.name]
        legged, hips = topology[ob.name]
        for tri in triangles:
            if mesh == 'h_face' and face_alpha([loops[k][1] for k in tri]) < 0.5:
                continue                                                      # a cornea
            if part == 'head':
                where, name = 'head', mesh
            else:
                vs = [loops[k][0] for k in tri]
                low = any(legged[v] for v in vs) or all(hips[v] for v in vs)
                where = 'lower' if low else 'upper'
                name = mesh if where == part else ('l_' if where == 'lower' else 'u_') + mesh.split('_', 1)[1]
            s = surfaces[where].setdefault(name, {'keys': {}, 'corners': [], 'triangles': []})
            corners = []
            for k in (tri[0], tri[2], tri[1]):
                v, uv = loops[k]
                n = normals[k]
                key = (ob.name, v, round(uv[0], 5), round(uv[1], 5), round(n.x, 3), round(n.y, 3), round(n.z, 3))
                if key not in s['keys']:
                    s['keys'][key] = len(s['corners'])
                    s['corners'].append((ob.name, v, k, uv))
                corners.append(s['keys'][key])
            s['triangles'].append(tuple(corners))

    def tag(name, rest_rot, origin):
        """A tag's frame in the game's axes about the seat: its origin, and its rotation from rest."""
        r = C @ (world(name).to_3x3() @ rest_rot.inverted()) @ C.transposed()
        return r, to_game(origin - seat)

    def local(frame, point):
        r, o = frame
        return r.transposed() @ (point - o)

    def capture():
        """The posed figure, by part: each surface's positions and normals, in the part's own frame, and the
        part's tags."""
        ev = evaluated()
        t_torso = tag('Hips', rest['Hips'], head('Spine'))
        t_head = tag('Head', rest['Head'], head('Head'))
        frames = {}
        for part, frame in (('upper', t_torso), ('lower', None), ('head', t_head)):
            out = {}
            for name, s in surfaces[part].items():
                xyz, nrm = [], []
                for obname, v, k, uv in s['corners']:
                    p, n = ev[obname][0][v], ev[obname][1][k]
                    if frame:
                        p, n = local(frame, p), frame[0].transposed() @ n
                    xyz.append(tuple(p * SCALE))
                    nrm.append(tuple(n))
                out[name] = (xyz, nrm)
            frames[part] = out
        r, o = t_head
        head_in_torso = (t_torso[0].transposed() @ r, local(t_torso, o))
        frames['tags'] = {'lower': [('tag_torso', t_torso[0], t_torso[1] * SCALE)],
                          'upper': [('tag_head', head_in_torso[0], head_in_torso[1] * SCALE),
                                    ('tag_weapon', t_torso[0].transposed(),
                                     local(t_torso, to_game(head('RightHand') - seat) + grip) * SCALE)]}
        return frames

    # the frames: the head's one, as the canonical pose has it; then every sequence's, the torso's and the legs'
    pose(pilot)
    head_frame = capture()['head']
    upper, lower, worst = [], [], {}
    cfg = []
    torsos = sum(n for _, parts, n, _, _ in SEQUENCES if parts == 'torso')
    for name, parts, n, fps, loops in SEQUENCES:
        # Quetoo, as Quake III, numbers the legs' frames after the torso's, and subtracts the torso's from them
        first = len(upper) if parts != 'legs' else len(lower) + torsos
        for i in range(n):
            p = pose_frame(name, i, n, base)
            if parts == 'legs':
                p = dict(pilot if p['stand'] < 0.5 else gunner, **{k: p[k] for k in ('stand', 'hips', 'feet', 'knees', 'ankle')})
            elif parts == 'torso':
                p = dict(p, **{k: pilot[k] for k in ('stand', 'hips', 'feet', 'knees', 'ankle')})
            m = pose(p)
            for limb, miss in m.items():
                worst[limb] = max(worst.get(limb, 0.0), miss)
            f = capture()
            if parts in ('both', 'torso'):
                upper.append((f['upper'], f['tags']['upper']))
            if parts in ('both', 'legs'):
                lower.append((f['lower'], f['tags']['lower']))
        cfg.append('%d\t%d\t%d\t%d\t\t// %s' % (first, n, n if loops else 0, fps, name))

    for name, (surface, vertices) in goggles_surfaces(SOURCES + GOGGLES, surfaces['head'], head_frame).items():
        surfaces['head'][name], head_frame[name] = surface, vertices

    write_md3('%s/head.md3' % out, 'head', [(head_frame, [])], surfaces['head'])
    write_md3('%s/upper.md3' % out, 'upper', upper, surfaces['upper'])
    write_md3('%s/lower.md3' % out, 'lower', lower, surfaces['lower'])
    open('%s/animation.cfg' % out, 'w').write(
        '// the pilot\'s sequences, Quake III\'s as Quetoo numbers them, by scripts/aces/pilot_figure.py: first frame,\n'
        '// frames, frames looped, frames per second\n' + '\n'.join(cfg) + '\n')
    open('%s/model.cfg' % out, 'w').write('{\n"type" "world"\n"scale" "%g"\n}\n' % (1.0 / SCALE))

    counts = {'%s %s' % (part, name): (len(s['triangles']), len(s['corners'])) for part in surfaces for name, s in surfaces[part].items()}
    print('PILOT_FIGURE ' + json.dumps({'eye': list(eye_seat), 'misses': misses, 'worst': worst, 'surfaces': counts,
                                        'frames': {'upper': len(upper), 'lower': len(lower)}}))


def alpha_of(path):
    """An image's alpha, in Blender, at the middle of a triangle's uvs."""
    import bpy
    image = bpy.data.images.load(path)
    width, height = image.size
    texels = image.pixels[:]

    def alpha(uvs):
        u, v = (sum(c[i] for c in uvs) / len(uvs) % 1.0 for i in (0, 1))
        return texels[(int(v * (height - 1)) * width + int(u * (width - 1))) * 4 + 3]

    return alpha


def goggles_surfaces(source, head, frame):
    """The goggles' surfaces of the head, by name, each with its positions and normals in the head's frame:
    their lenses put before its eyes, and their strap drawn about the helmet, whose outline, by angle about
    the head's axis and by height, the head's other surfaces give."""
    import bpy
    from mathutils import Matrix, Vector
    from mathutils.bvhtree import BVHTree

    points, triangles = [], []
    for name, s in head.items():
        at = len(points)
        points += [Vector(p) / SCALE for p in frame[name][0]]
        triangles += [tuple(at + k for k in t) for t in s['triangles']]
    outline = BVHTree.FromPolygons(points, triangles)

    before = set(bpy.data.objects)
    bpy.ops.import_scene.fbx(filepath=source + '/source/Goggles_final.fbx')
    ob = next(o for o in set(bpy.data.objects) - before if o.type == 'MESH')
    me = ob.data
    me.calc_loop_triangles()
    m = ob.matrix_world
    nm = m.to_3x3().inverted().transposed()
    turn = Matrix(((0.0, -1.0, 0.0), (1.0, 0.0, 0.0), (0.0, 0.0, 1.0)))     # to the game's axes, as to_game
    at, lens = Vector(GOGGLES_AT), Vector(GOGGLES_LENS)
    placed = [(turn @ (m @ v.co) - lens) * GOGGLES_SCALE + at for v in me.vertices]

    axis = Vector((GOGGLES_AXIS, 0.0, 0.0))
    around = [(math.atan2(p.y, p.x - axis.x), math.hypot(p.x - axis.x, p.y), p.z) for p in placed]
    start, over = (math.radians(a) for a in GOGGLES_WRAP)
    out = []
    for p, (angle, radius, height) in zip(placed, around):
        w = max(0.0, min(1.0, (abs(angle) - start) / over))
        w = w * w * (3.0 - 2.0 * w)
        way = Vector((math.cos(angle), math.sin(angle), 0.0))
        hit = outline.ray_cast(axis + Vector((0.0, 0.0, height)) + way * 0.5, -way)[0]
        if w and hit is not None:
            # the strap's inner face here: the least radius of its own vertices about this angle and height
            inner = min(r for a, r, h in around
                        if abs(math.remainder(a - angle, 2 * math.pi)) < math.radians(8) and abs(h - height) < 0.02)
            helmet = math.hypot(hit.x - axis.x, hit.y)
            radius += w * (helmet + GOGGLES_CLEAR - inner)
            p = axis + Vector((0.0, 0.0, height)) + way * radius
        out.append(p)

    uv = me.uv_layers.active.data
    alpha = alpha_of(source + '/textures/Goggles_Albedo.png')

    out_surfaces = {}
    for name, lens in (('h_goggles', False), ('h_glass', True)):
        keys, corners, faces, xyz, nrm = {}, [], [], [], []
        for lt in me.loop_triangles:
            if (alpha([uv[k].uv for k in lt.loops]) < 0.98) != lens:
                continue
            face = []
            for k in (lt.loops[0], lt.loops[2], lt.loops[1]):
                v = me.loops[k].vertex_index
                st = tuple(uv[k].uv)
                n = (turn @ (nm @ me.corner_normals[k].vector)).normalized()
                key = (v, round(st[0], 5), round(st[1], 5), round(n.x, 3), round(n.y, 3), round(n.z, 3))
                if key not in keys:
                    keys[key] = len(corners)
                    corners.append((ob.name, v, k, st))
                    xyz.append(tuple(out[v] * SCALE))
                    nrm.append(tuple(n))
                face.append(keys[key])
            faces.append(tuple(face))
        out_surfaces[name] = {'corners': corners, 'triangles': faces}, (xyz, nrm)
    return out_surfaces


def write_md3(path, name, frames, surfaces):
    """Writes an MD3: frames, each (its surfaces' positions and normals by name, its tags), and the surfaces,
    each with its vertices (corners) and triangles. Positions are in the MD3's units; a normal is two angles."""
    import struct
    names = sorted(surfaces)
    tags = [t[0] for t in frames[0][1]]

    def normal(n):
        x, y, z = n
        lat = int(round(math.atan2(y, x) * 128 / math.pi)) & 0xff
        lng = int(round(math.acos(max(-1.0, min(1.0, z))) * 128 / math.pi)) & 0xff
        v = (lat << 8) | lng
        return v - 0x10000 if v >= 0x8000 else v

    def q(c):
        v = int(round(c * 64))
        if not -32768 <= v <= 32767:
            raise SystemExit('pilot_figure: %s is beyond an MD3\'s reach' % path)
        return v

    body_frames = b''
    for positions, frame_tags in frames:
        pts = [p for nm in names for p in positions[nm][0]]
        lo = [min(p[k] for p in pts) for k in range(3)]
        hi = [max(p[k] for p in pts) for k in range(3)]
        radius = max(math.sqrt(sum(c * c for c in p)) for p in pts)
        body_frames += struct.pack('<3f3f3ff16s', *lo, *hi, 0.0, 0.0, 0.0, radius, name.encode()[:15])
    body_tags = b''
    for positions, frame_tags in frames:
        for tag_name, r, o in frame_tags:
            axes = [r.col[k] for k in range(3)]
            body_tags += struct.pack('<64s3f9f', tag_name.encode(), *o, *[c for a in axes for c in a])
    body_surfaces = b''
    for nm in names:
        s = surfaces[nm]
        nv, nt = len(s['corners']), len(s['triangles'])
        if nv > 4096 or nt > 8192:
            raise SystemExit('pilot_figure: %s\'s %s has %d vertices and %d triangles, more than an MD3\'s surface holds' % (path, nm, nv, nt))
        tris = b''.join(struct.pack('<3i', *t) for t in s['triangles'])
        st = b''.join(struct.pack('<2f', uv[0], 1.0 - uv[1]) for _, _, _, uv in s['corners'])
        xyz = b''
        for positions, frame_tags in frames:
            for p, n in zip(*positions[nm]):
                xyz += struct.pack('<4h', q(p[0]), q(p[1]), q(p[2]), normal(n))
        header = 108
        ofs_tris = header
        ofs_st = ofs_tris + len(tris)
        ofs_xyz = ofs_st + len(st)
        ofs_end = ofs_xyz + len(xyz)
        body_surfaces += struct.pack('<4s64siiiiiiiiii', b'IDP3', nm.encode(), 0, len(frames), 0, nv, nt,
                                     ofs_tris, header, ofs_st, ofs_xyz, ofs_end) + tris + st + xyz
    ofs_frames = 108
    ofs_tags = ofs_frames + len(body_frames)
    ofs_surfaces = ofs_tags + len(body_tags)
    ofs_end = ofs_surfaces + len(body_surfaces)
    with open(path, 'wb') as f:
        f.write(struct.pack('<4si64siiiiiiiii', b'IDP3', 15, name.encode(), 0, len(frames), len(tags), len(names), 0,
                            ofs_frames, ofs_tags, ofs_surfaces, ofs_end))
        f.write(body_frames + body_tags + body_surfaces)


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


def goggles_textures(source):
    """Writes the goggles' diffusemap, normalmap and specularmap, small, for they are, and their .mat, each
    part's shine from its roughness, the metal's the brightest; and their lenses' glass, glass.png and
    glass.mat, as an aircraft's."""
    import numpy as np
    from PIL import Image

    def load(name, mode, size):
        return np.asarray(Image.open('%s/textures/Goggles_%s.png' % (source, name)).convert(mode)
                          .resize((size, size), Image.LANCZOS)).astype(np.float32)

    # where the albedo is clear, under the lenses' glass, it is darkened, so that it does not bleed into
    # the rims' mipmaps
    a = load('Albedo', 'RGBA', 1024)
    alpha, ao = a[..., 3:] / 255.0, load('Occlusion', 'L', 1024)[..., None] / 255.0
    rgb = a[..., :3] * alpha * ao
    Image.fromarray(np.clip(rgb + 0.5, 0, 255).astype(np.uint8)).save(PLAYER + '/goggles.png')
    n = load('Normal', 'RGB', 1024).astype(np.uint8)
    n[..., 1] = 255 - n[..., 1]
    Image.fromarray(n).save(PLAYER + '/goggles_norm.png')

    shine = 0.12 + 0.55 * load('Metallic', 'L', 1024) / 255.0
    gloss = 1.0 - load('Roughness', 'L', 1024) / 255.0
    # the reflectance: the shine times 1.5, and the exponent that the gloss and a specularity of 4 give
    shine = shine * 1.5 * (8 / ((1 + 4 * gloss) ** 4 + 2)) ** (1 / 2.2)
    spec = np.dstack([shine, shine, shine, gloss])
    Image.fromarray((spec * 255 + 0.5).astype(np.uint8), 'RGBA').save(PLAYER + '/goggles_spec.png')

    open(PLAYER + '/goggles.mat', 'w').write(
        '{\n\tdiffusemap players/pilot/goggles\n\tnormalmap players/pilot/goggles_norm\n'
        '\tspecularmap players/pilot/goggles_spec\n\tspecularity 4\n}\n')
    Image.new('RGBA', (16, 16), GLASS).save(PLAYER + '/glass.png')
    open(PLAYER + '/glass.mat', 'w').write(
        '{\n\tdiffusemap players/pilot/glass\n\troughness 0\n\tspecularity 6\n\tsurface "blend_100"\n}\n')
    print('players/pilot: goggles, from %s/textures' % source)


def textures(source, surfaces):
    """Writes each material's diffusemap and normalmap as PNGs, its .mat, and default.skin, which dresses each
    surface (h_face, l_jacket, ...) in the material its name ends with."""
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
            h, w = rgb.shape[:2]
            left, top, right, bottom = EYE_INSET
            eyes = np.s_[int(top * h):int(bottom * h), int(left * w):int(right * w)]
            white = rgb[eyes].copy()
            rgb = balance(rgb, valid, SKIN)
            rgb[eyes] = white
        rgb = spread(rgb, valid, SPREAD)
        Image.fromarray(np.clip(rgb + 0.5, 0, 255).astype(np.uint8)).save('%s/%s.png' % (PLAYER, name))
        n = np.asarray(Image.open(tex + normal).convert('RGB')).copy()
        n[..., 1] = 255 - n[..., 1]
        Image.fromarray(n).save('%s/%s_norm.png' % (PLAYER, name))
        open('%s/%s.mat' % (PLAYER, name), 'w').write(
            '{\n\tdiffusemap players/pilot/%s\n\tnormalmap players/pilot/%s_norm\n}\n' % (name, name))
        print('players/pilot: %s, from %s%s and %s, green inverted' % (name, albedo, ' with ' + occlusion if occlusion else '', normal))
    goggles_textures(SOURCES + GOGGLES)
    lines = ['%s,players/pilot/%s\n' % (s, s.split('_', 1)[1]) for s in surfaces]
    open(PLAYER + '/default.skin', 'w').write(''.join(lines))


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
    print('players/pilot: head.md3, upper.md3, lower.md3: %d triangles (%s)' % (
        sum(c[0] for c in r['surfaces'].values()),
        ', '.join('%s %d, %d vertices' % (k, c[0], c[1]) for k, c in sorted(r['surfaces'].items()))))
    print('players/pilot: %d frames of the torso, %d of the legs; its eyes at %s from the seat' % (
        r['frames']['upper'], r['frames']['lower'], ['%.3f' % c for c in r['eye']]))
    print('players/pilot: the limbs\' worst misses in any frame: %s' % ', '.join('%s %.3f' % kv for kv in sorted(r['worst'].items())))
    worst = max(r['misses'].values())
    if worst > 0.005:
        sys.exit('pilot_figure: a limb misses its target by %.3f m: %s' % (worst, r['misses']))
    for old in ('head.obj', 'upper.obj', 'lower.obj', 'acmaterials.json'):
        if os.path.exists(PLAYER + '/' + old):
            os.remove(PLAYER + '/' + old)
    textures(source, sorted(k.split(' ', 1)[1] for k in r['surfaces']))
    subprocess.run([sys.executable, HERE + '/acmaterials.py', '--authored', PLAYER], check=True)
    print('players/pilot: written; render its icon with pilot_icon.py')


if __name__ == '__main__':
    if '--' in sys.argv:
        blender_main(*sys.argv[sys.argv.index('--') + 1:][:2])
    else:
        main()
