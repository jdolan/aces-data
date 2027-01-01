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
        dict(material='aircraft/spad-s7/interior', to='aircraft/common/pine', wood='pine', painted=True),
        # The interplane and cabane struts, a few pixels each of the airframe's skin.
        dict(material='aircraft/spad-s7/texture', to='aircraft/common/spruce', wood='spruce', struts=True),
    ],
    'nieuport-11': [
        # The interplane and cabane struts, a few pixels each of the airframe's skin.
        dict(material='aircraft/nieuport-11/texture', to='aircraft/common/spruce', wood='spruce', struts=True),
    ],
}


def painted_wood(skin, uv):
    """Whether the skin's colour at a face's middle is wood's."""
    return bool(wood_at(skin, np.mean(uv, axis=0)[None])[0])


def wood_at(skin, uv):
    """Whether the skin's colour at each texture coordinate (n, 2) is wood's: an orange or a brown, not too
    dark."""
    h, w = skin.shape[:2]
    rgb = skin[((1 - uv[:, 1] % 1) * h).astype(int) % h, ((uv[:, 0] % 1) * w).astype(int) % w].astype(float) / 255
    r, g, b = rgb.T
    hi, lo = rgb.max(1), rgb.min(1)
    hue = 60 * (g - b) / np.maximum(hi - lo, 1e-6)
    return (hi >= 0.2) & (hi - lo >= 0.4 * hi) & (hi == r) & (hue >= 12) & (hue <= 45)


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


def long_thin(p, across=0.08):
    """Whether corners are a strut's: over 25 cm long, under `across` metres across, four times as long as
    across."""
    extent = lengths(p)[2]
    return extent[0] > 0.25 and extent[1] < across and extent[0] > 4 * extent[1]


def legs(part, faces, v):
    """A piece that is a V of two struts joined at its foot, seen from the side, as its two legs, any other as
    it is: each with how far across it may be and be a strut. A V's leg is a blade, up to 25 cm."""
    corners = lambda some: np.array([v[int(c.split('/')[0]) - 1] for i in some for c in faces[i]])
    p = corners(part)
    if long_thin(p) or np.ptp(p[:, UP]) < 0.25:
        return [(part, 0.08)]
    foot = p[p[:, UP] < p[:, UP].min() + 0.05].mean(0)
    middles = np.array([corners([i]).mean(0) for i in part])
    angle = np.arctan2(middles[:, X] - foot[X], middles[:, UP] - foot[UP])
    high = middles[:, UP] > foot[UP] + 0.2
    if not high.any():
        return [(part, 0.08)]
    half = (angle[high].min() + angle[high].max()) / 2
    two = [[i for i, a in zip(part, angle) if a < half], [i for i, a in zip(part, angle) if a >= half]]
    if all(some and long_thin(corners(some), 0.25) for some in two):
        axis = [lengths(corners(some))[1][0] for some in two]
        if abs(axis[0] @ axis[1]) < np.cos(np.radians(15)):      # a blade split along itself is not a V
            return [(some, 0.25) for some in two]
    return [(part, 0.08)]


def struts(faces, v, vt, skin):
    """The struts among the faces: pieces over 25 cm long and under 8 cm across, four times as long as they
    are across, or the legs of a V of two such, that the skin paints mostly as wood. Each as (its faces, by index, its middle, its axis, and
    the bands along it, [(from, to)] in metres from its middle, that the skin paints otherwise: its bindings
    of tape and its fittings)."""
    found = []
    steps = 80          # a strut's faces are up to half a metre long, and its bindings a few centimetres
    bary = np.array([(a, b, steps - a - b) for a in range(steps + 1) for b in range(steps + 1 - a)], float) / steps
    for part, across in (leg for piece in pieces(faces, v) for leg in legs(piece, faces, v)):
        p = np.array([v[int(c.split('/')[0]) - 1] for i in part for c in faces[i]])
        if not long_thin(p, across):
            continue
        middle, axis = p.mean(0), lengths(p)[1][0]
        along, wood = [], []
        for i in part:
            corners = [c.split('/') for c in faces[i]]
            for k in range(1, len(corners) - 1):
                tri = [corners[0], corners[k], corners[k + 1]]
                q = bary @ np.array([v[int(c[0]) - 1] for c in tri])
                along.append((q - middle) @ axis)
                wood.append(wood_at(skin, bary @ np.array([vt[int(c[1]) - 1] for c in tri])))
        along, wood = np.concatenate(along), np.concatenate(wood)
        if wood.mean() < 0.8:
            continue
        # by the centimetre along it, where the paint is mostly not wood, for 2 cm or more
        first = along.min()
        at = ((along - first) / 0.01).astype(int)
        count = np.bincount(at)
        share = np.bincount(at, weights=wood) / np.maximum(count, 1)
        share = np.interp(np.arange(len(count)), np.nonzero(count)[0], share[count > 0])
        other = share < 0.5
        bands, start = [], None
        for k, o in enumerate(np.append(other, False)):
            if o and start is None:
                start = k
            elif not o and start is not None:
                if k - start >= 2:
                    bands.append((first + start * 0.01, first + k * 0.01))
                start = None
        found.append((part, middle, axis, bands))
    return found


def cut(corners, plane):
    """A face's corners, each a row of position, texture coordinate, normal and grey, split where plane(row)
    is zero: its triangles on each side."""
    d = np.array([plane(c) for c in corners])
    out = []
    for keep in (1, -1):
        poly = []
        for i in range(len(corners)):
            j = (i + 1) % len(corners)
            if keep * d[i] >= 0:
                poly.append(corners[i])
            if d[i] * d[j] < 0:
                poly.append(corners[i] + (corners[j] - corners[i]) * (d[i] / (d[i] - d[j])))
        out += [np.array([poly[0], poly[m], poly[m + 1]]) for m in range(1, len(poly) - 1)]
    return out


