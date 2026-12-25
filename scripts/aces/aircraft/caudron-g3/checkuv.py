#!/usr/bin/env python3
"""
Checks a Caudron's OBJs after finishes.py: that every face it mapped flat (cowl, cover, gunsteel, rubber) carries the
coordinates it was given, and that no face names a coordinate or normal past the end of its file. Lines added before
acleather.py's mark once shifted the numbers of the block after it, and only this showed it.

    checkuv.py [caudron-g3 | caudron-g4]        from the worktree's root, with Python's -I
"""
import sys, glob, numpy as np
sys.path[:0]=['scripts/aces','scripts/aces/aircraft/caudron-g3']
import finishes as F, materials
n=sys.argv[1]; good=bad=0; over=0
tiles={'cowl':(F.TILE,F.TILE),'cover':(F.TILE,F.TILE),'gunsteel':materials.FINISH['gunsteel'][1],'rubber':materials.FINISH['rubber'][1]}
for path in sorted(glob.glob('target/aces/models/aircraft/%s/*.obj'%n)):
    L=open(path).read().split('\n')
    v=np.array([[float(a) for a in l.split()[1:4]] for l in L if l.startswith('v ')])
    vt=[[float(a) for a in l.split()[1:3]] for l in L if l.startswith('vt ')]
    nvn=sum(l.startswith('vn ') for l in L); m=None
    for l in L:
        if l.startswith('usemtl '): m=l.split()[1].split('/')[-1]
        if l.startswith('f '):
            c=[x.split('/') for x in l.split()[1:]]
            if any(int(x[1])>len(vt) or (len(x)>2 and x[2] and int(x[2])>nvn) for x in c): over+=1; continue
            if m in tiles:
                ok=np.allclose(F.flat(v[[int(x[0])-1 for x in c]],tiles[m]),[vt[int(x[1])-1] for x in c],atol=1e-3); good+=ok; bad+=not ok
print(n,'flat-mapped faces right',good,'wrong',bad,'indices past the end',over)
