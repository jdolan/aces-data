#!/usr/bin/env python3
"""
The D.H.2's instrument board: a bulkhead of dark varnished wood across the nacelle under the nose deck's aft
lip, ahead of the pilot's knees, with his three instruments on it, where the model had two small slabs
standing in the air at either side of the gun, one dial of them facing across the cockpit.

    board.py

The wall is cut to the nacelle's own section, read from the cockpit's faces where they cross its station,
stops above the pilot's shins, and is notched about the Lewis gun, which lies in the deck's trough. The
airspeed indicator and the altimeter stand left of the gun and the rev counter right of it, as a D.H.2's
did: the model's own three (`asi`, `alt`, `rpm`, and their glasses), each turned about the vertical to face
straight aft and brought to 12.5 cm across. They keep their materials, which model.cfg lists as internal. The
slabs go; the shelf of `panel` under the gun, which is ahead of the wall, stays.

The approach is caudron-g3/bulkhead.py's, which hulls a section and so cannot leave the gun its notch, and
copies another aircraft's dials where these are the D.H.2's own.

Run with Python's -I; needs numpy, scipy and Pillow. Run it again and nothing moves: an OBJ that has a
bulkhead is left alone, and the material's files are written only if they differ.
"""
import io, os, sys
import numpy as np
from PIL import Image
from scipy.spatial import ConvexHull

HERE = os.path.dirname(os.path.abspath(__file__))
MODELS = os.path.normpath(os.path.join(HERE, '..', '..', '..', '..', 'target', 'aces', 'models'))
NAME = 'airco-dh2'
FOLDER = os.path.join(MODELS, 'aircraft', NAME)
PREFIX = 'aircraft/%s/' % NAME
WOOD = PREFIX + 'bulkhead'

X = 3.17                    # the wall's aft side: just ahead of the cockpit's rim, which ends at 3.16
THICK = 0.012
FOOT = 0.10                 # its lower edge; the floor is at -0.19
NOTCH = (0.085, 0.285)      # the gun's: its half width, and its floor
PROUD = 0.006               # how far a dial's face stands aft of the wall
ACROSS = 0.125              # a dial's width, metres
SLABS = X + THICK          # the old slabs, and the shelf where it crosses the wall: the panel's faces that begin aft of this
COLUMNS = 48
# each dial's place: toward the left wing, and up
# set about the gun's notch (0.085 either way) and the wall (0.3 across at this height, a dial 0.125 wide): the
# rev counter and the airspeed indicator level either side, the altimeter between them, lower
DIALS = {'rpm': (-0.2, 0.25), 'asi': (0.2, 0.25), 'alt': (0.0, 0.16)}

# the wood: a square of the shared pine, 80 cm of it, stained and varnished dark
TILE = 0.8
STAIN = (0.36, 0.30, 0.27)
MAT = """{
	diffusemap aircraft/airco-dh2/bulkhead
	roughness 1
	specularity 3
	normalmap aircraft/airco-dh2/bulkhead_norm
	specularmap aircraft/airco-dh2/bulkhead_spec
}
"""


def put(path, data):
    """Writes a file if it differs; whether it did."""
    if os.path.exists(path) and open(path, 'rb').read() == data:
        return False
    with open(path, 'wb') as f:
        f.write(data)
    return True


def material():
    """The bulkhead's maps and its .mat; the names of those written."""
    wrote = []
    if not os.path.exists(os.path.join(FOLDER, 'bulkhead.jpg')):
        pine = Image.open(os.path.join(MODELS, 'aircraft', 'common', 'pine.jpg')).convert('RGB').crop((0, 0, 1024, 1024))
        dark = np.asarray(pine, float) * STAIN
        Image.fromarray(dark.clip(0, 255).astype(np.uint8)).save(os.path.join(FOLDER, 'bulkhead.jpg'), quality=92)
        wrote.append('bulkhead.jpg')
    if not os.path.exists(os.path.join(FOLDER, 'bulkhead_norm.jpg')):
        Image.open(os.path.join(MODELS, 'aircraft', 'common', 'pine_norm.jpg')).convert('RGB').crop((0, 0, 1024, 1024)).save(
            os.path.join(FOLDER, 'bulkhead_norm.jpg'), quality=92)
        wrote.append('bulkhead_norm.jpg')
    if not os.path.exists(os.path.join(FOLDER, 'bulkhead_spec.png')):
        Image.open(os.path.join(MODELS, 'aircraft', 'common', 'pine_spec.png')).crop((0, 0, 1024, 1024)).save(
            os.path.join(FOLDER, 'bulkhead_spec.png'))
        wrote.append('bulkhead_spec.png')
    if put(os.path.join(FOLDER, 'bulkhead.mat'), MAT.encode()):
        wrote.append('bulkhead.mat')
    return wrote


