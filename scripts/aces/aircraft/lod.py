#!/usr/bin/env python3
"""Make an aircraft's low-poly models, drawn past 1 km (#1367): <part>-lod.obj beside each part that stays.

    lod.py <aircraft> [--error METRES] [--dry]

One -lod for the body (<aircraft>-lod.obj), the wings, the tail, the wheels, each propeller and its hub: they stay
separate because an aircraft that has lost a wing must still show it far away. A control surface is fused, at rest,
into the part that carries it in aircraft.json (ailerons into their wing, elevator and rudder into the tail or the body)
and has no -lod of its own. Same origin and axes as the full part, one frame, no tags. Only the full model's own
materials are used, so that the renderer dresses a -lod's faces in the livery by the material they share.

What goes: the faces of the materials in DELETE (bracing wires, guns, sights, glass, the cockpit's fittings, bolts and
rivets), those that model.cfg lists as `internal`, and what the aircraft's own row of EXTRA names. What is left is
simplified by meshoptimizer (installed in ~/Coding/aces-sources/lod/venv: run this with that python) one material at a time,
its borders locked, so that no seam opens between materials, within an error of ERROR metres (at 1 km a pixel
at the default field of view is 0.7 m, at 30 degrees 0.28 m); the vertex colours (the baked occlusion), the UVs and the
normals count toward the error. The full models are not touched. model.cfg gains { "type" "lod" "distance" "1000" }.
"""
import fnmatch
import json
import os
import re
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import numpy as np
import meshoptimizer as mo

ERROR = 0.015
GUNS = ['gunsteel*', 'gun*', 'gun_*']
COARSE = ['disc*', 'roundel*', 'cross*']
FINE = ['cowl*']     # a cowling is a big visible skin that must not thin out
STRUTS = ['steelwork*', 'spruce*', 'wood*']     # struts and spars: thin, and never the silhouette that matters
PRUNE_SIZE = 0.3      # metres: a whole piece smaller than this in every direction is dropped
BUDGET = 9000          # triangles an aircraft, under the 10,000 that were asked
SCALES = (1, 1.5, 2, 3, 4, 6, 8, 12, 16, 24)
QUIET = False
LOCKNOW = 1
UV_WEIGHT = 4.0         # how much a texture coordinate off its place counts against a collapse, beside the metres of position
FREE = False
LIVERY = None
COARSE_STRUTS = True
PILOT_MATERIALS = ['leather*', 'cloth*', 'canvas*', 'cockpit*', 'upholstery*', 'horsehair*', 'wicker*']
FINE_DELETE = ['thread*', 'wire*', 'string*', 'woundstring*', 'rigging*', 'cable*', 'rivet*', 'bolt*', 'screw*',
               'slot_screw*', 'nut*', 'sight*', 'tacho*', 'quadrant*', 'mkv*', 'markvaaltimeter*', 'panel', 'asi*']
# the two levels: the finer from 256 m (a pixel at 4K is 0.19 m), today's from 768 m
LEVELS = {
    'lod': dict(suffix='-lod', distance=256, delete=FINE_DELETE, extra=False, error=0.008, prune=0.03, budget=15000,
                hub=0.09, body=2, struts=False, pilot=True, cap=0.04),
    'lod2': dict(suffix='-lod2', distance=768, delete=None, extra=True, error=0.015, prune=0.12, budget=9000,
                 hub=0.12, body=4, struts=True, pilot=False, cap=0.05),
}
LOCK = 1             # lock the borders: a material's edge and a seam in the UVs stay where they are
SMOOTH = 40           # degrees: a sharper edge than this is a crease
BODY_FACTOR = 4        # the body's many small things are not the silhouette; the wings' and tail's outlines are
HUB_ERROR = 0.12       # an engine and its cooling fins are not seen at a kilometre

# material patterns (fnmatch, on the name after its last slash) whose faces are not drawn at a kilometre
DELETE = ['gunsteel*', 'gun*', 'thread*', 'wire*', 'string*', 'woundstring*', 'rigging*', 'cable*', 'glass*', 'celluloid*',
          'sight*', 'rivet*', 'bolt*', 'screw*', 'slot_screw*', 'nut*', 'asi*', 'tacho*', 'quadrant*', 'mkv*',
          'markvaaltimeter*', 'panel', 'wicker*', 'horsehair*', 'leather*']
