"""
Seats the crew of aces' aircraft: writes the "seats" of each aircraft's aircraft.json, where the client
game seats the pilot model, target/aces/players/pilot, in the aircraft's own coordinates (x toward the
nose, y toward the left wing, z up, in metres): the pilot's seat first, from which the aircraft is flown
and its cockpit is seen, which the client game leaves out of the cockpit view, and then its observers'
and gunners', whom the pilot sees from the cockpit. With --model, it writes the pilot model itself.

The figure is the seated pilot of FlightGear's ww1_pilot_old, without its control stick (manche) and
goggle glass (lunettesTr). Its origin is the seat. Every aircraft's FlightGear Models/Pilot/
all-pilots.xml places it, as x-m aft, y-m right and z-m up from the aircraft model's origin, which
is what ac2obj.py's --add takes. This script reruns each aircraft's conversion with the figure
added at each crew position in CREW, so that the figure lands in the same frame, with the same
centring, as the aircraft's own OBJ, and then takes the figure's faces out of the result: they are the
faces of its material. The rest of the result is compared, triangle for triangle, with the union of
the aircraft's shipped OBJs (every OBJ in its directory but the propellers, which the conversion
never carries), to prove that the frame did not move; adding a figure could move it, if the figure
stuck out of the aircraft's bounding box. The airframe's control surfaces, wheels, wings and tail are
lifted into OBJs of their own, so the airframe alone no longer holds every triangle.

Each figure is the pilot model moved, neither turned nor scaled, and its seat is where the model's
origin lands: the middle of the figure's bounds less the middle of the model's, the union of
players/pilot/head.obj, upper.obj and lower.obj, in the game's axes (an OBJ's v X Z Y), to a hundredth
of a millimetre. The figures are written seat by seat, each a block of the conversion's vertices. The
pilot's is the figure whose middle is nearest model.cfg's eye; the rest follow in CREW's order. Only
the numbers of each seat's "origin" are rewritten (acjson.py's set_seats), so that the comments that
name who sits where stay, and an aircraft.json must already have as many seats as CREW gives it.

A gunner who stands at a ring mount is placed as if on a stool: the seated figure is raised until its
head and shoulders show above the coaming and its lap is below it. The Gotha's nose and rear gunners
are raised 0.10 m from their all-pilots.xml height, the Handley Page's nose gunner 0.16 m from the
pilot's height, and its rear gunner, in the closed rear cabin, 0.75 m from the cabin floor. Every
figure faces forward: --add has no heading, so the Gotha's rear gunner, who faces aft, faces forward.

The Camel's own pilot is a group in camel.ac, which the Camel's conversion drops, and the Dr.I's is
FGData's generic pilot, so neither has a ww1_pilot_old placement. The Camel's figure is seated where
the Camel's own pilot sits, by torso, and the Dr.I's where dr1-base.xml puts the generic pilot, whose
torso and head are ww1_pilot_old's, at the same origin.

CREW holds the aircraft that this script seats. The X-Plane and FBX conversions seat theirs
themselves: xp2obj.py and fbx2obj.py print the seat of their pilot, which is their aircraft.json's.
The Fokker D.VIIF flies the D.VII's model, and its aircraft.json gives the D.VII's seat, by hand.

The pilot model. With --model, the reference aircraft, REFERENCE, is converted with its figure, and the
figure, moved so that its own origin, its seat, is the origin, is written as players/pilot/head.obj,
upper.obj and lower.obj: split by height, each triangle by its centroid, at the neck (NECK above the
seat) and at the waist (WAIST), as the meshes h_head, u_body and l_legs, which players/pilot/
default.skin dresses in the material players/pilot/default, as a Quetoo player's skin dresses its
meshes. The figure's origin is found from FIGURE itself: the middle of the bounds of its kept objects,
in the OBJ's axes, is the middle of the figure's bounds less its seat. That is how the shipped model
was made on 2026-12-18, from spad-s7's last pilot.obj, a figure of that conversion, and a run of
--model reproduces it to a hundredth of a millimetre; the seats of every aircraft were recovered
then, from its pilot.obj and crew.obj, which this script used to write, by subtracting the model, and
those files were removed. The material, players/pilot/default.mat, and its texture, default.jpg, are
the conversion's ww1_pilot_old.mat and ww1_pilot_old.png, which acmaterials.py made a JPEG of and set
the hardness and specularity of (its record is players/pilot/acmaterials.json). --model writes them
only where players/pilot has no texture, as default.png and default.mat, for acmaterials.py to be run
on players/pilot; and default.skin. The icon, default_i.png, a portrait of the head and shoulders, is
rendered by pilot_icon.py.

Usage: python3 scripts/aces/pilots.py WORK [name ...]
       python3 scripts/aces/pilots.py --model WORK
  WORK  a scratch directory; each aircraft is converted into WORK/<name>/. With no names, all 15.
The conversion commands are each aircraft's own, kept with the sources (SOURCES/glass/<name>/), and
read the inputs they were written against. They were written in a session's scratch folder, which
is gone, and name it, and its Python, in every path: this rewrites those to SOURCES (the aces-sources
folder, ~/Coding/aces-sources, or $ACES_SOURCES) and to PYTHON, the tools' virtual environment beside
quetoo (quetoo/src/tools/.venv, made by `make install-tools`), or $ACES_PYTHON, or else the Python that
runs this. Needs Pillow, for ac2obj.py. A conversion whose inputs are not in SOURCES stops, and says
which; the inputs the restored conversions read, SOURCES/restore, were never copied out of the scratch
folder, so those aircraft cannot be converted again.

An aircraft's crew can also be nudged by eye, in aircraftfu (src/tools of quetoo): its N key selects
a seat, and Ctrl+S rewrites the seats of its aircraft.json and the matching seat of CREW below.
"""
import glob, importlib.util, os, re, shlex, shutil, subprocess, sys

