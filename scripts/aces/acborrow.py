#!/usr/bin/env python3
"""
Sets what one aircraft has and another lacks into the other's airframe, drawing the donor's textures, and
rewrites the shipped OBJ in place:

- instruments, each with the glass over it, turned to face the pilot, on the other's panel;
- the Albatros D.III's Spandau, its slotted jacket and breech, in place of an aircraft's own flat or bare one,
  at each of that aircraft's muzzles.

    acborrow.py AIRCRAFT

Run with Python's -I; needs numpy and scipy. Run it again and nothing moves: what is already there is left.
An instrument borrowed for an aircraft's own cockpit wants its material in the aircraft's model.cfg, as
internal.
"""
import collections, json, os, sys
import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from rewood import MODELS, pieces, read_obj, write_obj
import acjson

# Each aircraft's borrowings: the donor, its instrument's material, where its dial's middle goes, in the OBJ's
# axes (nose, up, left), and its size beside the donor's.
BORROWED = {
    # The Fokker E.III's airspeed dial and tachometer, German as the D.VIII's, on the board that its converter
    # hangs under the decking.
    'fokker-d8': [
        dict(donor='fokker-e3', material='asi', at=(1.183, 0.428, -0.065), scale=0.8),
        dict(donor='fokker-e3', material='tach', at=(1.183, 0.428, 0.065), scale=0.8),
    ],
    # The Caudron G.3's airspeed dial and tachometer, French as the SPAD's own, at the ends of its board.
    'spad-s7': [
        dict(donor='caudron-g3', material='asi', at=(1.605, 0.545, -0.236), scale=0.82),
        dict(donor='caudron-g3', material='tach', at=(1.605, 0.542, 0.250), scale=0.82),
    ],
}


# The donor's gun: its materials, the muzzle of its starboard gun, in the OBJ's axes (nose, up, left), and the
# box about that muzzle which holds it and nothing else, metres aft, to either side, and above and below.
SPANDAU = dict(donor='albatros-d3', materials=('spandau', 'gunbarrelholes'), muzzle=(2.64, 0.76, -0.14),
               box=(1.25, 0.10, 0.12))

# Each aircraft that takes it, and the materials its own guns are drawn with: a piece of these that lies wholly
# about one of its muzzles is its gun, and goes.
REARMED = {
    'fokker-d8': ('gun',),
    'fokker-dr1': ('dirtmap', 'dirtmap_0f131d', 'dirtmap_1a1a1a', 'dirtmap_262e2b', 'dirtmap_808080',
                   'dirtmap_888888', 'leather'),
    'fokker-e3': ('texture',),
    'rumpler-c4': ('gun',),
    'siemens-schuckert-d4': ('spandau',),
}


def muzzles(name):
    """The aircraft's Spandaus' muzzles, in the OBJ's axes."""
    table = acjson.load(os.path.join(MODELS, 'aircraft', name, 'aircraft.json'))[0]
    return [np.array((float(x), float(up), float(left))) for x, left, up in (g['muzzle'] for g in table['guns'] if g['gun'] == 'spandau')]


def within(corners, muzzle, box):
    """Whether corners (n, 3) all lie in the box about a muzzle."""
    aft, side, height = box
    d = corners - muzzle
    return (d[:, 0].min() > -aft and d[:, 0].max() < 0.07 and np.abs(d[:, 2]).max() < side
            and np.abs(d[:, 1]).max() < height)


