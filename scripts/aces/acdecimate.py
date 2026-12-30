#!/usr/bin/env python3
"""
Collapses an aircraft's triangles with Blender, as far as leaves each surface within a limit of where it was (Jay,
27 December: 250,000 triangles an aircraft at most, the cockpit's with them; acthin.py first, which takes only what
nobody can see, and this for an aircraft that is still over). No part is dropped. How near each aircraft's
materials are kept is in WITHIN, which Jay picks from pictures at two or three strengths:

    acdecimate.py AIRCRAFT [PART.obj ...] [--within MM] [MATERIAL=MM ...] [--report] [--verbose]

Each material of each OBJ is collapsed alone, in these steps:

  - its points that all but touch are made one: a third of the Sopwith Triplane's fabric was triangles lower than
    a millimetre. A face and the twin drawn behind it, which share their points, are parted first, and in Blender
    only vertexes whose faces look the same way are made one, each corner keeping its paint;
  - each connected thing is taken by itself. A small thing is kept nearer than the limit, to a quarter of its own
    thickness, so that a wire stays a wire; one too thin for the limit halved four times, or of fewer than two
    dozen triangles, is left as it is;
  - Blender's Decimate modifier collapses the rest at the least ratio that keeps all but one old corner in a
    thousand within the limit, and none beyond three times it. Held where they are: the vertexes of a rim, so that
    no sheet parts from its neighbour and no lip leaves its hinge; those where the paint has a seam; and those that
    another material meets. Where a stronger try goes beyond the limit the vertexes there are held too, and the
    ratio is sought again: Blender takes first the narrow strips, which cost it least and go farthest;
  - then the paint: where a new triangle's paint has slipped more than four limits along the surface, the
    vertexes there are held and the ratio is sought again. A flat sheet takes a triangle metres long within any
    limit, drawn across every place where the paint's mapping turns;
  - what came back is tried. A surface more than 2% of which has no face where it had one, or wears paint from
    too far away, is left as it was, and that is said: LEFT AS IT IS. The distances above ask nothing of either;
  - the paint's coordinates come back from Blender; each corner's normal and grey come from the place on the old
    surface that lies there and faces as it does. Corners at one point with the same paint and shading are then
    made one vertex, as the game shares a vertex among corners whose values are equal.

Left as they are: the materials that `model.cfg` shows the aircraft's own pilot alone, which are his cockpit, and
the glass. The instruments that acfittings.py sets in a cockpit are collapsed where they are kept, once for every
aircraft that takes them, by aircraft/sopwith-triplane/cockpit.py, which calls collapse() for itself.

Run it last, after acthin.py, with Python's -I; needs numpy, scipy and Blender (BLENDER names it, if it is not in
/Applications or on the path). It leaves the GPU alone. An OBJ collapsed once is marked, and isn't collapsed again:
to change a strength, bring back the thinned OBJs and run it again. --within keeps every material that near, and
MATERIAL=MM one of them, in place of WITHIN; --report counts and writes nothing; --verbose says what was done to
each material.
"""
import fnmatch, os, shutil, subprocess, sys, tempfile
import numpy as np
from scipy.sparse import coo_matrix
from scipy.sparse.csgraph import connected_components

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..', 'tools', 'aircraftfu', 'convert'))
import acthin

# How near its old surface each aircraft's materials are kept, in millimetres. '*' is every material not named
WITHIN = {
    # the Caudrons' rotary engine, one model in three places and three quarters of each aircraft: at 2 mm its
    # cooling fins waver only with one cylinder filling the screen (Jay, 27 December, from 0.5, 1 and 2 mm)
    'caudron-g3': {'engine': 2.0},
    'caudron-g4': {'engine': 2.0},
}

COLLAPSED = '# acdecimate.py: collapsed'
SHEET = 0.0002           # a thing thinner than this is a sheet, which has no thickness to lose
HALVINGS = 4             # a thing may be kept to the limit halved this many times; a thinner one is left as it is
FEWEST = 24              # and a thing of fewer triangles than this is left as it is
WELD = 0.0001            # points this near are one point, or a quarter of the limit if that is less, in metres
CLEAN = 0.0003           # Blender makes one of the points this near, or six tenths of the limit if that is less
SEAM = 0.00012           # a vertex whose corners differ by more than this in their paint is on a seam of it
TEXEL = 1 / 8192.0       # corners at a point whose paint is within this are one vertex's
LEAN = 0.02              # and whose normals are: about a degree
LOST = 0.02              # a surface is left as it is if more of it than this has no face where it had one
PAINT = 4                # the paint may slip this many limits along the surface: 4 mm of a wing kept within 1 mm
SMEARED = 0.02           # and a surface is left as it is if it slipped further over more of it than this


