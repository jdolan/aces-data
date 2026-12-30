"""
Seats the crew of aces' aircraft: writes the "seats" of each aircraft's aircraft.json, where the client
game seats the pilot model, target/aces/players/pilot, in the aircraft's own coordinates (x toward the
nose, y toward the left wing, z up, in metres): the pilot's seat first, from which the aircraft is flown
and its cockpit is seen, which the client game leaves out of the cockpit view, and then its observers'
and gunners', whom the pilot sees from the cockpit.

The figure that seats them is the seated pilot of FlightGear's ww1_pilot_old, without its control stick (manche) and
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

Each figure is ww1_pilot_old moved, neither turned nor scaled, and its seat is where that figure's
origin lands: the middle of the figure's bounds less FIGURE_MIDDLE, the middle of ww1_pilot_old's own
bounds about its seat, in the game's axes (an OBJ's v X Z Y), to a hundredth of a millimetre. The
figures are written seat by seat, each a block of the conversion's vertices. The pilot's is the figure
whose middle is nearest model.cfg's eye; the rest follow in CREW's order. Only the numbers of each
seat's "origin" are rewritten (acjson.py's set_seats), so that the comments that name who sits where
stay, and an aircraft.json must already have as many seats as CREW gives it.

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

The pilot model. Until 2026-12-22 the pilot model, players/pilot, was ww1_pilot_old itself, its seat
at its origin, which this script wrote with --model, from spad-s7's conversion, remapping the faces
that its author's projection from in front had stretched. It is now JohnyxTR's figure, which
pilot_figure.py writes, posed so that its eyes are where ww1_pilot_old's were, so that every seat
holds for it. FIGURE_MIDDLE is ww1_pilot_old's model as --model wrote it, so the seats this script
finds are as they were; the code that wrote that model, and its remapping, are in the history.

Usage: python3 scripts/aces/pilots.py WORK [name ...]
  WORK  a scratch folder for the conversions
Each aircraft named (every one in CREW by default) is converted again, with the figure, and its seats
written into its aircraft.json.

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
spec = importlib.util.spec_from_file_location('acjson', os.path.join(HERE, '..', '..', 'tools', 'aircraftfu', 'convert', 'acjson.py'))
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
FIGURE = SOURCES + '/aircraft/fg/Aircraft/SPAD-VII/Models/Pilot/ww1_pilot_old.ac'
DROP = r'^ww1_pilot_old(#[0-9]+)?/(manche|lunettesTr)$'
MATERIAL = 'ww1_pilot_old'

# The middle of ww1_pilot_old's bounds about its seat, in the OBJ's axes, as --model wrote it: the union of
# its head, upper and lower body, (-0.42476, 0.66298), (-0.04229, 0.91355) and (-0.23402, 0.27885).
FIGURE_MIDDLE = (0.11911, 0.43563, 0.022415)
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
    'albatros-d1': [(1.022, 0.0, -0.032)],                  # albatros-di-model.xml's offsets of its pilot
    'albatros-c3': [(0.62, 0.0, 0.162), (1.437, 0.0, 0.158)],   # albatros-ciii-model.xml's offsets of its pilot.xml and observer.xml
    'albatros-d3': [(1.0, 0.0, -0.03)],                     # Albatros-DIII-model.xml's offsets of its pilot.xml
    'raf-be12': [(1.092, 0.0, -0.106)],                     # raf-be-12.xml's offsets of its pilot.xml
    'bristol-scout': [(0.783, 0.0, -0.137)],                # BristolScoutD.xml's offsets of its Pilot/pilot.xml
}

# Where each aircraft's conversion lives. 'wrapper' names the script that runs it with its
# arguments; 'script' the script that holds the ac2obj.py command, when that is another.
GLASS = SOURCES + '/glass'
# Where a conversion written since the scripts moved into this checkout lives, as
# CONVERSIONS/<aircraft>/convert.sh, taking OUT as its argument: it is run from there, with the figure.
CONVERSIONS = HERE + '/aircraft'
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
    if os.path.exists('%s/%s/convert.sh' % (CONVERSIONS, name)):         # an aircraft converted since 2026-12-18
        script = where + '/convert.sh'
        text = open('%s/%s/convert.sh' % (CONVERSIONS, name)).read()
        text = re.sub(r'^HERE=.*$', 'HERE=' + shlex.quote(CONVERSIONS), add_figure(text, crew), flags=re.M)
        open(script, 'w').write(text)
        cmd = ['bash', script, out]
    elif name == 'fokker-dr1':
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


def seat_of(figure, model_middle):
    """The seat of a figure, ww1_pilot_old moved, in the game's axes: where its origin lands,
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


def main():
    if len(sys.argv) < 2:
        sys.exit(__doc__)
    work, names = sys.argv[1], sys.argv[2:] or sorted(CREW)
    model_middle = FIGURE_MIDDLE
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