HERE = os.path.dirname(os.path.abspath(__file__))
spec = importlib.util.spec_from_file_location('acjson', HERE + '/acjson.py')
acjson = importlib.util.module_from_spec(spec)
spec.loader.exec_module(acjson)

DATA = os.path.dirname(os.path.dirname(HERE))
SOURCES = os.path.expanduser(os.environ.get('ACES_SOURCES', '~/Coding/aces-sources'))


def tools_python():
    """The Python of quetoo's tools' virtual environment, which has Pillow, beside this checkout."""
    if os.environ.get('ACES_PYTHON'):
        return os.environ['ACES_PYTHON']
    for quetoo in (DATA + '/../quetoo', DATA + '/../../quetoo'):
        python = os.path.abspath(quetoo + '/src/tools/.venv/bin/python3')
        if os.path.exists(python):
            return python
    return sys.executable


PYTHON = tools_python()
AIRCRAFT = DATA + '/target/aces/models/aircraft'
PLAYER = DATA + '/target/aces/players/pilot'
FIGURE = SOURCES + '/aircraft/fg/Aircraft/SPAD-VII/Models/Pilot/ww1_pilot_old.ac'
DROP = r'^ww1_pilot_old(#[0-9]+)?/(manche|lunettesTr)$'
MATERIAL = 'ww1_pilot_old'

# The pilot model: the aircraft whose figure it is, the heights above the seat, in metres, at which it
# is split, and its parts, each an OBJ of players/pilot and the mesh in it that default.skin dresses.
REFERENCE = 'spad-s7'
NECK, WAIST = 0.64, 0.32
PARTS = (('head', 'h_head'), ('upper', 'u_body'), ('lower', 'l_legs'))
SKIN = 'players/pilot/default'

