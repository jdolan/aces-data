#!/usr/bin/env python3
"""
Gives the bare metal of the Albatros D.Va's fittings and of its cockpit materials of their own, `parts-metal` and
`cockpit-metal`, which mirror the sky (acmetal.py). `parts` and `cockpit` wear one sheet of small swatches, each of
one stuff, which relief.py names (PARTS, and STUFF for which are bare): the aluminium, the steel, the blued steel and
the stained sheet go to the metal; the wood, the boards, the leather, the cloth and the paint stay. A face goes by
the swatch that its middle lies in, as relief.py counts them. The four materials wear the same pictures.

relief.py already writes into the specularmap what each swatch's stuff reflects, texel by texel, so the map is not
touched here. `cockpit-metal` joins `cockpit` among the internal faces of model.cfg.

    metal.py

Run it last (rebuild.sh). Run with Python's -I; needs numpy. Run it again and the same files are written. The `-lod`
models keep `parts` and `cockpit` throughout.
"""
import os, sys
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(os.path.dirname(HERE)))
sys.path.insert(0, HERE)
import acmetal
from relief import PARTS, STUFF, SIZE

FOLDER = os.path.normpath(os.path.join(HERE, '..', '..', '..', '..', 'target', 'aces', 'models', 'aircraft', 'albatros-d5'))
M = 'aircraft/albatros-d5/'
FILES = ('albatros-d5', 'tail', 'wing-left', 'wing-right')
BARE = np.zeros((SIZE, SIZE), bool)
for stuff, boxes in PARTS.items():                      # in relief.py's order, and with its margin of three texels
    for x0, y0, x1, y1 in boxes:
        BARE[max(y0 - 3, 0):y1 + 4, max(x0 - 3, 0):x1 + 4] = STUFF[stuff][2]


def pick(xyz, uv):
    t = uv - np.floor(uv.min(1, keepdims=True) + 1e-6)
    c = t.mean(1)
    return BARE[np.clip(((1 - c[:, 1]) * SIZE).astype(int), 0, SIZE - 1), np.clip((c[:, 0] * SIZE).astype(int), 0, SIZE - 1)]


def main():
    for name in ('parts', 'cockpit'):
        rows = [(f, *acmetal.split(os.path.join(FOLDER, f + '.obj'), M + name, M + name + '-metal', pick)) for f in FILES]
        rows = [r for r in rows if len(r[1])]
        acmetal.shares([('%s, %s' % (name, r[0]), r[1], r[2]) for r in rows]
                       + [(name, np.concatenate([r[1] for r in rows]), np.concatenate([r[2] for r in rows]))])
        acmetal.material(FOLDER, name, name + '-metal', M)
    path = os.path.join(FOLDER, 'model.cfg')
    text = open(path).read()
    if '"face" "cockpit-metal"' not in text:
        open(path, 'w').write(text.replace('"face" "cockpit"\n', '"face" "cockpit"\n"face" "cockpit-metal"\n'))


if __name__ == '__main__':
    main()