def blender_path():
    """Where Blender is."""
    for path in (os.environ.get('BLENDER'), '/Applications/Blender.app/Contents/MacOS/Blender',
                 shutil.which('blender'), shutil.which('Blender')):
        if path and os.path.exists(path):
            return path
    sys.exit('acdecimate.py needs Blender: install it, or name it in BLENDER')


def welded(points, near):
    """Each point's stand-in: the first of the points that lie within `near` of it, through one another."""
    from scipy.spatial import cKDTree
    pairs = cKDTree(points).query_pairs(near, output_type='ndarray')
    if not len(pairs):
        return np.arange(len(points))
    label = connected_components(coo_matrix((np.ones(len(pairs)), (pairs[:, 0], pairs[:, 1])),
                                            shape=(len(points), len(points))), directed=False)[1]
    first = np.full(label.max() + 1, len(points))
    np.minimum.at(first, label, np.arange(len(points)))
    return first[label]


def sides(t, normal, size):
    """Numbers the corners of the triangles so that at each point there are at most two vertexes: one for the faces
    that look the way its largest triangle does, or across it, and one for those that look back the other way, as
    the twin drawn behind a face does. The fans of triangles about a point are broken in these models, by slivers
    and by layers that lie upon one another, and walking them from edge to edge finds a dozen vertexes where there
    is one surface. Returns each corner's vertex."""
    point = t.reshape(-1)
    owner = np.repeat(np.arange(len(t)), 3)
    order = np.lexsort((-size[owner], point))                     # by point, its largest triangle first
    first = np.concatenate([[True], point[order][1:] != point[order][:-1]])
    lead = np.zeros(int(point.max()) + 1, np.int64)
    lead[point[order][first]] = owner[order][first]
    back = (normal[owner] * normal[lead[point]]).sum(axis=1) < -0.2
    return (point * 2 + back).reshape(-1, 3)


def things(vertex, points):
    """The things that the triangles make up, each the triangles joined through their vertexes, and how thick each
    is: across its thinnest way, by the spread of its points. Returns each triangle's thing, and each thing's
    thickness and number of triangles."""
    n = int(vertex.max()) + 1
    rows = np.concatenate([vertex[:, 0], vertex[:, 1]])
    cols = np.concatenate([vertex[:, 1], vertex[:, 2]])
    label = connected_components(coo_matrix((np.ones(len(rows)), (rows, cols)), shape=(n, n)), directed=False)[1]
    ids, thing = np.unique(label[vertex[:, 0]], return_inverse=True)
    which = np.repeat(thing, 3)
    p = points.reshape(-1, 3)
    count = np.bincount(which, minlength=len(ids)).astype(float)
    mean = np.stack([np.bincount(which, p[:, k], len(ids)) for k in range(3)], axis=1) / count[:, None]
    q = p - mean[which]
    spread = np.zeros((len(ids), 3, 3))
    for i in range(3):
        for j in range(3):
            spread[:, i, j] = np.bincount(which, q[:, i] * q[:, j], len(ids)) / count
    least = np.linalg.eigvalsh(spread)[:, 0]
    return thing, 2.8 * np.sqrt(np.maximum(least, 0)), np.bincount(thing, minlength=len(ids))


def blender(co, tris, uv, limit, seams):
    """Blender's collapse of one mesh, by acdecimate_bl.py: what it wrote."""
    with tempfile.TemporaryDirectory() as folder:
        np.savez(folder + '/in.npz', co=co, tris=tris, uv=uv, limit=limit, clean=min(CLEAN, 0.6 * limit), seams=seams,
                 tear=SEAM, slide=PAINT * limit)
        out = subprocess.run([blender_path(), '--background', '--factory-startup', '--python',
                              os.path.join(HERE, 'acdecimate_bl.py'), '--', folder + '/in.npz', folder + '/out.npz'],
                             capture_output=True, text=True)
        if not os.path.exists(folder + '/out.npz'):
            sys.exit(out.stdout[-3000:] + out.stderr[-3000:])
        got = np.load(folder + '/out.npz')
        return {k: got[k] for k in got.files}


