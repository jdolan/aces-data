import sys
sys.path.insert(0,"/Users/jdolan/Coding/aces-sources/tools/maps/test")
import xcfio, numpy as np
from PIL import Image
def view(D,n,out,crop=None,scale=2,names=None):
    L=lambda x:xcfio.load(D,x,n)
    h=L("heightmap")[...,:3].mean(-1)/65535.0
    if crop: r0,c0,m=crop
    else: r0=c0=0; m=n
    sl=(slice(r0,r0+m),slice(c0,c0+m))
    h=h[sl]
    # hillshade
    gy,gx=np.gradient(h*800/ (4056/ m if m==512 else 1))
    shade=np.clip(0.5+ (gx*-0.6+gy*0.8)*3,0,1)
    img=np.stack([shade]*3,-1)*0.85*255
    def paint(name,color,th=0.5,a=0.9):
        try: l=L(name)[sl]
        except FileNotFoundError: return
        m_=(l[...,3]/65535.0)>0 if th is None else (l[...,3]/65535.0)>=th
        for c in range(3): img[...,c]=np.where(m_,img[...,c]*(1-a)+color[c]*a,img[...,c])
    paint("forest",(40,160,40),0.5);paint("forest-hedges",(60,200,60),0.3);paint("forest-copses",(30,130,30),0.5);paint("forest-orchards",(30,130,30),0.5)
    paint("forest-riverside",(60,200,60),0.5);paint("forest-roadside",(60,200,60),0.5);paint("forest-aerodromes",(20,110,20),0.5)
    paint("city",(200,150,100),0.5)
    paint("water-lakes",(40,60,255),None);paint("water",(40,60,255),None)
    paint("roads",(240,60,60),0.5);paint("roads-aerodromes",(240,120,200),0.5);paint("rails",(250,230,0),0.5);paint("bridges",(255,255,255),0.3)
    paint("front",(255,140,0),0.5,0.5)
    Image.fromarray(np.clip(img,0,255).astype(np.uint8)).resize((m*scale,m*scale),Image.NEAREST).save(out)
if __name__=="__main__":
    view(sys.argv[1],int(sys.argv[2]),sys.argv[3],tuple(map(int,sys.argv[4].split(","))) if len(sys.argv)>4 else None)
