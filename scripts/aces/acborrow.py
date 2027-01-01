#!/usr/bin/env python3
"""
Sets what one aircraft has and another lacks into the other's airframe, drawing the donor's textures, and
rewrites the shipped OBJ in place:

- instruments, each with the glass over it, turned to face the pilot, on the other's panel;
- the Albatros D.III's Spandau, its slotted jacket and breech, in place of an aircraft's own flat or bare one,
  at each of that aircraft's muzzles;
- the Sopwith Camel's Vickers, likewise, turned as each muzzle points. (Every Lewis is aclewis.py's.)

    acborrow.py AIRCRAFT

Run with Python's -I; needs numpy and scipy. Run it again and nothing moves: what is already there is left.
An instrument borrowed for an aircraft's own cockpit wants its material in the aircraft's model.cfg, as
internal.
"""
import collections, json, os, sys
import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from accommon import SHARED
from rewood import MODELS, pieces, read_obj, write_obj
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..', 'tools', 'aircraftfu', 'convert'))
import acjson

def worn(donor, material):
    """The name that a donor's material goes by: the shared one's, if it is shared (accommon.py)."""
    name = 'aircraft/%s/%s' % (donor, material)
    return SHARED.get(name, name)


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


# The Vickers that replaces an aircraft's own (Jay, 25 December): the donor's gun, its materials, its
# muzzle in the OBJ's axes, and the box about that muzzle which holds it: metres aft, to either side, above and below.
# A material that is the donor's own is named by its file; a shared one in full, and never first. The Camel's cockpit
# instruments sit under its gun: `floor` leaves every piece that lies wholly below it. Its feed block's brass is near
# white, so it wears the S.E.5a's copy of that sheet, which that aircraft's parts.py tones to brass (`wear`).
GUNS = {
    'vickers': dict(donor='sopwith-camel', materials=('steelwork', 'rivet_888888', 'brushed_brass2', 'brushed_alloy',
                                                      'bolt-m8', 'bolt-m8_888888', 'palette', 'aircraft/common/gunsteel',
                                                      'aircraft/common/spruce'),
                    muzzle=(2.629, 0.618, 0.141), box=(1.2, 0.09, 0.19), floor=-0.08,
                    wear={'aircraft/sopwith-camel/brushed_brass2': 'aircraft/common/brushed_brass2'}),
}

# Each aircraft that takes them, and for each kind the materials its own guns are drawn with and the box about each of
# its muzzles (aircraft.json's) in which a whole piece of them is its gun. `through`: only a piece that the barrel's
# line passes through, which leaves a mounting's arms beside it.
REGUNNED = {
    'sopwith-snipe': dict(vickers=dict(materials=('vickers',), box=(1.4, 0.1, 0.15))),
    'sopwith-dolphin': dict(vickers=dict(materials=('gunsteel',), box=(1.4, 0.07, 0.14))),
    'sopwith-pup': dict(vickers=dict(materials=('gunsteel', 'jacket'), box=(1.45, 0.09, 0.14))),
    'sopwith-triplane': dict(vickers=dict(materials=('gunsteel',), box=(1.30, 0.13, 0.16))),
    # the Strutter's is of 'steel', from its windscreen's frame (2.57) to its muzzle (3.66); the frame and the sight's post stand
    # outside the box
    'sopwith-strutter': dict(vickers=dict(materials=('steel',), box=(1.25, 0.095, 0.11))),
}
# an upright post among a gun's pieces is its sight, which stays, raised by what the new gun stands above the old
SIGHT_UP = {'sopwith-pup': 0.05}


def aimed(name, kind):
    """The muzzles of an aircraft's guns of a kind, and the turn that points a level gun as each one does: in the
    OBJ's axes."""
    table = acjson.load(os.path.join(MODELS, 'aircraft', name, 'aircraft.json'))[0]
    out = []
    for g in table['guns']:
        if g['gun'] == kind:
            x, left, up = (float(a) for a in g['muzzle'])
            d = g.get('direction', (1, 0, 0))
            e = np.arctan2(float(d[2]), float(d[0]))
            c, s = np.cos(e), np.sin(e)
            out.append((np.array((x, up, left)), np.array(((c, -s, 0), (s, c, 0), (0, 0, 1)))))
    return out


# whose gun each is, and what it draws, for the credits of the aircraft that takes it
CREDITS = {
    'vickers': ('Models/vickersMG-ver6.ac', "the Sopwith Camel's", "of its Sopwith Camel (models-sopwith-camel.txt)",
                "the Camel's textures, and the S.E.5a's copy of its brass,"),
}


