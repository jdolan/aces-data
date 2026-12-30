"""superset.py NAME...: that an aircraft thinned anew only gained: every triangle that is committed (HEAD) is in the
worktree's too, corner for corner, with its material, paint, normals and shade. One that is not says that it was thinned
from other models than the ones that shipped, as the Camel's and the Caproni's nearly were on 30 December, from before
their occlusion was baked afresh. Exits 1 if any is missing."""
import glob, os, subprocess, sys, tempfile
import numpy as np
sys.path.insert(0, os.path.join(os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..', '..'), 'tools', 'aircraftfu', 'convert'))
import acthin
W = os.environ.get('WORKTREE', os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..', '..')) + '/'
bad = 0


def keys(path):
    m = acthin.Mesh(path)
    n = [m.material(g) for g in range(len(m.groups))]
    data = np.concatenate([m.v[m.f[:, :, 0]], m.vt[m.f[:, :, 1]], m.vn[m.f[:, :, 2]], m.grey[m.f[:, :, 3]].reshape(len(m.f), 3, -1)], axis=2)
    data = np.round(data, 5) + 0.0
    return [(n[g], tuple(sorted(map(tuple, t)))) for g, t in zip(m.group, data.tolist())]


for name in sys.argv[1:]:
    lost = gained = 0
    for path in sorted(glob.glob(W + 'target/aces/models/aircraft/%s/*.obj' % name)):
        text = subprocess.run(['git', '-C', W, 'show', 'HEAD:' + path[len(W):]], capture_output=True, check=True).stdout
        with tempfile.TemporaryDirectory() as d:
            old = os.path.join(d, os.path.basename(path))
            open(old, 'wb').write(text)
            a, b = keys(old), keys(path)
        there, was = set(b), set(a)
        gone = [k for k in a if k not in there]
        lost += len(gone)
        gained += sum(k not in was for k in b)
        if gone:
            print('  %s: %d of %d committed triangles are not in it: %s' % (os.path.basename(path), len(gone), len(a), gone[0][0]))
    print('%s: %d gained, %d lost' % (name, gained, lost))
    bad += lost
sys.exit(bad > 0)