def rearm(name):
    path = os.path.join(MODELS, 'aircraft', name, name + '.obj')
    donor = SPANDAU['donor']
    materials = ['aircraft/%s/%s' % (donor, m) for m in SPANDAU['materials']]
    if any(line == 'usemtl ' + materials[0] + '\n' for line in open(path)):
        print('%s: the Spandaus are there' % name)
        return

    # the donor's gun
    v, vt, vn, faces = parse(os.path.join(MODELS, 'aircraft', donor, donor + '.obj'))
    at = np.array([p[:3] for p in v])
    from_ = np.array(SPANDAU['muzzle'])
    gun = {m: [f for f in faces[m] if within(at[[c[0] for c in f]], from_, SPANDAU['box'])] for m in materials}

    # its own guns' faces
    body, rest = read_obj(path)
    own = np.array([[float(a) for a in s.split()[1:4]] for s in body if s.startswith('v ')])
    mine, material = [], None
    for i, s in enumerate(body):
        if s.startswith('usemtl '):
            material = s.split()[1]
        elif s.startswith('f ') and material.split('/')[-1] in REARMED[name]:
            mine.append((i, s.split()[1:]))
    gone = set()
    for part in pieces([f for _, f in mine], own):
        corners = own[[int(c.split('/')[0]) - 1 for k in part for c in mine[k][1]]]
        if any(within(corners, m, (1.5, 0.11, 0.16)) for m in muzzles(name)):
            gone.update(mine[k][0] for k in part)

    counts = {k: sum(1 for l in body if l.startswith(k + ' ')) for k in ('v', 'vt', 'vn')}
    lines, new = {'v': [], 'vt': [], 'vn': []}, {}
    for muzzle in muzzles(name):
        index = {'v': {}, 'vt': {}, 'vn': {}}

        def point(kind, i):
            """The new index of the donor's v, vt or vn i, moved to this muzzle, counted from 1."""
            if i not in index[kind]:
                if kind == 'v':
                    lines[kind].append('v %.5f %.5f %.5f' % tuple(at[i] - from_ + muzzle)
                                       + ''.join(' %g' % g for g in v[i][3:]))
                elif kind == 'vt':
                    lines[kind].append('vt %.6f %.6f' % tuple(vt[i]))
                else:
                    lines[kind].append('vn %.5f %.5f %.5f' % tuple(vn[i]))
                index[kind][i] = counts[kind] + len(lines[kind])
            return index[kind][i]

        for m, its in gun.items():
            for face in its:
                new.setdefault(m, []).append('f ' + ' '.join(
                    '%d/%d/%d' % (point('v', k[0]), point('vt', k[1]), point('vn', k[2])) for k in face))

    out = [s for i, s in enumerate(body) if i not in gone]
    # a material with no faces left to it is switched to no more
    switches = [i for i, s in enumerate(out) if s.startswith('usemtl ')] + [len(out)]
    empty = {i for i, after in zip(switches, switches[1:]) if not any(s.startswith('f ') for s in out[i:after])}
    out = [s for i, s in enumerate(out) if i not in empty]
    for kind in ('v', 'vn'):
        last = max(i for i, l in enumerate(out) if l.startswith(kind + ' ')) + 1
        out[last:last] = lines[kind]
    write_obj(path, out, rest, counts['vt'], lines['vt'], new)
    discard(name)
    print('%s: %d faces of its own guns for %d Spandaus of %d faces each' % (
        name, len(gone), len(muzzles(name)), sum(len(f) for f in gun.values())))


def discard(name):
    """Removes the textures of the aircraft's own guns that no face or material wears now."""
    folder = os.path.join(MODELS, 'aircraft', name)
    for m in REARMED[name]:
        material = 'aircraft/%s/%s' % (name, m)
        worn = any(line.rstrip('\n') == 'usemtl ' + material
                   for f in os.listdir(folder) if f.endswith('.obj') for line in open(os.path.join(folder, f)))
        named = any(material in open(os.path.join(folder, f)).read().split()
                    for f in os.listdir(folder) if f.endswith(('.mat', '.skin')) and f != m + '.mat')
        if worn or named:
            continue
        for tail in ('.jpg', '.png', '.mat', '_norm.jpg', '_spec.png', '_spec.jpg'):
            path = os.path.join(folder, m + tail)
            if os.path.exists(path):
                os.remove(path)
                print('  removed %s' % (m + tail))


def parse(path):
    """An OBJ's vertex, texture coordinate and normal lines, and each material's faces."""
    v, vt, vn, faces, material = [], [], [], collections.defaultdict(list), None
    for line in open(path):
        s = line.split()
        if not s:
            continue
        if s[0] == 'v':
            v.append([float(a) for a in s[1:]])
        elif s[0] == 'vt':
            vt.append([float(a) for a in s[1:3]])
        elif s[0] == 'vn':
            vn.append([float(a) for a in s[1:4]])
        elif s[0] == 'usemtl':
            material = s[1]
        elif s[0] == 'f':
            faces[material].append([[int(k) - 1 for k in c.split('/')] for c in s[1:]])
    return v, vt, vn, faces


