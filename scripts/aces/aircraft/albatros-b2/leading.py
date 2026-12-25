#!/usr/bin/env python3
"""
Gives the Albatros B.II's wings' leading edges room on the sheet. The conversion lays the roll of each leading edge,
some 5 cm of cloth, on two or three rows of texels at the edge of the wing's part, so every thread of the weave there
is drawn out into a bar ten times its length: a ragged dark band along the edge, from ahead and from below.

The faces of the roll (those that look ahead and have far too few texels for their size) are drawn out across the
sheet's bare ground beside the part, by GAIN but no further than REACH texels: crosses.py paints that ground plain
cloth. The corners where the roll joins the wing stay where they are.

    leading.py [-n]

-n reports and changes nothing. Run it with Python's -I, after finishes.py; needs numpy. Run again it changes nothing.
"""
import glob, os, sys
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path[:0] = [os.path.dirname(os.path.dirname(HERE))]
import rewood

FOLDER = os.path.normpath(os.path.join(HERE, '..', '..', '..', '..', 'target', 'aces', 'models', 'aircraft', 'albatros-b2'))
SKIN = 'aircraft/albatros-b2/texture'
SIZE = 4096
TIGHT = 2.0         # a face is the roll's when it has this many times fewer texels to the metre round the section than the wing has
REACH = 30          # texels of bare ground that the roll may take
APART = 0.01        # rolls further apart than this on the sheet are different wings'


def main():
    dry = sys.argv[1:] == ['-n']
    for path in sorted(glob.glob(os.path.join(FOLDER, '*.obj'))):
        body, rest = rewood.read_obj(path)
        v = np.array([[float(a) for a in l.split()[1:4]] for l in body if l.startswith('v ')])
        vt = np.array([[float(a) for a in l.split()[1:3]] for l in body if l.startswith('vt ')])
        if not len(vt):
            continue
        faces, material = [], None
        for k, line in enumerate(body):
            if line.startswith('usemtl '):
                material = line.split()[1]
            elif line.startswith('f ') and material == SKIN:
                c = [a.split('/') for a in line.split()[1:]]
                q, t = v[[int(a[0]) - 1 for a in c]], vt[[int(a[1]) - 1 for a in c]]
                n = np.cross(q[1] - q[0], q[2] - q[0])
                area = np.linalg.norm(n) / 2
                chord = np.hypot(np.ptp(q[:, 0]), np.ptp(q[:, 1]))      # its length round the wing's section
                if area > 1e-7 and chord > 1e-4:
                    faces.append((k, c, q, t, n[0] / (2 * area), np.ptp(t[:, 1]) * SIZE / chord))
        if not faces:
            continue
        usual = np.median([f[5] for f in faces])
        roll = [f for f in faces if f[4] > 0.3 and f[5] < usual / TIGHT and np.ptp(f[3][:, 1]) < np.ptp(f[3][:, 0])
                and abs(f[2][:, 2]).min() > 0.4]
        if not roll:
            continue
        # each wing's roll apart: by where it lies up the sheet
        roll.sort(key=lambda f: f[3][:, 1].mean())
        groups = [[roll[0]]]
        for f in roll[1:]:
            if f[3][:, 1].mean() - groups[-1][-1][3][:, 1].mean() < APART:
                groups[-1].append(f)
            else:
                groups.append([f])
        fresh, lines = [], dict()
        for g in groups:
            if len(g) < 8:          # a stray face, not a roll
                continue
            vs = np.concatenate([f[3][:, 1] for f in g])
            base, extent = vs.min(), np.ptp(vs)
            gain = min(usual / max(np.median([f[5] for f in g]), 1.0), REACH / SIZE / max(extent, 1e-9))
            print('%s: a roll of %d faces at v %.4f..%.4f, drawn out %.1f times' % (os.path.basename(path), len(g), base, base + extent, gain))
            if gain < 1.5:
                continue
            for k, c, q, t, _, _ in g:
                for a, one in zip(c, t):
                    fresh.append('vt %.5f %.5f' % (one[0], base + (one[1] - base) * gain))
                    a[1] = str(len(vt) + len(fresh))
                lines[k] = 'f ' + ' '.join('/'.join(a) for a in c)
        if dry or not lines:
            continue
        # the faces keep their place in the file; their texture coordinates are new ones, after the old
        rewood.write_obj(path, [lines.get(i, l) for i, l in enumerate(body)], rest, len(vt), fresh, {})


if __name__ == '__main__':
    main()
