#!/usr/bin/env python3
"""
Three corrections to the Fokker E.III's shape, in its shipped OBJs:

- the tyres, round: the source's are rings of few sides, whose corners show against the sky. Each is made anew as a
  torus of 64 sides by 16, about the same axle, as wide and as deep as the old one, on the shared rubber;
- the rudder and the elevator, thin: the source drew them as slabs 5 to 12 cm thick, where the real ones are fabric
  over a frame of steel tube 2.5 cm thick. Each is pressed toward its own middle plane until its rim is that thick;
- the compass, inside the instrument board's edge: it stood on the board's angled wing, nearer the pilot, and hung
  past the board's lower corner as he sees it. It and its glass turn to face aft, flat on the board under the
  airspeed dial, at 85% of their size, and are then made round as he sees them.

    shape.py

Run it after finishes.py, with Python's -I; needs numpy. Run it again and nothing changes.
"""
import os, sys
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(os.path.dirname(HERE)))
import rewood

FOLDER = os.path.normpath(os.path.join(HERE, '..', '..', '..', '..', 'target', 'aces', 'models', 'aircraft', 'fokker-e3'))
M = 'aircraft/fokker-e3/'
RUBBER = 'aircraft/common/rubber'
SIDES, ROUND = 64, 16           # a tyre's sides about its axle, and about its own section
TILE = 0.25                     # metres to one repeat of the rubber
RIM = 0.025                     # how thick a tail surface is, in metres
BOARD = 2.135                   # the instrument board's face, along the fuselage
COMPASS = (0.478, -0.113)       # where the compass's middle goes: up, and across the cockpit
DEEP = 0.03                     # how far the compass stands off the board, pressed flat as the other dials are
ROUND_DIAL, FOOT = 0.062, 0.428   # the compass glass's diameter once round, and its case's foot, in metres
SMALLER = 0.85                  # and how much smaller it is made, to fit under the airspeed dial
X, UP, ACROSS = 0, 1, 2


def read(path):
    body, rest = rewood.read_obj(path)
    rows = [k for k, l in enumerate(body) if l.startswith('v ')]
    v = np.array([[float(a) for a in body[k].split()[1:4]] for k in rows])
    return body, rest, rows, v


def faces_of(body, material):
    """The lines, by index, of a material's faces, and their vertices."""
    out, now = [], None
    for k, line in enumerate(body):
        if line.startswith('usemtl '):
            now = line.split()[1]
        elif line.startswith('f ') and now == material:
            out.append((k, [int(c.split('/')[0]) - 1 for c in line.split()[1:]]))
    return out


def put(body, rows, v, index):
    """Writes the vertices at `index` back, each line keeping its colour."""
    for i in index:
        body[rows[i]] = ' '.join(['v'] + ['%.5f' % a for a in v[i]] + body[rows[i]].split()[4:])


def tyre(path):
    body, rest, rows, v = read(path)
    old = faces_of(body, RUBBER)
    if not old or len(old) == 2 * SIDES * ROUND:
        return 0
    p = v[sorted({i for _, f in old for i in f})]
    centre = (p.min(0) + p.max(0)) / 2
    outer = np.hypot(p[:, X] - centre[X], p[:, UP] - centre[UP]).max()
    minor = np.ptp(p[:, ACROSS]) / 2
    major = outer - minor
    tris = np.array([v[f[:3]] for _, f in old])
    middle = tris.mean(1)
    flat = middle - centre
    ring = centre + np.stack([flat[:, X], flat[:, UP], 0 * flat[:, X]], 1) \
        / np.hypot(flat[:, X], flat[:, UP])[:, None] * major
    turn = np.sign((np.cross(tris[:, 1] - tris[:, 0], tris[:, 2] - tris[:, 0]) * (middle - ring)).sum())
    counts = {k: sum(l.startswith(k + ' ') for l in body) for k in ('v', 'vt', 'vn')}
    vs, vts, vns, faces = [], [], [], []
    for i in range(SIDES + 1):
        a = 2 * np.pi * i / SIDES
        for j in range(ROUND + 1):
            b = 2 * np.pi * j / ROUND
            n = np.array((np.cos(a) * np.cos(b), np.sin(a) * np.cos(b), np.sin(b)))
            at = centre + np.array((np.cos(a), np.sin(a), 0)) * major + n * minor
            vs.append('v %.5f %.5f %.5f 1 1 1' % tuple(at))
            vts.append('vt %.5f %.5f' % (a * major / TILE, b * minor / TILE))
            vns.append('vn %.4f %.4f %.4f' % tuple(n))
    for i in range(SIDES):
        for j in range(ROUND):
            a, b = i * (ROUND + 1) + j, (i + 1) * (ROUND + 1) + j
            for tri in ((a, b, b + 1), (a, b + 1, a + 1)):
                tri = tri if turn > 0 else tri[::-1]
                faces.append('f ' + ' '.join('%d/%d/%d' % (counts['v'] + k + 1, counts['vt'] + k + 1,
                                                           counts['vn'] + k + 1) for k in tri))
    gone = {k for k, _ in old}
    body = [l for k, l in enumerate(body) if k not in gone]
    body = [l for i, l in enumerate(body)
            if not l.startswith('usemtl ') or next((x for x in body[i + 1:] if x[:2] == 'f ' or x[:7] == 'usemtl '), '')[:2] == 'f ']
    for key, fresh in (('vn', vns), ('v', vs)):
        last = max(i for i, l in enumerate(body) if l.startswith(key + ' ')) + 1
        body[last:last] = fresh
    rewood.write_obj(path, body, rest, counts['vt'], vts, {RUBBER: faces})
    return 1


