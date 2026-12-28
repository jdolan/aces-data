#!/usr/bin/env python3
"""
Keeps the instruments and controls of the X-Plane Sopwith Triplane, which was this aircraft's model until mgg8's
took its place, as a file of their own: src/aces/aircraft/sopwith-triplane/cockpit.obj. scripts/aces/acfittings.py
sets them in the Sopwith Pup, the Sopwith Dolphin and the Triplane itself, and they draw the materials that stay
in the Triplane's directory (board, gauges, dash, cockpit, sight, sightglass_glass).

    cockpit.py OLD.obj

OLD.obj is that model's airframe as it shipped before any triangle was taken from it:

    git show 839cb610^:target/aces/models/aircraft/sopwith-triplane/sopwith-triplane.obj > OLD.obj

What is kept is what acfittings.py's GROUPS take, whole pieces by material and box, in the old model's own
coordinates, texture coordinates and normals, less the faces that lie on another and add nothing to it (Jay, 27
December: 250,000 triangles an aircraft, the cockpit's with them). The old model's converter wrote every face of
a sheet twice, once turned each way, because the engine culls back faces: half of these 86,000 faces were such
twins. Of the faces that lie on one another, these go:

  - in a closed solid, the ones turned into it, where one turned outward stays;
  - elsewhere, where they are all of materials that the engine draws from both sides (the alpha tested ones, read
    from the Triplane's .mat files), the ones turned from the pilot's eye in every aircraft that acfittings.py
    sets them in, and from a head's width about it (HEAD), where one turned to him stays: his is the side whose
    paint and normal should show. So with the panel's board and its painted face (BACKED), which cull back faces:
    acfittings.py stands the panel against a firewall, and nobody sees its back;
  - a face written twice the same way, in the same material and texels.

No place loses its last face, no point moves, and any other material that culls back faces keeps both sides of
its sheets. Make one of the two-sided materials opaque, or set the instruments in another aircraft, and this must
be run again, and each aircraft converted again: acfittings.py leaves a cockpit that has them as it is. The script
proves that the groups read from the file written are those read from the old model less these faces, face for
face.

Then Blender collapses what is left, as acdecimate.py does an aircraft's, each surface within WITHIN of where it
was: a quarter of a millimetre, half a pixel of a pilot's view of his panel. A screw's head 4 mm across was 800
triangles. The throttle is left as it is (SPARED): the figures on its quadrant are engraved a few tenths of a
millimetre deep, and are gone, or grey smears, at any strength that takes anything (looked at, at 0.25 and 0.5
mm, and with each thing kept within a fortieth of its own length besides, which changed nothing: the figures are
one thing with the quadrant). At 0.5 mm the board loses the strip of its top edge.
The script then checks that every face is still in one of acfittings.py's groups, and the throttle's are as they
were.

Run with Python's -I; needs numpy, scipy and Blender (acdecimate.py finds it).

Tried, and no good: making one of the points that all but touch (0.3 mm), in everything or only in the small
things that are all tiny faces: the throttle's figures went to dots.
"""
import collections, os, re, sys
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(os.path.dirname(HERE)))
import acfittings
from acborrow import parse
from rewood import MODELS, pieces

OUT = os.path.normpath(os.path.join(HERE, '..', '..', '..', '..', 'src', 'aces', 'aircraft', 'sopwith-triplane',
                                    'cockpit.obj'))
HEAD = 0.05                 # how far from its model.cfg's a pilot's eye is taken to be, each way, in metres
AWAY = 0.03                 # a face is turned from an eye when its normal is this far against the way to it
BACKED = ('board', 'dash')  # the panel's own sheets, which cull back faces: it stands against a firewall
WITHIN = 0.25               # how near Blender's collapse keeps each surface to where it was, in millimetres
SPARED = ('throttle',)      # the groups that it leaves as they are


def groups(path):
    """Each of acfittings.py's groups in an OBJ: its faces as (material, the corners' places, texture coordinates
    and normals), and the parsed file."""
    v, vt, vn, faces = parse(path)
    at = np.array([p[:3] for p in v])
    out = {}
    for group, (materials, lo, hi) in acfittings.GROUPS.items():
        picked = [(m, f) for m, its in faces.items() for f in its if m.split('/')[-1] in materials]
        taken = []
        for part in pieces([['%d' % (c[0] + 1) for c in f] for _, f in picked], at):
            q = at[sorted({c[0] for k in part for c in picked[k][1]})]
            if np.all(q >= lo) and np.all(q <= hi):
                taken += [picked[k] for k in part]
        out[group] = taken
    return out, (v, vt, vn)


def told(taken, parsed):
    """A group's faces as values, to compare two files' by."""
    v, vt, vn = parsed
    return sorted((m, tuple(tuple(np.round(v[c[0]][:3], 5)) + tuple(np.round(vt[c[1]], 6)) + tuple(np.round(vn[c[2]], 5))
                            for c in f)) for m, f in taken)


