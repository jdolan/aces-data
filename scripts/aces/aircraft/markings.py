"""Do an aircraft's ribs run on under its crosses and roundels, and across the joins of a surface's pieces?

    python3 -I -B scripts/aces/aircraft/markings.py [--pieces] <aircraft>...

A surface can lie on its sheet in several pieces: a cross or a roundel as a piece of its own over the cloth, an
aileron's top in strips. A relief that draws each piece as a surface leaves the marking flat, or draws it taut at an
edge that the cloth does not have. This reads each normal map back, turns every texel's slope to the aircraft's own
axes by its place on the model, and knows nothing of any aircraft's ribs. Of every sheet it says two things:

- markings: the pieces that lie over a larger piece (within OVER of it, facing the same way), and of those that lie
  over relief, which do not follow it: the slope of the piece against the slope of the cloth under it, texel by
  texel (`follows`, 1 is wholly; `deep`, how deep against the cloth's).
- joins: where two pieces of one part meet edge to edge on the model and lie the same way, the slope a few texels
  in from the edge, on either side. It should be the same cloth; the length of the joins where it is not. A hinge
  (two parts) and a corner are edges of the cloth, and are not joins.

It changes nothing. With --pieces it names each piece at fault by its rows and columns on the sheet.
"""
import glob, os, sys
import numpy as np
from PIL import Image
from scipy import ndimage
from scipy.spatial import cKDTree

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path[:0] = [os.path.join(HERE, '..')]
import acskinbake as ab

ROOT = os.path.normpath(os.path.join(HERE, '..', '..', '..'))
OVER = 0.03                             # a marking lies this near the cloth under it, at the most
LEAST = 150                             # a piece of fewer texels is not judged
RELIEF = 0.008                          # a slope under this, as a whole piece's, is no relief to follow
FOLLOWS, DEEP = 0.7, (0.5, 2.0)         # a marking follows the cloth under it this well, and is this deep against it


def slopes(b, path):
    """Each texel's slope as the normal map has it, a vector in the aircraft's axes that points uphill."""
    image = Image.open(path).convert('RGB')
    n = np.asarray(image).astype(np.float32) / 127.5 - 1

    def along(axis):
        step = np.roll(b.P, -1, axis) - b.P
        size = np.linalg.norm(step, axis=2, keepdims=True)
        ok = b.inside & np.roll(b.inside, -1, axis) & (size[..., 0] < 0.08)
        return np.where(ok[..., None], step / np.maximum(size, 1e-9), 0), ok

    (tu, oku), (tv, okv) = along(1), along(0)
    face = np.cross(tu, tv)                                          # the face's own normal, not its corners' smoothed
    face /= np.maximum(np.linalg.norm(face, axis=2, keepdims=True), 1e-9)
    return -(n[..., 0:1] * tu + n[..., 1:2] * tv) / np.maximum(n[..., 2:3], 0.2), oku & okv, face


def where(b, r, c):
    """Where texels lie on the aircraft, in words for a person to find them."""
    p, n = b.P[r, c], b.N[r, c].mean(0)
    return 'x %.2f..%.2f y %.2f..%.2f z %.2f..%.2f facing (%.1f %.1f %.1f) of %s' % (
        p[:, 0].min(), p[:, 0].max(), p[:, 1].min(), p[:, 1].max(), p[:, 2].min(), p[:, 2].max(), n[0], n[1], n[2],
        b.files[int(np.bincount(b.part[r, c]).argmax())])


