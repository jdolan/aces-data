"""Lists the connected pieces of each material in the SPAD S.XIII's OBJs: faces, bounds, size and UV box, largest
first. The model has no part names, so this is how a part is found before finishes.py's kind() is taught to know it.

Run from scripts/aces: python3 -I -B aircraft/spad-s13/pieces.py > pieces.txt
"""
import glob
import importlib.util
import os
import sys

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
SCRIPTS = os.path.normpath(os.path.join(HERE, '..', '..'))
O400 = os.path.join(SCRIPTS, 'aircraft', 'handley-page-o400')
MODEL = os.path.normpath(os.path.join(SCRIPTS, '..', '..', 'target', 'aces', 'models', 'aircraft', 'spad-s13'))

sys.path[:0] = [SCRIPTS, os.path.join(SCRIPTS, 'surfaces'), O400]
spec = importlib.util.spec_from_file_location('o400f', os.path.join(O400, 'finishes.py'))
o400 = importlib.util.module_from_spec(spec)
spec.loader.exec_module(o400)

for path in sorted(glob.glob(MODEL + '/*.obj')):
    obj = o400.Obj(path)
    for material, faces in obj.groups.items():
        pieces = o400.components(obj, faces)
        print('==', os.path.basename(path), material, len(faces), 'faces', len(pieces), 'pieces')
        rows = []
        for piece in pieces:
            p = np.array([obj.p[c[0] - 1] for f in piece for c in f])
            t = np.array([obj.t[c[1] - 1] for f in piece for c in f])
            rows.append((len(piece), p.min(0), p.max(0), t.min(0), t.max(0)))
        rows.sort(key=lambda r: -r[0])
        for n, lo, hi, tl, th in rows:
            print('%5d  lo %6.2f %6.2f %6.2f  hi %6.2f %6.2f %6.2f  size %5.2f %5.2f %5.2f  uv %.2f %.2f - %.2f %.2f'
                  % (n, *lo, *hi, *(hi - lo), *tl, *th))