def credit(name, kind):
    """Says in an aircraft's credits whose guns of a kind it wears, if they do not say: a conversion writes them anew."""
    path = os.path.join(MODELS, '..', 'docs', 'models-%s.txt' % name)
    model, whose, of, draws = CREDITS[kind]
    donor = GUNS[kind]['donor']
    with open(path) as f:
        text = f.read()
    if model in text:
        return
    one = len(aimed(name, kind)) == 1
    what = {'vickers': ('The Vickers', 'The two Vickers')}[kind]
    said = ('%s %s not this model\'s own: %s %s, FlightGear\'s %s\n'
            '%s, set at this aircraft\'s %s by scripts/aces/acborrow.py. %s\n'
            '%s and %s under its licence, models-%s.license.txt.\n') % (
        what[not one], 'is' if one else 'are', 'it is' if one else 'they are', whose, model, of,
        'muzzle' if one else 'muzzles', 'It draws' if one else 'They draw', draws, 'is' if one else 'are', donor)
    with open(path, 'w') as f:
        f.write(text.rstrip('\n') + '\n\n' + said)
    print('%s: the %s credited' % (name, kind))


def regun(name, kind):
    """Takes an aircraft's own guns of a kind out of its airframe, and sets the donor's at each muzzle."""
    credit(name, kind)
    path = os.path.join(MODELS, 'aircraft', name, name + '.obj')
    gun, own = GUNS[kind], REGUNNED[name][kind]
    donor = gun['donor']
    wanted = [m if '/' in m else worn(donor, m) for m in gun['materials']]
    body, rest = read_obj(path)
    if 'usemtl ' + wanted[0] in body + rest:
        print('%s: the %s are there' % (name, kind))
        return

    v, vt, vn, faces = parse(os.path.join(MODELS, 'aircraft', donor, donor + '.obj'))
    at = np.array([p[:3] for p in v])
    from_ = np.array(gun['muzzle'])
    picked = [f for m in wanted for f in faces[m]]
    theirs = {m: [] for m in wanted}
    corners = lambda f: at[[c[0] for c in f]]
    keys = [['%d' % (c[0] + 1) for c in f] for f in picked]
    for part in pieces(keys, at):
        q = np.concatenate([corners(picked[k]) for k in part])
        if within(q, from_, gun['box']) and q[:, 1].max() - from_[1] > gun.get('floor', -np.inf):
            for k in part:
                theirs[next(m for m in wanted if picked[k] in faces[m])].append(picked[k])

    mine_at = np.array([[float(a) for a in s.split()[1:4]] for s in body if s.startswith('v ')])
    mine, material = [], None
    for i, s in enumerate(body):
        if s.startswith('usemtl '):
            material = s.split()[1]
        elif s.startswith('f ') and material.split('/')[-1] in own['materials']:
            mine.append((i, s.split()[1:]))
    gone, raised = set(), set()
    side, height = own['box'][1], own['box'][2]
    for part in pieces([f for _, f in mine], mine_at):
        ids = sorted({int(c.split('/')[0]) - 1 for k in part for c in mine[k][1]})
        spread = np.ptp(mine_at[ids], axis=0)
        for muzzle, turn in aimed(name, kind):
            local = (mine_at[ids] - muzzle) @ turn
            if (local[:, 0].min() > -own['box'][0] and local[:, 0].max() < 0.1 and np.abs(local[:, 2]).max() < side
                    and np.abs(local[:, 1]).max() < height
                    and (not own.get('through') or (local[:, 2].min() < 0.005 and local[:, 2].max() > -0.005))):
                if name in SIGHT_UP and spread[0] < 0.02 and spread[1] > 0.1:
                    raised.update(ids)
                else:
                    gone.update(mine[k][0] for k in part)
                break

    counts = {k: sum(1 for l in body if l.startswith(k + ' ')) for k in ('v', 'vt', 'vn')}
    lines, new = {'v': [], 'vt': [], 'vn': []}, {}
    for muzzle, turn in aimed(name, kind):
        index = {'v': {}, 'vt': {}, 'vn': {}}

        def point(kind_, i):
            """The new index of the donor's v, vt or vn i, set at this muzzle and turned as it points, from 1."""
            if i not in index[kind_]:
                if kind_ == 'v':
                    lines[kind_].append('v %.5f %.5f %.5f' % tuple(turn @ (at[i] - from_) + muzzle)
                                        + ''.join(' %g' % g for g in v[i][3:]))
                elif kind_ == 'vt':
                    lines[kind_].append('vt %.6f %.6f' % tuple(vt[i]))
                else:
                    lines[kind_].append('vn %.5f %.5f %.5f' % tuple(turn @ np.array(vn[i])))
                index[kind_][i] = counts[kind_] + len(lines[kind_])
            return index[kind_][i]

        for m, its in theirs.items():
            for face in its:
                new.setdefault(gun.get('wear', {}).get(m, m), []).append('f ' + ' '.join(
                    '%d/%d/%d' % (point('v', k[0]), point('vt', k[1]), point('vn', k[2])) for k in face))

    index, out = 0, []
    for i, s in enumerate(body):
        if s.startswith('v '):
            if index in raised:
                w = s.split()
                w[2] = '%.5f' % (float(w[2]) + SIGHT_UP[name])
                s = ' '.join(w)
            index += 1
        if i not in gone:
            out.append(s)
    # a material with no faces left to it is switched to no more
    switches = [i for i, s in enumerate(out) if s.startswith('usemtl ')] + [len(out)]
    empty = {i for i, after in zip(switches, switches[1:]) if not any(s.startswith('f ') for s in out[i:after])}
    out = [s for i, s in enumerate(out) if i not in empty]
    for k in ('v', 'vn'):
        last = max(i for i, l in enumerate(out) if l.startswith(k + ' ')) + 1
        out[last:last] = lines[k]
    write_obj(path, out, rest, counts['vt'], lines['vt'], new)
    discard(name, own['materials'])
    print('%s: %d faces of its own %s for %d of %d faces each%s' % (
        name, len(gone), kind, len(aimed(name, kind)), sum(len(f) for f in theirs.values()),
        ', its sight raised' if raised else ''))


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
    materials = [worn(donor, m) for m in SPANDAU['materials']]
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


