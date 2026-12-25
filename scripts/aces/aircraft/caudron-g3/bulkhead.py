#!/usr/bin/env python3
"""
A wooden bulkhead between a Caudron's pilot and its observer, with an instrument board that the pilot can
read: the model has no wall between its two seats, only a decked arch over the pilot's legs, and the G.3's
dials stand on the observer's panel, behind the observer's back.

    bulkhead.py [caudron-g3 | caudron-g4]

The G.3's stands at the arch's forward mouth, on the aft rim of the observer's cockpit, and rises above the
deck as a low board: the pilot's eye, as Jay tuned it, is over the deck and ahead of the arch's aft mouth, so
a wall there is behind it, and one below the deck is hidden by the deck. The G.4's closes the upper part of
the arch's aft mouth, which faces its pilot. Either leaves the pilot's legs their way under it: a board 12 mm
thick of the shared pine (woods.py), cut to the arch's own outline, which is read from the cockpit's faces
where they cross the stations given. On it, in a row, are the G.3's own altimeter, tachometer and air speed
indicator: copies of the three on the observer's panel, each turned about the vertical to face straight aft,
and scaled to the board. They wear materials of their own names (`board_alt` and so on, which draw the same
textures), since the observer's are internal faces, drawn from the cockpit alone, and the bulkhead is seen
from outside. The G.4, which has no instruments at all, takes the G.3's.

The G.3's eye stood 26 cm ahead of its pilot's seat, over the arch and at the observer's back; every other
aircraft's is behind its seat's origin, at the pilot's head. It is moved there (Jay's word, 2026-12-24), where
the board is seen through the windscreen.

Run with Python's -I; needs numpy and scipy. Run it again and nothing moves: an OBJ that has a bulkhead is left
alone.
"""
import os, re, sys
import numpy as np
from scipy.spatial import ConvexHull

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.normpath(os.path.join(HERE, '..', '..')))
import rewood, woods

MODELS = rewood.MODELS
DIALS = 'caudron-g3'                # whose instruments they are
THICK = 0.012                       # the board, metres
PROUD = 0.006                       # how far a dial's face stands aft of it

# Each aircraft: the bulkhead's station and its lower edge; the stations at which the arch's outline is read;
# a panel that stands above the deck, as its half width, top and corner radius; the height of the dials' row,
# their size as a part of the G.3's own (13 cm across) and their places across it (toward the left wing), left
# to right as the pilot sees them; and the eye, if it moves.
AIRCRAFT = {
    # The G.3's board hangs from the deck midway under the arch, above the pilot's knees, where his eye sees it
    # under the arch's aft lip; the G.4's wall stops above his knees too, its dials in its upper half.
    'caudron-g3': dict(x=1.25, foot=0.50, stations=(1.25,), row=0.60, size=0.55,
                       dials=(('alt', 0.10), ('tach', 0.0), ('asi', -0.10)), eye='0.86 0 0.86'),
    'caudron-g4': dict(x=1.72, foot=0.50, stations=(1.72,), row=0.61, size=0.7,
                       dials=(('alt', 0.15), ('tach', 0.0), ('asi', -0.15))),
}

DIAL_MAT = """{
	diffusemap aircraft/%(aircraft)s/%(name)s
	roughness 0
	hardness 2
	specularity 2
	normalmap aircraft/%(aircraft)s/%(name)s_norm
	specularmap aircraft/%(aircraft)s/%(name)s_spec
}
"""


def read(path):
    """An OBJ's lines before and after acleather.py's mark, and its positions, greys, texture coordinates,
    normals and each material's faces (corner index triples, from 0)."""
    body, rest = rewood.read_obj(path)
    v = np.array([[float(a) for a in s.split()[1:]] for s in body if s.startswith('v ')])
    vt = np.array([[float(a) for a in s.split()[1:3]] for s in body if s.startswith('vt ')])
    vn = np.array([[float(a) for a in s.split()[1:4]] for s in body if s.startswith('vn ')])
    faces, material = {}, None
    for s in body + rest:
        if s.startswith('usemtl '):
            material = s.split()[1]
        elif s.startswith('f '):
            faces.setdefault(material, []).append([[int(a) - 1 for a in c.split('/')] for c in s.split()[1:]])
    return body, rest, v, vt, vn, faces


