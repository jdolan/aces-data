"""Runs acthin.materials() over every OBJ of every aircraft with two copies of acthin, and says where they differ or
fail: materials_check.py OLD_CONVERT NEW_CONVERT MODELS   (each the tools/aircraftfu/convert folder of a checkout)"""
import glob, importlib.util, os, sys
import numpy as np
def load(folder, name):
    sys.path.insert(0, folder)
    spec = importlib.util.spec_from_file_location(name, os.path.join(folder, 'acthin.py'))
    m = importlib.util.module_from_spec(spec); spec.loader.exec_module(m)
    sys.path.pop(0)
    return m
old, new, models = load(sys.argv[1], 'acthin_old'), load(sys.argv[2], 'acthin_new'), sys.argv[3]
old.MODELS = new.MODELS = models
same = differ = 0
failed_old, failed_new = {}, {}
for d in sorted(glob.glob(os.path.join(models, 'aircraft', '*'))):
    name = os.path.basename(d)
    for path in sorted(glob.glob(os.path.join(d, '*.obj'))):
        a = b = None
        try:
            a = old.materials(old.Mesh(path))
        except Exception as e:
            failed_old.setdefault(name, []).append('%s (%s)' % (os.path.basename(path), type(e).__name__))
        try:
            b = new.materials(new.Mesh(path))
        except Exception as e:
            failed_new.setdefault(name, []).append('%s (%s: %s)' % (os.path.basename(path), type(e).__name__, e))
        if a is not None and b is not None:
            if np.array_equal(a[0], b[0]) and np.array_equal(a[1], b[1]):
                same += 1
            else:
                differ += 1; print('DIFFERS', name, os.path.basename(path))
        elif b is not None:
            print('%-24s %-22s now read: %d triangles, %d hide, %d two-sided' % (name, os.path.basename(path), len(b[0]), b[0].sum(), b[1].sum()))
print('%d parts the same with both, %d differ; failed with the old: %d aircraft (%s); failed with the new: %s' % (same, differ, len(failed_old), ', '.join(sorted(failed_old)), failed_new or 'none'))