# Crew, in FlightGear's model frame: x aft, y right, z up, metres. Pilots are from each model's
# Models/Pilot/all-pilots.xml. Where that lists no observer or gunner (the Caudrons', Breguet's and
# Albatros's observers, and the Handley Page's gunners) the seat is read off the airframe's cockpit
# openings, and the figure is placed by eye and checked with acview.py --pilot. The Handley Page's nose gunner and
# the Caudron G.4's observer sit as far forward as they can: the figure's feet already reach the front of the
# conversion's bounds (the O/400's nose tip, 9.563 m; the G.4's, 3.615 m), and a figure further forward would
# stand out of the aircraft and move the frame that every other OBJ is in (the run stops at it).
CREW = {
    'albatros-b2': [(-2.04, 0.0, 0.0), (-0.60, 0.0, 0.0)],
    'breguet-14': [(-1.390, 0.010, 0.140), (-0.22, 0.0, 0.140)],
    'caproni-ca3': [(-3.95982, -0.28849, -0.18502), (-3.95982, 0.28849, -0.18502)],
    'sopwith-camel': [(0.276, 0.02, -0.20)],
    'caudron-g3': [(-1.010, 0.0, 0.085), (-1.87, 0.0, 0.085)],
    'caudron-g4': [(-1.567, 0.0, 0.080), (-2.65, 0.0, 0.080)],
    'airco-dh2': [(-2.813, 0.016, -0.123)],
    'fokker-dr1': [(1.0, 0.04, -0.52)],
    'fokker-e3': [(-1.780, 0.0, 0.090)],
    'gotha-g5': [(-4.04435, -0.17981, -0.09947), (-5.42, 0.0, 0.25), (-1.65, 0.0, 0.25)],
    'handley-page-o400': [(-8.010, 0.270, -0.780), (-8.88, 0.0, -0.62), (-0.50, 0.0, -0.73)],
    'nieuport-11': [(-1.317, 0.016, -0.106)],
    'raf-se5a': [(-0.269, 0.016, -0.106)],
    'spad-s7': [(-1.348, 0.0, -0.117)],
    'ansaldo-sva5': [(-0.920, 0.030, 0.190)],
}

# Where each aircraft's conversion lives. 'wrapper' names the script that runs it with its
# arguments; 'script' the script that holds the ac2obj.py command, when that is another.
GLASS = SOURCES + '/glass'
DR1 = SOURCES + '/restore/dr1/work/convert.sh'

# What the conversions name, which this replaces: the old session's scratch folder, the Python in it,
# and the checkout of quetoo-data that ac2obj.py was run from.
SCRATCH_PYTHON = re.compile(r'/private/tmp/claude-\d+/[^/\s"\']+/[^/\s"\']+/scratchpad/venv/bin/python3(?:\.\d+)?')
SCRATCH_FOLDER = re.compile(r'/private/tmp/claude-\d+/[^/\s"\']+/[^/\s"\']+/scratchpad')
OLD_DATA = '/Users/jdolan/Coding/quetoo-data'


def localise(text, name):
    """Returns a conversion script that reads SOURCES and runs PYTHON and this checkout's ac2obj.py, and stops,
    naming it, if the script reads an input that SOURCES does not hold."""
    text = SCRATCH_PYTHON.sub(PYTHON, text)
    text = SCRATCH_FOLDER.sub(SOURCES, text)
    text = text.replace('"$S/venv/bin/python3.12"', shlex.quote(PYTHON)).replace('$S/venv/bin/python3.12', shlex.quote(PYTHON))
    text = text.replace(OLD_DATA, DATA)
    missing = []
    for top, sub in re.findall(r'(?:\$S|' + re.escape(SOURCES) + r')/([A-Za-z0-9_.-]+)(?:/([A-Za-z0-9_.-]+))?', text):
        path = SOURCES + '/' + top + ('/' + sub if top == 'restore' and sub else '')
        if top not in ('venv', 'glass') and not os.path.exists(path) and path not in missing:
            missing.append(path)
    if missing:
        sys.exit('%s: its conversion reads %s, which is not there. %s' % (
            name, ', '.join(missing), 'The restored conversions\' inputs, SOURCES/restore, lived only in a session\'s scratch folder.'
            if any('/restore' in m for m in missing) else 'Set ACES_SOURCES to the aces-sources folder.'))
    return text
# The conversions' folders and output names, where they differ from the aircraft's.
STEM = {'albatros-b2': 'albatros', 'breguet-14': 'breguet14', 'handley-page-o400': 'hp-o400',
        'ansaldo-sva5': 'sva5', 'airco-dh2': 'dh2', 'caproni-ca3': 'ca3', 'nieuport-11': 'nieuport11',
        'raf-se5a': 'se5a', 'sopwith-camel': 'camel', 'spad-s7': 'spad7'}


def stem(name):
    return STEM.get(name, name)


