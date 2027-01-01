# Lists the connected parts of one material in an OBJ, each with its face count and its box (x, up, across), and so
# finds what a lump is made of or which faces to pick. Run:
#   python3 -I -B objparts.py <file.obj> <material, e.g. aircraft/common/enamel>
import numpy as np, collections, sys
path, mat = sys.argv[1:3]
v = []; m = None; F = []
for l in open(path):
    p = l.split()
    if l.startswith('v '):
        v.append(tuple(round(float(a), 4) for a in p[1:4]))
    elif l.startswith('usemtl '):
        m = p[1]
    elif l.startswith('f ') and m == mat:
        F.append([v[int(c.split('/')[0]) - 1] for c in p[1:]])
par = {}
def f(x):
    while par.setdefault(x, x) != x:
        par[x] = par[par[x]]; x = par[x]
    return x
for q in F:
    for a in q[1:]:
        par[f(a)] = f(q[0])
g = collections.defaultdict(list)
for q in F:
    g[f(q[0])].append(q)
print(len(F), 'faces', len(g), 'parts')
for k, qs in sorted(g.items(), key=lambda t: t[1][0][0]):
    pts = np.array([p for q in qs for p in q])
    print(' %4d' % len(qs), pts.min(0).round(2), pts.max(0).round(2))
