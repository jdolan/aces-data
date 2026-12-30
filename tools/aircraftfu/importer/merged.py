"""One OBJ of the whole assembled aircraft (every part placed as aircraft.json places it, the propeller at its hub), beside the textures, so that a
renderer that draws one OBJ draws it all. -> the folder written, and the name of the OBJ."""
import json, os, shutil
from importer import settings


def merge(out, dest):
    os.makedirs(dest, exist_ok=True)
    name = os.path.basename(out.rstrip('/'))
    d = json.loads(settings.strip_comments(open(os.path.join(out, 'aircraft.json')).read()))
    files = [(name + '.obj', (0, 0, 0))]
    for p in d.get('parts', []):
        if p.get('model'):
            files.append((p['model'], (0, 0, 0)))
    for p in d['propellers']:
        files.append((p['model'] + '.obj', tuple(p['hub'])))
    vs, vts, vns, faces = [], [], [], []
    for f, hub in files:
        path = os.path.join(out, f)
        if not os.path.exists(path):
            continue
        nv, nt, nn = len(vs), len(vts), len(vns)
        for line in open(path):
            w = line.split()
            if line.startswith('v '):
                vs.append('v %.5f %.5f %.5f' % (float(w[1]) + hub[0], float(w[2]) + hub[2], float(w[3]) + hub[1]))
            elif line.startswith('vt '):
                vts.append(line.strip())
            elif line.startswith('vn '):
                vns.append(line.strip())
            elif line.startswith('usemtl'):
                faces.append(line.strip())
            elif line.startswith('f '):
                faces.append('f ' + ' '.join('/'.join(str(int(x) + o) if x else '' for x, o in zip(c.split('/'), (nv, nt, nn))) for c in w[1:]))
    open(os.path.join(dest, name + '.obj'), 'w').write('\n'.join(vs + vts + vns + faces) + '\n')
    for f in os.listdir(out):
        if f.endswith(('.png', '.mat', '.jpg')) and not f.startswith('assembled'):
            shutil.copy(os.path.join(out, f), dest)
    return dest, name