def weights(p, a, b, c):
    """Where the point lies in the triangle, as the weight of each corner."""
    ab, ac, ap = b - a, c - a, p - a
    d00, d01, d11 = (ab * ab).sum(1), (ab * ac).sum(1), (ac * ac).sum(1)
    d20, d21 = (ap * ab).sum(1), (ap * ac).sum(1)
    det = np.maximum(d00 * d11 - d01 * d01, 1e-30)
    v, w = np.clip((d11 * d20 - d01 * d21) / det, 0, 1), np.clip((d00 * d21 - d01 * d20) / det, 0, 1)
    over = np.maximum(v + w, 1)
    v, w = v / over, w / over
    return np.stack([1 - v - w, v, w], axis=1)


def collapse(mesh, material, limit, where=None):
    """Collapses the material's triangles as far as the limit, in metres, allows: all of them, or those that `where`
    marks, the rest staying as they are with the points that the two share. Returns what was done, as lines."""
    groups = [g for g in range(len(mesh.groups)) if mesh.material(g).split('/')[-1] == material]
    mine = np.isin(mesh.group, groups)
    if where is not None:
        mine &= where
    if not mine.any():
        return []
    # the material's points that all but touch are one: a strip of slivers between two sheets closes, and they join
    used = np.unique(mesh.f[mine][:, :, 0])
    stand = np.arange(len(mesh.v))
    stand[used] = used[welded(mesh.v[used], min(WELD, limit / 4))]
    t = stand[mesh.f[mine][:, :, 0]]
    flat = (t[:, 0] == t[:, 1]) | (t[:, 1] == t[:, 2]) | (t[:, 2] == t[:, 0])
    gone = np.nonzero(mine)[0][flat]
    mine[gone] = False
    if not mine.any():
        return []
    f = mesh.f[mine].copy()
    f[:, :, 0] = t[~flat]
    t = f[:, :, 0]
    corners = mesh.v[t]
    normal = np.cross(corners[:, 1] - corners[:, 0], corners[:, 2] - corners[:, 0])
    size = np.linalg.norm(normal, axis=1)
    normal /= np.maximum(size, 1e-30)[:, None]
    vertex = np.unique(sides(t, normal, size), return_inverse=True)[1].reshape(-1, 3)
    thing, thick, count = things(vertex, corners)
    # held where they are, besides the rims, which Blender is told of once the slivers are gone: the vertexes where
    # the paint has a seam, whose corners differ in their paint, and those at a point that another material uses.
    # So no paint is drawn across a seam, and no surface parts from its neighbour
    a = vertex.reshape(-1)
    paint = mesh.vt[f[:, :, 1]].reshape(-1, 2)
    low, high = np.full((int(vertex.max()) + 1, 2), np.inf), np.full((int(vertex.max()) + 1, 2), -np.inf)
    np.minimum.at(low, a, paint)
    np.maximum.at(high, a, paint)
    seams = (high - low).max(axis=1) > SEAM
    point = np.zeros(len(seams), np.int64)
    point[a] = t.reshape(-1)
    shared = np.zeros(len(mesh.v), bool)
    shared[np.unique(stand[mesh.f[~mine][:, :, 0]])] = True
    seams |= shared[point]
    # each thing's own limit: the limit, or a quarter of its thickness if that is less, as the limit halved some times
    own = np.where(thick < SHEET, limit, np.minimum(limit, thick / 4))
    halved = np.ceil(np.log2(limit / np.maximum(own, 1e-12)) - 1e-9).astype(int)
    halved[(count < FEWEST) | (halved > HALVINGS)] = -1                          # left as it is
    lines, left, made = [], halved[thing] < 0, []
    for h in sorted(set(halved[halved >= 0])):
        chosen = halved[thing] == h
        ids, index, inverse = np.unique(vertex[chosen].reshape(-1), return_index=True, return_inverse=True)
        got = blender(corners[chosen].reshape(-1, 3)[index], inverse.reshape(-1, 3), mesh.vt[f[chosen][:, :, 1]],
                      limit / 2 ** h, seams[ids])
        co2, tris2, uv2 = got['co'], got['tris'], got['uv']
        area = np.linalg.norm(np.cross(co2[tris2[:, 1]] - co2[tris2[:, 0]], co2[tris2[:, 2]] - co2[tris2[:, 0]]), axis=1)
        whole = area > 1e-12
        tris2, uv2, source, at, slip = tris2[whole], uv2[whole], got['source'][whole], got['at'][whole], got['slip'][whole]
        slid = got['slid'][whole]
        # each corner's normal and grey, from the old triangle that lies there
        was = f[chosen][source.reshape(-1)]
        w = weights(at.reshape(-1, 3), *(mesh.v[was[:, k, 0]] for k in range(3)))
        vn = (mesh.vn[was[:, :, 2]] * w[:, :, None]).sum(axis=1)
        vn /= np.maximum(np.linalg.norm(vn, axis=1), 1e-9)[:, None]
        grey = (mesh.grey[was[:, :, 3]] * w).sum(axis=1)
        smeared = area[whole][slid > PAINT * limit / 2 ** h].sum() / max(area[whole].sum(), 1e-30)
        # what came back is tried: a surface that lost its face, or wears paint from elsewhere, is left as it was
        fault = next(('%.1f%% of it %s' % (100 * share, what)
                      for share, most, what in ((float(got['lost']), LOST, 'has no face where it had one'),
                                                (smeared, SMEARED, 'wears paint from too far away')) if share > most), None)
        if fault:
            left |= chosen
            lines.append('%s within %.3f mm: LEFT AS IT IS, %d triangles: %s'
                         % (material, 1000 * limit / 2 ** h, int(chosen.sum()), fault))
            continue
        made.append((np.round(co2, 5), tris2, uv2, vn, grey))
        lines.append('%s within %.3f mm: %d things, %d -> %d triangles; it moved %.3f mm (99.9%%), %.3f mm at most; '
                     'the paint slipped %.1f texels of 2048 (99%%), and too far over %.2f%% of it; '
                     '%.2f%% of it lost its face'
                     % (material, 1000 * limit / 2 ** h, len(set(thing[chosen])), int(chosen.sum()), len(tris2),
                        1000 * got['away'][1], 1000 * got['away'][2], 2048 * np.percentile(slip, 99) if len(slip) else 0,
                        100 * smeared, 100 * float(got['lost'])))
    if (halved < 0).any():
        lines.append('%s: %d things of %d triangles left as they are' % (material, int((halved < 0).sum()),
                                                                           int((halved[thing] < 0).sum())))
    if len(gone):
        lines.append('%s: %d slivers closed' % (material, len(gone)))
    # into the mesh: the triangles left as they are keep their corners, but for the points that were made one
    others = ~mine
    others[gone] = False
    kept = np.nonzero(mine)[0][left]
    others[kept] = True
    mesh.f[kept, :, 0] = t[left]
    keep_f, keep_group = mesh.f[others], mesh.group[others]
    for points, tris2, uv2, vn, grey in made:
        new = np.zeros((len(tris2), 3, 4), np.int64)
        new[:, :, 0] = len(mesh.v) + tris2
        new[:, :, 1] = len(mesh.vt) + np.arange(len(tris2) * 3).reshape(-1, 3)
        new[:, :, 2] = len(mesh.vn) + np.arange(len(tris2) * 3).reshape(-1, 3)
        new[:, :, 3] = len(mesh.grey) + np.arange(len(tris2) * 3).reshape(-1, 3)
        mesh.v = np.concatenate([mesh.v, points])
        mesh.vt = np.concatenate([mesh.vt, uv2.reshape(-1, 2)])
        mesh.vn = np.concatenate([mesh.vn, vn])
        mesh.grey = np.concatenate([mesh.grey, grey])
        keep_f, keep_group = np.concatenate([keep_f, new]), np.concatenate([keep_group, np.full(len(new), groups[0])])
    mesh.f, mesh.group = keep_f, keep_group
    return lines