def add_figure(text, crew):
    """Returns the conversion script with the figure added to every ac2obj.py command."""
    extra = ''.join(' --add %s@%s' % (shlex.quote(FIGURE), ','.join('%g' % c for c in at)) for at in crew)
    extra += ' --drop ' + shlex.quote(DROP)
    lines, found = text.split('\n'), 0
    for i, line in enumerate(lines):
        if 'ac2obj.py' in line and not line.lstrip().startswith('#'):
            if not line.endswith(' \\'):
                sys.exit('an ac2obj.py command that does not continue on the next line: ' + line)
            lines[i] = line[:-2] + extra + ' \\'
            found += 1
    if found != 1:
        sys.exit('%d ac2obj.py commands, not 1' % found)
    return '\n'.join(lines)


def convert(name, work):
    """Converts the aircraft with the figure in WORK/<name>/out and returns that directory."""
    where = '%s/%s' % (work, name)
    out = where + '/out'
    shutil.rmtree(where, ignore_errors=True)
    os.makedirs(where)
    crew = CREW[name]
    if name == 'fokker-dr1':
        script = where + '/convert.sh'
        if not os.path.exists(DR1):
            sys.exit('%s: its conversion, %s, is not there: SOURCES/restore lived only in a session\'s scratch folder' % (name, DR1))
        open(script, 'w').write(localise(add_figure(open(DR1).read(), crew), name))
        cmd = ['bash', script, out]
    else:
        wrapper_path = '%s/%s/convert.sh' % (GLASS, stem(name))
        if not os.path.exists(wrapper_path):
            sys.exit('%s: %s is not there; set ACES_SOURCES to the aces-sources folder' % (name, wrapper_path))
        wrapper = localise(open(wrapper_path).read(), name)
        orig = '%s/%s/convert-orig.sh' % (GLASS, stem(name))
        if os.path.exists(orig):
            script = where + '/convert-orig.sh'
            open(script, 'w').write(localise(add_figure(open(orig).read(), crew), name))
            call = [l for l in wrapper.split('\n') if 'convert-orig.sh' in l]
            if len(call) != 1:
                sys.exit('%s: no single call of convert-orig.sh' % name)
            call = call[0].replace(orig, script).replace('"$OUT"', shlex.quote(out))
            cmd = ['bash', '-c', 'set -euo pipefail; ' + call]
        else:                                                           # caproni-ca3 and gotha-g5
            script = where + '/convert.sh'
            text = re.sub(r'^OUT=.*$', 'OUT=' + shlex.quote(out), add_figure(wrapper, crew), flags=re.M)
            open(script, 'w').write(text)
            cmd = ['bash', script]
    log = open(where + '/convert.log', 'w')
    subprocess.run(cmd, check=True, stdout=log, stderr=subprocess.STDOUT)
    return out


def read_obj(path):
    v, vt, vn, groups, mat = [], [], [], {}, None
    for line in open(path):
        k, _, rest = line.rstrip('\n').partition(' ')
        if k == 'v': v.append(rest)
        elif k == 'vt': vt.append(rest)
        elif k == 'vn': vn.append(rest)
        elif k == 'usemtl': mat = rest; groups.setdefault(mat, [])
        elif k == 'f': groups[mat].append([tuple(int(i) - 1 for i in c.split('/')) for c in rest.split()])
    return v, vt, vn, groups


def triangle_keys(obj, skip=(), delta=(0, 0, 0)):
    v, vt, vn, groups = obj
    keys = set()
    for mat, faces in groups.items():
        if mat in skip:
            continue
        for f in faces:
            keys.add(tuple(sorted(tuple(round(float(x) - delta[i], 2) for i, x in enumerate(v[c[0]].split())) for c in f)))
    return keys


def bounds(positions):
    """The bounds of the positions, each a tuple of numbers or an OBJ's text of them, axis by axis."""
    pts = [tuple(float(x) for x in p.split()) if isinstance(p, str) else p for p in positions]
    return [(min(p[k] for p in pts), max(p[k] for p in pts)) for k in range(3)]


def middle(positions):
    """The middle of the positions' bounds."""
    return tuple((lo + hi) / 2 for lo, hi in bounds(positions))


