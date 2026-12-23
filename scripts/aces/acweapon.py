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

Usage: python3 scripts/aces/acweapon.py <aircraft> [...]
  Prints each gun's "tip", its drawn muzzle from the grip, and "pivot", the head of its post, which the
  mount's entry in aircraft.json carries beside "weapon" and "post".
"""
import importlib.util, math, os, sys

HERE = os.path.dirname(os.path.abspath(__file__))
DATA = os.path.dirname(os.path.dirname(HERE))
AIRCRAFT = DATA + '/target/aces/models/aircraft'

spec = importlib.util.spec_from_file_location('acparts', HERE + '/acparts.py')
acparts = importlib.util.module_from_spec(spec)
spec.loader.exec_module(acparts)

UNITS = 64
TAG_WEAPON = (0.15, 0.0, 0.58)                     # the grip, from the seat, in the gunner's axes

# Each aircraft's gunners' guns: the seat of its gunner, as aircraft.json has it, the gun's material, the
# post's material and box, and the ring's height, above which the post's faces rise, in the airframe's axes;
# and how far the gun is stowed to the left of straight aft, in degrees, as its muzzle's rod has it.
GUNS = {
    'albatros-c3': [{
        'name': 'observer',
        'seat': (0.69872, -0.00079, 0.09785),
        'material': 'aircraft/albatros-c3/parabellum',
        'yaw': 36.0,
        'post': ('aircraft/albatros-c3/albatros_ciii_f', ((0.32, -0.06, 0.55), (0.45, 0.06, 0.78)), 0.63),
    }],
}


def point(text):
    """An OBJ position's game point: `v X Z Y` is (X, Y, Z)."""
    a, b, c = (float(v) for v in text.split()[:3])
    return a, c, b


def text(p, digits=6):
    """A game point as an OBJ writes it."""
    return '%.*f %.*f %.*f' % (digits, p[0], digits, p[2], digits, p[1])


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

    # the airframe's first line says what else has been lifted from it
    with open('%s/%s.obj' % (where, name)) as f:
        first = f.readline().strip().lstrip('# ')
    acparts.write_obj('%s/%s.obj' % (where, name), airframe, kept,
                      "%s; less its gunners' guns, by scripts/aces/acweapon.py" % first)

    print('%s: %d faces of gun, %d of post: "weapon": "%s", "post": "%s", "tip": [%.3f, %.3f, %.3f], '
          '"pivot": [%.3f, %.3f, %.3f]' % ((name, len(lifted['gun']), len(lifted['post']), models['gun'],
                                               models['post']) + tip + head))


if __name__ == '__main__':
    for name in sys.argv[1:] or sorted(GUNS):
        for gun in GUNS[name]:
            lift(name, gun)
