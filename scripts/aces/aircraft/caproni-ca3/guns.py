#!/usr/bin/env python3
"""
Lifts the Caproni Ca.3's two Revellis and what each rides on out of its airframe, into `nose-gun.obj`, `nose-post.obj`,
`rear-gun.obj` and `rear-post.obj`, which the client game hangs on a gunner's hands and turns with him: as
scripts/aces/acweapon.py does for the others, in the gunner's own axes (x forward, y left, z up) at 64 to the metre,
from his grip. acweapon.py's two ways don't fit: the two guns share a material, the nose's points ahead on a tripod of
tube and the rear's aft on a post on its cage's ring, and each mounting is the airframe's own, kept.

The gunners stand: the nose's at the back of his gun, the rear's at the middle of his ring, on the platform over the
pusher's engine. A standing gunner's grip is 1.08 m above his soles, and each gun was modelled higher than that: the
gun comes down to his hands, and its tripod or post is made that much shorter from its foot, which stays where it was.
No face is dropped, and ten are made: the step that the nose gunner stands on, 12 cm above his floor.

    guns.py

Prints each mount's "tip" and "pivot" for aircraft.json. Run it after acgunmetal.py. Run it again and nothing moves: an
airframe that has no guns is left alone. Run with Python's -I; needs numpy.
"""
import os, sys
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(os.path.dirname(HERE), 'handley-page-o400'))
from wartime import Obj

FOLDER = os.path.normpath(os.path.join(HERE, '..', '..', '..', '..', 'target', 'aces', 'models', 'aircraft', 'caproni-ca3'))
GUN, STEEL = 'aircraft/caproni-ca3/gunsteel', 'aircraft/common/gunsteel'
PLY = 'aircraft/caproni-ca3/ply'
FLOOR = -0.48                                      # the nose's floor
UNITS = 64
GRIP = np.array((0.15, 0.0, 0.58))                 # the grip, from the seat, in the gunner's axes (acweapon.py's TAG_WEAPON)

# Each gunner, in the airframe's axes (x forward, y left, z up): his seat, as aircraft.json has it; whether he faces
# aft; the box of his gun, and how far it comes down; the box of what it rides on, and the height of its foot. The
# nose's tripod stood on its cockpit's rim, which is no ring: turned with him, its feet hung over the open cockpit. It
# is drawn in about its head to a narrow stand, 'stand', on the floor at that height and that much as wide, beside him.
GUNNERS = {
    'nose': dict(seat=(4.63, 0.0, 0.14), aft=False, gun=((4.7, -0.3, 0.7), (6.0, 0.3, 0.95)), down=0.12,
                 post=((4.55, -0.4, 0.36), (5.02, 0.4, 0.78)), foot=0.373, stand=(-0.48, 0.3)),
    'rear': dict(seat=(-0.02, 0.0, 1.134), aft=True, gun=((-1.4, -0.3, 1.75), (-0.1, 0.3, 2.0)), down=0.16,
                 post=((-0.41, -0.03, 1.54), (-0.34, 0.03, 1.84)), foot=1.55),
}


def game(p):
    """An OBJ's `v X Z Y` as a point x, y, z."""
    return np.array((p[0], p[2], p[1]))


def write(path, obj, faces, place, turn, comment):
    v, vt, vn, lines = {}, {}, {}, {}
    out = ['# ' + comment]
    for material, face in faces:
        corners = []
        for a, b, c in face:
            if a not in v:
                p = place(game(obj.p[a - 1])) * UNITS
                v[a] = len(v) + 1
                out.append('v %.6f %.6f %.6f %s' % (p[0], p[2], p[1], ' '.join(obj.v[a - 1].split()[4:7])))
            corners.append((a, b, c))
        lines.setdefault(material, []).append(corners)
    for material, group in lines.items():
        for face in group:
            for a, b, c in face:
                if b not in vt:
                    vt[b] = len(vt) + 1
                    out.append(obj.vt[b - 1])
                if c not in vn:
                    n = game(obj.n[c - 1]) * turn
                    vn[c] = len(vn) + 1
                    out.append('vn %.4f %.4f %.4f' % (n[0], n[2], n[1]))
    for material, group in lines.items():
        out.append('usemtl ' + material)
        for face in group:
            out.append('f ' + ' '.join('%d/%d/%d' % (v[a], vt[b], vn[c]) for a, b, c in face))
    with open(path, 'w') as f:
        f.write('\n'.join(out) + '\n')


