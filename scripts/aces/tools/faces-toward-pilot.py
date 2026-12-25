# faces-toward-pilot.py <a checkout's target/aces> <aircraft> <x0> <x1> <out.png> [across0 across1 up0 up1]
# An orthographic look from the pilot toward the nose at an instrument board: every face of the airframe's OBJ between
# x0 and x1 (metres toward the nose) that faces the pilot, textured, unlit, the nearest to the pilot winning. The viewer
# cannot look down into a cockpit; this shows whether the dials are in view at all (the Pup's sat behind its board),
# and what the board wears. The window defaults to 0.72 m across and up 0.25 to 0.72. Textures that the checkout lacks come from this script's own checkout.
import numpy as np, os, sys
from PIL import Image
ROOT=sys.argv[1].rstrip('/')+'/'; AC=sys.argv[2]; D=ROOT+'models/aircraft/'+AC+'/'; sys.argv[1:3]=[]
OWN=os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)),'..','..','..','target','aces'))+'/'
v=[];vt=[];F=[];m=None
for l in open(D+AC+'.obj'):
    if l.startswith('v '): v.append([float(a) for a in l.split()[1:4]])
    elif l.startswith('vt '): vt.append([float(a) for a in l.split()[1:3]])
    elif l.startswith('usemtl '): m=l.split()[1]
    elif l.startswith('f '):
        c=[x.split('/') for x in l.split()[1:4]]; F.append((m,[int(x[0])-1 for x in c],[int(x[1])-1 for x in c]))
v=np.array(v);vt=np.array(vt)
X0,X1=float(sys.argv[1]),float(sys.argv[2]); S=2400
A0,A1,U0,U1=[float(a) for a in sys.argv[4:8]] if len(sys.argv)>7 else (-0.36,0.36,0.25,0.72)
W,H=int((A1-A0)*S),int((U1-U0)*S)
img=np.zeros((H,W,3),np.uint8)+40; z=np.full((H,W),1e9)
tex={}
def T(m):
    if m not in tex:
        p=None
        for base in (ROOT+'models/'+m, ROOT+'textures/'+m, ROOT+m, OWN+m, OWN+'textures/'+m):
            for e in ('.jpg','.png'):
                if os.path.exists(base+e): p=base+e
        tex[m]=np.array(Image.open(p).convert('RGB')) if p else None
        if p is None: print('no texture',m)
    return tex[m]
for m,vi,ti in F:
    P=v[vi]
    if P[:,0].min()<X0 or P[:,0].max()>X1: continue
    n=np.cross(P[1]-P[0],P[2]-P[0])
    if n[0]>=0: continue                      # faces the pilot: normal toward -x
    sx=(P[:,2]-A0)*S; sy=(U1-P[:,1])*S
    x0,x1=int(max(0,sx.min())),int(min(W-1,sx.max()))+1; y0,y1=int(max(0,sy.min())),int(min(H-1,sy.max()))+1
    if x0>=x1 or y0>=y1: continue
    gx,gy=np.meshgrid(np.arange(x0,x1)+.5,np.arange(y0,y1)+.5)
    d=(sy[1]-sy[2])*(sx[0]-sx[2])+(sx[2]-sx[1])*(sy[0]-sy[2])
    if abs(d)<1e-9: continue
    a=((sy[1]-sy[2])*(gx-sx[2])+(sx[2]-sx[1])*(gy-sy[2]))/d; b=((sy[2]-sy[0])*(gx-sx[2])+(sx[0]-sx[2])*(gy-sy[2]))/d; c=1-a-b
    ins=(a>=0)&(b>=0)&(c>=0)
    depth=a*P[0,0]+b*P[1,0]+c*P[2,0]
    sub=z[y0:y1,x0:x1]; ok=ins&(depth<sub)
    if not ok.any(): continue
    t=T(m); uv=a[...,None]*vt[ti[0]]+b[...,None]*vt[ti[1]]+c[...,None]*vt[ti[2]]
    if t is None: col=np.array([255,0,255])
    else:
        h,w=t.shape[:2]; col=t[((1-uv[...,1])%1*h).astype(int)%h,(uv[...,0]%1*w).astype(int)%w]
    sub[ok]=depth[ok]; im=img[y0:y1,x0:x1]; im[ok]=col[ok] if t is not None else col
Image.fromarray(img).save(sys.argv[3]); print(W,H)
