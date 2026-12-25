"""sight.py DIR: which points on the Dolphin's board line the pilot's eye can see (DIR its models/aircraft folder). Rays from the eye to each point
against every OBJ's triangles but the dials' and the board's own."""
import sys, glob, numpy as np
tris=[]
for p in glob.glob(sys.argv[1]+'/*.obj'):
    if 'propeller' in p: continue
    v=[];mat=None
    for s in open(p):
        if s.startswith('v '): v.append([float(a) for a in s.split()[1:4]])
        elif s.startswith('usemtl'): mat=s.split()[1]
        elif s.startswith('f ') and not mat.endswith('dials') and mat!='woods/pine':
            i=[int(c.split('/')[0])-1 for c in s.split()[1:]]
            for k in range(1,len(i)-1): tris.append((v[i[0]],v[i[k]],v[i[k+1]]))
T=np.array(tris); A=T[:,0]; E1=T[:,1]-A; E2=T[:,2]-A
eye=np.array([1.255,1.272,0.0])
def clear(to):
    d=to-eye; h=np.cross(d,E2); a=(E1*h).sum(1); ok=np.abs(a)>1e-12
    f=1/np.where(ok,a,1); s=eye-A; u=f*(s*h).sum(1); q=np.cross(s,E1); w=f*(q@d); t=f*(E2*q).sum(1)
    return not (ok&(u>=0)&(w>=0)&(u+w<=1)&(t>1e-4)&(t<0.995)).any()
TILT=np.radians(56); rise=np.array([np.sin(TILT),np.cos(TILT),0]); to=np.array([1.84,0.87,0])
for lift in np.arange(0.10,-0.07,-0.01):
    print('%+.3f'%lift, ' '.join('.#'[clear(to+rise*lift+np.array([0,0,z]))] for z in np.arange(-0.10,0.101,0.01)), (to+rise*lift).round(2)[:2])