def step(obj):
    """The nose gunner's step: a plywood box on the nose's floor, 12 cm high, which his soles stand on."""
    seat = GUNNERS['nose']['seat']
    x0, x1, y0, y1, z0, z1 = seat[0] - 0.23, seat[0] + 0.23, -0.25, 0.25, FLOOR, seat[2] - 0.5
    out = obj.groups.setdefault(PLY, [])

    def quad(corners, normal):                      # corners as x, y, z; the OBJ's are x, up, left
        n = (normal[0], normal[2], normal[1])
        made = [obj.corner((c[0], c[2], c[1]), t, n) for c, t in zip(corners, ((0, 0), (0.46, 0), (0.46, 0.5), (0, 0.5)))]
        out.append([made[0], made[1], made[2]])
        out.append([made[0], made[2], made[3]])

    quad(((x0, y0, z1), (x1, y0, z1), (x1, y1, z1), (x0, y1, z1)), (0, 0, 1))
    quad(((x0, y0, z0), (x1, y0, z0), (x1, y0, z1), (x0, y0, z1)), (0, -1, 0))
    quad(((x0, y1, z0), (x1, y1, z0), (x1, y1, z1), (x0, y1, z1)), (0, 1, 0))
    quad(((x0, y0, z0), (x0, y1, z0), (x0, y1, z1), (x0, y0, z1)), (-1, 0, 0))
    quad(((x1, y0, z0), (x1, y1, z0), (x1, y1, z1), (x1, y0, z1)), (1, 0, 0))


def main():
    obj = Obj(os.path.join(FOLDER, 'caproni-ca3.obj'))
    if not obj.groups.get(GUN):
        print("the gunners' guns are lifted already")
        return
    for name, g in GUNNERS.items():
        seat, turn = np.array(g['seat']), np.array((-1.0, -1.0, 1.0) if g['aft'] else (1.0, 1.0, 1.0))

        def within(face, box):
            ps = np.array([game(obj.p[c[0] - 1]) for c in face])
            return (ps >= np.array(box[0])).all() and (ps <= np.array(box[1])).all()

        gun = [(GUN, f) for f in obj.groups[GUN] if within(f, g['gun'])]
        post = [(STEEL, f) for f in obj.groups[STEEL] if within(f, g['post'])]
        assert gun and post, name
        obj.groups[GUN] = [f for f in obj.groups[GUN] if not within(f, g['gun'])]
        obj.groups[STEEL] = [f for f in obj.groups[STEEL] if not within(f, g['post'])]
        top = max(game(obj.p[c[0] - 1])[2] for _, f in post for c in f)
        k = (top - g['down'] - g['foot']) / (top - g['foot'])

        def gunner(p):
            return (p - seat) * turn - GRIP

        def lowered(p):
            return gunner(p - np.array((0.0, 0.0, g['down'])))

        heads = np.array([game(obj.p[c[0] - 1]) for _, f in post for c in f])
        axis = heads[heads[:, 2] > top - 0.01].mean(0)

        def shortened(p):
            if 'stand' in g:
                floor, narrow = g['stand']
                z = floor + (p[2] - g['foot']) * (top - g['down'] - floor) / (top - g['foot'])
                return gunner(np.array((axis[0] + (p[0] - axis[0]) * narrow, axis[1] + (p[1] - axis[1]) * narrow, z)))
            return gunner(np.array((p[0], p[1], g['foot'] + (p[2] - g['foot']) * k)))

        write(os.path.join(FOLDER, name + '-gun.obj'), obj, gun, lowered, turn,
              "The %s's gun, lifted from caproni-ca3.obj by scripts/aces/aircraft/caproni-ca3/guns.py: the gunner's axes "
              "at %d to the metre, from his grip." % (name, UNITS))
        write(os.path.join(FOLDER, name + '-post.obj'), obj, post, shortened, turn,
              "The %s's gun's mounting, lifted from caproni-ca3.obj by scripts/aces/aircraft/caproni-ca3/guns.py: the "
              "gunner's axes at %d to the metre, from his grip." % (name, UNITS))
        ps = np.array([lowered(game(obj.p[c[0] - 1])) for _, f in gun for c in f])
        ahead = ps[ps[:, 0] > ps[:, 0].max() - 0.01]
        tip = (ps[:, 0].max(), ahead[:, 1].mean(), ahead[:, 2].mean())
        qs = np.array([shortened(game(obj.p[c[0] - 1])) for _, f in post for c in f])
        head = qs[qs[:, 2] > qs[:, 2].max() - 0.01]
        pivot = (head[:, 0].mean(), head[:, 1].mean(), qs[:, 2].max())
        back = ps[ps[:, 0] < ps[:, 0].min() + 0.02]
        print('%s: %d faces of gun, %d of its mounting: "weapon": "%s-gun.obj", "post": "%s-post.obj", '
              '"tip": [%.3f, %.3f, %.3f], "pivot": [%.3f, %.3f, %.3f]; the gun\'s back is %.3f %.3f from the grip, '
              'forward and up' % ((name, len(gun), len(post), name, name) + tip + pivot + (ps[:, 0].min(), back[:, 2].mean())))
    step(obj)
    obj.groups = type(obj.groups)((m, f) for m, f in obj.groups.items() if f)
    obj.write()


if __name__ == '__main__':
    main()