LEVELS['lod2']['delete'] = DELETE
# per aircraft: more to delete
EXTRA = {
    'sopwith-camel': [],
    'fokker-d7': ['cockpit'],
}


def last(m):
    return m.split('/')[-1]


def load_json(path):
    text = ''.join(l for l in open(path) if not l.strip().startswith('//'))
    return json.loads(text)


def parse_obj(path):
    """-> positions (N,3), colours (N,3), uvs, normals, and faces [(material, [(v, t, n) ...])] with 0-based indices."""
    v, col, vt, vn, faces = [], [], [], [], []
    mat = None
    for line in open(path):
        w = line.split()
        if not w:
            continue
        if w[0] == 'v':
            v.append([float(x) for x in w[1:4]])
            col.append([float(x) for x in w[4:7]] if len(w) >= 7 else [1.0, 1.0, 1.0])
        elif w[0] == 'vt': vt.append([float(x) for x in w[1:3]])
        elif w[0] == 'vn': vn.append([float(x) for x in w[1:4]])
        elif w[0] == 'usemtl': mat = w[1]
        elif w[0] == 'f':
            corners = []
            for c in w[1:]:
                p = c.split('/')
                corners.append((int(p[0]) - 1, int(p[1]) - 1 if len(p) > 1 and p[1] else -1,
                                int(p[2]) - 1 if len(p) > 2 and p[2] else -1))
            for i in range(1, len(corners) - 1):
                faces.append((mat, [corners[0], corners[i], corners[i + 1]]))
    return (np.array(v, np.float32), np.array(col, np.float32), np.array(vt, np.float32).reshape(-1, 2),
            np.array(vn, np.float32).reshape(-1, 3), faces)


def internal_patterns(cfg):
    out = []
    if not os.path.exists(cfg):
        return out
    blocks = re.findall(r'\{([^}]*)\}', open(cfg).read())
    for b in blocks:
        kv = re.findall(r'"([^"]+)"\s+"([^"]*)"', b)
        if ('type', 'internal') in kv:
            out += [v for k, v in kv if k == 'face']
    return out


def matches(name, patterns):
    return any(fnmatch.fnmatchcase(last(name), p) or fnmatch.fnmatchcase(name, p) for p in patterns)


import ctypes
import math
from meshoptimizer import simplifier as _s

_f = _s.lib.meshopt_simplifyWithAttributes          # the package's wrapper passes the error as a bare Python float
_P = ctypes.POINTER
_f.argtypes = [_P(ctypes.c_uint), _P(ctypes.c_uint), ctypes.c_size_t, _P(ctypes.c_float), ctypes.c_size_t, ctypes.c_size_t,
               _P(ctypes.c_float), ctypes.c_size_t, _P(ctypes.c_float), ctypes.c_size_t, _P(ctypes.c_ubyte), ctypes.c_size_t,
               ctypes.c_float, ctypes.c_uint, _P(ctypes.c_float)]
_f.restype = ctypes.c_size_t


def doubled(tris, P=None):
    """If most of a material's faces come twice, once in each winding, the single windings; else None."""
    seen = {}
    for a, b, c in tris:
        k = tuple(sorted((int(a), int(b), int(c))))
        seen.setdefault(k, []).append((int(a), int(b), int(c)))
    pairs = sum(1 for v in seen.values() if len(v) >= 2)
    if pairs < 0.6 * len(seen):
        return None
    return np.array([v[0] for v in seen.values()], np.uint32)