def section(v, faces, x):
    """The hull of where faces cross a station, as (across, up) corners."""
    points = []
    for face in faces:
        p = v[[c[0] for c in face]]
        for a, b in zip(p, np.roll(p, -1, axis=0)):
            if (a[0] - x) * (b[0] - x) < 0:
                points.append((a + (b - a) * (x - a[0]) / (b[0] - a[0]))[[2, 1]])
    points = np.array(points)
    return points[ConvexHull(points).vertices]


def span(shape, z):
    """A hull's lowest and highest points at `z` across."""
    ups = []
    for a, b in zip(shape, np.roll(shape, -1, axis=0)):
        if (a[0] - z) * (b[0] - z) <= 0 and a[0] != b[0]:
            ups.append(a[1] + (b[1] - a[1]) * (z - a[0]) / (b[0] - a[0]))
    return min(ups), max(ups)


def facing(tri, normal):
    """A triangle wound as the model's are (bulkhead.py's rule)."""
    p = np.array([c[0] for c in tri])
    return tri if np.cross(p[1] - p[0], p[2] - p[0]) @ np.array(normal) > 0 else tri[::-1]


def wall(shape):
    """The wall's corners (position, texture coordinate, normal, grey) by triangle: columns across the
    section, each from the foot to the skin, or to the notch's floor under the gun."""
    half = np.abs(shape[:, 0]).max() - 1e-4
    zs = sorted(set(np.linspace(-half, half, COLUMNS + 1)) | {-NOTCH[0], NOTCH[0]})
    edge = []
    for z in zs:
        low, high = span(shape, z)
        low = max(low, FOOT)
        edge.append((z, low, max(high, low)))

    def top(z, high, side):
        """The wall's top at a column's edge: the notch's floor inside it."""
        inside = abs(z) < NOTCH[0] - 1e-9 or (abs(z) < NOTCH[0] + 1e-9 and side * z < 0)
        return min(high, NOTCH[1]) if inside else high

    out = []
    for (z0, l0, h0), (z1, l1, h1) in zip(edge, edge[1:]):
        h0, h1 = top(z0, h0, 1), top(z1, h1, -1)
        for at, normal, grey in ((X, (-1, 0, 0), 0.8), (X + THICK, (1, 0, 0), 0.5)):
            c = [((at, up, z), ((z + 0.4) / TILE, (up + 0.2) / TILE), normal, grey)
                 for z, up in ((z0, l0), (z1, l1), (z1, h1), (z0, h0))]
            out.append(facing(c[:3], normal))
            out.append(facing([c[0], c[2], c[3]], normal))
        # the lower edge
        c = [((at, up, z), ((z + 0.4) / TILE, (at - X + 0.05) / TILE), (0, -1, 0), 0.45)
             for at, z, up in ((X, z0, l0), (X, z1, l1), (X + THICK, z1, l1), (X + THICK, z0, l0))]
        out.append(facing(c[:3], (0, -1, 0)))
        out.append(facing([c[0], c[2], c[3]], (0, -1, 0)))
    return out


def pieces(faces):
    """Faces' indices grouped by the vertices they share."""
    owner, groups = {}, []
    for i, face in enumerate(faces):
        found = sorted({owner[c[0]] for c in face if c[0] in owner})
        if found:
            g = found[0]
            for other in found[1:]:
                groups[g] += groups[other]
                for j in groups[other]:
                    for c in faces[j]:
                        owner[c[0]] = g
                groups[other] = []
        else:
            g = len(groups)
            groups.append([])
        groups[g].append(i)
        for c in face:
            owner[c[0]] = g
    return [g for g in groups if g]