def outline(v, faces, stations, foot, panel=None):
    """The bulkhead's outline: the convex hull of where the cockpit's faces cross the stations, above `foot`,
    and of the panel that stands above the deck, as (across, up) corners, in order about it."""
    points = []
    for x in stations:
        for face in faces:
            p = v[[c[0] for c in face], :3]
            for a, b in zip(p, np.roll(p, -1, axis=0)):
                if (a[0] - x) * (b[0] - x) < 0:
                    points.append((a + (b - a) * (x - a[0]) / (b[0] - a[0]))[[2, 1]])
    points = np.array(points)
    if not len(points) or points[:, 1].max() < foot + 0.2:
        sys.exit('bulkhead: no arch at x %s' % (stations,))
    # the wall at the foot's height, each side, and all that is above it
    low = points[np.abs(points[:, 1] - foot) < 0.08]
    half = np.abs(low[:, 0]).max()
    points = np.concatenate([points[points[:, 1] > foot], [[half, foot], [-half, foot]]])
    if panel:
        wide, top, radius = panel
        turn = np.linspace(0, np.pi / 2, 7)
        for side in (1, -1):
            points = np.concatenate([points, np.stack([side * (wide - radius + radius * np.cos(turn)),
                                                       top - radius + radius * np.sin(turn)], 1)])
    hull = ConvexHull(points)
    return points[hull.vertices]


def board(shape, x):
    """The bulkhead's corners (position, texture coordinate, normal, grey) by face: its aft side, which the
    pilot sees, its forward side, and its lower edge."""
    uv = lambda p: (p[2] * 100.0 / woods.TILE_CM + 0.37, p[1] * 100.0 / woods.TILE_CM + 0.11)
    middle = shape.mean(0)

    def corner(point, at, normal, grey):
        p = (at, point[1], point[0])
        return p, uv(p), normal, grey

    out = []
    for at, normal, grey, flip in ((x, (-1, 0, 0), 0.8, False), (x + THICK, (1, 0, 0), 0.5, True)):
        for a, b in zip(shape, np.roll(shape, -1, axis=0)):
            tri = [corner(middle, at, normal, grey), corner(a, at, normal, grey), corner(b, at, normal, grey)]
            out.append(facing(tri[::-1] if flip else tri, normal))
    # the lower edge, the hull's two lowest corners
    low = shape[np.argsort(shape[:, 1])[:2]]
    a, b = low[np.argsort(low[:, 0])]
    quad = [corner(a, x, (0, -1, 0), 0.45), corner(b, x, (0, -1, 0), 0.45),
            corner(b, x + THICK, (0, -1, 0), 0.45), corner(a, x + THICK, (0, -1, 0), 0.45)]
    out.append(facing(quad[:3], (0, -1, 0)))
    out.append(facing([quad[0], quad[2], quad[3]], (0, -1, 0)))
    return out


def facing(tri, normal):
    """A triangle wound as the model's are: its corners' own normal along its right-hand one."""
    p = np.array([c[0] for c in tri])
    return tri if np.cross(p[1] - p[0], p[2] - p[0]) @ np.array(normal) > 0 else tri[::-1]


