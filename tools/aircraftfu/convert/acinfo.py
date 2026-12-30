"""Per-object triangles and bounds of AC3D models, in the game frame (x nose, y left, z up, metres),
placed as ac2obj.py places them, before it centres the airframe.

Usage: acinfo.py MODEL.ac [--add FILE.ac@X,Y,Z ...] [--match REGEX] [--depth N]
Each object's bounds include everything beneath it.
"""
import os
import argparse, importlib.util, re, sys

spec = importlib.util.spec_from_file_location('ac2obj', os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..', '..', 'scripts', 'aces', 'ac2obj.py'))
ac2obj = importlib.util.module_from_spec(spec)
spec.loader.exec_module(ac2obj)

ap = argparse.ArgumentParser()
ap.add_argument('model')
ap.add_argument('--add', action='append', default=[])
ap.add_argument('--match', default='')
ap.add_argument('--depth', type=int, default=99)
args = ap.parse_args()

sources = [(args.model, (0.0, 0.0, 0.0))]
for add in args.add:
    f, _, at = add.partition('@')
    sources.append((f, ac2obj.offset_to_ac(*ac2obj.vector(at or '0,0,0', '--add'))))
match = re.compile(args.match)
stems = set()
for f, at in sources:
    stem = f.rsplit('/', 1)[-1].rsplit('.', 1)[0]
    k, base = 2, stem
    while stem in stems:
        stem, k = '%s#%d' % (base, k), k + 1
    stems.add(stem)
    materials, world = ac2obj.read_ac(f, stem)

    def points(o, off):
        m = ac2obj.compose(off, o)
        pts = [ac2obj.ac_to_game(ac2obj.apply(m, v)) for v in o.verts]
        tris = sum(len(r) - 2 for fl, mat, r in o.surfs if not fl & 0xF)
        for kid in o.kids:
            p, t = points(kid, m)
            pts += p
            tris += t
        return pts, tris

    def visit(o, off, depth):
        m = ac2obj.compose(off, o)
        if depth <= args.depth and match.search(o.path):
            pts, tris = points(o, off)
            if pts:
                lo = [min(p[k] for p in pts) for k in range(3)]
                hi = [max(p[k] for p in pts) for k in range(3)]
                print('%-60s %6d  min %7.3f %7.3f %7.3f  max %7.3f %7.3f %7.3f' % (o.path, tris, *lo, *hi))
        for kid in o.kids:
            visit(kid, m, depth + 1)

    visit(world, at, 0)
