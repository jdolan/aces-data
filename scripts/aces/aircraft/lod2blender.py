"""The 768 m level, one file for the whole aircraft, made with Blender's Decimate (Collapse) from the -lod parts (#1367).

    blender -b -P lod2blender.py -- <aircraft> [--target=1000]

At 768 m a fighter is about sixty pixels across: its wings, fuselage, tail, wheels and struts, nothing else. The -lod
parts are imported and joined (the body's, the wings', the tail's and the wheels'; the propeller and its hub, which
turn, are not); the faces of every material that is not a skin the livery paints, or a wheel, or a strut, are removed
(guns, wires, the engine, the cockpit and its fittings, the pilot); and what is left is decimated to the target, by
material, so that the skins keep their own colours. It is written as the body's -lod2.obj; the other parts' own -lod2
files go, since a part without one is skipped at that distance and the body's holds them. That is one draw call.
"""
import fnmatch
import glob
import os
import re
import sys

import bmesh
import bpy

ROOT = os.environ.get('ACES_ROOT', os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..', '..'))
TARGET = 1000
MODE = os.environ.get('LOD2_MODE', 'slab')       # slab | plain (no slabs) | collapse (no loft, no slabs)
BIG = set()
REF = []        # the -lod parts' vertices: (positions, normals, shade)
KEEP = ['*disc*', '*roundel*', '*cross*', '*rubber*', '*tyre*', '*tire*', '*spruce*', '*steelwork*', '*wood*', '*strut*']     # wheels and struts, besides the skins
KEEP += [p for p in os.environ.get('LOD2_KEEP', '').split(',') if p]        # LOD2_KEEP=iron: more materials that an aircraft's struts are made of
DROP = ['*gun*', '*wire*', '*glass*', '*leather*', '*palette*', '*brass*', '*alloy*', '*cockpit*', '*pilot*', '*cloth*']
args = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else []
names = [a for a in args if not a.startswith('--')]
for a in args:
    if a.startswith('--target='):
        TARGET = int(a.split('=')[1])


import numpy as np

STRUT = [p for p in os.environ.get('LOD2_STRUT', '').split(',') if p] + ['*spruce*', '*steelwork*', '*wood*', '*strut*', '*rubber*', '*disc*', '*roundel*', '*cross*']
SECTIONS = 20
SIDES = 8


def base_name(n):
    return re.sub(r'\.\d{3}$', '', n)


def mesh_arrays(obj):
    """-> (triangles (T,3,3) positions, uv (T,3,2), material names (T,))"""
    me = obj.data
    me.calc_loop_triangles()
    n = len(me.vertices)
    v = np.empty(n * 3, np.float64)
    me.vertices.foreach_get('co', v)
    v = v.reshape(-1, 3)
    lt = me.loop_triangles
    vi = np.empty(len(lt) * 3, np.int64)
    lt.foreach_get('vertices', vi)
    li = np.empty(len(lt) * 3, np.int64)
    lt.foreach_get('loops', li)
    mi = np.empty(len(lt), np.int64)
    lt.foreach_get('material_index', mi)
    uvl = np.empty(len(me.loops) * 2, np.float64)
    me.uv_layers.active.data.foreach_get('uv', uvl)
    uvl = uvl.reshape(-1, 2)
    names = np.array([base_name(m.name) if m else '' for m in me.materials])
    return v[vi.reshape(-1, 3)], uvl[li.reshape(-1, 3)], names[mi]


def build_object(name, verts, faces, uvs, mats):
    """A mesh from numpy: verts (N,3), faces list of (a,b,c), uvs (F,3,2), mats list of material names."""
    me = bpy.data.meshes.new(name)
    me.from_pydata([tuple(x) for x in verts], [], [tuple(f) for f in faces])
    slots = sorted(set(mats))
    for s in slots:
        me.materials.append(bpy.data.materials.get(s) or bpy.data.materials.new(s))
    for poly, m in zip(me.polygons, mats):
        poly.material_index = slots.index(m)
        poly.use_smooth = True
    layer = me.uv_layers.new(name='UVMap')
    for poly, uv in zip(me.polygons, uvs):
        for k, li in enumerate(poly.loop_indices):
            layer.data[li].uv = tuple(uv[k])
    me.update()
    obj = bpy.data.objects.new(name, me)
    bpy.context.scene.collection.objects.link(obj)
    # the normals outward from the middle of a closed piece, and sharp where it is boxy (slabs, wheels), smooth for a loft
    bm = bmesh.new()
    bm.from_mesh(me)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    bm.to_mesh(me)
    bm.free()
    for poly in me.polygons:
        poly.use_smooth = (name == 'loft')
    me.update()
    return obj


TEX = {}


def texture(mat):
    """The default livery's picture of a material, as an array (h, w, 3), or None."""
    if mat in TEX:
        return TEX[mat]
    arr = None
    models = os.path.join(ROOT, 'target', 'aces', 'models') + '/'
    mp = models + mat + '.mat'
    if os.path.exists(mp):
        mm = re.search(r'diffusemap\s+(\S+)', open(mp).read())
        if mm:
            for ext in ('.jpg', '.png'):
                if os.path.exists(models + mm.group(1) + ext):
                    img = bpy.data.images.load(models + mm.group(1) + ext)
                    w, h = img.size
                    arr = np.array(img.pixels[:], np.float32).reshape(h, w, 4)[..., :3]
                    bpy.data.images.remove(img)
                    break
    TEX[mat] = arr
    return arr


def sample(mat, uv):
    arr = texture(mat)
    if arr is None:
        return np.zeros(3)
    h, w = arr.shape[:2]
    x = np.clip((uv[:, 0] % 1.0) * w, 0, w - 1).astype(int)
    y = np.clip((uv[:, 1] % 1.0) * h, 0, h - 1).astype(int)
    return arr[y, x]


def affine(P, UV):
    """uv = [x y z 1] M, by least squares."""
    A = np.hstack([P, np.ones((len(P), 1))])
    M, *_ = np.linalg.lstsq(A, UV, rcond=None)
    return M


# LOD2_FLAT=1: a cell where the picture goes light against dark takes a flat colour, not its piece of the picture
FLAT_MARKS = bool(os.environ.get('LOD2_FLAT'))


def T_uv_mean(U):
    return U.mean(axis=1)


def carry(verts, faces, T, U, M, flat_marks=False):
    """Textures for new faces: each takes the material of the nearest source face, and the picture's map there, fitted to its
    neighbours; where the picture is cut in charts that bend, the colour at that place. -> (materials, uvs)"""
    cent = T.mean(axis=1)
    tn = np.cross(T[:, 1] - T[:, 0], T[:, 2] - T[:, 0])
    tn /= np.maximum(np.linalg.norm(tn, axis=1)[:, None], 1e-12)
    fmats, fuvs = [], []
    for f in faces:
        P = verts[list(f)]
        fn = np.cross(P[1] - P[0], P[2] - P[0])
        fn /= max(np.linalg.norm(fn), 1e-12)
        agree = (tn @ fn) > 0.6                 # the skin that faces the same way
        if agree.sum() < 12:
            agree = np.abs(tn @ fn) > 0.6
        d2 = ((cent - P.mean(axis=0)) ** 2).sum(axis=1)
        d2 = np.where(agree, d2, d2 + 1e6)
        m = M[np.argmin(d2)]
        same = np.nonzero((M == m) & agree)[0]
        if len(same) < 6:
            same = np.nonzero(M == m)[0]
        order = same[np.argsort(((cent[same] - P.mean(axis=0)) ** 2).sum(axis=1))]
        Mx, res, near = None, 9.0, order[:14]
        for k in (40, 24, 14, 8, 5):          # the most neighbours that still lie on one map of the picture
            nr = order[:k]
            if len(nr) < 3:
                continue
            Mk = affine(T[nr].reshape(-1, 3), U[nr].reshape(-1, 2))
            rk = np.abs(np.hstack([T[nr].reshape(-1, 3), np.ones((len(nr) * 3, 1))]) @ Mk - U[nr].reshape(-1, 2)).max()
            if rk < 0.006:
                Mx, res, near = Mk, rk, nr
                break
        fmats.append(m)
        # a place where the picture is a cross, a roundel or a stripe (light against dark beside it) is the mean of what lies under the
        # face, not the picture's map carried over it: a face is a few pixels at 768 m, and a map stretched over it smears the white
        if flat_marks and FLAT_MARKS and Mx is not None:
            cn = order[:24]
            cl = sample(m, T_uv_mean(U[cn])).mean(axis=1)
            if cl.max() - cl.min() > 0.45:
                Mx = None
        if Mx is not None:
            fuvs.append(np.hstack([P, np.ones((3, 1))]) @ Mx)           # the picture's map is plain here: carried over
        else:                                                           # charts that bend: the face takes the colour at its centre
            near = order[:40 if flat_marks else 14]
            res = 9.0
            cuv = U[near].mean(axis=1)
            col = sample(m, cuv)
            lum = col.mean(axis=1)
            if flat_marks:          # a texel a little darker than the middle of the neighbours'
                pick1 = int(np.argsort(lum)[int(0.3 * len(lum))])      # a little darker than the middle: a cross is never a lamp
            else:
                pick1 = int(np.argsort(lum)[len(lum) // 2])
            fuvs.append(np.repeat(cuv[pick1][None, :], 3, axis=0))
        if os.environ.get('LOD2_DEBUG'):
            print('   face', m.split('/')[-1], 'resid %.3f' % res, 'uv', np.round(fuvs[-1].min(axis=0), 2), np.round(fuvs[-1].max(axis=0), 2))
    return fmats, fuvs


def loft(obj, skin_test, tail=None):
    """A closed octagonal loft along x, fitted to the outline of the body's skin faces, carrying their textures over.
    -> (the loft object or None, the names of the materials it replaces)."""
    tri, uv, mat = mesh_arrays(obj)
    pick = np.array([skin_test(m) for m in mat])
    if pick.sum() < 20:
        return None, pick, None
    T, U, M = tri[pick], uv[pick], mat[pick]
    inside = None
    if tail is not None:                  # the fuselage's rear end is often the tail part's: what lies within its width and height
        tt, tu, tm = tail
        c = tt.mean(axis=1)
        inside = (np.abs(c[:, 1]) <= np.abs(T[..., 1]).max()) & (c[:, 2] >= T[..., 2].min()) & (c[:, 2] <= T[..., 2].max()) \
            & np.array([skin_test(m) and not fnmatch.fnmatch(m.lower(), '*plan*') and not fnmatch.fnmatch(m.lower(), '*under*') for m in tm]) \
            & (c[:, 0] < T[..., 0].min() + (T[..., 0].max() - T[..., 0].min()) * 0.5)
        T, U, M = np.concatenate([T, tt[inside]]), np.concatenate([U, tu[inside]]), np.concatenate([M, tm[inside]])
    xs = T[..., 0]
    x0, x1 = xs.min(), xs.max()
    stations = np.linspace(x0, x1, SECTIONS + 2)[1:-1]            # the loft's two ends are caps just inside the skin
    ang = np.arange(SIDES) * 2 * np.pi / SIDES
    dirs = np.stack([np.cos(ang), np.sin(ang)], 1)                 # in (y, z): 0 = the left side, 2 = above
    rings = []
    for x in stations:
        side = (xs.min(axis=1) <= x) & (xs.max(axis=1) >= x)
        segs = []
        for tr in T[side]:
            pts = []
            for a, b in ((0, 1), (1, 2), (2, 0)):
                pa, pb = tr[a], tr[b]
                if (pa[0] - x) * (pb[0] - x) < 0:
                    s = (x - pa[0]) / (pb[0] - pa[0])
                    pts.append((pa + s * (pb - pa))[1:])
            if len(pts) == 2:
                segs.append(pts)
        if not segs:
            rings.append(None)
            continue
        segs = np.array(segs)
        allp = segs.reshape(-1, 2)
        c = (allp.min(axis=0) + allp.max(axis=0)) / 2
        ring = []
        for dv in dirs:
            best = 0.0
            p, q = segs[:, 0] - c, segs[:, 1] - c
            e = q - p
            den = dv[0] * (-e[:, 1]) - dv[1] * (-e[:, 0])
            ok = np.abs(den) > 1e-9
            tt = np.where(ok, (p[:, 0] * (-e[:, 1]) - p[:, 1] * (-e[:, 0])) / np.where(ok, den, 1), 0)
            ss = np.where(ok, (dv[0] * p[:, 1] - dv[1] * p[:, 0]) / np.where(ok, den, 1), -1)
            hit = ok & (tt > 0) & (ss >= 0) & (ss <= 1)
            best = tt[hit].max() if hit.any() else 0.0
            ring.append(best)
        rings.append((x, c, np.array(ring)))
    good = [r for r in rings if r is not None]
    if len(good) < 3:
        return None, pick, None
    verts, faces = [], []
    for x, c, r in good:
        r = np.where(r > 0, r, r[r > 0].mean() if (r > 0).any() else 0.01)
        for k in range(SIDES):
            verts.append((x, c[0] + r[k] * dirs[k][0], c[1] + r[k] * dirs[k][1]))
    n = len(good)
    for i in range(n - 1):
        for k in range(SIDES):
            a, b = i * SIDES + k, i * SIDES + (k + 1) % SIDES
            c_, d_ = a + SIDES, b + SIDES
            faces += [(a, c_, d_), (a, d_, b)]
    # caps: a vertex at each end, a little beyond the first and last rings, on the axis
    for end, ring_i, sign in ((0, 0, -1), (1, n - 1, 1)):
        x, c, r = good[ring_i]
        verts.append((x + sign * 0.02 * (x1 - x0), c[0], c[1]))
        ci = len(verts) - 1
        for k in range(SIDES):
            a, b = ring_i * SIDES + k, ring_i * SIDES + (k + 1) % SIDES
            faces.append((ci, b, a) if end == 0 else (ci, a, b))
    verts = np.array(verts)
    # the faces wind outward? check the first side face against the ring's centre
    fa = np.array(faces)
    nrm = np.cross(verts[fa[:, 1]] - verts[fa[:, 0]], verts[fa[:, 2]] - verts[fa[:, 0]])
    ctr = verts[fa].mean(axis=1)
    axisc = np.array([[0, g[1][0], g[1][1]] for g in good])
    # a face points outward when it points away from the axis point of its own station
    ax = np.array([np.interp(ctr[i, 0], [g[0] for g in good], [g[1][0] for g in good]) for i in range(len(fa))])
    az = np.array([np.interp(ctr[i, 0], [g[0] for g in good], [g[1][1] for g in good]) for i in range(len(fa))])
    outward = (nrm[:, 1] * (ctr[:, 1] - ax) + nrm[:, 2] * (ctr[:, 2] - az)) > 0
    flip = ~outward
    capmask = np.arange(len(fa)) >= (n - 1) * SIDES * 2
    flip &= ~capmask
    for i in np.nonzero(flip)[0]:
        faces[i] = (faces[i][0], faces[i][2], faces[i][1])
    fmats, fuvs = carry(verts, faces, T, U, M)
    return build_object('loft', verts, faces, fuvs, fmats), pick, inside


DECAL = ['*disc*', '*roundel*', '*cross*']


def components(T):
    """Connected pieces of a triangle soup, by shared (welded) vertices. -> list of index arrays"""
    keys = np.round(T / 0.005).astype(np.int64)
    parent = list(range(len(T)))

    def find(i):
        while parent[i] != i:
            parent[i] = parent[parent[i]]
            i = parent[i]
        return i
    seen = {}
    for i in range(len(T)):
        for k in map(tuple, keys[i]):
            if k in seen:
                parent[find(i)] = find(seen[k])
            else:
                seen[k] = i
    groups = {}
    for i in range(len(T)):
        groups.setdefault(find(i), []).append(i)
    return [np.array(g) for g in groups.values()]


SLAB_CELL = 1.0       # metres: a slab's faces are cut to cells this size, so that each takes the picture's map from the skin beside it
                      # (one face over a whole wing takes one map, and a cross or a camouflage edge smears across it)


def grid_slab(rings, cell):
    """The closed box through the rings (each four corners), its faces cut to cells of about `cell`, the corners shared so that
    nothing cracks. -> (verts, faces)"""
    verts, key, faces = [], {}, []

    def vid(p):
        k = tuple(np.round(p, 5))
        if k not in key:
            key[k] = len(verts)
            verts.append(p)
        return key[k]
    nside = [max(1, int(np.ceil(max(np.linalg.norm(R[(k + 1) % 4] - R[k]) for R in rings) / cell))) for k in range(4)]
    for i in range(len(rings) - 1):
        A, B = rings[i], rings[i + 1]
        nv = max(1, int(np.ceil(max(np.linalg.norm(B[k] - A[k]) for k in range(4)) / cell)))
        for k in range(4):
            j = (k + 1) % 4
            nu = nside[k]
            P = [[None] * (nv + 1) for _ in range(nu + 1)]
            for u in range(nu + 1):
                for v in range(nv + 1):
                    a_ = A[k] + (A[j] - A[k]) * (u / nu)
                    b_ = B[k] + (B[j] - B[k]) * (u / nu)
                    P[u][v] = vid(a_ + (b_ - a_) * (v / nv))
            for u in range(nu):
                for v in range(nv):
                    a_, b_, c_, d_ = P[u][v], P[u + 1][v], P[u + 1][v + 1], P[u][v + 1]
                    faces += [(a_, b_, c_), (a_, c_, d_)]
    for R in (rings[0], rings[-1]):
        edge = []
        for k in range(4):
            for u in range(nside[k]):
                edge.append(vid(R[k] + (R[(k + 1) % 4] - R[k]) * (u / nside[k])))
        c = vid(np.mean(R, axis=0))
        for q in range(len(edge)):
            faces.append((edge[q], edge[(q + 1) % len(edge)], c))
    return verts, faces


def slabs(T, U, M, minarea):
    """Thin pieces (a wing's panel, a fin, a tailplane) as closed slabs: a few stations along the span, each the box of the
    piece's chord and thickness there, carrying the textures over. -> (objects, mask of the triangles they replace)"""
    objs = []
    taken = np.zeros(len(T), bool)
    if not len(T):
        return objs, taken
    cr = np.cross(T[:, 1] - T[:, 0], T[:, 2] - T[:, 0])
    area = np.linalg.norm(cr, axis=1) / 2
    for comp in components(T):
        if area[comp].sum() < minarea:
            continue
        pts = T[comp].reshape(-1, 3)
        lo, hi = pts.min(axis=0), pts.max(axis=0)
        ext = hi - lo
        th = int(np.argmin(ext))
        if os.environ.get('LOD2_DEBUG'):
            print('   comp', len(comp), 'area %.2f' % area[comp].sum(), 'lo', np.round(lo, 2), 'ext', np.round(ext, 2), set(M[comp]))
        o = [i for i in range(3) if i != th]
        sp = o[0] if ext[o[0]] >= ext[o[1]] else o[1]
        ch = o[1] if sp == o[0] else o[0]
        if not (ext[th] < 0.4 * ext[ch] and ext[sp] > 0.3):
            continue
        n_st = 5 if ext[sp] > 1.5 else 3
        pos = np.linspace(lo[sp], hi[sp], n_st)
        pos[0] += 0.01 * ext[sp]
        pos[-1] -= 0.01 * ext[sp]
        rings = []
        Tc = T[comp]
        for s in pos:
            mn = Tc[..., sp].min(axis=1)
            mx = Tc[..., sp].max(axis=1)
            sel = Tc[(mn <= s) & (mx >= s)]
            q = []
            for tr in sel:
                for a_, b_ in ((0, 1), (1, 2), (2, 0)):
                    pa, pb = tr[a_], tr[b_]
                    if (pa[sp] - s) * (pb[sp] - s) < 0:
                        f = (s - pa[sp]) / (pb[sp] - pa[sp])
                        q.append(pa + f * (pb - pa))
            if not q:
                rings.append(None)
                continue
            q = np.array(q)
            rings.append((q[:, ch].min(), q[:, ch].max(), q[:, th].min(), q[:, th].max()))
        good = [(s, r) for s, r in zip(pos, rings) if r is not None]
        if len(good) < 2:
            continue
        rings_pts = []
        for s, (c0, c1, t0, t1) in good:
            if t1 - t0 < 0.025:
                m_ = (t0 + t1) / 2
                t0, t1 = m_ - 0.0125, m_ + 0.0125
            R = []
            for cc, tt_ in ((c0, t0), (c1, t0), (c1, t1), (c0, t1)):
                v = np.zeros(3)
                v[sp], v[ch], v[th] = s, cc, tt_
                R.append(v)
            rings_pts.append(R)
        verts, faces = grid_slab(rings_pts, SLAB_CELL)
        verts = np.array(verts)
        ctr = verts.mean(axis=0)
        fixed = []
        for f in faces:
            P = verts[list(f)]
            if np.dot(np.cross(P[1] - P[0], P[2] - P[0]), P.mean(axis=0) - ctr) < 0:
                f = (f[0], f[2], f[1])
            fixed.append(f)
        fm, fu = carry(verts, fixed, Tc, U[comp], M[comp], flat_marks=True)
        objs.append(build_object('slab', verts, fixed, fu, fm))
        taken[comp] = True
    return objs, taken


def wheel_prisms(obj):
    """Each wheel (a connected piece of rubber) as an octagonal prism round its axle. -> object or None"""
    tri, uv, mat = mesh_arrays(obj)
    pick = np.array([fnmatch.fnmatch(m.lower(), '*rubber*') for m in mat])
    if not pick.any():
        return None
    T = tri[pick]
    # union the triangles by shared (rounded) vertices
    keys = [tuple(map(tuple, np.round(t / 0.005).astype(np.int64))) for t in T]
    parent = list(range(len(T)))

    def find(i):
        while parent[i] != i:
            parent[i] = parent[parent[i]]
            i = parent[i]
        return i
    seen = {}
    for i, kk in enumerate(keys):
        for k in kk:
            if k in seen:
                parent[find(i)] = find(seen[k])
            else:
                seen[k] = i
    groups = {}
    for i in range(len(T)):
        groups.setdefault(find(i), []).append(i)
    verts, faces, uvs, mats = [], [], [], []
    rubber = next(m for m in mat[pick])
    discs = [i for i, m in enumerate(mat) if fnmatch.fnmatch(m.lower(), '*disc*')]
    dmat = mat[discs[0]] if discs else None
    duv = uv[discs].reshape(-1, 2).mean(axis=0) if discs else None
    for idx in groups.values():
        pts = T[idx].reshape(-1, 3)
        lo, hi = pts.min(axis=0), pts.max(axis=0)
        ext = hi - lo
        if ext.max() < 0.15:
            continue
        axis = int(np.argmin(ext))
        o = [i for i in range(3) if i != axis]
        c = (lo + hi) / 2
        r = max(ext[o[0]], ext[o[1]]) / 2
        w = ext[axis] / 2
        base = len(verts)
        for side in (-1, 1):
            for k in range(SIDES):
                a = 2 * np.pi * (k + 0.5) / SIDES
                v = c.copy()
                v[axis] = c[axis] + side * w
                v[o[0]] = c[o[0]] + r * np.cos(a)
                v[o[1]] = c[o[1]] + r * np.sin(a)
                verts.append(v)
        ring = lambda s, k: base + s * SIDES + k % SIDES
        quads = []
        for k in range(SIDES):
            quads += [(ring(0, k), ring(1, k), ring(1, k + 1)), (ring(0, k), ring(1, k + 1), ring(0, k + 1))]
        for k in range(1, SIDES - 1):
            quads += [(ring(0, 0), ring(0, k + 1), ring(0, k)), (ring(1, 0), ring(1, k), ring(1, k + 1))]
        # wind outward: against the centre
        for qi, f in enumerate(quads):
            P = np.array([verts[i] for i in f])
            nm = np.cross(P[1] - P[0], P[2] - P[0])
            if np.dot(nm, P.mean(axis=0) - c) < 0:
                f = (f[0], f[2], f[1])
            faces.append(f)
            if qi >= 2 * SIDES and dmat is not None:       # the two faces of the wheel: its cover
                mats.append(dmat)
                uvs.append([tuple(duv)] * 3)
            else:
                mats.append(rubber)
                uvs.append([(0.5 + (verts[i][o[0]] - c[o[0]]) / (2 * r), 0.5 + (verts[i][o[1]] - c[o[1]]) / (2 * r)) for i in f])
    if not faces:
        return None
    return build_object('wheels', np.array(verts), faces, uvs, mats)


def shade_arrays(me):
    n = len(me.vertices)
    P = np.empty(n * 3)
    me.vertices.foreach_get('co', P)
    N = np.empty(n * 3)
    me.vertex_normals.foreach_get('vector', N)
    C = np.ones(n)
    if len(me.color_attributes):
        a = me.color_attributes[0]
        if a.domain == 'POINT':
            c = np.empty(n * 4)
            a.data.foreach_get('color', c)
            C = c.reshape(-1, 4)[:, 0]
            # the importer takes the file's shades as sRGB and makes them linear; the exporter writes the numbers as they are,
            # so the shades are held here as the file has them
            C = np.where(C <= 0.0031308, C * 12.92, 1.055 * np.power(np.maximum(C, 1e-9), 1 / 2.4) - 0.055)
    return P.reshape(-1, 3), N.reshape(-1, 3), C


def reshade(obj):
    """The baked occlusion of every vertex of a built or collapsed piece: the median shade of the nearest vertices of the -lod
    parts whose normals face the same way (within 60 degrees), else the 75th percentile of them all."""
    from mathutils import kdtree
    P = np.concatenate([r[0] for r in REF])
    N = np.concatenate([r[1] for r in REF])
    C = np.concatenate([r[2] for r in REF])
    tree = kdtree.KDTree(len(P))
    for i, p in enumerate(P):
        tree.insert(p, i)
    tree.balance()
    me = obj.data
    Q, QN, _ = shade_arrays(me)
    fallback = float(np.percentile(C, 75))
    out = np.empty(len(Q))
    for i in range(len(Q)):
        near = tree.find_n(Q[i], 24)
        pick = [idx for _, idx, _ in near if float(N[idx] @ QN[i]) > 0.5][:8]
        out[i] = float(np.median(C[pick])) if pick else fallback
    for a in list(me.color_attributes):
        me.color_attributes.remove(a)
    att = me.color_attributes.new('Color', 'FLOAT_COLOR', 'POINT')
    col = np.repeat(out[:, None], 4, axis=1)
    col[:, 3] = 1.0
    att.data.foreach_set('color', col.reshape(-1))
    me.color_attributes.active_color = att
    return out


def livery(d):
    """The materials the skins replace, by their full names."""
    out = set()
    for skin in glob.glob(os.path.join(d, '*.skin')):
        for line in open(skin):
            first = line.split(',')[0].strip()
            if first and not first.startswith('//'):
                out.add(first)
    return out


def tris_of(path):
    return sum(len(l.split()) - 3 for l in open(path) if l.startswith('f '))


def clear():
    bpy.ops.object.select_all(action='SELECT')
    bpy.ops.object.delete()
    for block in (bpy.data.meshes, bpy.data.materials, bpy.data.images):
        for item in list(block):
            block.remove(item)


def keeps(mat, skins):
    mat = re.sub(r'\.\d{3}$', '', mat)
    if mat in skins:
        return True
    low = mat.lower()
    if any(fnmatch.fnmatch(low, p) for p in DROP):
        return False
    return mat in BIG or any(fnmatch.fnmatch(low, p) for p in KEEP)


for name in names:
    d = os.path.join(ROOT, 'target', 'aces', 'models', 'aircraft', name)
    skins = livery(d)
    wingmats = set()
    tail_inside = None
    parts = [f for f in sorted(glob.glob(os.path.join(d, '*-lod.obj')))
             if not os.path.basename(f).startswith(('propeller',))]
    clear()
    REF.clear()
    area = {}
    for src in parts:
        before = set(bpy.data.objects)
        bpy.ops.wm.obj_import(filepath=src, forward_axis='Y', up_axis='Z')
        for o in [o for o in bpy.data.objects if o not in before]:
            REF.append(shade_arrays(o.data))
            for poly in o.data.polygons:
                k = re.sub(r'\.\d{3}$', '', o.data.materials[poly.material_index].name)
                area[k] = area.get(k, 0.0) + poly.area
    clear()
    total_area = sum(area.values()) or 1.0
    BIG.clear()
    BIG |= {k for k, v in area.items() if v / total_area >= 0.03}      # the surfaces that make the shape
    shares = {'wing': 0.14, 'tail': 0.10, 'wheels': 0.06}
    used = sum(v for k, v in shares.items() for p in parts if os.path.basename(p).startswith(k))
    kept = 0
    parts.sort(key=lambda f: (os.path.basename(f) != name + '-lod.obj', f))      # the body first: it holds the fuselage
    for src in glob.glob(os.path.join(d, 'wing*-lod.obj')):
        wingmats |= {base_name(l.split()[1]) for l in open(src) if l.startswith('usemtl')}
    skin_test = lambda m: (m in skins or m in BIG) and not any(fnmatch.fnmatch(m.lower(), q) for q in STRUT) \
        and (m not in wingmats or m in skins)
    tail_inside = None
    for src in parts:
        base_part = os.path.basename(src)
        before = set(bpy.data.objects)
        bpy.ops.wm.obj_import(filepath=src, forward_axis='Y', up_axis='Z')
        obj = [o for o in bpy.data.objects if o not in before][0]
        for slot in obj.material_slots:        # Blender numbers a name that comes again: .001; it is the same material
            bn = base_name(slot.material.name)
            if bn != slot.material.name and bn in bpy.data.materials:
                slot.material = bpy.data.materials[bn]
        me = obj.data
        if base_part.startswith('wheels'):
            extra = wheel_prisms(obj)
            if extra is not None:
                bpy.data.objects.remove(obj)
                continue
        tri, uvs_, mats_ = mesh_arrays(obj)
        used = np.zeros(len(tri), bool)
        if base_part == name + '-lod.obj':
            tailf = os.path.join(d, 'tail-lod.obj')
            tail = None
            if os.path.exists(tailf):
                bpy.ops.wm.obj_import(filepath=tailf, forward_axis='Y', up_axis='Z')
                to = bpy.context.selected_objects[0]
                tail = mesh_arrays(to)
                bpy.data.objects.remove(to)
            lo, pick, tail_inside = (None, np.zeros(len(tri), bool), None) if MODE == 'collapse' else loft(obj, skin_test, tail)
            if lo is not None:
                used |= pick
            print('  loft', 'none' if lo is None else len(lo.data.polygons), flush=True)
        elif base_part.startswith('tail') and tail_inside is not None:
            used |= tail_inside
        # thin pieces become slabs; the rest (struts, decals, what is chunky) is collapsed
        skinlike = np.array([keeps(m, skins) and not any(fnmatch.fnmatch(m.lower(), q) for q in STRUT + DECAL) for m in mats_]) & ~used
        idx = np.nonzero(skinlike)[0]
        sl, taken = ([], np.zeros(len(idx), bool)) if MODE != 'slab' else slabs(tri[idx], uvs_[idx], mats_[idx], 0.02)
        used[idx[taken]] = True
        print('  slabs', base_part, len(sl), flush=True)
        keepmask = np.array([keeps(m, skins) for m in mats_]) & ~used
        bm = bmesh.new()
        bm.from_mesh(me)
        me.calc_loop_triangles()
        # polygons of the object are triangles or quads: delete by polygon index via the triangle table
        gone = []
        polyused = np.zeros(len(me.polygons), bool)
        lt_poly = np.empty(len(me.loop_triangles), np.int64)
        me.loop_triangles.foreach_get('polygon_index', lt_poly)
        polykeep = np.zeros(len(me.polygons), bool)
        polykeep[lt_poly[keepmask]] = True
        bm.faces.ensure_lookup_table()
        gone = [f for f in bm.faces if not polykeep[f.index]]
        bmesh.ops.delete(bm, geom=gone, context='FACES')
        bm.to_mesh(me)
        bm.free()
        n = len(me.polygons)
        kept += n
        if MODE == 'slab':
            share = 0.12 if base_part == name + '-lod.obj' else 0.06
        elif MODE == 'plain':
            share = 0.18 if base_part == name + '-lod.obj' else (0.10 if base_part.startswith('tail') else 0.14)
        else:
            share = next((v for k, v in {'wing': 0.14, 'tail': 0.10}.items() if base_part.startswith(k)), 0.62)
        m = obj.modifiers.new('d', 'DECIMATE')
        m.decimate_type = 'COLLAPSE'
        m.ratio = min(1.0, TARGET * share / max(1, n))
        m.use_collapse_triangulate = True
        m.delimit = {'MATERIAL'}
        print('  part', base_part, n, '->', round(TARGET * share), flush=True)
    meshes = [o for o in bpy.data.objects if o.type == 'MESH']
    for o in meshes:
        bpy.ops.object.select_all(action='DESELECT')
        o.select_set(True)
        bpy.context.view_layer.objects.active = o
        for md in list(o.modifiers):
            bpy.ops.object.modifier_apply(modifier=md.name)
    bpy.ops.object.select_all(action='DESELECT')
    for o in meshes:
        o.select_set(True)
    bpy.context.view_layer.objects.active = meshes[0]
    bpy.ops.object.join()
    reshade(bpy.context.active_object)
    out = os.path.join(d, name + '-lod2.obj')
    bpy.ops.wm.obj_export(filepath=out, forward_axis='Y', up_axis='Z', export_selected_objects=True, apply_modifiers=True,
                          export_uv=True, export_normals=True, export_colors=True, export_materials=True,
                          export_triangulated_mesh=True, export_smooth_groups=False)
    for f in glob.glob(out[:-4] + '.mtl'):
        os.remove(f)
    lines = [l for l in open(out) if not l.startswith('mtllib')]
    open(out, 'w').writelines(lines)
    sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
    import lodwires                  # no wire, control horn or bracing strand goes into a distant model (#1367)
    lodwires.clean(out)
    for f in glob.glob(os.path.join(d, '*-lod2.obj')):
        if f != out:
            os.remove(f)
    for f in glob.glob(os.path.join(d, 'propeller*-lod2.obj')):      # a propeller is a blurred disc in the game: nothing here
        os.remove(f)
    print('LOD2BLENDER %s %d kept of %d -> %d triangles' % (name, kept, sum(tris_of(f) for f in parts), tris_of(out)), flush=True)
