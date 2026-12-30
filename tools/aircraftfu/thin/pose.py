"""pose.py MODELS AIRCRAFT SURFACE.obj END OUT.obj: a control surface's OBJ at an end of its travel (0 or -1)."""
import os, sys
import numpy as np
sys.path.insert(0, os.path.join(os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..', '..'), 'tools', 'aircraftfu', 'convert'))
import acthin
models, name, surface, end, out = sys.argv[1:6]
directory = os.path.join(models, 'aircraft', name)
hang = acthin.hinges(directory)
pivot, axis, travel = next((p, a, t) for s in hang.values() for m, p, a, _, t in s if m == surface)
degrees = travel[int(end)][1]
print(surface, 'pivot', pivot, 'axis', axis, 'travel', travel, 'turned', degrees)
lines = open(os.path.join(directory, surface)).read().split('\n')
v = np.array([[float(x) for x in l.split()[1:4]] for l in lines if l.startswith('v ')])
n = np.array([[float(x) for x in l.split()[1:4]] for l in lines if l.startswith('vn ')])
v = acthin.turned_about(v, np.array(pivot), axis, degrees)
if len(n):
    n = acthin.turned_about(n, np.zeros(3), axis, degrees)
vi = ni = 0
with open(out, 'w') as f:
    for l in lines:
        if l.startswith('v '):
            rest = l.split()[4:]
            f.write('v %.6f %.6f %.6f%s\n' % (tuple(v[vi]) + ((' ' + ' '.join(rest)) if rest else '',)))
            vi += 1
        elif l.startswith('vn '):
            f.write('vn %.5f %.5f %.5f\n' % tuple(n[ni]))
            ni += 1
        else:
            f.write(l + '\n')
