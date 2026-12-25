#!/usr/bin/env python3
"""Lists every part of the Pfalz longer than 0.8 m by file and material, with its face count and its size along, up
and across: wires, rods and struts among them (few faces, or one size very small), and the skins too.

    python3 -I -B scripts/aces/aircraft/pfalz-d3/wires.py        (from the repository's root)

Use it before guessing which sheet a wire wears: under a livery, a wire that wears a repainted material shows the
livery's colours in bits. It found the flying wires in the wings' files, wearing the cowl's material."""
import importlib.util,numpy as np,glob,os
spec=importlib.util.spec_from_file_location('fin','scripts/aces/aircraft/pfalz-d3/finishes.py');f=importlib.util.module_from_spec(spec);spec.loader.exec_module(f)
for path in sorted(glob.glob('target/aces/models/aircraft/pfalz-d3/*.obj')):
  o=f.Obj(path)
  for g,fs in o.groups.items():
    for c in f.o400.components(o,fs):
        p=np.array([o.p[v[0]-1] for face in c for v in face]); s=np.ptp(p,axis=0)
        if np.sort(s)[-1]>0.8:
            print(os.path.basename(path),g.split('/')[-1],len(c),s.round(2))
