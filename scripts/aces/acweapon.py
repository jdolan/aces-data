"""
Lifts a gunner's flexible gun out of an airframe's OBJ, into an OBJ of its own that the client game hangs
on the gunner's hands, and its post into another, which turns with him but does not tip with the gun.

The gun's model is written in the gunner's own axes (x forward, y left, z up) at UNITS to the metre, as
the pilot model's MD3s are, with its origin at his grip, TAG_WEAPON from his seat, where pilot_figure.py
puts the pilot model's tag_weapon: so the client game hangs it on that tag as it is. An airframe models its
gun stowed, pointing aft, which is the gunner facing aft: the model is turned half round about him. A gun
stowed askew is then turned straight about its post, its barrel over it.

The gun's faces are those of its own material. The post shares its material with other parts of the
airframe, so it is its box: its faces lie within it, and rise above the ring. No face is created or dropped;
those lifted leave the airframe. Run it after every other step of an aircraft's conversion, on the OBJ that
ships: acparts.py and acbreak.py, run again on their own, do not give the gun back to the airframe.

A gun modelled level and pointing ahead is set with a point of it on the grip instead: an airframe's own,
which leaves it, or one borrowed from another's, for a mount whose airframe models none, which stays there.
Its post is the pillar of this repository's own (pillar.py); or its post and ring are another aircraft's,
copied, or its post alone, stretched down into the cockpit as a pillar, where a ring would not meet the rim.

Usage: python3 scripts/aces/acweapon.py <aircraft> [...]
  Prints each gun's "tip", its drawn muzzle from the grip, and "pivot", the head of its post, which the
  mount's entry in aircraft.json carries beside "weapon" and "post".
"""
import collections, importlib.util, math, os, shutil, sys

HERE = os.path.dirname(os.path.abspath(__file__))
DATA = os.path.dirname(os.path.dirname(HERE))
AIRCRAFT = DATA + '/target/aces/models/aircraft'

sys.path.insert(0, HERE)
import aclewis                              # it needs numpy, which the rest doesn't

spec = importlib.util.spec_from_file_location('acparts', HERE + '/acparts.py')
acparts = importlib.util.module_from_spec(spec)
spec.loader.exec_module(acparts)

UNITS = 64
TAG_WEAPON = (0.15, 0.0, 0.58)                     # the grip, from the seat, in the gunner's axes