# The Albatros D.III's instruments (the D.V is drawn on its model) for the German aircraft with plain clock faces: each
# is a piece of its one `instruments` sheet, chosen by the box (middle, half the size) that its faces' centres lie in, in
# the OBJ's axes (nose, up, left); it is turned about the vertical to face aft, set where `at` puts the middle of
# its box, and scaled. The aircraft's own `dials` leave its airframe and its distant versions.
ALBATROS = dict(donor='albatros-d3', material='instruments')
DIALS = {
    # the black airspeed dial, the clock and the cluster of five gauges, over the three of its board
    'aeg-g4': dict(own='dials', items=[
        dict(box=((1.454, 0.614, -0.224), (0.03, 0.04, 0.04)), at=(2.872, 0.292, -0.245), scale=1.0),
        dict(box=((1.434, 0.633, -0.004), (0.05, 0.06, 0.06)), at=(2.872, 0.297, -0.12), scale=0.84),
        dict(box=((1.362, 0.620, 0.229), (0.04, 0.065, 0.065)), at=(2.872, 0.292, 0.005), scale=0.62)]),
    'rumpler-c4': dict(own='dials', items=[
        dict(box=((1.454, 0.614, -0.224), (0.03, 0.04, 0.04)), at=(1.724, 0.483, -0.15), scale=1.05),
        dict(box=((1.434, 0.633, -0.004), (0.05, 0.06, 0.06)), at=(1.724, 0.483, 0.0), scale=0.8),
        dict(box=((1.362, 0.620, 0.229), (0.04, 0.065, 0.065)), at=(1.724, 0.483, 0.15), scale=0.62)]),
}


