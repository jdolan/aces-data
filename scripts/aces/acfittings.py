#!/usr/bin/env python3
"""
Fits out a cockpit that its model left with little but clock faces, from the X-Plane Sopwith Triplane's: its dials
and magneto switches on the firewall, its fuel sight glass, and its stick, rudder bar, throttle quadrant and
trimming wheel (Jay, 26 December). The aircraft's own dials go, with what else it names.

That cockpit is src/aces/aircraft/sopwith-triplane/cockpit.obj, in that model's own place and size, and its
materials are the Triplane's still (models/aircraft/common/sopwith-board.mat and the rest): the Triplane that
ships is another model, fitted out from it as the others are (aircraft/sopwith-triplane/cockpit.py).

    acfittings.py AIRCRAFT

Run it after an aircraft's other steps and before acocclusion.py, with Python's -I; needs numpy and scipy. Run it
again and nothing moves.
"""
import os, sys
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from rewood import MODELS, ROOT, pieces, read_obj
from acborrow import parse, worn
from accommon import SHARED
import aclewis

DONOR = 'sopwith-triplane'
COCKPIT = os.path.join(ROOT, 'src', 'aces', 'aircraft', DONOR, 'cockpit.obj')
# what is taken, in that cockpit's OBJ axes (nose, up, left): its materials, and the box that holds each whole piece
GROUPS = {
    # the panel as one: its board, on whose picture the dials and placards are painted, and all that stands on it
    'panel':   (('board', 'gauges', 'dash', 'cockpit', 'sight', 'sightglass_glass', 'pump'), (1.33, 0.10, -0.37),
                (1.45, 0.36, 0.28)),
    'throttle': (('cockpit',), (1.14, 0.02, 0.20), (1.35, 0.19, 0.28)),
    'trim':    (('cockpit',), (1.19, 0.02, -0.34), (1.36, 0.20, -0.28)),
    'stick':   (('cockpit',), (0.95, -0.20, -0.12), (1.20, 0.23, 0.05)),
    'rudder':  (('cockpit',), (1.38, -0.30, -0.22), (1.65, -0.14, 0.22)),
}
# the Triplane's panel stands at this station, which lands on the aircraft's firewall
PANEL = 1.40

# Each aircraft: what goes of its own, by material and box (None: all of it); where each group's middle goes, in its
# own axes, but that what stands on the panel is placed by its station from the firewall (nose None); each group's
# size beside the Triplane's; and the floor that the stick reaches down to.
FITTINGS = {
    # its firewall is the board that it has, which leans: the panel stands just aft of the board's top
    'sopwith-dolphin': dict(
        remove=(('dials', None),
                ('gunsteel', ((1.85, 0.86, -0.04), (2.18, 1.0, 0.04))),           # the dummy Aldis sight and its post
                ('gunsteel', ((1.57, -0.29, -0.04), (1.68, 0.31, 0.04)))),        # its own stick
        firewall=1.810, scale=0.66,
        at={'panel': (None, 0.51, 0.0), 'throttle': (1.72, 0.48, 0.30),
            'trim': (1.68, 0.46, -0.315), 'stick': (1.62, 0.12, 0.0), 'rudder': (1.80, -0.19, 0.0)},
        floor=-0.27),
    'sopwith-pup': dict(
        remove=(('dials', None),),
        firewall=1.168, scale=0.65,
        at={'panel': (None, 0.445, 0.0), 'throttle': (1.02, 0.38, 0.262),
            'trim': (1.00, 0.36, -0.268), 'stick': (1.03, 0.24, 0.0), 'rudder': (1.38, 0.07, 0.0)},
        floor=-0.05),
    # the 1½ Strutter's board is a plain plywood sheet with its three dials 6 cm behind it; its own stick and rudder
    # bar stay (skip), and the panel, throttle and trimming wheel are the Triplane's
    'sopwith-strutter': dict(
        remove=(('dials', None),),
        firewall=2.455, scale=0.65, skip=('stick', 'rudder'),
        at={'panel': (None, 0.32, 0.0), 'throttle': (2.41, 0.29, 0.26), 'trim': (2.39, 0.27, -0.268)},
        floor=-0.30),
    # the Pup's fuselage, and its cockpit, a little lower in the model; its own stick and rudder bar go, the bar from
    # ahead of the cockpit's front wall, where it could not be seen, and the Triplane's stand on its floor
    'sopwith-triplane': dict(
        remove=(('dials', None),
                ('fittings', ((1.17, 0.14, -0.18), (1.22, 0.32, 0.18))),          # the board that they stood on
                ('enamel', ((1.10, -0.42, -0.04), (1.19, 0.11, 0.04))),           # its own stick and grip
                ('enamel', ((1.54, -0.42, -0.23), (1.61, -0.36, 0.23)))),         # its own rudder bar
        firewall=1.174, scale=0.65,
        at={'panel': (None, 0.23, 0.0), 'throttle': (1.026, 0.165, 0.262),
            'trim': (1.006, 0.145, -0.268), 'stick': (1.036, -0.10, 0.0), 'rudder': (1.235, -0.268, 0.0)},
        floor=-0.300),
}
INTERNAL = ('board', 'cockpit', 'dash', 'gauges', 'pump', 'sight', 'sightglass_glass')


