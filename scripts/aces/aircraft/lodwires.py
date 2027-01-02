#!/usr/bin/env python3
"""Takes the wires out of an aircraft's distant models (#1367): loose pieces that are long and thin, under a pixel at 256 m or 768 m.

    lodwires.py <aircraft> ... [--dry]        every <part>-lod.obj and -lod2.obj of the aircraft
    lodwires.py --all [--dry]                 every aircraft that has them
    lodwires.py <aircraft> ... | --all --check    fails unless no piece over 30 cm long is thinner than ROD (2.5 cm) in both its small extents

A flying, landing, bracing or control wire is a piece of the model that is joined to nothing, a strand at most a few centimetres
thick, and metres long. At 256 m a pixel is 0.19 m at 4K, and at 768 m half a metre: a wire is under one, and is drawn as dots that
come and go. lod.py and lod2blender.py call `clean` on what they write, so that a remade model has none, and this script does
the same to the models that are there.

A piece is the faces that share an edge (to a millimetre), so that a wire that only touches a strut is a piece of its own; its length and thickness are the largest and the middle
extent along its own axes (a principal-component fit). It goes when it is

    over LONG and thinner than WIRE, whatever it is made of: a wire;
    over LONG_THIN and thinner than THIN, and not made of a KEEP material: a control rod, a turnbuckle, a bracing wire;
    shorter than SMALL[level] in every direction, thinner than FLAT[level], and made of one of FITTINGS: a control horn, a bolt, a fitting.

What is kept: struts, undercarriage legs, tail booms, skids, exhausts, gun barrels, tyres and the skins (KEEP), and any piece
that is joined to the aircraft: a strut's end touches its wing, and a wire that starts at one is part of it.
Run it with the python of ~/Coding/aces-sources/lod/venv, or any with numpy.
"""
import collections
import fnmatch
import glob
import os
import sys

import numpy as np

# Every size is in metres. A pixel at 256 m is about 0.24 m on Jay's screen, and at 768 m three times that.
WIRE = 0.012             # anything this thin (its middle extent) and over LONG is a wire, whatever it is made of
LONG = 0.5
ROD = 0.025            # a piece over LONG_THIN with its two smaller extents both under this is a wire, whatever it is called
# a strut is 4 cm or more; a rod this thin that is one of these is a gun barrel, a pipe, a tyre or a boom, not a wire
ROD_EXEMPT = ['exhaust*', 'stack*', 'manifold*', 'spandau*', 'lewis*', 'vickers*', 'jacket*', 'gunbarrel*', 'tyre*', 'tire*',
              'wheel*', 'axle*', 'boom*', 'skid*', 'propeller*']
THIN = 0.05              # a long piece under this is a wire, a control rod or a turnbuckle, unless it is a KEEP material
LONG_THIN = 0.3          # how long such a piece must be
SMALL = {'lod': 0.15, 'lod2': 0.6}
FLAT = {'lod': 0.06, 'lod2': 0.12}      # and no thicker than this: a horn is a plate or a stub, a cylinder or a hub is not     # a loose piece shorter than this in every direction is a horn, a bolt or a fitting: under a pixel
# the small loose pieces of these are horns, bolts and fittings; those of an engine, a cockpit or a skin are its detail, and stay
FITTINGS = ['casting*', 'gunsteel*', 'fittings*', 'steel', 'steel*', 'brass*', 'alloy*', 'floaters*', 'wire*', 'arame*', 'thread*',
            'string*', 'cable*', 'rigging*']
# what is kept however thin or small: struts, legs, booms, skids, exhausts, gun barrels, tyres, wheels, roundels and crosses
KEEP = ['strut*', 'spruce*', 'tube*', 'tubes*', 'legs*', 'leg*', 'skid*', 'gear*', 'exhaust*', 'stack*', 'manifold*', 'tyre*',
        'tire*', 'rubber*', 'disc*', 'roundel*', 'cross*', 'wheel*', 'spandau*', 'lewis*', 'vickers*', 'jacket*', 'gunbarrel*',
        'spoke*', 'steelwork*', 'wood*', 'ply*', 'pine*', 'hull*', 'fuselage*', 'wings*', 'tail*', 'cowl*', 'nose*', 'paint',
        'cabin*', 'boom*', 'axle*']

SLIVER_H = 0.02          # a face of a strut, a leg or a fitting that is narrower than this and longer than SLIVER_L is a strand of a wire that is built
SLIVER_L = 0.12          # into the strut it braces, or into a leg: no strut is that narrow, and it is under a pixel
SLIVER_MATS = ['strut*', 'spruce*', 'tube*', 'tubes*', 'legs*', 'leg*', 'gear*', 'steel', 'steel*', 'casting*', 'gunsteel*',
               'fittings*', 'brass*', 'alloy*', 'floaters*', 'wire*', 'arame*', 'thread*', 'string*', 'cable*', 'rigging*']


