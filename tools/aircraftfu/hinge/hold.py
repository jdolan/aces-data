"""Writes a copy of an aircraft's folder with one driver's control surfaces turned: hold.py FROM TO DRIVER DEGREES.
TO is made as .../models/aircraft/NAME, with the materials of FROM's tree beside it, so that persp.py paints it."""
import os, shutil, sys
import numpy as np
sys.path.insert(0, os.path.join(os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..', '..'), 'tools', 'aircraftfu', 'convert'))
import acthin
src, dst, driver, degrees = sys.argv[1], sys.argv[2], sys.argv[3], float(sys.argv[4])
assert '/models/aircraft/' in dst
shutil.rmtree(dst, ignore_errors=True)
os.makedirs(os.path.dirname(dst), exist_ok=True)
shutil.copytree(src, dst)
materials = os.path.join(dst[:dst.index('/models/') + len('/models')], 'aircraft', 'common')
if not os.path.exists(materials):
    os.symlink(os.path.join(src[:src.index('/models/') + len('/models')], 'aircraft', 'common'), materials)
acthin.MODELS = src[:src.index('/models/') + len('/models')]
for parent, hang in acthin.hinges(src).items():
    for model, pivot, axis, drive, travel in hang:
        if drive != driver or not degrees:
            continue
        lines = open(os.path.join(src, model)).read().split('\n')
        at = [i for i, l in enumerate(lines) if l.startswith('v ')]
        v = np.array([[float(a) for a in lines[i].split()[1:4]] for i in at])
        w = acthin.turned_about(v, np.array(pivot), axis, degrees)
        for i, p in zip(at, w):
            word = lines[i].split()
            word[1:4] = ['%.5f' % c for c in p]
            lines[i] = ' '.join(word)
        open(os.path.join(dst, model), 'w').write('\n'.join(lines))
        print(model, 'held at %.1f degrees about' % degrees, np.round(pivot, 4), np.round(axis, 3), 'trailing edge up' if w[np.argmin(v[:, 0])][1] > v[np.argmin(v[:, 0])][1] else 'trailing edge down')