def dial(v, vt, vn, faces, to, size):
    """An instrument's faces, turned about the vertical so that its dial faces aft, its dial's middle at
    `to`, at `size` times its own: corners as board() gives them. The dial is the faces that draw the lower left quarter of its
    texture."""
    front, weight, middle = np.zeros(3), 0.0, np.zeros(3)
    for face in faces:
        p, uv = v[[c[0] for c in face], :3], vt[[c[1] for c in face]].mean(0) % 1
        if uv[0] < 0.5 and uv[1] < 0.5:
            n = np.cross(p[1] - p[0], p[2] - p[0]) / 2
            area = np.linalg.norm(n)
            front, weight, middle = front + n, weight + area, middle + p.mean(0) * area
    middle = middle / weight
    n = front * (1, 0, 1)
    n = n / np.linalg.norm(n)
    turn = np.array([[-n[0], 0, -n[2]], [0, 1, 0], [n[2], 0, -n[0]]])      # takes n to straight aft
    out = []
    for face in faces:
        out.append([((v[c[0], :3] - middle) * size @ turn.T + to, vt[c[1]], vn[c[2]] @ turn.T, float(v[c[0], 3]))
                    for c in face])
    return out


def main():
    name = sys.argv[1] if len(sys.argv) > 1 else 'caudron-g3'
    spec = AIRCRAFT[name]
    directory = os.path.join(MODELS, 'aircraft', name)
    path = os.path.join(directory, name + '.obj')
    wood = 'aircraft/%s/bulkhead' % name
    body, rest, v, vt, vn, faces = read(path)
    if 'eye' in spec:
        cfg = os.path.join(directory, 'model.cfg')
        text = open(cfg).read()
        moved, n = re.subn(r'("type" "eye"\s*"origin" ")[^"]*(")', r'\g<1>%s\2' % spec['eye'], text)
        if n != 1:
            sys.exit('bulkhead: no eye in %s' % cfg)
        if moved != text:
            open(cfg, 'w').write(moved)
    if wood in faces:
        print('%s: has its bulkhead' % name)
        return
    shape = outline(v, faces['aircraft/%s/interior' % name], spec['stations'], spec['foot'], spec.get('panel'))
    new = {wood: board(shape, spec['x'])}
    _, _, dv, dvt, dvn, dfaces = read(os.path.join(MODELS, 'aircraft', DIALS, DIALS + '.obj'))
    for kind, across in spec['dials']:
        new['aircraft/%s/board_%s' % (DIALS, kind)] = dial(
            dv, dvt, dvn, dfaces['aircraft/%s/%s' % (DIALS, kind)],
            np.array([spec['x'] - PROUD, spec['row'], across]), spec['size'])

    # every corner is a vertex, a texture coordinate and a normal of its own, but that equal ones are shared
    lines = {'v': [], 'vt': [], 'vn': []}
    seen = {'v': {}, 'vt': {}, 'vn': {}}
    count = {'v': len(v), 'vt': len(vt), 'vn': len(vn)}

    def index(kind, text):
        if text not in seen[kind]:
            lines[kind].append(text)
            seen[kind][text] = count[kind] + len(lines[kind])
        return seen[kind][text]

    written = {}
    for material, its in new.items():
        for face in its:
            corners = []
            for p, uv, n, grey in face:
                n = np.array(n, float)
                corners.append('%d/%d/%d' % (
                    index('v', 'v %.5f %.5f %.5f' % tuple(p) + (' %g' % round(grey, 2)) * 3),
                    index('vt', 'vt %.6f %.6f' % tuple(uv)),
                    index('vn', 'vn %.5f %.5f %.5f' % tuple(n / np.linalg.norm(n)))))
            written.setdefault(material, []).append('f ' + ' '.join(corners))
    for kind in ('v', 'vn'):
        last = max(i for i, s in enumerate(body) if s.startswith(kind + ' ')) + 1
        body[last:last] = lines[kind]
    rewood.write_obj(path, body, rest, len(vt), lines['vt'], written)

    rewood.alias(wood, 'pine')
    for kind, _ in spec['dials']:
        with open(os.path.join(MODELS, 'aircraft', DIALS, 'board_%s.mat' % kind), 'w') as f:
            f.write(DIAL_MAT % dict(aircraft=DIALS, name=kind))
    print('%s: a bulkhead of %d corners at x %g, and %s' % (
        name, len(shape), spec['x'], ', '.join(kind for kind, _ in spec['dials'])))


if __name__ == '__main__':
    main()