def last(m):
    return m.split('/')[-1]


def is_fitting(materials):
    m = materials.most_common(1)[0][0]
    return any(fnmatch.fnmatchcase(last(m), p) for p in FITTINGS)


def kept(materials):
    """the material that most of a piece is made of is one of KEEP"""
    m = materials.most_common(1)[0][0]
    return any(fnmatch.fnmatchcase(last(m), p) for p in KEEP)


def parse(path):
    lines = open(path, errors='replace').read().split('\n')
    return lines


def loose_wires(lines, level):
    """-> set of face line numbers to remove"""
    V = []
    faces = []              # (line number, [vertex indices], material)
    mat = ''
    for n, l in enumerate(lines):
        if l.startswith('v '):
            V.append([float(x) for x in l.split()[1:4]])
        elif l.startswith('usemtl'):
            mat = l.split()[1]
        elif l.startswith('f '):
            faces.append((n, [int(t.split('/')[0]) - 1 for t in l.split()[1:]], mat))
    if not faces:
        return set()
    V = np.array(V)
    key = {}
    idx = [key.setdefault(tuple(np.round(v, 3)), len(key)) for v in V]
    # a piece is the faces that share an edge: a wire that only touches a strut at a point is a piece of its own
    parent = list(range(len(faces)))

    def find(a):
        while parent[a] != a:
            parent[a] = parent[parent[a]]
            a = parent[a]
        return a
    edges = {}
    for fi, (_, q, _) in enumerate(faces):
        for i in range(len(q)):
            e = tuple(sorted((idx[q[i]], idx[q[(i + 1) % len(q)]])))
            if e in edges:
                parent[find(fi)] = find(edges[e])
            else:
                edges[e] = fi
    P = np.array(list(key))
    comps = collections.defaultdict(lambda: [set(), [], collections.Counter()])
    for fi, (n, q, m) in enumerate(faces):
        c = comps[find(fi)]
        c[0].update(idx[t] for t in q)
        c[1].append(n)
        c[2][m] += len(q) - 2
    drop = set()
    for fi, (n, q, m) in enumerate(faces):
        if len(q) >= 3 and any(fnmatch.fnmatchcase(last(m), p) for p in SLIVER_MATS):
            A, B, C = (P[idx[t]] for t in q[:3])
            edges3 = [np.linalg.norm(B - A), np.linalg.norm(C - B), np.linalg.norm(A - C)]
            area2 = np.linalg.norm(np.cross(B - A, C - A))
            lng = max(edges3)
            if lng > SLIVER_L and lng > 0 and area2 / lng < SLIVER_H:
                drop.add(n)
    for verts, fl, mats in comps.values():
        if len(verts) < 3:
            continue
        X = P[list(verts)]
        X = X - X.mean(0)
        _, _, vt = np.linalg.svd(X, full_matrices=False)
        e = np.ptp(X @ vt.T, axis=0)
        if level == 'lod2' and e[0] > 1.5 and e[2] < 0.04 and is_fitting(mats):
            drop.update(fl)                                   # a lattice of wires that the collapse made into a flat sheet
        elif e[0] > LONG and e[1] < WIRE:
            drop.update(fl)                                   # a wire, of any material
        elif e[0] > LONG_THIN and e[1] < ROD and e[2] < ROD and not any(fnmatch.fnmatchcase(last(m), q) for m in mats for q in ROD_EXEMPT):
            drop.update(fl)                                   # a bracing or undercarriage wire called a strut, or a rubber cord
        elif kept(mats):
            continue
        elif e[0] > LONG_THIN and e[1] < THIN:
            drop.update(fl)                                   # a control rod, a turnbuckle, a bracing wire
        elif e[0] < SMALL[level] and e[2] < FLAT[level] and is_fitting(mats):
            drop.update(fl)                                   # a horn, a bolt, a fitting
    return drop