def dials(name):
    """Takes an aircraft's own dials out of its airframe and its distant versions, and sets the Albatros's
    instruments on its board."""
    folder = os.path.join(MODELS, 'aircraft', name)
    cfg = DIALS[name]
    donor, sheet = ALBATROS['donor'], worn(ALBATROS['donor'], ALBATROS['material'])
    own = 'aircraft/%s/%s' % (name, cfg['own'])
    path = os.path.join(folder, name + '.obj')
    if any(l.rstrip('\n') == 'usemtl ' + sheet for l in open(path)):
        print('%s: the Albatros instruments are there' % name)
        return
    v, vt, vn, faces = parse(os.path.join(MODELS, 'aircraft', donor, donor + '.obj'))
    mine = faces[sheet]
    centre = [np.mean([v[c[0]][:3] for c in f], 0) for f in mine]

    body, rest = read_obj(path)
    counts = {k: sum(1 for l in body if l.startswith(k + ' ')) for k in ('v', 'vt', 'vn')}
    lines = {'v': [], 'vt': [], 'vn': []}
    new = {}
    for item in cfg['items']:
        middle, half = np.array(item['box'][0]), np.array(item['box'][1])
        picked = [f for f, c in zip(mine, centre) if np.all(np.abs(c - middle) <= half)]
        out, _ = dial(picked, v)
        # turned so that its face looks straight aft: about the vertical to face aft, then about the cross axis
        # until it stands upright, as a flat board holds it
        turn = np.arctan2(0.0, -1.0) - np.arctan2(out[2], out[0])
        c, s = np.cos(turn), np.sin(turn)
        R = np.array([[c, 0, -s], [0, 1, 0], [s, 0, c]])
        tilt = R @ out
        lean = np.arctan2(tilt[1], -tilt[0])            # above the horizon, positive
        c, s = np.cos(lean), np.sin(lean)
        R = np.array([[c, -s, 0], [s, c, 0], [0, 0, 1]]) @ R
        index = {'v': {}, 'vt': {}, 'vn': {}}

        def point(kind, i):
            if i not in index[kind]:
                if kind == 'v':
                    p = R @ (np.array(v[i][:3]) - middle) * item['scale'] + np.array(item['at'])
                    lines[kind].append('v %.5f %.5f %.5f' % tuple(p) + ''.join(' %g' % g for g in v[i][3:]))
                elif kind == 'vt':
                    lines[kind].append('vt %.6f %.6f' % tuple(vt[i]))
                else:
                    lines[kind].append('vn %.5f %.5f %.5f' % tuple(R @ np.array(vn[i])))
                index[kind][i] = counts[kind] + len(lines[kind])
            return index[kind][i]

        for face in picked:
            new.setdefault(sheet, []).append('f ' + ' '.join(
                '%d/%d/%d' % (point('v', k[0]), point('vt', k[1]), point('vn', k[2])) for k in face))
        print('  %d faces at %s, turned %.0f degrees' % (len(picked), item['at'], np.degrees(turn)))

    for f in sorted(os.listdir(folder)):
        if not f.endswith('.obj') or f.split('-lod')[0].split('.')[0] != name:
            continue
        b, r = (body, rest) if f == name + '.obj' else read_obj(os.path.join(folder, f))
        material, out = None, []
        for s in b:
            if s.startswith('usemtl '):
                material = s.split()[1]
            if s.startswith('f ') and material == own:
                continue
            out.append(s)
        switches = [i for i, s in enumerate(out) if s.startswith('usemtl ')] + [len(out)]
        empty = {i for i, after in zip(switches, switches[1:]) if not any(s.startswith('f ') for s in out[i:after])}
        out = [s for i, s in enumerate(out) if i not in empty]
        if f == name + '.obj':
            for k in ('v', 'vn'):
                last = max(i for i, l in enumerate(out) if l.startswith(k + ' ')) + 1
                out[last:last] = lines[k]
            write_obj(os.path.join(folder, f), out, r, counts['vt'], lines['vt'], new)
        else:
            write_obj(os.path.join(folder, f), out, r, 0, [], {})
    discard(name, (cfg['own'],))
    print('%s: its own %s for the Albatros\'s instruments' % (name, cfg['own']))


# The Albatros D.III's control stick, its rudder bar and its compass, for the German aircraft with a broomstick: each
# part is the faces of a material of the donor whose centres lie in a box (low corner, high corner; the OBJ's axes: nose, up,
# left), moved without turning by `move`. `remove` is the aircraft's own stick: the pieces of a material whose bounding
# box's middle lies in a box and which are smaller than `under` along every axis, which go.
STICKS = {
    'rumpler-c4': dict(
        move=(0.05, -0.02, 0.0),
        remove=dict(material='wire', box=((1.40, -0.45, -0.10), (1.60, 0.40, 0.10)), under=0.7)),
    'aeg-g4': dict(
        move=(1.05, -0.33, -0.12),
        remove=dict(material='casting', box=((2.40, -0.50, -0.25), (2.60, 0.10, 0.0)), under=0.9)),
}
FITTINGS = (
    # the stick and its grips, the rudder bar and its heels (the floor rails beside them are left: their pictures are stretched)
    ('int-wood', (1.395, -0.36, -0.10), (1.475, 0.45, 0.10)),
    ('int-wood', (1.40, -0.31, -0.36), (1.46, -0.25, 0.36)),
    ('int-wood', (1.50, -0.34, -0.17), (1.605, -0.20, 0.17)),
)