def placed(cfg, group, taken, at):
    """Where a group of the Triplane's goes in an aircraft: its vertexes, the lowest corner of its bounds, the middle
    that it is placed by, its size beside the Triplane's, and where that middle goes."""
    ids = sorted({c[0] for _, f in taken for c in f})
    low, high = at[ids].min(0), at[ids].max(0)
    middle = (low + high) / 2
    # the panel is placed by its board's middle, not by what overhangs it
    board = sorted({c[0] for m, f in taken if m.endswith('/board') for c in f})
    if board:
        middle = (at[board].min(0) + at[board].max(0)) / 2
    x, up, left = cfg['at'][group]
    scale = cfg['scale'] if x is None else 0.95
    if x is None:
        x = cfg['firewall'] + (middle[0] - PANEL) * scale
    return ids, low, middle, scale, np.array((x, up, left))


def fit(name):
    cfg = FITTINGS[name]
    folder = os.path.join(MODELS, 'aircraft', name)
    path = os.path.join(folder, name + '.obj')
    body, rest = read_obj(path)
    if any(line == 'usemtl ' + worn(DONOR, 'gauges') for line in body + rest):
        print('%s: the Triplane\'s fittings are there' % name)
        return

    # what goes of its own
    gone = set()
    at_ = np.array([[float(a) for a in s.split()[1:4]] for s in body + rest if s.startswith('v ')])
    for material, box in cfg['remove']:
        mine, current = [], None
        for i, s in enumerate(body + rest):
            if s.startswith('usemtl '):
                current = s.split()[1]
            elif s.startswith('f ') and current.split('/')[-1] == material:
                mine.append((i, s.split()[1:]))
        for part in pieces([f for _, f in mine], at_):
            q = at_[sorted({int(c.split('/')[0]) - 1 for k in part for c in mine[k][1]})]
            if box is None or (np.all(q >= box[0]) and np.all(q <= box[1])):
                gone.update(mine[k][0] for k in part)

    def without(lines, offset):
        out = [s for i, s in enumerate(lines) if i + offset not in gone]
        switches = [i for i, s in enumerate(out) if s.startswith('usemtl ')] + [len(out)]
        empty = {i for i, after in zip(switches, switches[1:]) if not any(s.startswith('f ') for s in out[i:after])}
        return [s for i, s in enumerate(out) if i not in empty]

    out, tail = without(body, 0), without(rest, len(body))

    # the Triplane's
    v, vt, vn, faces = parse(COCKPIT)
    at = np.array([p[:3] for p in v])
    lines = {'v': [], 'vt': [], 'vn': []}
    new = {}
    for group, (materials, lo, hi) in GROUPS.items():
        if group in cfg.get('skip', ()):
            continue
        picked = [(m, f) for m, its in faces.items() for f in its if m.split('/')[-1] in materials]
        taken = []
        for part in pieces([['%d' % (c[0] + 1) for c in f] for _, f in picked], at):
            q = at[sorted({c[0] for k in part for c in picked[k][1]})]
            if np.all(q >= lo) and np.all(q <= hi):
                taken += [picked[k] for k in part]
        if not taken:
            raise SystemExit('the Triplane has no %s' % group)
        ids, low, middle, scale, to = placed(cfg, group, taken, at)
        stretched = {}
        if group == 'stick':
            for i in ids:
                p = (at[i] - middle) * scale + to
                if at[i][1] < low[1] + 0.035:
                    p[1] = cfg['floor'] + (at[i][1] - low[1])
                stretched[i] = p
        index = {'v': {}, 'vt': {}, 'vn': {}}

        def point(kind, i):
            if i not in index[kind]:
                if kind == 'v':
                    p = stretched.get(i, (at[i] - middle) * scale + to)
                    lines[kind].append('v %.5f %.5f %.5f' % tuple(p))
                elif kind == 'vt':
                    lines[kind].append('vt %.6f %.6f' % tuple(vt[i]))
                else:
                    lines[kind].append('vn %.5f %.5f %.5f' % tuple(vn[i]))
                index[kind][i] = len(lines[kind])
            return index[kind][i]

        for m, f in taken:
            new.setdefault(SHARED.get(m, m), []).append('f ' + ' '.join(
                '%d/%d/%d' % (point('v', c[0]), point('vt', c[1]), point('vn', c[2])) for c in f))
        print('%s: %s, %d faces' % (name, group, len(taken)))

    aclewis.write(path, out, tail, lines, new)

    config = os.path.join(folder, 'model.cfg')
    with open(config) as f:
        text = f.read()
    if '"internal"' not in text:
        with open(config, 'w') as f:
            f.write(text.rstrip('\n') + '\n{\n"type" "internal"\n'
                    + ''.join('"face" "%s"\n' % m for m in (SHARED.get(n, n) for n in INTERNAL)) + '}\n')

    docs = os.path.join(MODELS, '..', 'docs', 'models-%s.txt' % name)
    with open(docs) as f:
        text = f.read()
    if 'acfittings.py' not in text:
        with open(docs, 'w') as f:
            f.write(text.rstrip('\n') + "\n\nThe instruments and controls are not this model's own: they are the "
                    "X-Plane Sopwith Triplane's (models-%s.txt), set in this\ncockpit by scripts/aces/acfittings.py. "
                    "They draw their textures in the Triplane's directory and are under their terms.\n" % DONOR)
    print('%s: %d faces of its own out' % (name, len(gone)))


if __name__ == '__main__':
    fit(sys.argv[1])
