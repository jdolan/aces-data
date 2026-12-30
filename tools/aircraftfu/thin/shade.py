"""shade.py BEFORE_DIR AFTER_DIR [PART...]: how far the shading and the paint of each part moved between two copies of
an aircraft's folder, the model as it was and as it is thinned: over places on the triangles that are drawn now, the
normal that the game would shade by there (the corners' normals, weighed and made a unit) against the one at the
nearest place of the surface as it was, and the texture coordinate likewise. A corner that acthin's flatten() takes
out moves neither, by its rule; where one did, a long triangle is lit as another would be. Says for each part the
share of its area that is over half a degree off and over two degrees, the most, and where; and in brackets the same
measure of the part as it was against itself, which is the measure's own noise: where small things lie on a skin, a
place on the skin is now and then held against one of them. What a part reads over its noise moved. CPU only.
ACES_SCRIPTS names the scripts' folder, if not the thinning worktree's."""
import glob
import os
import sys

sys.path[:0] = [os.environ.get('ACES_SCRIPTS', os.path.join(os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..', '..'), 'tools', 'aircraftfu', 'convert'))]
import numpy as np
import acthin
from scipy.spatial import cKDTree

STEP, MOST = 0.01, 24          # a place every centimetre of a triangle, or so many to its longest side
REACH = 0.0005                 # a place farther than this from the surface as it was is not measured, in metres
MEET = 0.00025                 # and triangles this much farther than the nearest are at the place too: FLAT and a little


def grid(n):
    return np.array([[i, j, n - i - j] for i in range(n + 1) for j in range(n + 1 - i)], float) / n


def places(P, step, most):
    """Places over each triangle, their weights of its corners, which triangle each is on and the area each stands for."""
    sides = np.linalg.norm(P - np.roll(P, 1, axis=1), axis=2).max(axis=1)
    area = 0.5 * np.linalg.norm(np.cross(P[:, 1] - P[:, 0], P[:, 2] - P[:, 0]), axis=1)
    count = np.clip(np.ceil(sides / step), 1, most).astype(int)
    W, on, stands = [], [], []
    for n in np.unique(count):
        g = grid(n)
        mine = np.nonzero(count == n)[0]
        W.append(np.tile(g, (len(mine), 1)))
        on.append(np.repeat(mine, len(g)))
        stands.append(np.repeat(area[mine] / len(g), len(g)))
    return np.concatenate(W), np.concatenate(on), np.concatenate(stands)


def weights(p, a, b, c):
    """Each point's weights of its triangle's corners, at the place in the triangle nearest it, and how far that is."""
    e1, e2, r = b - a, c - a, p - a
    d11, d12, d22 = (e1 * e1).sum(1), (e1 * e2).sum(1), (e2 * e2).sum(1)
    den = np.maximum(d11 * d22 - d12 * d12, 1e-30)
    u = (d22 * (r * e1).sum(1) - d12 * (r * e2).sum(1)) / den
    v = (d11 * (r * e2).sum(1) - d12 * (r * e1).sum(1)) / den
    w = np.clip(np.stack([1 - u - v, u, v], axis=1), 0, 1)
    w /= w.sum(axis=1)[:, None]
    q = w[:, :1] * a + w[:, 1:2] * b + w[:, 2:] * c
    return w, np.linalg.norm(q - p, axis=1)


def part(before, after):
    a, b = acthin.Mesh(before), acthin.Mesh(after)
    if not len(a.f) or not len(b.f):
        return None
    PA, PB = a.v[a.f[:, :, 0]], b.v[b.f[:, :, 0]]
    NA, NB = a.vn[a.f[:, :, 2]], b.vn[b.f[:, :, 2]]
    TA, TB = a.vt[a.f[:, :, 1]], b.vt[b.f[:, :, 1]]
    WA, onA, _ = places(PA, 0.004, 96)
    tree = cKDTree(np.einsum('pk,pkx->px', WA, PA[onA]))
    WB, onB, stands = places(PB, STEP, MOST)
    at = np.einsum('pk,pkx->px', WB, PB[onB])
    nb = np.einsum('pk,pkx->px', WB, NB[onB])
    nb /= np.maximum(np.linalg.norm(nb, axis=1), 1e-30)[:, None]
    tb = np.einsum('pk,pkx->px', WB, TB[onB])
    faceB = np.cross(PB[:, 1] - PB[:, 0], PB[:, 2] - PB[:, 0])[onB]
    near = tree.query(at, 24)[1]
    faceA = np.cross(PA[:, 1] - PA[:, 0], PA[:, 2] - PA[:, 0])
    fars, angs, uvs = [], [], []
    for k in range(near.shape[1]):
        t = onA[near[:, k]]
        w, far = weights(at, PA[t, 0], PA[t, 1], PA[t, 2])
        # the surface as it was, facing as this one does: not the other face of a sheet
        fars.append(np.where((faceA[t] * faceB).sum(1) > 0, far, np.inf))
        na = np.einsum('pk,pkx->px', w, NA[t])
        na /= np.maximum(np.linalg.norm(na, axis=1), 1e-30)[:, None]
        angs.append(np.degrees(np.arccos(np.clip((na * nb).sum(1), -1, 1))))
        uvs.append(np.abs(np.einsum('pk,pkx->px', w, TA[t]) - tb).max(axis=1))
    fars, angs, uvs = np.array(fars), np.array(angs), np.array(uvs)
    best = fars.min(axis=0)
    # of the triangles within the thinning's reach of the nearest, the one that agrees best: several meet at an edge,
    # each with its own shading and its own paint
    among = fars <= best[None] + MEET
    angle = np.where(among, angs, np.inf).min(axis=0)
    paint = np.where(among, uvs, np.inf).min(axis=0)
    ok = best <= REACH
    return at[ok], angle[ok], paint[ok], stands[ok], float(stands.sum()), len(a.f), len(b.f)


def main():
    before, after = sys.argv[1].rstrip('/'), sys.argv[2].rstrip('/')
    only = sys.argv[3:]
    total = 0
    for path in sorted(glob.glob(after + '/*.obj')):
        name = os.path.basename(path)
        if only and name[:-4] not in only:
            continue
        if not os.path.exists(before + '/' + name):
            continue
        out = part(before + '/' + name, path)
        if out is None:
            continue
        at, angle, paint, stands, area, was, now = out
        if not len(at):
            continue
        half, two = stands[angle > 0.5].sum(), stands[angle > 2].sum()
        texel = stands[paint > 0.00049].sum()                 # a texel of 2048
        noise = [0.0, 0.0, 0.0]
        if was != now:
            _, angle0, paint0, stands0 = part(before + '/' + name, before + '/' + name)[:4]
            noise = [stands0[angle0 > 0.5].sum(), stands0[angle0 > 2].sum(), stands0[paint0 > 0.00049].sum()]
        moved = max(half - noise[0], 0)
        total += moved
        flag = '  <--' if moved > 0.005 or max(two - noise[1], 0) > 0.001 or max(texel - noise[2], 0) > 0.005 else ''
        over = angle > 0.5
        worst = int(np.argmax(np.where(over, stands, 0))) if over.any() else 0
        print('%-24s %6d -> %6d  %7.3f m2; over 0.5 deg %7.0f cm2 (%6.0f), over 2 deg %7.0f cm2 (%6.0f), paint over a texel %7.0f cm2 (%6.0f); such as %.1f deg at %.3f %.3f %.3f%s' % (
            name, was, now, area, half * 1e4, noise[0] * 1e4, two * 1e4, noise[1] * 1e4, texel * 1e4, noise[2] * 1e4, angle[worst], *at[worst], flag))
    print('over half a degree and over the noise, in all: %.0f cm2' % (total * 1e4))


if __name__ == '__main__':
    main()
