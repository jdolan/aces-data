#!/usr/bin/env python3
"""
Moves an aircraft's wooden faces off the few texels their source gave them onto a shared wood (woods.py),
laid at its scale with the grain along each part: rewrites the shipped OBJs in place, keeping their
vertices, the occlusion baked into them, and every other face.

    rewood.py AIRCRAFT

Run with Python's -I; needs numpy and Pillow. Run it again and nothing moves: the faces it moved are no
longer of the skins it reads.

Each part is a piece of the faces chosen, joined at their corners. Each face is laid flat on the axis it
most faces, its u along the part's grain, so a part's faces run on into each other at their edges. A strut,
a long thin piece painted as wood, is wrapped instead: u along its length, v about it.
"""
import glob, os, sys
import numpy as np
from PIL import Image

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import woods
from acleather import MARK

ROOT = os.path.normpath(os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..'))
MODELS = os.path.join(ROOT, 'target', 'aces', 'models')

X, UP, ACROSS = 0, 1, 2       # an OBJ's axes: toward the nose, up, toward a wing

# Each aircraft's rules: the faces of `material`, all of them or, with `wood`, those its skin paints as
# wood; the material they move to; and the grain's axis, else each part's longest.
RECIPES = {
    'spad-s7': [
        # The board under the windscreen: a swatch of 256 texels across 74 cm. It is seen from its own
        # cockpit alone, so it takes a material of its own name, which model.cfg can list as internal.
        dict(material='aircraft/spad-s7/panel', to='aircraft/spad-s7/boards', wood='pine', grain=ACROSS),
        # The cockpit's walls where they are wood, most of them a single column of texels.
        dict(material='aircraft/spad-s7/interior', to='woods/pine', wood='pine', painted=True),
        # The interplane and cabane struts, a few pixels each of the airframe's skin.
        dict(material='aircraft/spad-s7/texture', to='woods/spruce', wood='spruce', struts=True),
    ],
}


def painted_wood(skin, uv):
    """Whether the skin's colour at a face's middle is wood's: an orange or a brown, not too dark."""
    h, w = skin.shape[:2]
    u, t = np.mean(uv, axis=0)
    r, g, b = skin[int((1 - t % 1) * h) % h, int((u % 1) * w) % w] / 255.0
    hi, lo = max(r, g, b), min(r, g, b)
    if hi < 0.2 or hi - lo < 0.4 * hi or hi != r:
        return False
    return 12 <= 60 * (g - b) / (hi - lo) <= 45


def pieces(faces, v):
    """The faces, by index, as parts: those that share corners."""
    parent = list(range(len(faces)))

    def find(a):
        while parent[a] != a:
            parent[a] = parent[parent[a]]
            a = parent[a]
        return a

    seen = {}
    for i, face in enumerate(faces):
        for corner in face:
            at = tuple(np.round(v[int(corner.split('/')[0]) - 1], 4))
            if at in seen:
                parent[find(i)] = find(seen[at])
            else:
                seen[at] = i
    parts = {}
    for i in range(len(faces)):
        parts.setdefault(find(i), []).append(i)
    return list(parts.values())


def lay(faces, v, grain, rng):
    """Each face's texture coordinates on a wood, the grain along the axis `grain`, or each part's
    longest."""
    uvs = [None] * len(faces)
    for part in pieces(faces, v):
        p = np.array([v[int(c.split('/')[0]) - 1] for i in part for c in faces[i]])
        middle = (p.min(0) + p.max(0)) / 2
        along = grain if grain is not None else int(np.argmax(p.max(0) - p.min(0)))
        offset = rng.uniform(0, 1, 2)       # each part of another stretch of the wood
        for i in part:
            q = np.array([v[int(c.split('/')[0]) - 1] for c in faces[i]])
            facing = int(np.argmax(np.abs(np.cross(q[1] - q[0], q[2] - q[0]))))
            flat = [a for a in (X, UP, ACROSS) if a != facing]
            a = along if along in flat else flat[0]
            b = flat[0] if flat[1] == a else flat[1]
            uvs[i] = (q[:, (a, b)] - middle[[a, b]]) * 100.0 / woods.TILE_CM + offset
    return uvs


def lengths(p):
    """A piece's corners about their middle, its own axes, longest first, and its extent along each."""
    c = p - p.mean(0)
    axes = np.linalg.svd(c, full_matrices=False)[2]
    return c, axes, np.ptp(c @ axes.T, axis=0)


def struts(faces, v, vt, skin):
    """Which of the faces, by index, are wood on struts: pieces over 25 cm long and under 8 cm across, four
    times as long as they are across, that the skin mostly paints as wood. Its bindings of tape and its
    fittings, which it paints otherwise, stay on the skin."""
    chosen = []
    for part in pieces(faces, v):
        p = np.array([v[int(c.split('/')[0]) - 1] for i in part for c in faces[i]])
        extent = lengths(p)[2]
        if not (extent[0] > 0.25 and extent[1] < 0.08 and extent[0] > 4 * extent[1]):
            continue
        wood = [i for i in part if painted_wood(skin, [vt[int(c.split('/')[1]) - 1] for c in faces[i]])]
        if len(wood) >= 0.8 * len(part):
            chosen += wood
    return chosen


def wrap(faces, v, rng):
    """Each face's texture coordinates on a wood wrapped about its piece, the grain along its length."""
    uvs = [None] * len(faces)
    for part in pieces(faces, v):
        p = np.array([v[int(c.split('/')[0]) - 1] for i in part for c in faces[i]])
        middle = p.mean(0)
        c, axes, _ = lengths(p)
        round_ = np.hypot(c @ axes[1], c @ axes[2]).mean()
        offset = rng.uniform(0, 1, 2)
        for i in part:
            q = np.array([v[int(k.split('/')[0]) - 1] for k in faces[i]]) - middle
            phi = np.arctan2(q @ axes[2], q @ axes[1])
            if np.ptp(phi) > np.pi:
                phi[phi < 0] += 2 * np.pi
            uvs[i] = np.stack([q @ axes[0], phi * round_], -1) * 100.0 / woods.TILE_CM + offset
    return uvs


def alias(to, wood):
    """The material `to`, which draws `wood` under a name of an aircraft's own."""
    path = os.path.join(MODELS, to + '.mat')
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, 'w') as f:
        f.write(woods.MAT % dict(name=wood))