def clean(path, dry=False):
    level = "lod2" if path.endswith("-lod2.obj") else "lod"
    """Removes the wires from one model. -> (triangles before, after)"""
    lines = parse(path)
    tris = lambda ls: sum(len(l.split()) - 3 for l in ls if l.startswith('f '))
    before = tris(lines)
    drop = loose_wires(lines, level)
    if not drop:
        return before, before
    kept = [l for n, l in enumerate(lines) if n not in drop]
    # the places and normals no face uses go, and the rest are numbered again
    used = [set(), set(), set()]
    for l in kept:
        if l.startswith('f '):
            for t in l.split()[1:]:
                for i, p in enumerate(t.split('/')):
                    if p:
                        used[i].add(int(p))
    remap = [{}, {}, {}]
    count = [0, 0, 0]
    out = []
    for l in kept:
        w = l.split(None, 1)[0] if l.strip() else ''
        slot = {'v': 0, 'vt': 1, 'vn': 2}.get(w)
        if slot is not None:
            count[slot] += 1
            if count[slot] in used[slot]:
                remap[slot][count[slot]] = len(remap[slot]) + 1
                out.append(l)
        elif w == 'f':
            ts = []
            for t in l.split()[1:]:
                ts.append('/'.join(str(remap[i][int(p)]) if p else '' for i, p in enumerate(t.split('/'))))
            out.append('f ' + ' '.join(ts))
        else:
            out.append(l)
    if not dry:
        with open(path, 'w') as f:
            f.write('\n'.join(out))
    after = tris(out)
    if not dry and after < before:
        after = clean(path)[1]               # what is left of a strut after its wire went may be a wire: until nothing more goes
    return before, after


def thin_pieces(path):
    """-> [(length, thickness, material, middle)] of the pieces over 30 cm long whose two smaller extents are both under ROD"""
    lines = parse(path)
    V = []
    faces = []
    mat = ''
    for l in lines:
        if l.startswith('v '):
            V.append([float(x) for x in l.split()[1:4]])
        elif l.startswith('usemtl'):
            mat = last(l.split()[1])
        elif l.startswith('f '):
            faces.append(([int(t.split('/')[0]) - 1 for t in l.split()[1:]], mat))
    key = {}
    idx = [key.setdefault(tuple(np.round(v, 3)), len(key)) for v in V]
    P = np.array(list(key)) if key else np.zeros((0, 3))
    parent = list(range(len(faces)))

    def find(a):
        while parent[a] != a:
            parent[a] = parent[parent[a]]
            a = parent[a]
        return a
    edges = {}
    for fi, (q, _) in enumerate(faces):
        for i in range(len(q)):
            e = tuple(sorted((idx[q[i]], idx[q[(i + 1) % len(q)]])))
            if e in edges:
                parent[find(fi)] = find(edges[e])
            else:
                edges[e] = fi
    comps = collections.defaultdict(lambda: [set(), collections.Counter()])
    for fi, (q, m) in enumerate(faces):
        c = comps[find(fi)]
        c[0].update(idx[t] for t in q)
        c[1][m] += 1
    out = []
    for verts, mats in comps.values():
        if len(verts) < 3:
            continue
        X = P[list(verts)]
        mid = X.mean(0)
        e = np.sort(np.ptp((X - mid) @ np.linalg.svd(X - mid, full_matrices=False)[2].T, axis=0))[::-1]
        m = mats.most_common(1)[0][0]
        if e[0] > 0.3 and e[1] < ROD and e[2] < ROD and not any(fnmatch.fnmatchcase(m, q) for q in ROD_EXEMPT):
            out.append((round(float(e[0]), 2), round(float(e[1]), 3), m, np.round(mid, 2).tolist()))
    return out


def check(name, root):
    """the models of an aircraft that still have a wire (the same count as `--check` prints) -> a list of lines"""
    bad = []
    for f in sorted(glob.glob(os.path.join(root, name, '*-lod.obj')) + glob.glob(os.path.join(root, name, '*-lod2.obj'))):
        if os.path.basename(f).startswith('propeller'):
            continue                  # a rotary's cylinders and a propeller's blades are thin and long, and are not wires
        for t in thin_pieces(f):
            bad.append('%s: %s' % (os.path.basename(f), t))
    return bad


def main():
    args = [a for a in sys.argv[1:] if not a.startswith('--')]
    root = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..', '..', 'target', 'aces', 'models', 'aircraft')
    if '--all' in sys.argv:
        args = sorted(os.path.basename(d) for d in glob.glob(os.path.join(root, '*')) if glob.glob(os.path.join(d, '*-lod*.obj')))
    if not args:
        sys.exit(__doc__)
    if '--check' in sys.argv:
        failed = 0
        for name in args:
            bad = check(name, root)
            failed += len(bad)
            for b in bad:
                print('%-22s wire left: %s' % (name, b))
        print('%d wires left' % failed)
        sys.exit(1 if failed else 0)
    for name in args:
        row = {}
        for f in sorted(glob.glob(os.path.join(root, name, '*-lod.obj')) + glob.glob(os.path.join(root, name, '*-lod2.obj'))):
            if os.path.basename(f).startswith('propeller'):
                continue
            lv = 'lod2' if f.endswith('-lod2.obj') else 'lod'
            b, a = clean(f, '--dry' in sys.argv)
            x = row.setdefault(lv, [0, 0])
            x[0] += b
            x[1] += a
        print('%-22s' % name, '   '.join('%s %6d -> %6d' % (lv, b, a) for lv, (b, a) in sorted(row.items())))


if __name__ == '__main__':
    main()