def simplify_group(P, A, W, tris, error, lock=None, seams=True):
    lock = LOCKNOW if lock is None else lock
    tris = np.asarray(tris, np.uint32)
    """tris: (T,3) uint32 indices into P/A; -> the simplified (T',3), as vertex indices of P."""
    used, inv = np.unique(tris, return_inverse=True)
    pos = np.ascontiguousarray(P[used], np.float32)
    att = np.ascontiguousarray(A[used], np.float32)
    idx = np.ascontiguousarray(inv.astype(np.uint32).reshape(-1))
    dest = np.zeros_like(idx)
    # a vertex where the picture is cut, one place with two UVs, is held: the livery's marks stay where they are
    place = {}
    for i, q in enumerate(np.round(pos / 0.002).astype(np.int64)):
        place.setdefault(tuple(q), set()).add(tuple(np.round(att[i, 3:5], 3)))
    seams = np.array([1 if seams and len(place[tuple(q)]) > 1 else 0 for q in np.round(pos / 0.002).astype(np.int64)], np.uint8)
    err = ctypes.c_float(0)
    n = _f(dest.ctypes.data_as(_P(ctypes.c_uint)), idx.ctypes.data_as(_P(ctypes.c_uint)), len(idx),
           pos.ctypes.data_as(_P(ctypes.c_float)), len(pos), 12, att.ctypes.data_as(_P(ctypes.c_float)), att.shape[1] * 4,
           W.ctypes.data_as(_P(ctypes.c_float)), len(W), seams.ctypes.data_as(_P(ctypes.c_ubyte)), 12, error, lock | 4 | 8, ctypes.byref(err))
    return used[dest[:n].reshape(-1, 3)]


