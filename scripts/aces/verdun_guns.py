"""Writes verdun's _guns.ent: batteries, anti-aircraft guns and nests along the hand-drawn front, each team behind its own trench.
The batteries stand where a headless run found that their rounds clear the ground to their targets, and face them.

Usage: python3 scripts/aces/verdun_guns.py [target/aces/scenarios/verdun/_guns.ent]
"""
import math
import sys
OUT=sys.argv[1] if len(sys.argv)>1 else 'target/aces/scenarios/verdun/_guns.ent'
P=[(1600,5000),(2000,2000),(1000,-800),(-1000,-3300),(-2500,-5200)]
seg=[math.dist(P[i],P[i+1]) for i in range(4)]; L=sum(seg)
def at(f):
    d=f*L
    for i in range(4):
        if d<=seg[i] or i==3:
            t=min(d/seg[i],1); a,b=P[i],P[i+1]
            x=a[0]+(b[0]-a[0])*t; y=a[1]+(b[1]-a[1])*t
            tx,ty=(b[0]-a[0])/seg[i],(b[1]-a[1])/seg[i]
            return x,y,tx,ty
        d-=seg[i]
def norm(tx,ty):
    nx,ny=ty,-tx            # perpendicular
    return (nx,ny) if nx>0 else (-nx,-ny)   # points east, toward the Central Powers
out=['// Verdun\'s guns, a part for the scenario editor to import: the artillery, the anti-aircraft guns and the machine-gun nests of\n// both teams along the front, each behind its own trench. A battery shells the other team\'s trench, a pair of guns to a battery.\n']
def art(team,name,model,f,back,along=0):
    x,y,tx,ty=at(f); nx,ny=norm(tx,ty); s=1 if team==2 else -1
    ox,oy=x+s*nx*back+tx*along,y+s*ny*back+ty*along
    ang=math.degrees(math.atan2((y-s*ny*150)-oy,(x-s*nx*150)-ox))%360
    key=name.lower().replace(' ','_')
    s_=''
    for k,(dx,dy,n) in enumerate(((0,0,1),(tx*20,ty*20,4))):
        s_+='{\n\t"classname" "func_artillery_team%d"\n'%team
        if k==0: s_+='\t"name" "%s"\n'%name
        s_+='\t"model" "%s"\n\t"origin" "%d %d 1000"\n\t"angle" "%d"\n\t"target" "%s_%d"\n}\n'%(model,ox+dx,oy+dy,ang,key,n)
    for n in range(6):
        d=(n-2.5)*120
        px,py=x+tx*d-s*nx*150,y+ty*d-s*ny*150
        s_+='{\n\t"classname" "info_notnull"\n\t"targetname" "%s_%d"\n\t"team" "%s"\n\t"origin" "%d %d 1000"\n}\n'%(key,n+1,key,px,py)
    return s_
def gun(cls,team,f,back,along=0):
    x,y,tx,ty=at(f); nx,ny=norm(tx,ty); s=1 if team==2 else -1
    ang=math.degrees(math.atan2(-s*ny,-s*nx))%360
    return '{\n\t"classname" "%s_team%d"\n\t"origin" "%d %d 1000"\n\t"angle" "%d"\n}\n'%(cls,team,x+s*nx*back+tx*along,y+s*ny*back+ty*along,ang)
LG='models/mapobjects/artillery/light-gun/light-gun.obj';FH='models/mapobjects/artillery/field-howitzer/field-howitzer.obj';HH='models/mapobjects/artillery/heavy-howitzer/heavy-howitzer.obj'
for name,model,f,along in (('Fleury heavy battery',HH,.25,0),('Souville battery',FH,.5,0),('Esnes battery',FH,.75,-400),('Bethincourt battery',FH,.88,0)):
    out.append(art(1,name,model,f,800,along))
for name,model,f in (('Ornes battery',FH,.12),('Damvillers heavy battery',HH,.38),('Azannes heavy battery',HH,.62),('Romagne battery',FH,.88)):
    out.append(art(2,name,model,f,800))
out.append('// The anti-aircraft guns, and the machine-gun nests\n')
for t in (1,2):
    for f in (.22,.52,.8): out.append(gun('func_flak',t,f,700,200*t))
    for f in (.08,.34,.6,.86): out.append(gun('func_machine_gun_nest',t,f,400))
open(OUT,'w').write('\n'.join(out))
print(OUT)