def thin(path):
    """Presses a tail surface's fabric toward its middle plane, until it is RIM thick."""
    body, rest, rows, v = read(path)
    index = sorted({i for _, f in faces_of(body, M + 'texture') for i in f})
    if not index:
        return 0
    p = v[index]
    middle = p.mean(0)
    normal = np.linalg.svd(p - middle, full_matrices=False)[2][2]
    off = (p - middle) @ normal
    thick = np.ptp(off)
    if thick < RIM * 1.2:
        return 0
    v[index] = p - np.outer(off * (1 - RIM / thick), normal)
    put(body, rows, v, index)
    open(path, 'w').write('\n'.join(body + rest) + '\n')
    return thick


def compass(path):
    """Turns the compass to face aft, flat on the board under the airspeed dial, and a little smaller."""
    body, rest, rows, v = read(path)
    own = sorted({i for _, f in faces_of(body, M + 'compass') for i in f})
    p = v[own]
    low, high = p.min(0), p.max(0)
    if high[X] > BOARD - 0.01:
        return 0
    glass = faces_of(body, M + 'glass_ffffff')
    index = set(own)
    for part in rewood.pieces([[str(i + 1) for i in f] for _, f in glass], v):      # the compass's own glass
        piece = sorted({i for k in part for i in glass[k][1]})
        if (v[piece] >= low - 0.02).all() and (v[piece] <= high + 0.02).all():
            index |= set(piece)
    index = sorted(index)
    middle = (low + high) / 2

    def turned(angle):
        c, s = np.cos(angle), np.sin(angle)
        q = v[index] - middle
        return np.stack([c * q[:, X] - s * q[:, ACROSS], q[:, UP], s * q[:, X] + c * q[:, ACROSS]], 1) * SMALLER

    angle = min(np.radians(np.arange(-80, 81)), key=lambda a: np.ptp(turned(a)[:, X]))
    q = turned(angle)
    q[:, X] *= DEEP / np.ptp(q[:, X])
    q += np.array((BOARD - 0.002, COMPASS[0], COMPASS[1])) - np.array((q[:, X].max(), (q[:, UP].min() + q[:, UP].max()) / 2,
                                                                 (q[:, ACROSS].min() + q[:, ACROSS].max()) / 2))
    v[index] = q
    put(body, rows, v, index)
    open(path, 'w').write('\n'.join(body + rest) + '\n')
    return np.degrees(angle)


def round_compass(path):
    """Makes the compass's dial round as the pilot sees it. Pressed flat, the bowl's tilted glass was an oval twice
    as wide as high: it and its case are narrowed and heightened about their middle until the glass is a circle, and
    stood on the board's lower edge."""
    body, rest, rows, v = read(path)
    own = sorted({i for _, f in faces_of(body, M + 'compass') for i in f})
    low, high = v[own].min(0), v[own].max(0)
    glass = faces_of(body, M + 'glass_ffffff')
    dial = []
    for part in rewood.pieces([[str(i + 1) for i in f] for _, f in glass], v):
        piece = sorted({i for k in part for i in glass[k][1]})
        if (v[piece] >= low - 0.02).all() and (v[piece] <= high + 0.02).all():
            dial = piece
    wide, tall = np.ptp(v[dial, ACROSS]), np.ptp(v[dial, UP])
    if not dial or wide < tall * 1.1:
        return 0
    index = sorted(set(own) | set(dial))
    middle = (low + high) / 2
    size = ROUND_DIAL / np.array((wide, tall))                  # across, and up
    v[index, ACROSS] = middle[ACROSS] + (v[index, ACROSS] - middle[ACROSS]) * size[0]
    v[index, UP] = (v[index, UP] - low[UP]) * size[1] + FOOT
    put(body, rows, v, index)
    open(path, 'w').write('\n'.join(body + rest) + '\n')
    return wide / tall


def main():
    done = []
    tyres = sum(tyre(os.path.join(FOLDER, name)) for name in ('wheels.obj', 'wheels-2.obj'))
    if tyres:
        done.append('%d tyres made round' % tyres)
    for name in ('rudder.obj', 'elevator.obj'):
        was = thin(os.path.join(FOLDER, name))
        if was:
            done.append('%s pressed from %.0f mm to %.0f' % (name[:-4], was * 1000, RIM * 1000))
    moved = compass(os.path.join(FOLDER, 'fokker-e3.obj'))
    if moved:
        done.append('the compass turned %.0f degrees onto the board' % moved)
    if round_compass(os.path.join(FOLDER, 'fokker-e3.obj')):
        done.append('the compass made round')
    print('; '.join(done) or 'the shapes are as they should be')


if __name__ == '__main__':
    main()