def stick(name):
    """Takes an aircraft's own control stick out of its airframe, and sets the Albatros's, with its rudder bar, there."""
    cfg = STICKS[name]
    donor = 'albatros-d3'
    folder = os.path.join(MODELS, 'aircraft', name)
    path = os.path.join(folder, name + '.obj')
    sheet = worn(donor, 'int-wood')
    if any(l.rstrip('\n') == 'usemtl ' + sheet for l in open(path)):
        print('%s: the Albatros stick is there' % name)
        return
    v, vt, vn, faces = parse(os.path.join(MODELS, 'aircraft', donor, donor + '.obj'))
    at = np.array([p[:3] for p in v])
    chosen = {}
    for m, lo, hi in FITTINGS:
        for i, f in enumerate(faces[worn(donor, m)]):
            c = np.mean([at[k[0]] for k in f], 0)
            if np.all(c >= lo) and np.all(c <= hi):
                chosen[(m, i)] = f
    move = np.array(cfg['move'])

    body, rest = read_obj(path)
    counts = {k: sum(1 for l in body if l.startswith(k + ' ')) for k in ('v', 'vt', 'vn')}
    lines = {'v': [], 'vt': [], 'vn': []}
    index = {'v': {}, 'vt': {}, 'vn': {}}
    new = {}

    def point(kind, i):
        if i not in index[kind]:
            if kind == 'v':
                lines[kind].append('v %.5f %.5f %.5f' % tuple(np.array(v[i][:3]) + move) + ''.join(' %g' % g for g in v[i][3:]))
            elif kind == 'vt':
                lines[kind].append('vt %.6f %.6f' % tuple(vt[i]))
            else:
                lines[kind].append('vn %.5f %.5f %.5f' % tuple(vn[i]))
            index[kind][i] = counts[kind] + len(lines[kind])
        return index[kind][i]

    for (m, _), face in chosen.items():
        new.setdefault(worn(donor, m), []).append('f ' + ' '.join(
            '%d/%d/%d' % (point('v', k[0]), point('vt', k[1]), point('vn', k[2])) for k in face))

    # the aircraft's own stick
    rm = cfg['remove']
    own = np.array([[float(a) for a in s.split()[1:4]] for s in body if s.startswith('v ')])
    mine, material = [], None
    for i, s in enumerate(body):
        if s.startswith('usemtl '):
            material = s.split()[1]
        elif s.startswith('f ') and material.split('/')[-1] == rm['material']:
            mine.append((i, s.split()[1:]))
    gone = set()
    for part in pieces([f for _, f in mine], own):
        q = own[[int(c.split('/')[0]) - 1 for k in part for c in mine[k][1]]]
        mid, size = (q.min(0) + q.max(0)) / 2, q.max(0) - q.min(0)
        if np.all(mid >= rm['box'][0]) and np.all(mid <= rm['box'][1]) and size.max() < rm['under']:
            gone.update(mine[k][0] for k in part)
            print('  its own stick piece: %d faces at %s, size %s' % (len(part), np.round(mid, 2), np.round(size, 2)))
    out = [s for i, s in enumerate(body) if i not in gone]
    switches = [i for i, s in enumerate(out) if s.startswith('usemtl ')] + [len(out)]
    empty = {i for i, after in zip(switches, switches[1:]) if not any(s.startswith('f ') for s in out[i:after])}
    out = [s for i, s in enumerate(out) if i not in empty]
    for k in ('v', 'vn'):
        last = max(i for i, l in enumerate(out) if l.startswith(k + ' ')) + 1
        out[last:last] = lines[k]
    write_obj(path, out, rest, counts['vt'], lines['vt'], new)
    print('%s: %d faces of its own stick for the Albatros\'s %d' % (name, len(gone), len(chosen)))


def discard(name, materials=None):
    """Removes the textures of the aircraft's own guns that no face or material wears now."""
    folder = os.path.join(MODELS, 'aircraft', name)
    for m in materials or REARMED[name]:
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
        donor, material = one['donor'], worn(one['donor'], one['material'])
        if any(line == 'usemtl ' + material + '\n' for line in open(path)):
            print('%s: %s is there' % (name, material))
            continue
        v, vt, vn, faces = parse(os.path.join(MODELS, 'aircraft', donor, donor + '.obj'))
        mine = faces[material]
        corners = np.array([v[c[0]][:3] for f in mine for c in f])
        lo, hi = corners.min(0) - 0.02, corners.max(0) + 0.02
        glass = [f for f in faces[worn(donor, 'glass_ffffff')]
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
        for m, its in ((material, mine), (worn(donor, 'glass_ffffff'), glass)):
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
    if sys.argv[1] in DIALS:
        dials(sys.argv[1])
    if sys.argv[1] in STICKS:
        stick(sys.argv[1])
    for kind in REGUNNED.get(sys.argv[1], ()):
        regun(sys.argv[1], kind)