def share(mesh, first):
    """Makes one vertex of the corners that the collapse made at one point with the same paint and shading. Each
    corner came back with a normal, a grey and a texture coordinate of its own, all but equal to its neighbours':
    the game shares a vertex among corners whose values are equal, and would draw three vertexes a triangle. A
    point's grey is the mean of its corners'; its normal and its paint, the mean of those that agree. `first` is
    the first grey that the collapse made. Returns how many vertexes the game makes of the whole mesh."""
    f = mesh.f
    new = (f[:, :, 3] >= first).all(axis=1)
    if new.any():
        corners = f[new]
        point = corners[:, :, 0].reshape(-1)
        total, count = np.zeros(len(mesh.v)), np.zeros(len(mesh.v))
        np.add.at(total, point, mesh.grey[corners[:, :, 3].reshape(-1)])
        np.add.at(count, point, 1)
        ids, at = np.unique(point, return_inverse=True)
        corners[:, :, 3] = (len(mesh.grey) + at).reshape(-1, 3)
        mesh.grey = np.concatenate([mesh.grey, np.round(total[ids] / count[ids], 2)])
        for k, step in ((1, TEXEL), (2, LEAN)):
            values = mesh.vt if k == 1 else mesh.vn
            mine = values[corners[:, :, k].reshape(-1)]
            key = np.concatenate([point[:, None], np.round(mine / step).astype(np.int64)], axis=1)
            group = np.unique(key, axis=0, return_inverse=True)[1].reshape(-1)
            mean, times = np.zeros((group.max() + 1, mine.shape[1])), np.zeros(group.max() + 1)
            np.add.at(mean, group, mine)
            np.add.at(times, group, 1)
            mean /= times[:, None]
            corners[:, :, k] = (len(values) + group).reshape(-1, 3)
            if k == 1:
                mesh.vt = np.concatenate([values, mean])
            else:
                mesh.vn = np.concatenate([values, mean / np.maximum(np.linalg.norm(mean, axis=1), 1e-9)[:, None]])
        f[new] = corners
    # as the game shares them: by the values that are written
    rows = np.concatenate([np.round(mesh.v[f[:, :, 0].reshape(-1)], 5), np.round(mesh.grey[f[:, :, 3].reshape(-1)], 2)[:, None],
                           np.round(mesh.vt[f[:, :, 1].reshape(-1)], 6), np.round(mesh.vn[f[:, :, 2].reshape(-1)], 4),
                           mesh.group.repeat(3)[:, None]], axis=1)
    return len(np.unique(rows, axis=0))


