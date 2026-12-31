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

import numpy as np
import meshoptimizer as mo

ERROR = 0.05
HUB_ERROR = 0.12       # an engine and its cooling fins are not seen at a kilometre
DISTANCE = 1000

# material patterns (fnmatch, on the name after its last slash) whose faces are not drawn at a kilometre
DELETE = ['gunsteel*', 'gun*', 'thread*', 'wire*', 'string*', 'woundstring*', 'rigging*', 'cable*', 'glass*', 'celluloid*',
          'sight*', 'rivet*', 'bolt*', 'screw*', 'slot_screw*', 'nut*', 'asi*', 'tacho*', 'quadrant*', 'mkv*',
          'markvaaltimeter*', 'panel*', 'wicker*', 'horsehair*', 'leather*']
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
from meshoptimizer import simplifier as _s

_f = _s.lib.meshopt_simplifyWithAttributes          # the package's wrapper passes the error as a bare Python float
_P = ctypes.POINTER
_f.argtypes = [_P(ctypes.c_uint), _P(ctypes.c_uint), ctypes.c_size_t, _P(ctypes.c_float), ctypes.c_size_t, ctypes.c_size_t,
               _P(ctypes.c_float), ctypes.c_size_t, _P(ctypes.c_float), ctypes.c_size_t, _P(ctypes.c_ubyte), ctypes.c_size_t,
               ctypes.c_float, ctypes.c_uint, _P(ctypes.c_float)]
_f.restype = ctypes.c_size_t


def simplify_group(P, A, W, tris, error):
    """tris: (T,3) uint32 indices into P/A; -> the simplified (T',3), as vertex indices of P."""
    used, inv = np.unique(tris, return_inverse=True)
    pos = np.ascontiguousarray(P[used], np.float32)
    att = np.ascontiguousarray(A[used], np.float32)
    idx = np.ascontiguousarray(inv.astype(np.uint32).reshape(-1))
    dest = np.zeros_like(idx)
    err = ctypes.c_float(0)
    n = _f(dest.ctypes.data_as(_P(ctypes.c_uint)), idx.ctypes.data_as(_P(ctypes.c_uint)), len(idx),
           pos.ctypes.data_as(_P(ctypes.c_float)), len(pos), 12, att.ctypes.data_as(_P(ctypes.c_float)), att.shape[1] * 4,
           W.ctypes.data_as(_P(ctypes.c_float)), len(W), None, 12, error, 4 | 8, ctypes.byref(err))
    return used[dest[:n].reshape(-1, 3)]


def build(parts, delete, error):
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
    Nn = [n / (np.linalg.norm(n) or 1.0) if np.linalg.norm(n) else np.array([0, 1, 0], np.float32) for n in Nsum]
    if not groups:
        return None, 0
    P = np.array(Pn, np.float32)
    A = np.hstack([np.array(Cn, np.float32), np.array(UVn, np.float32), np.array(Nn, np.float32)])
    W = np.array([0.02, 0.02, 0.02, 0.1, 0.1, 0.02, 0.02, 0.02], np.float32)
    out = {}
    for mat, tris in groups.items():
        t = simplify_group(P, A, W, np.array(tris, np.uint32), error)
        if len(t):
            out[mat] = t
    used = sorted({int(i) for t in out.values() for i in t.reshape(-1)})
    remap = {o: n + 1 for n, o in enumerate(used)}
    lines = ['# low-poly version for the far view, by scripts/aces/aircraft/lod.py']
    for i in used:
        lines.append('v %.5f %.5f %.5f %.2f %.2f %.2f' % (*P[i], *Cn[i]))
    for i in used:
        lines.append('vt %.5f %.5f' % tuple(UVn[i]))
    for i in used:
        n = Nn[i]
        l = float(np.linalg.norm(n)) or 1.0
        lines.append('vn %.5f %.5f %.5f' % (n[0] / l, n[1] / l, n[2] / l))
    count = 0
    for mat, t in out.items():
        lines.append('usemtl ' + mat)
        for a, b, c in t:
            lines.append('f ' + ' '.join('%d/%d/%d' % ((remap[int(q)],) * 3) for q in (a, b, c)))
            count += 1
    return lines, count


def main():
    args = [a for a in sys.argv[1:] if not a.startswith('--')]
    if not args:
        sys.exit(__doc__)
    name = args[0]
    error = float(sys.argv[sys.argv.index('--error') + 1]) if '--error' in sys.argv else ERROR
    if '--error' in sys.argv:
        args = [a for a in args if a != str(error)]
    root = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..', '..', 'target', 'aces', 'models', 'aircraft')
    d = os.path.join(root, name)
    aj = load_json(os.path.join(d, 'aircraft.json'))
    if 'model' in aj and 'parts' not in aj:
        sys.exit('%s takes the parts of %s: make that one' % (name, aj['model']))
    delete = DELETE + EXTRA.get(name, []) + internal_patterns(os.path.join(d, 'model.cfg'))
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
        for key in ('model', 'hubModel'):
            pass
        jobs[pr['model']] = [os.path.join(d, pr['model'] + '.obj')]
        hub = os.path.join(d, pr['model'] + '-hub.obj')
        if os.path.exists(hub):
            jobs[pr['model'] + '-hub'] = [hub]
    total = 0
    for base, paths in jobs.items():
        paths = [p for p in paths if os.path.exists(p)]
        if not paths:
            print('  %-22s (no file)' % base)
            continue
        before = sum(1 for p in paths for _ in parse_obj(p)[4])
        e = max(error, HUB_ERROR) if base.endswith('-hub') else error
        lines, n = build(paths, delete, e)
        while lines is not None and n == 0 and e > 0.004:       # a part of small things all went: keep what the error allows
            e /= 2
            lines, n = build(paths, delete, e)
        if lines is None:
            print('  %-22s %6d -> nothing' % (base, before))
            continue
        total += n
        print('  %-22s %6d -> %5d  (fused: %s)' % (base, before, n, ', '.join(os.path.basename(p)[:-4] for p in paths[1:]) or '-'))
        if '--dry' not in sys.argv:
            with open(os.path.join(d, base + '-lod.obj'), 'w') as f:
                f.write('\n'.join(lines) + '\n')
    print('%s: %d triangles in all' % (name, total))
    cfg = os.path.join(d, 'model.cfg')
    if '--dry' not in sys.argv:
        text = open(cfg).read() if os.path.exists(cfg) else ''
        if '"lod"' not in text:
            with open(cfg, 'w') as f:
                f.write(text + ('\n' if text and not text.endswith('\n') else '') + '{\n"type" "lod"\n"distance" "%d"\n}\n' % DISTANCE)


main()
