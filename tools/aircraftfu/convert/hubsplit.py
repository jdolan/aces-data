"""Splits a combined propeller OBJ into blades and hub: hub = combined - blades, by each face's
vertex positions, uvs and material. Writes the blades as given and the hub with the combined
file's own vertex tables. Usage: hubsplit.py COMBINED.obj BLADES.obj OUT_BLADES.obj OUT_HUB.obj"""
import shutil, sys
from collections import Counter

combined, blades, out_blades, out_hub = sys.argv[1:5]


def parse(path):
    v, vt, vn, faces, mat, head = [], [], [], [], None, []
    for line in open(path):
        line = line.rstrip('\n')
        if line.startswith('#'):
            head.append(line)
        elif line.startswith('v '):
            v.append(line[2:])
        elif line.startswith('vt '):
            vt.append(line[3:])
        elif line.startswith('vn '):
            vn.append(line[3:])
        elif line.startswith('usemtl '):
            mat = line.split()[1]
        elif line.startswith('f '):
            idx = [tuple(int(i) - 1 for i in tok.split('/')) for tok in line.split()[1:]]
            faces.append((mat, idx))
    return v, vt, vn, faces, head


def key(v, vt, mat, idx):
    return (mat,) + tuple((v[a], vt[b]) for a, b, c in idx)


cv, cvt, cvn, cfaces, chead = parse(combined)
bv, bvt, bvn, bfaces, _ = parse(blades)
bkeys = Counter(key(bv, bvt, m, i) for m, i in bfaces)
hub, matched = [], Counter()
for m, i in cfaces:
    k = key(cv, cvt, m, i)
    if bkeys[k] > matched[k]:
        matched[k] += 1
    else:
        hub.append((m, i))
missing = sum((bkeys - matched).values())
if missing:
    sys.exit('hubsplit: %d blade faces are not in the combined propeller' % missing)
if len(hub) + len(bfaces) != len(cfaces):
    sys.exit('hubsplit: %d + %d != %d' % (len(hub), len(bfaces), len(cfaces)))
shutil.copyfile(blades, out_blades)
if hub:
    used_v = sorted({a for m, i in hub for a, b, c in i})
    used_vt = sorted({b for m, i in hub for a, b, c in i})
    used_vn = sorted({c for m, i in hub for a, b, c in i})
    rv = {o: n for n, o in enumerate(used_v)}
    rvt = {o: n for n, o in enumerate(used_vt)}
    rvn = {o: n for n, o in enumerate(used_vn)}
    out = [chead[0].replace('propeller of', 'propeller hub of') if chead else '# propeller hub']
    out += ['v ' + cv[o] for o in used_v] + ['vt ' + cvt[o] for o in used_vt] + ['vn ' + cvn[o] for o in used_vn]
    cur = None
    for m, i in sorted(hub, key=lambda f: f[0]):
        if m != cur:
            out.append('usemtl ' + m)
            cur = m
        out.append('f ' + ' '.join('%d/%d/%d' % (rv[a] + 1, rvt[b] + 1, rvn[c] + 1) for a, b, c in i))
    open(out_hub, 'w').write('\n'.join(out) + '\n')
mats = sorted({m.rsplit('/', 1)[-1] for m, i in hub})
print('combined %d = blades %d + hub %d; hub materials: %s' % (len(cfaces), len(bfaces), len(hub), ' '.join(mats)))
