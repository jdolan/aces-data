#!/usr/bin/env python3
"""
Sets instruments of one aircraft on another's panel: copies each, with the glass over it, turned to face the
pilot, into the other's airframe, where they draw the donor's textures. Rewrites the shipped OBJ in place.

    acborrow.py AIRCRAFT

Run with Python's -I; needs numpy. Run it again and nothing moves: an instrument already there is left.
An instrument borrowed for an aircraft's own cockpit wants its material in the aircraft's model.cfg, as
internal.
"""
import collections, os, sys
import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from rewood import MODELS, read_obj, write_obj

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
    borrow(sys.argv[1])