def two_sided():
    """The instruments' materials that the engine draws from both sides: the alpha tested ones."""
    names = {m for materials, _, _ in acfittings.GROUPS.values() for m in materials}
    folder = os.path.join(MODELS, 'aircraft', 'sopwith-triplane')
    return {m for m in names if os.path.exists(os.path.join(folder, m + '.mat'))
            and 'alpha_test' in open(os.path.join(folder, m + '.mat')).read()}


def eyes(group, taken, at):
    """Where a pilot's eye can be from a group, in the old model's coordinates: in each aircraft that acfittings.py
    sets the instruments in, its model.cfg's eye and HEAD each way from it."""
    out = []
    for name, cfg in acfittings.FITTINGS.items():
        text = open(os.path.join(MODELS, 'aircraft', name, 'model.cfg')).read()
        found = re.search(r'"type"\s+"eye"\s+"origin"\s+"([^"]+)"', text)
        if not found:
            raise SystemExit('%s: its model.cfg has no eye' % name)
        x, left, up = (float(a) for a in found.group(1).split())            # the game's axes: nose, left, up
        _, _, middle, scale, to = acfittings.placed(cfg, group, taken, at)
        for axis in range(3):
            for way in (-HEAD, HEAD):
                eye = np.array((x, up, left))
                eye[axis] += way
                out.append((eye - to) / scale + middle)
        out.append((np.array((x, up, left)) - to) / scale + middle)
    return np.array(out)


def crossings(origin, way, tris):
    """How many of the triangles (n, 3, 3) a ray from origin along way crosses."""
    a, e1, e2 = tris[:, 0], tris[:, 1] - tris[:, 0], tris[:, 2] - tris[:, 0]
    h = np.cross(way, e2)
    det = (e1 * h).sum(1)
    ok = np.abs(det) > 1e-14
    inv = np.where(ok, 1.0 / np.where(ok, det, 1.0), 0.0)
    s = origin - a
    u = (s * h).sum(1) * inv
    q = np.cross(s, e1)
    w = (q @ way) * inv
    t = (e2 * q).sum(1) * inv
    return int((ok & (u > 0) & (w > 0) & (u + w < 1) & (t > 1e-7)).sum())


def spare(taken, parsed, both, seats):
    """The faces of a group, by index, that lie on another and add nothing to it (see the top), as three sets: those
    turned into a closed solid, the twins of a sheet that are turned from every eye of `seats`, and the repeats."""
    v, vt, _ = parsed
    at = np.array([p[:3] for p in v])
    faces = [f for _, f in taken]
    material = [m.split('/')[-1] for m, _ in taken]
    rng = np.random.default_rng(1)
    inward, twins, repeats = set(), set(), set()

    def normal(k):
        p = at[[c[0] for c in faces[k]]]
        n = np.cross(p[1] - p[0], p[2] - p[0])
        return p, n / (np.linalg.norm(n) or 1.0)

    def turned(k):
        """Whether the face is turned from every eye."""
        p, n = normal(k)
        to = seats - p.mean(0)
        return bool(np.all((to @ n) / np.linalg.norm(to, axis=1) < -AWAY))

    for part in pieces([['%d' % (c[0] + 1) for c in f] for f in faces], at):
        place = collections.defaultdict(list)                # a face's three places: the faces that lie there
        for k in part:
            place[frozenset(tuple(np.round(at[c[0]], 5)) for c in faces[k])].append(k)
        edges = collections.Counter()
        for where in place:
            if len(where) == 3:
                p = sorted(where)
                for e in ((p[0], p[1]), (p[0], p[2]), (p[1], p[2])):
                    edges[e] += 1
        closed = bool(edges) and all(n == 2 for n in edges.values())
        tris = np.array([at[[c[0] for c in faces[ks[0]]]] for ks in place.values()]) if closed else None
        for where, ks in place.items():
            if len(ks) < 2 or len(where) < 3:
                continue
            # the same face twice: one way round, in one material and the same texels
            seen, left = set(), []
            for k in ks:
                turn = min(tuple(tuple(np.round(at[c[0]], 5)) + tuple(np.round(vt[c[1]], 6)) for c in
                                 faces[k][i:] + faces[k][:i]) for i in range(3))
                if (material[k], turn) in seen:
                    repeats.add(k)
                else:
                    seen.add((material[k], turn))
                    left.append(k)
            if len(left) < 2:
                continue
            if closed:
                into = []
                for k in left:
                    p, n = normal(k)
                    votes = sum(crossings(rng.dirichlet((2, 2, 2)) @ p + n * 1e-6, n, tris) % 2 for _ in range(3))
                    if votes >= 2:
                        into.append(k)
                if len(into) < len(left):
                    inward.update(into)
            elif all(material[k] in both or material[k] in BACKED for k in left):
                away = [k for k in left if turned(k)]
                if len(away) < len(left):
                    twins.update(away)
    return inward, twins, repeats