def dial(faces, v):
    """The way an instrument faces, the normal that most of its area has, and the middle of those faces."""
    total, middles = collections.Counter(), collections.defaultdict(list)
    for face in faces:
        p = np.array([v[c[0]][:3] for c in face])
        n = np.cross(p[1] - p[0], p[2] - p[0])
        area = np.linalg.norm(n)
        if area > 1e-12:
            key = tuple(np.round(n / area, 1))
            total[key] += area
            middles[key].append(p.mean(0))
    key = total.most_common(1)[0][0]
    p = np.array(middles[key])
    return np.array(key) / np.linalg.norm(key), (p.min(0) + p.max(0)) / 2


def borrow(name):
    path = os.path.join(MODELS, 'aircraft', name, name + '.obj')
    for one in BORROWED[name]:
        donor, material = one['donor'], 'aircraft/%s/%s' % (one['donor'], one['material'])
        if any(line == 'usemtl ' + material + '\n' for line in open(path)):
            print('%s: %s is there' % (name, material))
            continue
        v, vt, vn, faces = parse(os.path.join(MODELS, 'aircraft', donor, donor + '.obj'))
        mine = faces[material]
        corners = np.array([v[c[0]][:3] for f in mine for c in f])
        lo, hi = corners.min(0) - 0.02, corners.max(0) + 0.02
        glass = [f for f in faces['aircraft/%s/glass_ffffff' % donor]
                 if np.all(np.mean([v[c[0]][:3] for c in f], 0) >= lo) and np.all(np.mean([v[c[0]][:3] for c in f], 0) <= hi)]
        out, middle = dial(mine, v)
        # turned about the vertical until it faces aft, at the pilot
        turn = np.arctan2(0.0, -1.0) - np.arctan2(out[2], out[0])
        c, s = np.cos(turn), np.sin(turn)
        R = np.array([[c, 0, -s], [0, 1, 0], [s, 0, c]])
        at = np.array(one['at'])

        body, rest = read_obj(path)
        counts = {k: sum(1 for l in body if l.startswith(k + ' ')) for k in ('v', 'vt', 'vn')}
        lines = {'v': [], 'vt': [], 'vn': []}
        index = {'v': {}, 'vt': {}, 'vn': {}}

        def point(kind, i):
            """The new index of the donor's v, vt or vn i, turned and placed, counted from 1."""
            if i not in index[kind]:
                if kind == 'v':
                    p = R @ (np.array(v[i][:3]) - middle) * one['scale'] + at
                    lines[kind].append('v %.5f %.5f %.5f' % tuple(p) + ''.join(' %g' % g for g in v[i][3:]))
                elif kind == 'vt':
                    lines[kind].append('vt %.6f %.6f' % tuple(vt[i]))
                else:
                    lines[kind].append('vn %.5f %.5f %.5f' % tuple(R @ np.array(vn[i])))
                index[kind][i] = counts[kind] + len(lines[kind])
            return index[kind][i]

        new = {}
        for m, its in ((material, mine), ('aircraft/%s/glass_ffffff' % donor, glass)):
            for face in its:
                new.setdefault(m, []).append('f ' + ' '.join(
                    '%d/%d/%d' % (point('v', k[0]), point('vt', k[1]), point('vn', k[2])) for k in face))
        for kind in ('v', 'vn'):
            last = max(i for i, l in enumerate(body) if l.startswith(kind + ' ')) + 1
            body[last:last] = lines[kind]
        write_obj(path, body, rest, counts['vt'], lines['vt'], new)
        print('%s: %d faces of %s and %d of its glass, turned %.0f degrees' % (
            name, len(mine), material, len(glass), np.degrees(turn)))


if __name__ == '__main__':
    if sys.argv[1] in BORROWED:
        borrow(sys.argv[1])
    if sys.argv[1] in REARMED:
        rearm(sys.argv[1])
