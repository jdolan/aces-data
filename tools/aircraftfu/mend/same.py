"""same.py NEW OLD NAME...: whether each aircraft's parts in the models tree NEW stand where they do in OLD: the places
that their faces use (a point that no face uses is not looked at, nor how often a place is written), and the faces'
count."""
import glob, os, sys
import numpy as np


def places(path):
    v, used, faces = [], set(), 0
    for line in open(path):
        if line.startswith('v '):
            v.append(line.split()[1:4])
        elif line.startswith('f '):
            faces += 1
            used.update(int(c.split('/')[0]) - 1 for c in line.split()[1:])
    v = np.array(v, float).reshape(-1, 3)
    return np.unique(np.round(v[sorted(used)], 5), axis=0), faces


new, old = sys.argv[1:3]
for name in sys.argv[3:]:
    worst, said = 0.0, []
    for path in sorted(glob.glob(os.path.join(new, name, '*.obj'))):
        (a, fa), (b, fb) = places(path), places(os.path.join(old, name, os.path.basename(path)))
        if a.shape != b.shape or fa != fb:
            said.append('%s: %d places and %d faces, against %d and %d' % (os.path.basename(path), len(a), fa, len(b), fb))
        elif len(a):
            worst = max(worst, float(np.abs(a - b).max()))
    print('%s: %s' % (name, '; '.join(said) if said else 'the same places, within %.5f m' % worst))
