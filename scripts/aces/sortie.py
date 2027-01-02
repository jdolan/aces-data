"""Builds scenarios/<map>/sortie-template.ent from the map's parts and scenarios: every aerodrome keeping every aircraft of its team,
the balloons and the guns that the map's scenarios place (and a part, _guns.ent, if it has one, but for Cappy's, which holds a campaign day's: its template has the matches'), the trucks and the trains of a part, _traffic.ent, where it has one, and a bomber raid from every
field to the nearest enemy one, or the raids of a part, _raids.ent, where it has one. The base scenario lends its air starts and its patrols; a map that has no scenario
yet has neither.

Usage: python3 scripts/aces/sortie.py target/aces/scenarios/<map> [<base scenario>]
The base scenario is the map's in BASES, below, unless one is named.
"""
import re,sys,glob,os,math
D=sys.argv[1].rstrip('/')
MAP=os.path.basename(D)
# the scenario that lends each map's template its air starts and its patrols, where none is named: the one whose are the shipped
# template's. Where two do alike they are the same to the line, and the first is named; London's template has no patrol, and no base
BASES={'argonne':'multiplayer-autumn-1916','cappy':'multiplayer-winter-1917','flanders':'multiplayer-spring-1918',
       'grappa':'multiplayer-autumn-1918','st-mihiel':'multiplayer-autumn-1918','verdun':'multiplayer-summer-1918',
       'vosges':'multiplayer-summer-1918'}
BASE=sys.argv[2] if len(sys.argv)>2 else BASES.get(MAP)
# the maps whose template has no raids: London's enemy has no fields, only air starts over Essex, for a bomber to set out from, and the
# Entente's fields keep the Home Defence's fighters and no bombers, so that a raid from a field to the nearest enemy one has no place to begin.
# London's shipped template is written by hand besides (by night, in autumn, under a full moon, with a brief of its own): this does not write it
NO_RAIDS=('london',)
# and the maps whose guns part is a campaign day's, and not what their template holds
MATCH_GUNS=('cappy',)
BOMBERS={1:[('breguet-14',2),('handley-page-o400',2),('caproni-ca3',2),('breguet-14',2)],2:[('gotha-g5',2),('gotha-g5',2),('albatros-c3',1),('gotha-g5',2)]}
BLOCK=r'(?:^//[^\n]*\n)*\{\n.*?\n\}\n'
def blocks(t): return re.findall(BLOCK,t,flags=re.S|re.M)
def kv(b): return dict(re.findall(r'"([^"]+)" "([^"]*)"',b))
def read(f): return open(D+'/'+f).read()
# the machine guns along the front, which nestline.py puts into each scenario, and the template has from their part
NESTS=r'// The machine guns along the front, by scripts/aces/nestline\.py\n.*?// The end of the machine guns along the front\n'
def strip(f):
    p=D+'/'+f
    return re.sub(r'(?m)^//.*\n','',open(p).read()).strip('\n') if os.path.exists(p) else ''
def setkey(b,k,v):
    if re.search(r'(?m)^\t"%s" "'%re.escape(k),b): return re.sub(r'(?m)^(\t"%s" ")[^"]*(")'%re.escape(k),lambda m:m.group(1)+v+m.group(2),b,count=1)
    return b.replace('\n}\n','\n\t"%s" "%s"\n}\n'%(k,v))
def drop(b,k): return re.sub(r'(?m)^\t"%s" "[^"]*"\n'%re.escape(k),'',b)
def origin(b): return tuple(float(x) for x in kv(b)['origin'].split())

# the fields, and what hangs on each
part=read('_aerodromes.ent'); fields={}; order=[]; cur=None
for b in blocks(part):
    d=kv(b)
    if d['classname'].startswith('func_aerodrome'): cur=d['targetname']; order.append(cur); fields[cur]={'aero':b,'rest':[],'d':d}
    elif cur: fields[cur]['rest'].append(b)
def team(tn): return int(fields[tn]['d']['classname'][-1])
def pos(tn): return origin(fields[tn]['aero'])

base=blocks(read(BASE+'.ent')) if BASE else []
airstarts=[]
for b in base:
    d=kv(b)
    if d['classname'].startswith('func_aerodrome') and 'mins' not in d: airstarts.append(d['targetname'])
air=[]
for b in base:
    d=kv(b)
    if (d['classname'].startswith('func_aerodrome') and d.get('targetname') in airstarts) or (d['classname']=='info_aircraft_spawn' and d.get('target') in airstarts): air.append(b)
caps=[b for b in base if kv(b)['classname']=='func_cap']

# guns and balloons: the union of the map's scenarios, by where they stand
gunsA=[];gunsB=[];balloons=[];seen=set();need=set();notnull={}
files=sorted(glob.glob(D+'/multiplayer-*.ent'))
files.sort(key=lambda f:(os.path.basename(f)[:-4]!=BASE,f))
for f in files:
    for b in blocks(re.sub(NESTS,'',open(f).read(),flags=re.S)):
        d=kv(b); c=d['classname']
        if re.match(r'func_(artillery|flak|machine_gun_nest)_team|func_balloon_team',c):
            k=(c,d['origin'])
            if k in seen: continue
            seen.add(k)
            (balloons if c.startswith('func_balloon') else gunsA if c.startswith('func_artillery') else gunsB).append(b)
            if 'target' in d: need.add(re.sub(r'_\d+$','',d['target']))
        elif c=='info_notnull' and 'team' in d: notnull.setdefault(d['targetname'],b)
chains=[b for tn,b in notnull.items() if kv(b)['team'] in need]
# a map's guns part holds all its guns, and a scenario's own are among them: but Cappy's holds a campaign day's, which no match is, and its
# template has the guns of the matches, as the Sortie menu flies over what they do
if strip('_guns.ent') and MAP not in MATCH_GUNS: gunsA=[];gunsB=[];chains=[]
def tidy(b):
    return b if kv(b).get('objective')!=None or True else b