def sheet(directory, files, name, verbose):
    path = os.path.join(directory, name + '_norm.jpg')
    b = ab.bake(directory, files, (name, ), Image.open(path).size)
    if not b.inside.any():
        return None
    g, ok, face = slopes(b, path)
    labels, count = ndimage.label(b.inside)
    sizes = np.bincount(labels.ravel())
    texel = float(np.median(np.maximum(b.su, b.sv)[b.inside]))
    core = ndimage.binary_erosion(b.inside, iterations=2) & ok
    strength = np.sqrt(ndimage.mean((g * g).sum(2), labels * core, np.arange(count + 1)))
    strength = np.nan_to_num(strength)
    rows, cols = np.nonzero(core)
    lab = labels[rows, cols]
    pick = (rows % 2 == 0) & (cols % 2 == 0)
    out = dict(name=name, pieces=int((sizes[1:] >= LEAST).sum()), markings=0, over_relief=0, astray=0, area=0.0,
               astray_area=0.0, joins=0.0, broken=0.0, lines=[])

    # markings: a piece over a piece at least twice its size
    marking = np.zeros(count + 1, bool)
    reach = max(OVER, 3 * texel)
    trees = {}
    for i in np.argsort(sizes[1:])[::-1] + 1:
        if sizes[i] < LEAST or sizes[i] * 2 > sizes[1:].max():
            continue
        tier = int(np.ceil(np.log(2.0 * sizes[i]) / np.log(3.0)))
        if tier not in trees:
            keep = pick & (sizes[lab] >= 3.0 ** tier)
            trees[tier] = (cKDTree(b.P[rows[keep], cols[keep]]), rows[keep], cols[keep]) if keep.any() else None
        if trees[tier] is None:
            continue
        tree, tr, tc = trees[tier]
        mine = lab == i
        if mine.sum() > 4000:
            mine &= pick
        r, c = rows[mine], cols[mine]
        if not len(r):
            continue
        far, at = tree.query(b.P[r, c], distance_upper_bound=reach)
        found = np.isfinite(far)
        if found.any():
            found[found] &= (b.N[r[found], c[found]] * b.N[tr[at[found]], tc[at[found]]]).sum(1) > 0.9
        if found.mean() < 0.7:
            continue
        marking[i] = True
        scale = sizes[i] * texel * texel
        out['markings'] += 1
        out['area'] += scale
        a, under = g[r[found], c[found]], g[tr[at[found]], tc[at[found]]]
        deep_under = float(np.sqrt((under * under).sum(1).mean()))
        if deep_under < RELIEF:
            continue
        out['over_relief'] += 1
        deep = float(np.sqrt((a * a).sum(1).mean())) / deep_under
        follows = float((a * under).sum() / max(np.sqrt((a * a).sum() * (under * under).sum()), 1e-9))
        if follows < FOLLOWS or not DEEP[0] < deep < DEEP[1]:
            out['astray'] += 1
            out['astray_area'] += scale
            box = ndimage.find_objects((labels == i).astype(np.int8))[0]
            out['lines'].append((scale, 'marking rows %d-%d cols %d-%d, %.3f m2: follows %.2f, deep %.2f, %s' % (
                box[0].start, box[0].stop, box[1].start, box[1].stop, scale, follows, deep, where(b, r, c))))

    # joins: the texels three in from a piece's edge, against another piece's that lie beside them on the model
    ring = ndimage.binary_erosion(b.inside, iterations=3) & ~ndimage.binary_erosion(b.inside, iterations=4) & ok
    ring &= ~marking[labels]
    r, c = np.nonzero(ring)
    if len(r):
        tree = cKDTree(b.P[r, c])
        far, at = tree.query(b.P[r, c], k=40, distance_upper_bound=9 * texel)
        other = np.isfinite(far) & (labels[r, c][np.minimum(at, len(r) - 1)] != labels[r, c][:, None])
        first = other.argmax(1)
        has = other.any(1)
        j = at[np.arange(len(r)), first]
        j = np.where(has, j, 0)
        # the same part, and faces that lie the same way: a hinge or a corner is an edge of the cloth
        has &= (np.abs((face[r, c] * face[r[j], c[j]]).sum(1)) > 0.97) & (b.part[r, c] == b.part[r[j], c[j]])
        apart = np.linalg.norm(g[r, c] - g[r[j], c[j]], axis=1)
        typical = np.maximum(np.maximum(strength[labels[r, c]], strength[labels[r[j], c[j]]]), 0.02)
        broken = has & (apart > 0.75 * typical)
        out['joins'] = float(has.sum() * texel / 2)
        pairs = {}
        for a_, b_, bad in zip(labels[r, c][has], labels[r[j], c[j]][has], broken[has]):
            key = (min(a_, b_), max(a_, b_))
            n, k = pairs.get(key, (0, 0))
            pairs[key] = (n + 1, k + int(bad))
        for (p, q), (n, k) in pairs.items():
            if n * texel / 2 >= 0.15 and k >= 0.3 * n:
                out['broken'] += n * texel / 2
                box = ndimage.find_objects((labels == p).astype(np.int8))[0]
                both = has & (np.minimum(labels[r, c], labels[r[j], c[j]]) == p) & (
                    np.maximum(labels[r, c], labels[r[j], c[j]]) == q)
                out['lines'].append((n * texel / 2, 'join of %.2f m at rows %d-%d cols %d-%d: %d%% of it differs, %s' % (
                    n * texel / 2, box[0].start, box[0].stop, box[1].start, box[1].stop, 100 * k // n,
                    where(b, r[both], c[both]))))
    return out


def aircraft(name, verbose=False):
    directory = os.path.join(ROOT, 'target', 'aces', 'models', 'aircraft', name)
    files = sorted(os.path.basename(f) for f in glob.glob(os.path.join(directory, '*.obj')) if '-lod' not in f)
    total = dict(astray=0, astray_area=0.0, broken=0.0)
    for path in sorted(glob.glob(os.path.join(directory, '*_norm.jpg'))):
        out = sheet(directory, files, os.path.basename(path)[:-len('_norm.jpg')], verbose)
        if out is None or (not out['markings'] and not out['joins']):
            continue
        print('%-20s %-12s %4d pieces; markings %3d (%.2f m2), over relief %3d, astray %3d (%.2f m2); joins %6.2f m, '
              'differ %6.2f m' % (name, out['name'], out['pieces'], out['markings'], out['area'], out['over_relief'],
                                  out['astray'], out['astray_area'], out['joins'], out['broken']))
        for key in total:
            total[key] += out[key]
        if verbose:
            for _, line in sorted(out['lines'], reverse=True)[:10]:
                print('      ' + line)
    print('%-20s in all: %d markings astray, %.2f m2; %.2f m of joins differ' % (
        name, total['astray'], total['astray_area'], total['broken']))
    sys.stdout.flush()
    return total


if __name__ == '__main__':
    names = [a for a in sys.argv[1:] if not a.startswith('--')]
    for name in names:
        aircraft(name, '--pieces' in sys.argv)