def decimate(directory, only=(), within=None, report=False, verbose=False):
    """Collapses the OBJs of an aircraft's directory, or those named, each material within what WITHIN or `within`
    says of it."""
    name = os.path.basename(directory)
    limits = within or WITHIN.get(name)
    if not limits:
        sys.exit('%s: nothing says how near to keep it. Name it in WITHIN, or give --within MM' % name)
    own = acthin.config(directory)[0]
    total = [0, 0]
    for model in sorted(f for f in os.listdir(directory) if f.endswith('.obj') and (not only or f in only)):
        mesh = acthin.Mesh(os.path.join(directory, model))
        if COLLAPSED in mesh.head and not report:
            continue
        if acthin.THINNED not in mesh.head:
            sys.exit('%s: thin it first, with acthin.py' % model)
        # glass: a material none of whose triangles hides what is behind it. One that is alpha tested hides where
        # its picture is solid, as a gun's slotted jacket does, and is collapsed with the rest
        casts = acthin.materials(mesh)[0]
        names = sorted({mesh.material(g).split('/')[-1] for g in range(len(mesh.groups))})
        clear = {n for n in names
                 if not casts[np.isin(mesh.group, [g for g in range(len(mesh.groups)) if mesh.material(g).split('/')[-1] == n])].any()}
        was, first, lines = len(mesh.f), len(mesh.grey), []
        for material in names:
            near = limits.get(material, limits.get('*'))
            if near and material not in clear and not any(fnmatch.fnmatch(material.lower(), q.lower()) for q in own):
                lines += collapse(mesh, material, near / 1000)
        if len(mesh.f) == was and not lines:
            continue
        # points that Blender made may fall on old ones: the mesh keeps points apart by index, so fold them together
        mesh.v, point = np.unique(mesh.v, axis=0, return_inverse=True)
        mesh.f[:, :, 0] = point.reshape(-1)[mesh.f[:, :, 0]]
        vertexes = share(mesh, first)
        total[0] += was
        total[1] += len(mesh.f)
        print('%s: %d -> %d triangles, of %d vertexes' % (model, was, len(mesh.f), vertexes), flush=True)
        print(''.join('  %s\n' % line for line in lines if verbose or 'LEFT AS IT IS' in line), end='', flush=True)
        if not report:
            mesh.head = [h for h in mesh.head if h != COLLAPSED] + [COLLAPSED]
            mesh.write()
    if total[0]:
        print('%s: %d triangles of %d' % (name, total[1], total[0]), flush=True)


def main():
    args = [a for a in sys.argv[1:] if not a.startswith('--')]
    if not args:
        sys.exit(__doc__)
    within = {}
    if '--within' in sys.argv:
        within['*'] = float(sys.argv[sys.argv.index('--within') + 1])
        args.remove(sys.argv[sys.argv.index('--within') + 1])
    for a in [a for a in args if '=' in a]:
        within[a.split('=')[0]] = float(a.split('=')[1])
        args.remove(a)
    decimate(os.path.join(acthin.MODELS, 'aircraft', args[0]), args[1:], within, '--report' in sys.argv,
             '--verbose' in sys.argv)


if __name__ == '__main__':
    main()