def nearest_enemy(tn):
    t=team(tn); best=None
    for o in order:
        if team(o)!=t:
            d=math.dist(pos(tn)[:2],pos(o)[:2])
            if not best or d<best[0]: best=(d,o)
    return best[1]
def flights():
    out='';seq={1:0,2:0}
    for tn in order:
        t=team(tn); ac,count=BOMBERS[t][seq[t]%4]; seq[t]+=1
        e=nearest_enemy(tn); a=pos(tn); z=pos(e)
        mid=((a[0]+z[0])/2,(a[1]+z[1])/2)
        name=fields[tn]['d']['name']
        out+='{\n\t"classname" "info_waypoint"\n\t"targetname" "raid_%s_front"\n\t"target" "raid_%s_target"\n\t"origin" "%d %d 1800"\n\t"spawnflags" "2"\n\t"points" "5"\n}\n'%(tn,tn,mid[0],mid[1])
        out+='{\n\t"classname" "info_waypoint"\n\t"targetname" "raid_%s_target"\n\t"origin" "%d %d 1500"\n\t"spawnflags" "1"\n\t"radius" "300"\n}\n'%(tn,z[0],z[1])
        out+='{\n\t"classname" "info_flight"\n\t"name" "the raid from %s"\n\t"aerodrome" "%s"\n\t"target" "raid_%s_front"\n\t"aircraft" "%s"\n\t"count" "%d"\n\t"delay" "90"\n\t"respawn" "300"\n}\n'%(name,name,tn,ac,count)
    return out
def obj(name,points,count): return '{\n\t"classname" "func_objective"\n\t"name" "%s"\n\t"points" "%d"\n\t"count" "%d"\n}\n'%(name,points,count)

# the roster's groups of airmen at the map's front, for a match's unnamed pilots
AIRMEN={'cappy':'airmen-britain airmen-france airmen-germany','flanders':'airmen-britain airmen-france airmen-germany',
        'london':'airmen-britain airmen-germany','grappa':'airmen-italy airmen-britain airmen-austria airmen-germany'
        }.get(MAP,'airmen-france airmen-usa airmen-germany')
w='{\n\t"classname" "worldspawn"\n\t"message" "Sortie"\n\t"brief" "A free flight: fly where you like, against whom you like."\n\t"season" "summer"\n\t"time" "10:30"\n\t"wind_speed" "3"\n\t"wind_angle" "0"\n\t"clouds" "0.3"\n\t"sky" "clear"\n\t"airmen" "%s"\n}\n'%AIRMEN
hdr='''// %s, a sortie: the scenario that the Sortie menu rewrites for each flight, and no scenario to play as it stands.
//
// It holds everything that the map can have: every aerodrome, each keeping every aircraft of its team (a sandbox, which
// does not keep to the aircraft of any quarter of the war), the balloons, the artillery, the flak and the machine-gun
// nests, and a bomber flight to the nearest enemy field from each aerodrome, each flying its route for its objective,
// again and again. The menu removes what its player leaves out, writes the flights it asks for, and sets the time, the
// season and the weather in the world below, and plays the copy.
//
// Built by the generator in aces-data's scripts/aces/sortie.py from the map's parts and scenarios.
// The overlay's format is described in the aces game's README, under Scenarios.

'''%MAP.title()
body=hdr+w+'\n'
body+=(obj('Balloon Bust',5,4) if balloons else '')+(obj('Combat Patrol',5,10) if caps else '')+('' if MAP in NO_RAIDS else obj('Aerodrome Raid',5,len(order)//2))+'\n'
body+='\n'.join(caps)+'\n'
body+='\n'.join(balloons)+'\n'
for b in air:
    if kv(b)['classname'].startswith('func_aerodrome'): b=setkey(b,'aircraft','all'); b=b if MAP in NO_RAIDS else setkey(b,'objective','Aerodrome Raid')
    body+=b+'\n'
for tn in order:
    f=fields[tn]; a=setkey(f['aero'],'aircraft','all'); a=a if MAP in NO_RAIDS else setkey(a,'objective','Aerodrome Raid')
    body+=a+'\n'+'\n'.join(f['rest'])+'\n'
body+='\n// Guns.\n\n'+'\n'.join(gunsA+chains+gunsB)+'\n'
if strip('_guns.ent') and MAP not in MATCH_GUNS: body+='\n'+strip('_guns.ent')+'\n'
if strip('_nests.ent'): body+='\n// The machine guns along the front, by scripts/aces/nestline.py\n'+strip('_nests.ent')+'\n// The end of the machine guns along the front\n'
# the trucks and the trains, which src/tools/aces_traffic.py in quetoo writes to the part and puts into the template too, all of them,
# as the year is the player's to choose: marked, as it marks them, so that it puts them in place again
if os.path.exists(D+'/_traffic.ent'): body+='\n// The trucks and the trains, by src/tools/aces_traffic.py\n'+read('_traffic.ent').split('\n\n',1)[1]+'// The end of the trucks and the trains\n'
body+='\n// Raids.\n\n'+(strip('_raids.ent') or ('' if MAP in NO_RAIDS else flights()))
for p in ('_world.ent','_landmarks.ent','_ambience.ent','_vegetation.ent'):
    s=strip(p)
    if s: body+='\n'+s+'\n'
open(D+'/sortie-template.ent','w').write(re.sub(r'\n{3,}','\n\n',body))
print(MAP,len(order),'fields',len(air),'air blocks',len(gunsA),'artillery',len(gunsB),'flak+nests',len(balloons),'balloons',len(chains),'chain points')