# Each aircraft's gunners' guns. One of its own: the seat of its gunner, as aircraft.json has it, the gun's
# material, the post's material and box, and the ring's height, above which the post's faces rise, in the
# airframe's axes; and how far the gun is stowed to the left of straight aft, in degrees, as its muzzle's rod
# has it. One modelled pointing ahead: the aircraft, the material and the box of its faces there, the point
# of it that lands on the grip, in that airframe's axes, whose post and ring go with it, and, with the post
# alone, how high above the seat the pillar's foot is.
GUNS = {
    # the AEG's own two Parabellums, which its conversion levels (aircraft/mgg8.py), on pillars
    'aeg-g4': [{
        'name': 'nose',
        'seat': (4.0755, 0.0, -0.0483),
        'from': ('aeg-g4', 'aircraft/aeg-g4/parabellum', ((3.55, -0.15, 0.33), (5.05, 0.2, 0.73))),
        'anchor': (3.744, 0.021, 0.473),
        'mount': 'pillar',
        'floor': 0.05,
    }, {
        'name': 'rear',
        'seat': (0.7755, 0.0, -0.0983),
        'from': ('aeg-g4', 'aircraft/aeg-g4/parabellum', ((-0.2, -0.15, 0.3), (1.3, 0.15, 0.71))),
        'anchor': (-0.004, 0.018, 0.408),
        'mount': 'pillar',
        'floor': 0.05,
    }],
    # the Staaken's own nose and dorsal Parabellums, the dorsal twinned, which its conversion levels (aircraft/mgg8.py);
    # its ventral gunner is within the fuselage, and holds none
    'staaken-r6': [{
        'name': 'nose',
        'seat': (10.1959, 0.0, -0.7985),
        'from': ('staaken-r6', 'aircraft/staaken-r6/parabellum', ((9.797, -0.075, -0.333), (11.17, 0.136, -0.022))),
        'anchor': (9.937, 0.020, -0.244),
        'mount': 'pillar',
        'floor': 0.05,
    }, {
        'name': 'rear',
        'seat': (0.3959, 0.0, -0.3885),
        'from': ('staaken-r6', 'aircraft/staaken-r6/parabellum', ((-0.506, -0.28, 0.12), (0.874, 0.33, 0.447))),
        'anchor': (-0.366, 0.022, 0.228),
        'mount': 'pillar',
        'floor': 0.05,
    }],
    # the Strutter's own Lewis, which its conversion levels (aircraft/mgg8.py), on a pillar; its Scarff ring stays
    'sopwith-strutter': [{
        'name': 'observer',
        'seat': (0.7042, 0.0, 0.1704),
        'from': ('sopwith-strutter', 'aircraft/sopwith-strutter/parabellum', ((0.278, -0.215, 0.533), (1.319, 0.095, 0.836))),
        'anchor': (0.418, -0.060, 0.630),
        'mount': 'pillar',
        'floor': 0.05,
    }],
    # the Rumpler's own Parabellum, which its conversion levels (aircraft/mgg8.py), on a pillar
    'rumpler-c4': [{
        'name': 'observer',
        'seat': (0.3431, 0.0, -0.0255),
        'from': ('rumpler-c4', 'aircraft/rumpler-c4/parabellum', ((0.1, 0.1, 0.5), (1.5, 0.45, 0.9))),
        'anchor': (0.246, 0.251, 0.636),
        'mount': 'pillar',
        'floor': 0.05,
    }],
    'albatros-c3': [{
        'name': 'observer',
        'seat': (0.69872, -0.00079, 0.09785),
        'material': 'aircraft/albatros-c3/parabellum',
        'yaw': 36.0,
        'post': ('aircraft/albatros-c3/albatros_ciii_f', ((0.32, -0.06, 0.55), (0.45, 0.06, 0.78)), 0.63),
    }],
    # this repository's own Lewis (aclewis.py), its muzzle at `tip` from the grip
    'breguet-14': [{
        'name': 'observer',
        'tip': (0.914, 0.002, 0.074),
        'mount': 'albatros-c3',
    }],
    # its own two Parabellums, whose cockpits' rims are low, and wider than the C.III's ring
    'gotha-g5': [{
        'name': 'nose',
        'seat': (5.31229, 0.0, 0.26308),
        'from': ('gotha-g5', 'aircraft/gotha-g5/guns', ((3.5, -0.3, 0.5), (7.0, 0.3, 0.9))),
        'anchor': (5.60, 0.0, 0.69),
        'mount': 'albatros-c3',
        'floor': 0.05,
    }, {
        'name': 'rear',
        'seat': (1.54229, 0.0, 0.26308),
        'from': ('gotha-g5', 'aircraft/gotha-g5/guns', ((0.0, -0.3, 0.5), (3.5, 0.3, 0.9))),
        'anchor': (1.00, 0.0, 0.69),
        'mount': 'albatros-c3',
        'floor': 0.05,
    }, {
        # the third gun, in the tunnel of the belly, which the rear gunner takes down to when targets are below and aft:
        # his own gun and post again, on the Parabellum he swaps in
        'name': 'belly',
        'copy': 'rear',
    }],
    # the Lewis, as the Breguet has it
    'caudron-g4': [{
        'name': 'observer',
        'tip': (0.914, 0.002, 0.074),
        'mount': 'albatros-c3',
    }],
    # its rear gunner is shut in his cabin, where a gun would only be seen poking through its walls, so he has none
    'handley-page-o400': [{
        'name': 'nose',
        'tip': (0.914, 0.002, 0.074),
        'mount': 'albatros-c3',
    }],
}