def unbind(faces, part, middle, axis, bands, v, vt, vn, greys, add):
    """A strut's faces cut at its bands' ends: (its wood's faces, those of its bands), each a list of corner
    strings, `add` giving the new corners their indices."""
    wood, bound = [], []
    edges = [e for band in bands for e in band]
    for i in part:
        corners = [c.split('/') for c in faces[i]]
        row = [np.concatenate([v[int(c[0]) - 1], vt[int(c[1]) - 1], vn[int(c[2]) - 1], greys[int(c[0]) - 1]])
               for c in corners]
        tris = [np.array([row[0], row[k], row[k + 1]]) for k in range(1, len(row) - 1)]
        whole = True
        for edge in edges:
            after = []
            for t in tris:
                d = (t[:, :3] - middle) @ axis - edge
                if d.max() > 1e-4 and d.min() < -1e-4:
                    after += cut(t, lambda c: (c[:3] - middle) @ axis - edge)
                    whole = False
                else:
                    after.append(t)
            tris = after
        for t in tris:
            at = (t[:, :3].mean(0) - middle) @ axis
            target = bound if any(a <= at <= b for a, b in bands) else wood
            target.append(faces[i] if whole else [add(c) for c in t])
    return wood, bound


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
    greys = np.array([[float(a) for a in s.split()[4:]] for s in body if s.startswith('v ')])
    vt = [[float(a) for a in s.split()[1:3]] for s in body if s.startswith('vt ')]
    vn = np.array([[float(a) for a in s.split()[1:4]] for s in body if s.startswith('vn ')])
    added = {'v': [], 'vt': [], 'vn': []}

    def add(row):
        """A new corner from a row of position, texture coordinate, normal and grey: its indices."""
        p, uv, n, g = row[:3], row[3:5], row[5:8], row[8:]
        added['v'].append('v %.5f %.5f %.5f' % tuple(p) + ''.join(' %g' % round(float(a), 2) for a in g))
        added['vt'].append('vt %.6f %.6f' % tuple(uv))
        added['vn'].append('vn %.5f %.5f %.5f' % tuple(n / np.linalg.norm(n)))
        return '%d/%d/%d' % (len(v) + len(added['v']), len(vt) + len(added['vt']), len(vn) + len(added['vn']))

    faces, material = {}, None              # each material's faces: {line: corners}
    for i, s in enumerate(body):
        if s.startswith('usemtl '):
            material = s.split()[1]
        elif s.startswith('f '):
            faces.setdefault(material, {})[i] = s.split()[1:]
    new, gone = {}, set()
    for rule in RECIPES[name]:
        mine = faces.get(rule['material'], {})
        at = list(mine)
        if (rule.get('painted') or rule.get('struts')) and at:
            skin = np.asarray(Image.open(os.path.join(MODELS, rule['material'] + '.jpg')).convert('RGB'))
        if rule.get('painted'):
            at = [i for i in at if painted_wood(skin, [vt[int(c.split('/')[1]) - 1] for c in mine[i]])]
        if not at:
            continue
        chosen, kept = [mine[i] for i in at], []
        rng = np.random.default_rng(len(chosen))
        if rule.get('struts'):
            found = struts(chosen, v, vt, skin)
            split_ = [unbind(chosen, *strut, v, vt, vn, greys, add) for strut in found]
            at = [at[k] for part, *_ in found for k in part]
            chosen = [f for wood, _ in split_ for f in wood]
            kept = [f for _, bound in split_ for f in bound]
        if not at:
            continue
        # the split corners' indices follow the OBJ's own, then the new texture coordinates
        everything = np.concatenate([v, np.array([[float(a) for a in s.split()[1:4]] for s in added['v']]).reshape(-1, 3)])
        if rule.get('struts'):      # each strut by itself, so that a V's legs are not wrapped as one
            uvs = [uv for wood, _ in split_ for uv in wrap(wood, everything, rng)]
        else:
            uvs = lay(chosen, v, rule.get('grain'), rng)
        for face, uv in zip(chosen, uvs):
            corners = []
            for corner, to in zip(face, uv):
                c = corner.split('/')
                added['vt'].append('vt %.6f %.6f' % tuple(to))
                c[1] = str(len(vt) + len(added['vt']))
                corners.append('/'.join(c))
            new.setdefault(rule['to'], []).append('f ' + ' '.join(corners))
        for face in kept:
            new.setdefault(rule['material'], []).append('f ' + ' '.join(face))
        gone.update(at)
        moved[rule['material']] += len(chosen)
    if not gone:
        return

    out = [s for i, s in enumerate(body) if i not in gone]
    # a material with no faces left to it is switched to no more
    switches = [i for i, s in enumerate(out) if s.startswith('usemtl ')] + [len(out)]
    empty = {i for i, after in zip(switches, switches[1:]) if not any(s.startswith('f ') for s in out[i:after])}
    out = [s for i, s in enumerate(out) if i not in empty]
    for kind in ('v', 'vn'):
        last = max(i for i, s in enumerate(out) if s.startswith(kind + ' ')) + 1
        out[last:last] = added[kind]
    write_obj(path, out, rest, len(vt), added['vt'], new)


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
        if rule['to'] != 'aircraft/common/' + rule['wood']:
            alias(rule['to'], rule['wood'])
        print('%s: %d faces from %s to %s' % (name, moved[rule['material']], rule['material'], rule['to']))


if __name__ == '__main__':
    main()