def build(parts, delete, error, extra=()):
    """parts: [obj path, ...] fused into one -lod. -> (lines, triangle count)"""
    Pn, Cn, UVn, Nsum, key = [], [], [], [], {}
    groups = {}
    for path in parts:
        v, col, vt, vn, faces = parse_obj(path)
        for mat, tri in faces:
            if matches(mat, delete):
                continue
            ids = []
            for vi, ti, ni in tri:
                # a vertex is a position and a place in the picture: the normals of its corners are averaged, and a
                # seam in the UVs stays a seam, so that the livery's marks are not smeared across a face
                uv = tuple(np.round(vt[ti], 4)) if ti >= 0 else (0.0, 0.0)
                k = (path, vi, uv)
                if k not in key:
                    key[k] = len(Pn)
                    Pn.append(v[vi]); Cn.append(col[vi]); UVn.append(uv); Nsum.append(np.zeros(3, np.float32))
                if ni >= 0:
                    Nsum[key[k]] += vn[ni]
                ids.append(key[k])
            groups.setdefault(mat, []).append(ids)
    if PRUNE_SIZE:
        # a piece of the model that is small all through, a bolt, a bracket, a loose fitting, is under a pixel: it goes
        # whole, found by the faces that share a place (a seam in the UVs does not part a piece)
        place = {}
        parent = list(range(len(Pn)))
        def find(x):
            while parent[x] != x:
                parent[x] = parent[parent[x]]; x = parent[x]
            return x
        for i, pt in enumerate(Pn):
            k = tuple(np.round(pt / 0.002).astype(np.int64))
            if k in place:
                parent[find(i)] = find(place[k])
            else:
                place[k] = i
        for mat, tris in groups.items():
            for ids in tris:
                parent[find(ids[1])] = find(ids[0]); parent[find(ids[2])] = find(ids[0])
        lo, hi = {}, {}
        Pa = np.array(Pn, np.float32)
        for i in range(len(Pn)):
            r = find(i)
            lo[r] = np.minimum(lo[r], Pa[i]) if r in lo else Pa[i].copy()
            hi[r] = np.maximum(hi[r], Pa[i]) if r in hi else Pa[i].copy()
        small = {r for r in lo if float(np.linalg.norm(hi[r] - lo[r])) < PRUNE_SIZE}
        groups = {m: [ids for ids in tr if find(ids[0]) not in small] for m, tr in groups.items()}
        groups = {m: tr for m, tr in groups.items() if tr}
    for mat, tri in extra:                  # (material, three (position, uv) corners): the crew, made here
        ids = []
        for pos, uv in tri:
            Pn.append(np.array(pos, np.float32)); Cn.append(np.array([0.6, 0.6, 0.6], np.float32)); UVn.append(tuple(uv))
            Nsum.append(np.zeros(3, np.float32)); ids.append(len(Pn) - 1)
        groups.setdefault(mat, []).append(ids)
    Nn = [n / (np.linalg.norm(n) or 1.0) if np.linalg.norm(n) else np.array([0, 1, 0], np.float32) for n in Nsum]
    if not groups:
        return None, 0
    P = np.array(Pn, np.float32)
    A = np.hstack([np.array(Cn, np.float32), np.array(UVn, np.float32), np.array(Nn, np.float32)])
    W = np.array([0.02, 0.02, 0.02, UV_WEIGHT, UV_WEIGHT, 0.0, 0.0, 0.0], np.float32)
    out = {}
    for mat, tris in groups.items():
        tris = np.array(tris, np.uint32)
        held = LIVERY is None or mat in LIVERY or (bool(os.environ.get('LOD_HOLD')) and matches(mat.split('/')[-1], os.environ['LOD_HOLD'].split(',')))      # only where the livery paints marks need a seam be held
        both = doubled(tris, P)               # a thin skin drawn with both windings: simplified as one, drawn again turned about
        if both is not None:
            tris = both
        if matches(mat, COARSE):          # roundels and crosses are a few dozen faces and rings of faces: kept whole, as in the full model
            t = simplify_group(P, A, W, tris, error * 3, 1, True)      # a flat disc's rim is held
        elif matches(mat, FINE):
            t = tris                   # kept whole
        elif matches(mat, GUNS):           # the guns are stubs from 256 m: a pipe and a block
            t = simplify_group(P, A, W, tris, error * 8, None, held)
        elif COARSE_STRUTS and matches(mat, STRUTS):
            t = simplify_group(P, A, W, tris, error * 3, None, held)
        else:
            t = simplify_group(P, A, W, tris, error, None, held)
        if len(t) and both is not None:
            t = np.vstack([t, t[:, ::-1]])
        if len(t):
            out[mat] = t
    # The normals are made anew from the faces that are left, as the simplifier's own would belong to faces that have gone:
    # a vertex takes the angle-weighted normal of the faces about it that lie within SMOOTH degrees of each other, and a
    # sharper edge splits it, so that a wing's top and its underside, and its edge, are not shaded as one.
    corners = {}                    # (vertex, cluster) -> normal index
    normals, against, count = [], 0, 0
    body = []
    for mat, tr in out.items():
        body.append('usemtl ' + mat)
        faces = []
        for a_, b_, c_ in tr:
            a_, b_, c_ = int(a_), int(b_), int(c_)
            e1, e2 = P[b_] - P[a_], P[c_] - P[a_]
            fn = np.cross(e1, e2)
            ln = float(np.linalg.norm(fn))
            if ln < 1e-12:
                continue
            old = Nn[a_] + Nn[b_] + Nn[c_]
            if float(np.dot(fn, old)) < 0:
                against += 1
            faces.append(((a_, b_, c_), fn / ln, ln))
        around = {}
        for fi, (vs, fn, ln) in enumerate(faces):
            for k, v_ in enumerate(vs):
                q, r = P[vs[(k + 1) % 3]] - P[v_], P[vs[(k + 2) % 3]] - P[v_]
                ang = float(np.arccos(np.clip(np.dot(q, r) / ((np.linalg.norm(q) * np.linalg.norm(r)) or 1.0), -1, 1)))
                around.setdefault(v_, []).append((fi, ang))
        cluster = {}
        for v_, lst in around.items():
            heads = []              # [normal sum, first face's normal]
            for fi, ang in lst:
                fn = faces[fi][1]
                for h in heads:
                    if float(np.dot(h[1], fn)) > math.cos(math.radians(SMOOTH)):
                        h[0] = h[0] + fn * ang
                        cluster[(fi, v_)] = h
                        break
                else:
                    h = [fn * ang, fn]
                    heads.append(h); cluster[(fi, v_)] = h
        for fi, (vs, fn, ln) in enumerate(faces):
            row = []
            for v_ in vs:
                h = cluster[(fi, v_)]
                key = (v_, id(h))
                if key not in corners:
                    n = h[0] / (float(np.linalg.norm(h[0])) or 1.0)
                    corners[key] = len(normals) + 1
                    normals.append(n)
                row.append((v_, corners[key]))
            body.append(row)
            count += 1
    used = sorted({int(v_) for ln_ in body if not isinstance(ln_, str) for v_, _ in ln_})
    remap = {o: n + 1 for n, o in enumerate(used)}
    lines = ['# low-poly version for the far view, by scripts/aces/aircraft/lod.py']
    for i in used:
        lines.append('v %.5f %.5f %.5f %.2f %.2f %.2f' % (*P[i], *Cn[i]))
    for i in used:
        lines.append('vt %.5f %.5f' % tuple(UVn[i]))
    for n in normals:
        lines.append('vn %.5f %.5f %.5f' % tuple(n))
    for ln_ in body:
        if isinstance(ln_, str):
            lines.append(ln_)
        else:
            lines.append('f ' + ' '.join('%d/%d/%d' % (remap[v_], remap[v_], nn) for v_, nn in ln_))
    if against and not QUIET:
        print('    %d faces of %s face against their old normals' % (against, parts[0].split('/')[-1]))
    return lines, count