# The ring that an aircraft's observer stands in, which others borrow: its material, its centre, its radii and
# its heights, in the airframe's axes.
RINGS = {
    'albatros-c3': ('aircraft/albatros-c3/albatros_ciii_f', (0.725, 0.0), (0.33, 0.45), (0.55, 0.63)),
}


def point(text):
    """An OBJ position's game point: `v X Z Y` is (X, Y, Z)."""
    a, b, c = (float(v) for v in text.split()[:3])
    return a, c, b


def text(p, digits=6):
    """A game point as an OBJ writes it."""
    return '%.*f %.*f %.*f' % (digits, p[0], digits, p[2], digits, p[1])


def muzzle(points):
    """A gun's muzzle: its foremost point."""
    front = max(p[0] for p in points)
    ahead = [p for p in points if p[0] > front - 0.01]
    return front, sum(p[1] for p in ahead) / len(ahead), sum(p[2] for p in ahead) / len(ahead)


def largest_island(faces, positions):
    """The faces of the biggest set that share corners' positions."""
    parent = {}

    def find(a):
        while parent.setdefault(a, a) != a:
            parent[a] = parent[parent[a]]
            a = parent[a]
        return a

    keys = [[tuple(round(c, 4) for c in positions[k[0]]) for k in corners] for _, corners in faces]
    for ks in keys:
        for k in ks[1:]:
            parent[find(k)] = find(ks[0])
    count = collections.Counter(find(ks[0]) for ks in keys)
    most = count.most_common(1)[0][0]
    return [f for f, ks in zip(faces, keys) if find(ks[0]) == most]


def inside(ps, box):
    lo, hi = box
    return all(lo[i] <= p[i] <= hi[i] for p in ps for i in range(3))


def rewrite(name, airframe, kept):
    """Writes an airframe back without its gunners' guns, its first line saying so once."""
    path = '%s/%s/%s.obj' % (AIRCRAFT, name, name)
    with open(path) as f:
        first = f.readline().strip().lstrip('# ')
    less = "; less its gunners' guns, by scripts/aces/acweapon.py"
    acparts.write_obj(path, airframe, kept, first if first.endswith(less) else first + less)


def mounting(name, gun):
    """Writes the post of a gun set on the grip: the pillar of this repository's own (pillar.py), or another
    aircraft's, with its ring, or stretched into a pillar."""
    mount = gun['mount']
    if mount == 'pillar':
        sys.path.insert(0, HERE)
        import pillar                       # it needs numpy and Pillow, which the rest doesn't
        return pillar.write('%s/%s/%s-post.obj' % (AIRCRAFT, name, gun['name']),
                            (gun['floor'] - TAG_WEAPON[2]))
    post = acparts.read_obj('%s/%s/%s-post.obj' % (AIRCRAFT, mount, GUNS[mount][0]['name']))

    # the head, which the gun tips about, in metres
    points = [point(v) for v in post.v]
    top = max(p[2] for p in points)
    head = [p for p in points if p[2] > top - UNITS * 0.01]
    head = (sum(p[0] for p in head) / len(head) / UNITS, sum(p[1] for p in head) / len(head) / UNITS, top / UNITS)

    if 'floor' in gun:
        bottom = min(p[2] for p in points)
        foot = (gun['floor'] - TAG_WEAPON[2]) * UNITS
        post.v = [text((p[0], p[1], foot if p[2] < bottom + UNITS * 0.01 else p[2])) for p in points]
        what = 'post, stretched into a pillar,'
    else:
        seat = GUNS[mount][0]['seat']
        ring_material, centre, (near, far), (low, high) = RINGS[mount]
        airframe = acparts.read_obj('%s/%s/%s.obj' % (AIRCRAFT, mount, mount))
        positions = [point(v) for v in airframe.v]

        def is_ring(m, corners):
            ps = [positions[k[0]] for k in corners]
            return m == ring_material and all(near <= math.hypot(p[0] - centre[0], p[1] - centre[1]) <= far
                                              and low <= p[2] <= high for p in ps)

        # the deck behind the cockpit has faces within the ring's bounds too, which it does not touch
        ring = largest_island([(m, c) for m, c in airframe.faces if is_ring(m, c)], positions)
        if len(ring) < 24:
            acparts.fail('%s: no ring to borrow from %s' % (name, mount))

        # in the post's own axes, the gunner's, from his grip
        for m, corners in ring:
            shifted = []
            for a, b, c in corners:
                p, n = positions[a], point(airframe.vn[c])
                q = (-(p[0] - seat[0]) - TAG_WEAPON[0], -(p[1] - seat[1]) - TAG_WEAPON[1], (p[2] - seat[2]) - TAG_WEAPON[2])
                post.v.append(text(tuple(UNITS * x for x in q)))
                post.vt.append(airframe.vt[b])
                post.vn.append(text((-n[0], -n[1], n[2]), 4))
                shifted.append((len(post.v) - 1, len(post.vt) - 1, len(post.vn) - 1))
            post.faces.append((m, tuple(shifted)))
        what = 'post and ring'

    acparts.write_obj('%s/%s/%s-post.obj' % (AIRCRAFT, name, gun['name']), post, post.faces,
                      "The %s's %s from %s by scripts/aces/acweapon.py: the gunner's axes at %d to the metre, from his "
                      "grip." % (gun['name'], what, mount, UNITS))
    return len(post.faces), head


