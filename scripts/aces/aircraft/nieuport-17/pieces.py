import sys, os, glob
import numpy as np
from PIL import Image
F='/Users/jdolan/Coding/polish-nieuport-17/target/aces/models/aircraft/nieuport-17'
skins={m:np.asarray(Image.open(f'{F}/{m}.jpg').convert('RGB')) for m in ('ali','fuso')}
def pieces(P):
    parent=list(range(len(P)))
    def find(a):
        while parent[a]!=a:
            parent[a]=parent[parent[a]]; a=parent[a]
        return a
    seen={}
    for i,p in enumerate(P):
        for q in p:
            at=tuple(np.round(q,4))
            if at in seen: parent[find(i)]=find(seen[at])
            else: seen[at]=i
    parts={}
    for i in range(len(P)): parts.setdefault(find(i),[]).append(i)
    return list(parts.values())
for path in sorted(glob.glob(F+'/*.obj')):
    L=open(path).read().split('\n')
    v=np.array([[float(a) for a in l.split()[1:4]] for l in L if l.startswith('v ')])
    vt=np.array([[float(a) for a in l.split()[1:3]] for l in L if l.startswith('vt ')])
    m=None; faces={}
    for l in L:
        if l.startswith('usemtl '): m=l.split()[1].split('/')[-1]
        elif l.startswith('f ') and m in skins:
            c=[[int(a) for a in q.split('/')[:2]] for q in l.split()[1:]]
            faces.setdefault(m,[]).append(c)
    for m,fs in faces.items():
        P=[v[[c[0]-1 for c in f]] for f in fs]
        U=[vt[[c[1]-1 for c in f]] for f in fs]
        for part in sorted(pieces(P),key=lambda p:-len(p)):
            pts=np.concatenate([P[i] for i in part]); uv=np.concatenate([U[i] for i in part])
            lo,hi=pts.min(0),pts.max(0)
            img=skins[m]; h,w=img.shape[:2]
            px=img[np.clip(((1-uv[:,1])%1*h).astype(int),0,h-1),np.clip((uv[:,0]%1*w).astype(int),0,w-1)].mean(0)
            print('%-18s %-4s n=%5d lo=(%6.2f %6.2f %6.2f) hi=(%6.2f %6.2f %6.2f) uv=(%.3f %.3f)-(%.3f %.3f) rgb=%3d %3d %3d'%(os.path.basename(path),m,len(part),*lo,*hi,*uv.min(0),*uv.max(0),*px))