def livery_materials(d):
    """The materials the skins replace, which carry the marks of a livery; None if the aircraft has no skin."""
    out = set()
    for f in os.listdir(d):
        if f.endswith('.skin'):
            for l in open(os.path.join(d, f)):
                if l.strip() and not l.startswith('#') and ',' in l:
                    out.add(l.split(',')[0].strip())
    return out or None


def pilot(seat, mat, uv):
    """A head and shoulders at a seat, in about a hundred triangles: an ellipsoid head and an ellipsoid across the shoulders.
    The seat's origin is the hip point; x runs forward, y to the left, z up."""
    sx, sy, sz = seat
    tris = []

    def ellipsoid(c, r, n=8, m=6):
        pts = {}
        for i in range(m + 1):
            th = math.pi * i / m
            for j in range(n):
                ph = 2 * math.pi * j / n
                pts[i, j] = ((c[0] + r[0] * math.sin(th) * math.cos(ph), c[1] + r[1] * math.sin(th) * math.sin(ph),
                              c[2] + r[2] * math.cos(th)), uv)
        for i in range(m):
            for j in range(n):
                a_, b_, c_, d_ = pts[i, j], pts[i, (j + 1) % n], pts[i + 1, (j + 1) % n], pts[i + 1, j]
                if i > 0:
                    tris.append((mat, [a_, d_, b_]) if False else (mat, [a_, b_, d_]))
                if i < m - 1:
                    tris.append((mat, [b_, c_, d_]))
    ellipsoid((sx - 0.02, sy, sz + 0.72), (0.11, 0.095, 0.12))        # head and helmet
    ellipsoid((sx - 0.08, sy, sz + 0.50), (0.13, 0.26, 0.17))          # shoulders and chest
    return tris


def seat_material(body_path, name):
    """The material of the body's own that does for leather and cloth, and a UV in it. -> (material, uv) or None"""
    first = {}
    mat = None
    vt = []
    for l in open(body_path):
        w = l.split()
        if not w:
            continue
        if w[0] == 'vt':
            vt.append((float(w[1]), float(w[2])))
        elif w[0] == 'usemtl':
            mat = w[1]
        elif w[0] == 'f' and mat not in first:
            p = w[1].split('/')
            if len(p) > 1 and p[1]:
                first[mat] = vt[int(p[1]) - 1]
    for pat in PILOT_MATERIALS:
        for m, uv in first.items():
            if fnmatch.fnmatchcase(last(m), pat):
                return m, uv
    return None


def main():
    args = [a for a in sys.argv[1:] if not a.startswith('--')]
    if not args:
        sys.exit(__doc__)
    name = args[0]
    root = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..', '..', 'target', 'aces', 'models', 'aircraft')
    d = os.path.join(root, name)
    aj = load_json(os.path.join(d, 'aircraft.json'))
    if 'model' in aj and 'parts' not in aj:
        sys.exit('%s takes the parts of %s: make that one' % (name, aj['model']))
    cfgpath = os.path.join(d, 'model.cfg')
    internal = internal_patterns(cfgpath)
    jobs = {}                                          # lod name -> [obj paths]
    jobs[name] = [os.path.join(d, name + '.obj')]

    def fuse(part, into):
        for child in part.get('parts', []):
            jobs[into].append(os.path.join(d, child['model']))
            fuse(child, into)
    for part in aj.get('parts', []):
        base = part['model'][:-4]
        jobs[base] = [os.path.join(d, part['model'])]
        fuse(part, base)
    for pr in aj.get('propellers', []):
        jobs[pr['model']] = [os.path.join(d, pr['model'] + '.obj')]
        hub = os.path.join(d, pr['model'] + '-hub.obj')
        if os.path.exists(hub):
            jobs[pr['model'] + '-hub'] = [hub]
    only = [a[8:] for a in sys.argv if a.startswith('--level=')]
    for level, cfg in LEVELS.items():
        if only and level not in only:
            continue
        run_level(name, d, aj, jobs, internal, level, cfg)
    if '--dry' not in sys.argv:
        text = open(cfgpath).read() if os.path.exists(cfgpath) else ''
        text = re.sub(r'\{\s*"type"\s+"lod"[^}]*\}\s*', '', text)          # ours, from before, and none else
        text = text.rstrip('\n') + ('\n' if text.strip() else '')
        for level, cfg in LEVELS.items():
            text += '{\n"type" "lod"\n"distance" "%d"\n}\n' % cfg['distance']
        with open(cfgpath, 'w') as f:
            f.write(text)