def shipped_objs(name):
    """Returns the aircraft's shipped OBJs, every one in its directory but its propellers'. Its
    airframe has had parts lifted out into OBJs of their own (control surfaces, wheels, wings and
    tail), so the conversion is compared with all of them together."""
    where = '%s/%s' % (AIRCRAFT, name)
    paths = sorted(p for p in glob.glob(where + '/*.obj') if not os.path.basename(p).startswith('propeller'))
    if not paths:
        sys.exit('%s: no shipped OBJs' % name)
    return [read_obj(p) for p in paths]


def shift(obj, shipped):
    """Returns how far the conversion's airframe lies from the shipped one, along each axis. A
    conversion is centred on its whole aircraft's bounds, which the shipped OBJs', made in an earlier
    run, differ from by a few millimetres, so the figure moves by the same to land in the shipped one.
    The airframe's own bounds are used: the figure is not in them. shipped is the list of the
    shipped OBJs, read by read_obj."""
    v, vt, vn, groups = obj
    used = {c[0] for m, faces in groups.items() if not m.endswith('/' + MATERIAL) for f in faces for c in f}
    a = bounds([v[i] for i in sorted(used)])
    b = bounds([p for o in shipped for p in o[0]])
    lo = [a[k][0] - b[k][0] for k in range(3)]
    hi = [a[k][1] - b[k][1] for k in range(3)]
    if any(abs(lo[k] - hi[k]) > 0.002 or abs(lo[k]) > 0.02 for k in range(3)):
        sys.exit('the conversion is not the shipped airframe moved: its bounds differ by %s at the low end, %s at the high' % (lo, hi))
    return [(lo[k] + hi[k]) / 2 for k in range(3)]


def extract(name, out, delta):
    """The figures' faces out of the conversion, moved by delta: their positions, in the OBJ's axes,
    their texture coordinates and normals, as the conversion wrote them, and their triangles, each
    corner (v, vt, vn), indexes of those in the order of their first use, as pilot.obj was written; and
    the figures' material. The figures are written one after another, so each is a block of the
    positions."""
    v, vt, vn, groups = read_obj('%s/%s.obj' % (out, stem(name)))
    mats = [m for m in groups if m.endswith('/' + MATERIAL)]
    if len(mats) != 1:
        sys.exit('%s: the figure is in %d materials, not 1: %s' % (name, len(mats), mats))
    faces = groups[mats[0]]
    if any(len(f) != 3 or len(f[0]) != 3 for f in faces):
        sys.exit('%s: a face that is not a v/vt/vn triangle' % name)
    maps, lists, src = ({}, {}, {}), ([], [], []), (v, vt, vn)
    out_faces = []
    for f in faces:
        corner = []
        for c in f:
            idx = []
            for k in range(3):
                if c[k] not in maps[k]:
                    maps[k][c[k]] = len(lists[k])
                    if k:
                        lists[k].append(src[k][c[k]])
                    else:
                        lists[k].append(tuple(round(float(x) - delta[i], 5) + 0.0 for i, x in enumerate(src[0][c[0]].split())))
                idx.append(maps[k][c[k]])
            corner.append(tuple(idx))
        out_faces.append(corner)
    return lists[0], lists[1], lists[2], out_faces, mats[0]


