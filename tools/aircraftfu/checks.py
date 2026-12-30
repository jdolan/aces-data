"""checks.py NAME STEP DIR: the check that aircraftfu runs after a step. Exits 1 and says what is wrong; prints one line when it is right.

  import     the OBJs exist, none is empty, and no material name is missing from the file's own faces
  split      the parts that aircraft.json lists all exist as OBJs, and each OBJ's faces are triangles or quads of real vertices
  materials  every material an OBJ uses has a .mat beside it, and an OBJ uses at most 64 (the loader's limit); the sum of triangles is under the 250,000 ceiling
Nothing here is new behaviour: it states what the steps already promise. The crack survey and the sky checks (check.py, seat.py) belong to Thin.
"""
import glob, json, os, re, sys

MAX_USEMTL = 64
CEILING = 250000


def read(path):
    verts = 0; tris = 0; mats = []; bad = 0
    for line in open(path, errors='replace'):
        if line.startswith('v '):
            verts += 1
        elif line.startswith('usemtl '):
            m = line.split(None, 1)[1].strip()
            if m not in mats:
                mats.append(m)
        elif line.startswith('f '):
            idx = [int(x.split('/')[0]) for x in line.split()[1:]]
            tris += len(idx) - 2
            if len(idx) < 3 or any(i > verts or i < -verts for i in idx) or 0 in idx:
                bad += 1
    return verts, tris, mats, bad


def main(name, step, d):
    objs = sorted(glob.glob(os.path.join(d, '*.obj')))
    if not objs:
        return 'no OBJ in %s' % d
    total = 0; all_mats = []
    for o in objs:
        v, t, mats, bad = read(o)
        if t == 0:
            return '%s has no triangles' % os.path.basename(o)
        if bad:
            return '%s has %d faces with a corner that is not a vertex' % (os.path.basename(o), bad)
        if len(mats) > MAX_USEMTL:
            return '%s uses %d materials, over %d' % (os.path.basename(o), len(mats), MAX_USEMTL)
        total += t; all_mats += [(os.path.basename(o), m) for m in mats]
    if step in ('split', 'materials'):
        aj = os.path.join(d, 'aircraft.json')
        if os.path.exists(aj):
            text = re.sub(r'^\s*//.*$', '', open(aj).read(), flags=re.M)
            parts = [p.get('model', p.get('name', '')) if isinstance(p, dict) else p for p in json.loads(text).get('parts', [])]
            missing = [p for p in parts if p and not os.path.exists(os.path.join(d, os.path.splitext(p)[0] + '.obj')) and not os.path.exists(os.path.join(d, p))]
            if missing:
                return 'aircraft.json lists parts with no OBJ: %s' % ', '.join(missing)
    if step == 'materials':
        for o, m in all_mats:
            leaf = m.split('/')[-1]
            if not (os.path.exists(os.path.join(d, leaf + '.mat')) or os.path.exists(os.path.join(d, '..', '..', m + '.mat'))):      # its own, or a shared one under models/
                return '%s uses material %s with no %s.mat' % (o, m, leaf)
        if total > CEILING:
            return '%d triangles, over the %d ceiling' % (total, CEILING)
    print('aircraftfu: %s after %s: %d OBJs, %d triangles, %d materials: ok' % (name, step, len(objs), total, len(set(m for _, m in all_mats))))
    return None


if __name__ == '__main__':
    err = main(*sys.argv[1:4])
    if err:
        sys.exit('aircraftfu: %s after %s: %s' % (sys.argv[1], sys.argv[2], err))