def place(name, gun):
    """Writes a gunner's gun that is modelled pointing ahead, its own airframe's or another's, and its post."""
    source_name, material, box = gun['from']
    source = acparts.read_obj('%s/%s/%s.obj' % (AIRCRAFT, source_name, source_name))
    positions = [point(v) for v in source.v]
    faces, kept = [], []
    for m, c in source.faces:
        (faces if m == material and inside([positions[k[0]] for k in c], box) else kept).append((m, c))
    if not faces:
        acparts.fail('%s: no %s gun in %s: it has been lifted already, or the box is wrong' % (name, gun['name'], source_name))

    anchor = gun['anchor']
    moved = [tuple(p[i] - anchor[i] for i in range(3)) for p in positions]
    model = acparts.Obj()
    model.vt, model.vn = source.vt, source.vn
    model.v = [text(tuple(UNITS * c for c in p)) for p in moved]
    acparts.write_obj('%s/%s/%s-gun.obj' % (AIRCRAFT, name, gun['name']), model, faces,
                      "The %s's gun, from %s.obj by scripts/aces/acweapon.py: the gunner's axes at %d to the metre, from "
                      "his grip." % (gun['name'], source_name, UNITS))
    tip = muzzle([moved[k[0]] for _, c in faces for k in c])

    if source_name == name:
        rewrite(name, source, kept)

    posted, head = mounting(name, gun)

    print('%s: %d faces of gun from %s, %d of its post: "weapon": "%s-gun.obj", "post": "%s-post.obj", '
          '"tip": [%.3f, %.3f, %.3f], "pivot": [%.3f, %.3f, %.3f]'
          % ((name, len(faces), source_name, posted, gun['name'], gun['name']) + tip + head))