def rewood(path, name, moved):
    """Moves the faces that the aircraft's rules choose in one OBJ, and counts them in `moved`."""
    body, rest = read_obj(path)
    v = np.array([[float(a) for a in s.split()[1:4]] for s in body if s.startswith('v ')])
    vt = [[float(a) for a in s.split()[1:3]] for s in body if s.startswith('vt ')]
    faces, material = {}, None              # each material's faces: {line: corners}
    for i, s in enumerate(body):
        if s.startswith('usemtl '):
            material = s.split()[1]
        elif s.startswith('f '):
            faces.setdefault(material, {})[i] = s.split()[1:]
    fresh, new, gone = [], {}, set()
    for rule in RECIPES[name]:
        mine = faces.get(rule['material'], {})
        at = list(mine)
        if (rule.get('painted') or rule.get('struts')) and at:
            skin = np.asarray(Image.open(os.path.join(MODELS, rule['material'] + '.jpg')).convert('RGB'))
            if rule.get('painted'):
                at = [i for i in at if painted_wood(skin, [vt[int(c.split('/')[1]) - 1] for c in mine[i]])]
            else:
                at = [at[k] for k in struts([mine[i] for i in at], v, vt, skin)]
        if not at:
            continue
        chosen = [mine[i] for i in at]
        rng = np.random.default_rng(len(chosen))
        uvs = wrap(chosen, v, rng) if rule.get('struts') else lay(chosen, v, rule.get('grain'), rng)
        for face, uv in zip(chosen, uvs):
            corners = []
            for corner, to in zip(face, uv):
                c = corner.split('/')
                fresh.append('vt %.6f %.6f' % tuple(to))
                c[1] = str(len(vt) + len(fresh))
                corners.append('/'.join(c))
            new.setdefault(rule['to'], []).append('f ' + ' '.join(corners))
        gone.update(at)
        moved[rule['material']] += len(at)
    if not gone:
        return

    out = [s for i, s in enumerate(body) if i not in gone]
    # a material with no faces left to it is switched to no more
    switches = [i for i, s in enumerate(out) if s.startswith('usemtl ')] + [len(out)]
    empty = {i for i, after in zip(switches, switches[1:]) if not any(s.startswith('f ') for s in out[i:after])}
    out = [s for i, s in enumerate(out) if i not in empty]
    write_obj(path, out, rest, len(vt), fresh, new)


def read_obj(path):
    """An OBJ's lines, before acleather.py's mark and after it: what follows the mark is acleather.py's,
    which it takes back when it runs again, so a change goes before it."""
    lines = open(path).read().rstrip('\n').split('\n')
    k = lines.index(MARK) if MARK in lines else len(lines)
    return lines[:k], lines[k:]


def write_obj(path, body, rest, vts, fresh, new):
    """Writes an OBJ's lines back with new texture coordinates, after its `vts` before the mark, and new
    faces by material, numbering the coordinates after the mark past the new ones."""
    out = list(body)
    last = max(i for i, s in enumerate(out) if s.startswith('vt ')) + 1
    out[last:last] = fresh
    for to, its in new.items():
        out += ['usemtl ' + to] + its

    def renumbered(s):
        """A face after the mark, its texture coordinates counted past the new ones."""
        if not s.startswith('f '):
            return s
        corners = [c.split('/') for c in s.split()[1:]]
        for c in corners:
            if int(c[1]) > vts:
                c[1] = str(int(c[1]) + len(fresh))
        return 'f ' + ' '.join('/'.join(c) for c in corners)

    with open(path, 'w') as f:
        f.write('\n'.join(out + [renumbered(s) for s in rest]) + '\n')


def main():
    name = sys.argv[1]
    directory = os.path.join(MODELS, 'aircraft', name)
    moved = {rule['material']: 0 for rule in RECIPES[name]}
    for path in sorted(glob.glob(os.path.join(directory, '*.obj'))):
        rewood(path, name, moved)
    for rule in RECIPES[name]:
        if rule['to'] != 'woods/' + rule['wood']:
            alias(rule['to'], rule['wood'])
        print('%s: %d faces from %s to %s' % (name, moved[rule['material']], rule['material'], rule['to']))


if __name__ == '__main__':
    main()