def main():
    wrote = material()
    path = os.path.join(FOLDER, NAME + '.obj')
    lines = open(path).read().rstrip('\n').split('\n')
    if 'usemtl ' + WOOD in lines:
        print('%s: has its board%s' % (NAME, wrote and '; wrote ' + ', '.join(wrote) or ''))
        return

    at = {'v': [], 'vt': [], 'vn': []}          # each kind's line numbers
    faces, where, material_of = {}, {}, None    # corners by material, and each face's line
    for i, s in enumerate(lines):
        kind = s.split(' ', 1)[0]
        if kind in at:
            at[kind].append(i)
        elif kind == 'usemtl':
            material_of = s.split()[1]
        elif kind == 'f':
            faces.setdefault(material_of, []).append([[int(a) - 1 for a in c.split('/')] for c in s.split()[1:]])
            where.setdefault(material_of, []).append(i)
    v = np.array([[float(a) for a in lines[i].split()[1:4]] for i in at['v']])
    vt = np.array([[float(a) for a in lines[i].split()[1:3]] for i in at['vt']])
    vn = np.array([[float(a) for a in lines[i].split()[1:4]] for i in at['vn']])

    fresh, seen = {'v': [], 'vt': [], 'vn': []}, {'v': {}, 'vt': {}, 'vn': {}}

    def index(kind, text):
        if text not in seen[kind]:
            fresh[kind].append(text)
            seen[kind][text] = len(at[kind]) + len(fresh[kind])
        return seen[kind][text]

    # the dials: each turned to face aft, scaled and moved, its glass with it
    glass = faces.get(PREFIX + 'glass_ffffff', [])
    panes = pieces(glass)
    moved, turned = {}, {}                       # vertices' new places; faces' lines rewritten
    for name, (across, up) in DIALS.items():
        its = faces[PREFIX + name]
        front, weight, middle = np.zeros(3), 0.0, np.zeros(3)
        for face in its:
            p, uv = v[[c[0] for c in face]], vt[[c[1] for c in face]].mean(0) % 1
            if uv[0] > 0.5 and uv[1] > 0.5:     # the dial's face is the sheet's upper right quarter
                n = np.cross(p[1] - p[0], p[2] - p[0]) / 2
                area = np.linalg.norm(n)
                front, weight, middle = front + n, weight + area, middle + p.mean(0) * area
        middle = middle / weight
        used = sorted({c[0] for face in its for c in face})
        # which way it faces: the side of it that the cockpit's middle is on, along its face's normal
        n = front * (1, 0, 1)
        n = n / np.linalg.norm(n)
        depth = (v[used] - middle) @ n
        if abs(depth.min()) < abs(depth.max()):   # the body is behind the face: the normal points into it
            n = -n
        turn = np.array([[-n[0], 0, -n[2]], [0, 1, 0], [n[2], 0, -n[0]]])      # takes n to straight aft
        size = ACROSS / np.ptp(v[used][:, 1])
        to = np.array([X - PROUD, up, across])
        pane = min(panes, key=lambda g: np.linalg.norm(
            v[[c[0] for j in g for c in glass[j]]].mean(0) - middle)) if panes else []
        group = [(PREFIX + name, j) for j in range(len(its))] + [(PREFIX + 'glass_ffffff', j) for j in pane]
        for mat, j in group:
            corners = []
            for c in faces[mat][j]:
                moved[c[0]] = (v[c[0]] - middle) * size @ turn.T + to
                normal = vn[c[2]] @ turn.T
                corners.append('%d/%d/%d' % (c[0] + 1, c[1] + 1, index(
                    'vn', 'vn %.5f %.5f %.5f' % tuple(normal / max(np.linalg.norm(normal), 1e-9)))))
            turned[where[mat][j]] = 'f ' + ' '.join(corners)
    for mat, its in faces.items():
        if mat.split('/')[-1] not in DIALS and mat != PREFIX + 'glass_ffffff':
            if any(c[0] in moved for face in its for c in face):
                sys.exit('board: a dial shares a vertex with %s' % mat)
    for i, p in moved.items():
        grey = lines[at['v'][i]].split()[4:]
        lines[at['v'][i]] = ' '.join(['v'] + ['%.5f' % a for a in p] + grey)
    for i, s in turned.items():
        lines[i] = s

    # the slabs go
    panel = PREFIX + 'panel'
    drop = {where[panel][j] for j, face in enumerate(faces.get(panel, []))
            if v[[c[0] for c in face], 0].min() < SLABS}
    if drop and len(drop) == len(faces[panel]):
        sys.exit('board: the whole panel is aft of %g' % SLABS)

    # the wall
    shape = section(v, faces[PREFIX + 'interior'], X + THICK / 2)
    new = []
    for tri in wall(shape):
        new.append('f ' + ' '.join('%d/%d/%d' % (
            index('v', 'v %.5f %.5f %.5f' % tuple(p) + (' %g' % grey) * 3),
            index('vt', 'vt %.6f %.6f' % tuple(uv)),
            index('vn', 'vn %.5f %.5f %.5f' % tuple(n))) for p, uv, n, grey in tri))

    out = [s for i, s in enumerate(lines) if i not in drop]
    out += fresh['v'] + fresh['vt'] + fresh['vn'] + ['usemtl ' + WOOD] + new
    with open(path, 'w') as f:
        f.write('\n'.join(out) + '\n')
    print('%s: a bulkhead at x %g, %.0f cm across and up to %.2f, of %d faces; %s moved to it; %d faces of the '
          'slabs dropped%s' % (NAME, X, 200 * np.abs(shape[:, 0]).max(), shape[:, 1].max(), len(new),
                               ', '.join(DIALS), len(drop), wrote and '; wrote ' + ', '.join(wrote) or ''))


if __name__ == '__main__':
    main()
