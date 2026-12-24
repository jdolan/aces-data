#!/usr/bin/env python3
"""
Gives the metal of the Sopwith Camel's nose a material of its own, camel_nose, in the shipped OBJ, so that its
finish can be set apart from the fabric's. It wears camel_side's skin and liveries: acdetail.py writes its .mat
and theirs, and the liveries' .skin lines, from the detail recipe's `also`.

    nose.py

Run with Python's -I; needs numpy. Run it again and nothing moves.
"""
import os
import numpy as np

PATH = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..', '..', '..', 'target', 'aces', 'models',
                    'aircraft', 'sopwith-camel', 'sopwith-camel.obj')
SIDE, NOSE = 'aircraft/sopwith-camel/camel_side', 'aircraft/sopwith-camel/camel_nose'
RECT = (0.0, 380 / 2048, 500 / 2048, 1500 / 2048)      # the nose's art on the sheet: u0, v0, u1, v1, v from the top
AFT = 1.30                                              # no metal lies farther aft than this, in metres


def main():
    lines = open(PATH).read().split('\n')
    if 'usemtl ' + NOSE in lines:
        print('the nose has its own material')
        return
    x = [float(l.split()[1]) for l in lines if l.startswith('v ')]
    vt = np.array([[float(a) for a in l.split()[1:3]] for l in lines if l.startswith('vt ')])
    kept, moved, material = [], [], None
    for line in lines:
        if line.startswith('usemtl '):
            material = line.split()[1]
        if line.startswith('f ') and material == SIDE:
            corners = [c.split('/') for c in line.split()[1:]]
            uv = vt[[int(c[1]) - 1 for c in corners]] % 1.0
            u, v = uv[:, 0].mean(), 1 - uv[:, 1].mean()
            if RECT[0] <= u < RECT[2] and RECT[1] <= v < RECT[3] and np.mean([x[int(c[0]) - 1] for c in corners]) > AFT:
                moved.append(line)
                continue
        kept.append(line)
    while kept and not kept[-1]:
        kept.pop()
    open(PATH, 'w').write('\n'.join(kept + ['usemtl ' + NOSE] + moved) + '\n')
    print('%d faces of the nose to %s' % (len(moved), NOSE))


if __name__ == '__main__':
    main()