def main(old):
    found, parsed = groups(old)
    v, vt, vn = parsed
    at = np.array([p[:3] for p in v])
    both = two_sided()
    if not both:
        raise SystemExit('none of the instruments\' materials is alpha tested: are they where they were?')
    print('drawn from both sides: %s' % ', '.join(sorted(both)))
    lines = ["# the instruments and controls of the X-Plane Sopwith Triplane, by scripts/aces/aircraft/"
             "sopwith-triplane/cockpit.py:", "# what scripts/aces/acfittings.py sets in a cockpit. See "
             "target/aces/docs/models-sopwith-triplane.txt."]
    index = {'v': {}, 'vt': {}, 'vn': {}}
    rows = {'v': [], 'vt': [], 'vn': []}
    by_material = {}
    seen = set()

    def point(kind, i):
        if i not in index[kind]:
            if kind == 'v':
                rows[kind].append('v %.5f %.5f %.5f' % tuple(v[i][:3]))
            elif kind == 'vt':
                rows[kind].append('vt %.6f %.6f' % tuple(vt[i]))
            else:
                rows[kind].append('vn %.5f %.5f %.5f' % tuple(vn[i]))
            index[kind][i] = len(rows[kind])
        return index[kind][i]

    kept = {}
    for group, taken in found.items():
        if not taken:
            raise SystemExit('%s has no %s' % (old, group))
        inward, twins, repeats = spare(taken, parsed, both, eyes(group, taken, at))
        gone = inward | twins | repeats
        kept[group] = [face for k, face in enumerate(taken) if k not in gone]
        print('%s: %d faces of %d: %d turned into a closed solid, %d twins turned from the pilot, %d repeats' % (
            group, len(kept[group]), len(taken), len(inward), len(twins), len(repeats)))
        for m, f in kept[group]:
            key = (m, tuple(tuple(c) for c in f))
            if key in seen:                     # a piece that two groups' boxes hold is written once
                continue
            seen.add(key)
            by_material.setdefault(m, []).append('f ' + ' '.join(
                '%d/%d/%d' % (point('v', c[0]), point('vt', c[1]), point('vn', c[2])) for c in f))
    lines += rows['v'] + rows['vt'] + rows['vn']
    for m in sorted(by_material):
        lines += ['usemtl ' + m] + by_material[m]
    os.makedirs(os.path.dirname(OUT), exist_ok=True)
    with open(OUT, 'w') as f:
        f.write('\n'.join(lines) + '\n')
    again, reparsed = groups(OUT)
    for group in found:
        if told(kept[group], parsed) != told(again[group], reparsed):
            raise SystemExit('%s: the file written does not give the old model\'s %s, less its spare faces' % (OUT, group))
    print('%d faces of %d, proved to give each group as the old model does, less those' % (
        sum(len(faces) for faces in by_material.values()), sum(len(taken) for taken in found.values())))
    collapse(lines[:2], again, reparsed)


def collapse(head, before, parsed):
    """Collapses the file written within WITHIN, with Blender, but for the groups that are SPARED, and checks what
    comes back: every face in a group, and the spared groups' as they were. `before` is the groups as written."""
    import acdecimate, acthin
    mesh = acthin.Mesh(OUT)
    boxes = [acfittings.GROUPS[group][1:] for group in SPARED]

    def free():
        p = mesh.v[mesh.f[:, :, 0]]
        return ~np.any([((p >= lo) & (p <= hi)).all(axis=(1, 2)) for lo, hi in boxes], axis=0)

    was, first = len(mesh.f), len(mesh.grey)
    for material in sorted({mesh.material(g).split('/')[-1] for g in range(len(mesh.groups))}):
        if not material.endswith('_glass'):
            for line in acdecimate.collapse(mesh, material, WITHIN / 1000, free()):
                if 'LEFT AS IT IS' in line:
                    print(line)
    mesh.v, point = np.unique(mesh.v, axis=0, return_inverse=True)
    mesh.f[:, :, 0] = point.reshape(-1)[mesh.f[:, :, 0]]
    acdecimate.share(mesh, first)
    mesh.head = head
    mesh.write()
    with open(OUT) as f:
        text = [line for line in f.read().split('\n') if line != acthin.THINNED]
    with open(OUT, 'w') as f:
        f.write('\n'.join(text))
    after, reparsed = groups(OUT)
    total = sum(len(faces) for faces in parse(OUT)[3].values())
    if sum(len(taken) for taken in after.values()) != total:
        raise SystemExit('%s: a face is in no group, or in two, since the collapse' % OUT)

    def places(taken, values):
        return sorted((m, tuple(tuple(np.round(values[0][c[0]][:3], 5)) + tuple(np.round(values[1][c[1]], 6))
                                for c in f)) for m, f in taken)

    for group in SPARED:
        if places(before[group], parsed) != places(after[group], reparsed):
            raise SystemExit('%s: the collapse moved its %s' % (OUT, group))
    print('wrote %s: %d faces of %d, each surface within %.2f mm: %s' % (OUT, total, was, WITHIN, ', '.join(
        '%s %d' % (group, len(taken)) for group, taken in after.items())))


if __name__ == '__main__':
    main(sys.argv[1])