def figures(name, positions, faces, seats):
    """The positions of each of the aircraft's figures, in CREW's order: each a block of them."""
    if len(positions) % seats:
        sys.exit('%s: %d vertices are not %d figures' % (name, len(positions), seats))
    block = len(positions) // seats
    for f in faces:
        if len({c[0] // block for c in f}) != 1:
            sys.exit('%s: a face spans two figures' % name)
    return [positions[i * block:(i + 1) * block] for i in range(seats)]


def eye_origin(name):
    """The eye of the aircraft's model.cfg, in the game's axes: x forward, y left, z up."""
    text = open('%s/%s/model.cfg' % (AIRCRAFT, name)).read()
    for block in re.findall(r'\{([^}]*)\}', text):
        if re.search(r'"type"\s+"eye"', block):
            return [float(c) for c in re.search(r'"origin"\s+"([^"]+)"', block).group(1).split()]
    sys.exit('%s: model.cfg has no eye' % name)


def game(p):
    """A point in an OBJ's axes (x forward, y up, z left) in the game's (x forward, y left, z up)."""
    return (p[0], p[2], p[1])


def model_positions(directory=PLAYER):
    """The positions of the pilot model, the union of its parts, in the OBJ's axes."""
    out = []
    for part, mesh in PARTS:
        path = '%s/%s.obj' % (directory, part)
        if not os.path.exists(path):
            sys.exit('%s is not there: write the pilot model first, with --model' % path)
        out += [tuple(float(x) for x in p.split()) for p in read_obj(path)[0]]
    return out


def seat_of(figure, model_middle):
    """The seat of a figure, the pilot model moved, in the game's axes: where the model's origin lands,
    to a hundredth of a millimetre, and a value nearer nought than that, nought."""
    m = middle(figure)
    seat = game(tuple(m[k] - model_middle[k] for k in range(3)))
    return [0.0 if abs(c) < 2e-5 else round(c, 5) + 0.0 for c in seat]


def ordered_seats(name, blocks, model_middle):
    """The seats of the aircraft's figures, the pilot's first, the figure whose middle is nearest the
    eye, and then the rest in CREW's order."""
    eye = eye_origin(name)

    def distance(i):
        mid = game(tuple(sum(p[k] for p in blocks[i]) / len(blocks[i]) for k in range(3)))
        return (mid[0] - eye[0]) ** 2 + (mid[1] - eye[1]) ** 2

    pilot = min(range(len(blocks)), key=distance)
    order = [pilot] + [i for i in range(len(blocks)) if i != pilot]
    return [seat_of(blocks[i], model_middle) for i in order]


def figure_points(path=FIGURE):
    """The positions of FIGURE's kept objects, as an OBJ of it writes them: AC3D's (x aft, y up, z
    toward the left wing), each placed by its loc and its parents', as v -x y z."""
    lines = open(path, encoding='latin-1').read().split('\n')
    drop = re.compile(DROP.replace('^ww1_pilot_old(#[0-9]+)?/', '^'))
    points, i = [], 0

    def obj(base):
        nonlocal i
        i += 1
        name, loc, verts, kids = '', (0.0, 0.0, 0.0), [], 0
        while True:
            line = lines[i]
            i += 1
            if line.startswith('name'):
                name = line.split('"')[1]
            elif line.startswith('loc'):
                loc = tuple(float(x) for x in line.split()[1:])
            elif line.startswith('rot'):
                sys.exit('%s: a rotated object, which no figure has' % path)
            elif line.startswith('numvert'):
                n = int(line.split()[1])
                verts = [tuple(float(x) for x in lines[i + k].split()) for k in range(n)]
                i += n
            elif line.startswith('numsurf'):
                for _ in range(int(line.split()[1])):
                    while not lines[i].startswith('refs'):
                        i += 1
                    i += 1 + int(lines[i].split()[1])
            elif line.startswith('kids'):
                kids = int(line.split()[1])
                break
        here = tuple(base[k] + loc[k] for k in range(3))
        if not drop.match(name):
            points.extend((-(p[0] + here[0]), p[1] + here[1], p[2] + here[2]) for p in verts)
        for _ in range(kids):
            obj(here)

    while not lines[i].startswith('OBJECT'):
        i += 1
    obj((0.0, 0.0, 0.0))
    return points


def write_model(positions, vt, vn, faces, seat, directory=PLAYER):
    """Writes the figure, moved by -seat (in the OBJ's axes) so that its seat is the origin, as the
    pilot model's parts, split by height at NECK and WAIST, each triangle by its centroid. Returns how
    many triangles each part has."""
    canon = [tuple(round(p[k] - seat[k], 5) + 0.0 for k in range(3)) for p in positions]
    inside = {'head': lambda y: y >= NECK, 'upper': lambda y: WAIST <= y < NECK, 'lower': lambda y: y < WAIST}
    os.makedirs(directory, exist_ok=True)
    counts = {}
    for part, mesh in PARTS:
        chosen = [f for f in faces if inside[part](sum(canon[c[0]][1] for c in f) / 3)]
        maps, lists, lines = ({}, {}, {}), ([], [], []), []
        for f in chosen:
            corner = []
            for c in f:
                idx = []
                for k, src in enumerate((canon, vt, vn)):
                    if c[k] not in maps[k]:
                        maps[k][c[k]] = len(lists[k])
                        lists[k].append('%.5f %.5f %.5f' % src[c[k]] if k == 0 else src[c[k]])
                    idx.append(maps[k][c[k]] + 1)
                corner.append('%d/%d/%d' % tuple(idx))
            lines.append('f ' + ' '.join(corner))
        text = ['# the ww1_pilot_old figure\'s %s, its seat at the origin, by scripts/aces/pilots.py' % part] + \
               ['v ' + x for x in lists[0]] + ['vt ' + x for x in lists[1]] + ['vn ' + x for x in lists[2]] + \
               ['usemtl ' + mesh] + lines
        open('%s/%s.obj' % (directory, part), 'w').write('\n'.join(text) + '\n')
        counts[part] = len(chosen)
    if sum(counts.values()) != len(faces):
        sys.exit('the parts hold %d triangles of the figure\'s %d' % (sum(counts.values()), len(faces)))
    return counts


def write_skin(directory=PLAYER):
    """Writes default.skin, which dresses each of the model's meshes in SKIN."""
    open(directory + '/default.skin', 'w').write(''.join('%s,%s\n' % (mesh, SKIN) for part, mesh in PARTS))


def figure_seat(figure, path=FIGURE):
    """Where the figure's own origin, its seat, lies, in the OBJ's axes: the middle of its bounds less
    the middle of the bounds of FIGURE's kept objects, of which it must be a copy, moved."""
    a, b = bounds(figure_points(path)), bounds(figure)
    if any(abs((b[k][1] - b[k][0]) - (a[k][1] - a[k][0])) > 2e-5 for k in range(3)):
        sys.exit('the figure is not %s moved: their bounds differ in size' % path)
    return tuple((b[k][0] + b[k][1]) / 2 - (a[k][0] + a[k][1]) / 2 for k in range(3))


def model(work):
    """Writes the pilot model from the reference aircraft's conversion: its figure, its seat the origin."""
    out = convert(REFERENCE, work)
    positions, vt, vn, faces, mat = extract(REFERENCE, out, (0.0, 0.0, 0.0))
    (figure,) = figures(REFERENCE, positions, faces, 1)
    seat = figure_seat(figure)
    counts = write_model(positions, vt, vn, faces, seat)
    write_skin()
    print('players/pilot: the figure of %s, its seat at %s in the conversion; %s triangles' % (
        REFERENCE, ['%.5f' % c for c in game(seat)], counts))
    if not any(os.path.exists('%s/default%s' % (PLAYER, e)) for e in ('.png', '.jpg')):
        shutil.copy('%s/%s.png' % (out, MATERIAL), PLAYER + '/default.png')
        text = open('%s/%s.mat' % (out, MATERIAL)).read().replace(mat, SKIN)
        open(PLAYER + '/default.mat', 'w').write(text)
        print('players/pilot: default.png and default.mat written; run acmaterials.py on players/pilot')


def main():
    if len(sys.argv) < 2:
        sys.exit(__doc__)
    if sys.argv[1] == '--model':
        if len(sys.argv) != 3:
            sys.exit(__doc__)
        model(sys.argv[2])
        return
    work, names = sys.argv[1], sys.argv[2:] or sorted(CREW)
    model_middle = middle(model_positions())
    for name in names:
        if name not in CREW:
            sys.exit('%s: CREW does not seat it' % name)
        out = convert(name, work)
        obj = read_obj('%s/%s.obj' % (out, stem(name)))
        shipped = shipped_objs(name)
        delta = shift(obj, shipped)
        positions, vt, vn, faces, mat = extract(name, out, delta)
        seats = ordered_seats(name, figures(name, positions, faces, len(CREW[name])), model_middle)
        acjson.write_seats(acjson.aircraft_json('%s/%s' % (AIRCRAFT, name)), seats)
        shipped = set().union(*(triangle_keys(o) for o in shipped))
        rest = triangle_keys(obj, skip=(mat,), delta=delta)
        print('%-11s shifted %s; %d seats, %5d figure triangles; the rest vs shipped: %d / %d triangles match, %d only here, %d only shipped' % (
            name, ['%.4f' % d for d in delta], len(seats), len(faces), len(rest & shipped), len(shipped), len(rest - shipped), len(shipped - rest)))


if __name__ == '__main__':
    main()
