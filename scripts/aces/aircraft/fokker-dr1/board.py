#!/usr/bin/env python3
"""
The pale grey slab under the Fokker Dr.I pilot's nose is no instrument board: the Dr.I had none, its few
instruments stand about the cockpit, and the slab is the ammunition box between the guns' butts, a box of 32
triangles 21 cm long, 33 high and 57 wide, whose top is 37 cm below the eye and half a metre ahead of it. The
source paints it with `dirtmap_808080`, a flat grey of blotches with no relief, which the cockpit's light
turns nearly white. The box was of aluminium sheet, as a replica's is, so its faces move to the cockpit's own
brushed aluminium, `brushed_alloy_a3a5a0`, which has a normal map and a specular one. They keep their
vertices, texture coordinates and normals: only their material changes.

    board.py [FOLDER] [--to MATERIAL] [--dry]

FOLDER is the model's (default target/aces/models/aircraft/fokker-dr1); MATERIAL is one of that folder's, by
its bare name (default brushed_alloy_a3a5a0; `wood1` makes a plywood box); --dry prints and writes nothing.

`brushed_alloy_a3a5a0` is among model.cfg's internal faces, drawn from the cockpit alone, as the stick, the
seat's frame and the rest of the cockpit's contents are; `dirtmap_808080` is not. Name a material that is not
internal (`brushed_alloy_595959`, `wood1`) if the box must be seen from outside.

The box is found by its shape, not by line numbers: the piece of `dirtmap_808080`, joined at its corners,
that spans more than 40 cm across the fuselage and 20 cm in height, with its top above 0.45, and any flat
panel of that material that lies inside it (its partition). The faces go to the end of MATERIAL's own group,
or to a new group, always before acleather.py's mark; no `v`, `vt` or `vn` line is added, removed or moved,
so the block after the mark keeps its numbering. Run it again and nothing moves: the box is no longer of
`dirtmap_808080`. A fresh conversion brings the box back, so run it after convert and before acleather.py or
after it, either way.

Run with Python's -I. Needs nothing but Python.
"""
import os, sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.normpath(os.path.join(HERE, '..', '..', '..', '..'))
FOLDER = os.path.join(ROOT, 'target', 'aces', 'models', 'aircraft', 'fokker-dr1')
MODEL = 'fokker-dr1.obj'
PREFIX = 'aircraft/fokker-dr1/'
FROM = 'dirtmap_808080'
TO = 'brushed_alloy_595959'

# acleather.py's mark, spelled here so that this script imports nothing; the two must stay alike.
MARK = '# acleather.py: the cockpit rims, moved to their leather. Each rim\'s faces follow its "from" line.'

X, UP, ACROSS = 0, 1, 2             # an OBJ's axes: toward the nose, up, toward the left wing
EPS = 0.002                         # metres


def pieces(faces, v):
    """Faces (line index, [position indices]) as pieces joined at their corners' positions."""
    parent = {}

    def find(a):
        while parent.setdefault(a, a) != a:
            parent[a] = parent[parent[a]]
            a = parent[a]
        return a

    def key(i):
        return tuple(round(c, 4) for c in v[i])

    for _, corners in faces:
        for c in corners[1:]:
            parent[find(key(c))] = find(key(corners[0]))
    out = {}
    for face in faces:
        out.setdefault(find(key(face[1][0])), []).append(face)
    return list(out.values())


def bounds(piece, v):
    points = [v[c] for _, corners in piece for c in corners]
    return [min(p[a] for p in points) for a in range(3)], [max(p[a] for p in points) for a in range(3)]


def is_box(lo, hi):
    """The ammunition box: wide, tall, and its top just under the guns."""
    return hi[ACROSS] - lo[ACROSS] > 0.40 and hi[UP] - lo[UP] > 0.20 and hi[UP] > 0.45 and hi[X] - lo[X] > 0.10


def main():
    args = [a for a in sys.argv[1:] if not a.startswith('--')]
    dry = '--dry' in sys.argv
    to = TO
    if '--to' in sys.argv:
        to = sys.argv[sys.argv.index('--to') + 1]
        args.remove(to)
    folder = args[0] if args else FOLDER
    path = os.path.join(folder, MODEL)
    if not os.path.exists(os.path.join(folder, to + '.mat')):
        sys.exit('board.py: no %s.mat in %s' % (to, folder))

    text = open(path).read()
    lines = text.rstrip('\n').split('\n')
    k = lines.index(MARK) if MARK in lines else len(lines)
    body, rest = lines[:k], lines[k:]

    v, faces, material = [], [], None
    for i, s in enumerate(body):
        if s.startswith('v '):
            v.append([float(a) for a in s.split()[1:4]])
        elif s.startswith('usemtl '):
            material = s.split()[1]
        elif s.startswith('f ') and material == PREFIX + FROM:
            faces.append((i, [int(c.split('/')[0]) - 1 for c in s.split()[1:]]))

    parts = [(p, bounds(p, v)) for p in pieces(faces, v)]
    boxes = [(p, b) for p, b in parts if is_box(*b)]
    if not boxes:
        print('board.py: no ammunition box of %s in %s: nothing moved (it has been moved already, or the '
              'model has changed)' % (FROM, path))
        return
    if len(boxes) > 1:
        sys.exit('board.py: %d pieces of %s look like the ammunition box; not guessing' % (len(boxes), FROM))
    box, (lo, hi) = boxes[0]
    moved = list(box)
    print('board.py: the ammunition box, %d faces of %s: x %.3f to %.3f, up %.3f to %.3f, across %.3f to %.3f'
          % (len(box), FROM, lo[X], hi[X], lo[UP], hi[UP], lo[ACROSS], hi[ACROSS]))
    for p, (plo, phi) in parts:
        inside = all(plo[a] > lo[a] - EPS and phi[a] < hi[a] + EPS for a in range(3))
        flat = min(phi[a] - plo[a] for a in range(3)) < EPS
        if p is not box and inside and flat and len(p) <= 4:
            moved += p
            print('board.py: a panel inside it, %d faces: x %.3f to %.3f, up %.3f to %.3f, across %.3f to %.3f'
                  % (len(p), plo[X], phi[X], plo[UP], phi[UP], plo[ACROSS], phi[ACROSS]))

    gone = {i for i, _ in moved}
    taken = [body[i] for i in sorted(gone)]
    # Where they go: after the last face of the material's own group, else in a new group at the body's end.
    material, last = None, None
    for i, s in enumerate(body):
        if s.startswith('usemtl '):
            material = s.split()[1]
        elif s.startswith('f ') and material == PREFIX + to:
            last = i
    out = []
    for i, s in enumerate(body):
        if i not in gone:
            out.append(s)
        if i == last:
            out += taken
    if last is None:
        while out and out[-1] == '':
            out.pop()
        out += ['usemtl ' + PREFIX + to] + taken
    # A group of the old material left with no face (the box was not the whole of it, but be sure).
    kept = []
    for i, s in enumerate(out):
        if s.startswith('usemtl '):
            following = next((t for t in out[i + 1:] if t.startswith(('f ', 'usemtl '))), None)
            if following is None or following.startswith('usemtl '):
                if not any(t.startswith('#') for t in out[i + 1:i + 2]):
                    continue
        kept.append(s)
    out = kept

    print('board.py: %d faces from %s to %s%s' % (len(taken), FROM, to, ', not written (--dry)' if dry else ''))
    if not dry:
        with open(path, 'w') as f:
            f.write('\n'.join(out + rest) + '\n')


if __name__ == '__main__':
    main()