def run_level(name, d, aj, jobs, internal, level, cfg):
    global LIVERY
    LIVERY = livery_materials(d)
    global ERROR, PRUNE_SIZE, BUDGET, HUB_ERROR, BODY_FACTOR, COARSE_STRUTS, QUIET
    ERROR, PRUNE_SIZE, BUDGET = cfg['error'], cfg['prune'], cfg['budget']
    HUB_ERROR, BODY_FACTOR, COARSE_STRUTS = cfg['hub'], cfg['body'], cfg['struts']
    # a wing is 7 pixels thick seen end on at 400 px: its two skins must not be collapsed into one, so the error stays
    # under about half the thickness, and an aircraft that will not fit the budget with that is left over it
    cap = cfg['cap'] * float(os.environ.get('LOD_CAP', 1))          # LOD_CAP=0.5: a finer second try for a type that failed
    scales = [s for s in SCALES if ERROR * s <= cap] or [SCALES[0]]
    delete = cfg['delete'] + (EXTRA.get(name, []) if cfg['extra'] else []) + internal
    error = ERROR
    extra = []
    if cfg['pilot']:
        sm = seat_material(os.path.join(d, name + '.obj'), name)
        if sm:
            for s in aj.get('seats', []):
                extra += pilot(s['origin'], sm[0], sm[1])
        else:
            print('  (no leather or cloth in the body: no crew drawn)')
    def attempt(scale):
        global FREE
        total, made = 0, []
        for base, paths in jobs.items():
            paths = [p for p in paths if os.path.exists(p)]
            if not paths:
                continue
            before = sum(1 for p in paths for _ in parse_obj(p)[4])
            global LOCKNOW
            LOCKNOW = 0 if base.endswith('-hub') or FREE else LOCK     # an engine's fins need no seam held; at a coarse error nor does a wing's border
            e = error * scale
            e = max(e, HUB_ERROR) if base.endswith('-hub') else (min(e * BODY_FACTOR, 2 * cap) if base == name else e)     # a hull's two skins must not be one
            lines, n = build(paths, delete, e, extra if base == name else ())
            while lines is not None and n == 0 and e > 0.004:   # a part of small things all went: keep what the error allows
                e /= 2
                lines, n = build(paths, delete, e, extra if base == name else ())
            if lines is not None:
                total += n
                made.append((base, paths, before, n, lines))
        return total, made
    QUIET = True
    best = None
    for FREE_ in (False, True):           # the borders held first; let go only if the budget cannot be kept otherwise
        global FREE
        FREE = FREE_
        lo, hi = 0, len(scales) - 1
        while lo <= hi:
            mid = (lo + hi) // 2
            total, made = attempt(scales[mid])
            if "--verbose" in sys.argv: print("   %s x%g: %d" % ("free" if FREE else "locked", scales[mid], total))
            if total <= BUDGET:
                best = (scales[mid], made); hi = mid - 1
            else:
                lo = mid + 1
        if best:
            break
    if best is None:
        best = (scales[-1], made)
    scale, made = best
    QUIET = False
    total = 0
    print('%s %s: error x%g' % (name, level, scale))
    for base, paths, before, n, lines in made:
        total += n
        print('  %-22s %6d -> %5d  (fused: %s)' % (base, before, n, ', '.join(os.path.basename(p)[:-4] for p in paths[1:]) or '-'))
        if '--dry' not in sys.argv:
            with open(os.path.join(d, base + cfg['suffix'] + '.obj'), 'w') as f:
                f.write('\n'.join(lines) + '\n')
            if not base.startswith('propeller'):
                import lodwires          # no wire, control horn or bracing strand goes into a distant model (#1367)
                lodwires.clean(os.path.join(d, base + cfg['suffix'] + '.obj'))
    print('%s %s: %d triangles in all' % (name, level, total))


if __name__ == '__main__':
    main()