def lift(name, gun):
    """Lifts one gunner's gun and post out of the aircraft's airframe."""
    where = '%s/%s' % (AIRCRAFT, name)
    airframe = acparts.read_obj('%s/%s.obj' % (where, name))

    positions = [point(v) for v in airframe.v]
    post_material, (lo, hi), ring = gun['post']

    def is_post(mat, corners):
        ps = [positions[c[0]] for c in corners]
        return (mat == post_material and max(p[2] for p in ps) > ring
                and all(lo[i] <= p[i] <= hi[i] for p in ps for i in range(3)))

    lifted = {'gun': [], 'post': []}
    kept = []
    for mat, corners in airframe.faces:
        if mat == gun['material']:
            lifted['gun'].append((mat, corners))
        elif is_post(mat, corners):
            lifted['post'].append((mat, corners))
        else:
            kept.append((mat, corners))

    if not lifted['gun'] or not lifted['post']:
        acparts.fail('%s: no %s gun or post in its airframe: it has been lifted already, or the box is wrong'
                     % (name, gun['name']))

    seat = gun['seat']
    grip = TAG_WEAPON

    def gunner(p):
        """An airframe point as the gunner, facing aft, has it, from his grip."""
        return (-(p[0] - seat[0]) - grip[0], -(p[1] - seat[1]) - grip[1], (p[2] - seat[2]) - grip[2])

    # the post's head, which the gun tips about
    post = [gunner(positions[c[0]]) for _, corners in lifted['post'] for c in corners]
    top = max(p[2] for p in post)
    head = [p for p in post if p[2] > top - 0.01]
    head = (sum(p[0] for p in head) / len(head), sum(p[1] for p in head) / len(head), top)

    # the gun is turned straight about the post, then moved across until its muzzle is over it
    c, s = math.cos(math.radians(gun['yaw'])), math.sin(math.radians(gun['yaw']))

    def turned(v):
        return v[0] * c + v[1] * s, v[1] * c - v[0] * s, v[2]

    def about_post(p):
        q = turned((p[0] - head[0], p[1] - head[1], p[2]))
        return q[0] + head[0], q[1] + head[1], q[2]

    ps = [about_post(gunner(positions[c[0]])) for _, corners in lifted['gun'] for c in corners]
    front = max(p[0] for p in ps)
    muzzle = [p for p in ps if p[0] > front - 0.01]
    across = head[1] - sum(p[1] for p in muzzle) / len(muzzle)
    tip = (front, head[1], sum(p[2] for p in muzzle) / len(muzzle))

    def straight(p):
        q = about_post(gunner(p))
        return q[0], q[1] + across, q[2]

    models = {}
    for kind, faces in lifted.items():
        place = straight if kind == 'gun' else gunner
        source = acparts.Obj()
        source.vt = airframe.vt
        source.v = [text(tuple(UNITS * c for c in place(p))) for p in positions]
        normals = [(-n[0], -n[1], n[2]) for n in (point(v) for v in airframe.vn)]
        source.vn = [text(turned(n) if kind == 'gun' else n, 4) for n in normals]
        models[kind] = '%s-%s.obj' % (gun['name'], 'gun' if kind == 'gun' else 'post')
        acparts.write_obj('%s/%s' % (where, models[kind]), source, faces,
                          "The %s's %s, lifted from %s.obj by scripts/aces/acweapon.py: the gunner's axes at %d to the "
                          "metre, from his grip." % (gun['name'], 'gun' if kind == 'gun' else "gun's post", name, UNITS))

    rewrite(name, airframe, kept)

    print('%s: %d faces of gun, %d of post: "weapon": "%s", "post": "%s", "tip": [%.3f, %.3f, %.3f], '
          '"pivot": [%.3f, %.3f, %.3f]' % ((name, len(lifted['gun']), len(lifted['post']), models['gun'],
                                               models['post']) + tip + head))


def borrowed(name, gun):
    """Writes the post of a gunner whose gun is aclewis.py's own, which writes the gun itself."""
    posted, head = mounting(name, gun)
    print('%s: %d faces of post: "post": "%s-post.obj", "tip": [%.3f, %.3f, %.3f], "pivot": [%.3f, %.3f, %.3f]'
          % ((name, posted, gun['name']) + gun['tip'] + head))


def copied(name, gun):
    """Writes a gunner's gun and post as copies of another's of the same aircraft."""
    folder = os.path.join(AIRCRAFT, name)
    for part in ('gun', 'post'):
        shutil.copyfile(os.path.join(folder, '%s-%s.obj' % (gun['copy'], part)),
                        os.path.join(folder, '%s-%s.obj' % (gun['name'], part)))
    print('%s: %s-gun.obj and %s-post.obj, as the %s\'s' % (name, gun['name'], gun['name'], gun['copy']))


if __name__ == '__main__':
    for name in sys.argv[1:] or sorted(GUNS):
        for gun in GUNS[name]:
            (copied if 'copy' in gun else place if 'from' in gun else borrowed if 'tip' in gun else lift)(name, gun)
        # a Lewis lifted from an airframe, or borrowed, gives way to this repository's own
        aclewis.mounted(name)
