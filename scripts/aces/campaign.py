"""The missions of the British campaign that are written from their maps' parts: each is a scenario, named for its
date, that practice-britain.lst lists in order. It takes the map's sun, landmarks, vegetation, guns, where the map has
a part of them, and machine-gun nests from the parts beside it, so that a mission flies over the same ground as the map's matches, and adds what is
the mission's own: its worldspawn, the fields it uses, its air starts, flights and routes.

The missions that this does not list were written by hand, and it leaves them alone. Each that it writes is given its
parked aircraft, by place_parked_aircraft.py, as the last of it.

Usage: python3 scripts/aces/campaign.py [<mission>...]
"""

import os
import re
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import place_parked_aircraft

ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..', 'target', 'aces', 'scenarios')

NESTS_BEGIN = '// The machine guns along the front, by scripts/aces/nestline.py\n'
NESTS_END = '// The end of the machine guns along the front\n'

NOTE = '// Written by scripts/aces/campaign.py. The overlay\'s format is described in the aces game\'s README, under Scenarios.\n'


def ent(classname, **keys):
    return '{\n\t"classname" "%s"\n' % classname + ''.join('\t"%s" "%s"\n' % (k, v) for k, v in keys.items()) + '}\n'


def part(map_name, name):
    """The entities of a part, without the comments that head it."""
    text = open(os.path.join(ROOT, map_name, name + '.ent')).read()
    return text[text.index('{'):].rstrip('\n') + '\n'


def guns(map_name, flak):
    """The map's guns. The early missions are flown low and without their anti-aircraft guns, which would bring down the
    scripted pilots before the player had met anyone."""
    text = part(map_name, '_guns')
    if not flak:
        text = ''.join(b for b in re.findall(r'\{\n.*?\n\}\n+', text, re.S) if 'func_flak' not in b)
    return text


def aerodromes(map_name, fields):
    """The map's fields, each of those named keeping the aircraft given; the rest keep none, and are idle."""
    text = part(map_name, '_aerodromes')
    for field, aircraft in fields.items():
        text, count = re.subn(r'("targetname" "%s"\n)' % field, r'\1\t"aircraft" "%s"\n' % aircraft, text)
        assert count == 1, field
    return text


def air_start(team, target, name, x, y, z, aircraft, yaw, spawns=4):
    text = ent('func_aerodrome_%s' % team, targetname=target, name=name, origin='%d %d %d' % (x, y, z),
               aircraft=aircraft)
    for i in range(spawns):
        text += ent('info_aircraft_spawn', target=target, origin='%d %d %d' % (x, y + 60 * i, z),
                    angles='0 %d 0' % yaw)
    return text


def flight(name, aerodrome, aircraft, count, ai='', route=None, delay=0, **extra):
    keys = dict(name=name, aerodrome=aerodrome, aircraft=aircraft, count=count, delay=delay, respawn=-1)
    if ai:
        keys['ai'] = ai
    if route:
        keys['target'] = route[0]
    return ent('info_flight', **keys, **extra)


def route(prefix, points, loop=True):
    """A route of waypoints, each (x, y, z) or (x, y, z, keys), round and round, or home at its end."""
    text = ''
    for i, point in enumerate(points):
        keys = dict(targetname='%s_%d' % (prefix, i), origin='%d %d %d' % point[:3])
        if i + 1 < len(points):
            keys['target'] = '%s_%d' % (prefix, i + 1)
        elif loop:
            keys['target'] = '%s_0' % prefix
        if len(point) > 3:
            keys.update(point[3])
        text += ent('info_waypoint', **keys)
    return text


def path(prefix):
    return ('%s_0' % prefix,)


def airship(aerodrome, *points):
    """A Zeppelin passing by, a sight and no one's task: in at the first point, and gone at the last."""
    return flight('a Zeppelin', aerodrome, 'zeppelin-l30', 1, route=path('zeppelin'), delay=5, passing=1) + \
        route('zeppelin', points, loop=False)


# the roster's groups of airmen at the Somme and in Flanders, for the seats that no flight names
AIRMEN = 'airmen-britain airmen-france airmen-germany'


def worldspawn(message, brief, weather, airmen=AIRMEN, **mission):
    keys = dict(message=message, brief=brief, single_life=1, mission_team='Entente')
    keys.update(mission)
    keys.update(weather)
    keys['airmen'] = airmen
    return ent('worldspawn', **keys)


def traffic(map_name, comment, **keys):
    """The vehicles of the map's `_traffic.ent` that the comment `// <comment>` heads, each given the keys: a column or a
    train that the mission is about, which counts toward its objective."""
    text = open(os.path.join(ROOT, map_name, '_traffic.ent')).read()
    start = text.index('// %s\n' % comment)
    end = text.find('\n// ', start + 1)
    block = text[start:end if end != -1 else len(text)].rstrip('\n') + '\n'
    for key, value in keys.items():
        block = block.replace('\n}\n', '\n\t"%s" "%s"\n}\n' % (key, value))
    return block


def marked(text, target, **keys):
    """The aerodrome entities `text` holds, the one whose targetname is `target` given the keys."""
    text, count = re.subn(r'("targetname" "%s"\n)' % target,
                          lambda m: m.group(1) + ''.join('\t"%s" "%s"\n' % item for item in keys.items()), text)
    assert count == 1, target
    return text


SPOT = dict(spawnflags=2, points=5)

MISSIONS = {}

# 25 July 1915: Hawker's evening of three fights over Passchendaele, in which he won the first Victoria Cross given
# for air fighting. The player flies beside him.

MISSIONS['campaign-britain-1915-07-25'] = dict(map='flanders', header='''// Flanders, 25 July 1915: the first mission of the British campaign, on flanders.
//
// On the evening of the 25th of July 1915 Captain Lanoe Hawker of No. 6 Squadron, flying a Bristol Scout with a Lewis gun
// mounted beside the cockpit to fire past the propeller, met three German two-seaters one after another near Passchendaele
// and drove down all three, and was given the Victoria Cross for it.
//
// The player is a second lieutenant new to the squadron, who takes off already beside Hawker over our lines, shoots down
// two of the two-seaters and lands. That he flew beside anyone is ours. The two-seaters are Albatros B.IIs, which stand in
// for the Albatros C.I, and carry no gun; a crew shot down flies again from its air start.
''', body=lambda: [
    worldspawn('Beside Hawker: 25 July 1915', '''Welcome to No. 6 Squadron. This evening you fly
beside Captain Hawker, to Passchendaele, where the
German two-seaters have been busy.
Your second Lewis fires out to the left, past the
propeller: keep your man ahead and to your left,
and use the second trigger.
Shoot down two, and land.''',
               dict(time_limit=25, season='summer', time='19:00', sky='clear', wind_speed=3, wind_angle=0, wind_gust=1,
                    wind_turbulence=0.6, clouds=0.2, cloud_base=1900, cloud_top=2500, cloud_seed=725),
               mission_downs=2, mission_home=1),
    '// the player starts in the air beside Hawker, behind our lines at Ypres, and lands at Vlamertinge or any field of ours\n'
    + air_start('team1', 'with_hawker', 'Air start, with Hawker', -2600, -900, 1300, 'bristol-scout', 30, 2),
    aerodromes('flanders', {'f3': 'bristol-scout'}),
    '// Hawker, who waits for you a moment before he leads the way to Passchendaele\n'
    + flight('Captain Hawker', 'Air start, with Hawker', 'bristol-scout', 1, 'Hawker', path('hawker'))
    + route('hawker', [(-2000, -600, 1300, dict(wait=20)), (400, 800, 1400), (3400, 2800, 1400), (3000, 600, 1300),
                       (4400, 1800, 1400)]),
    '// the German two-seaters, over Passchendaele and over Gheluvelt\n'
    + air_start('team2', 'over_passchendaele', 'Air start over Passchendaele', 4400, 3000, 1300, 'albatros-b2', 180)
    + air_start('team2', 'over_gheluvelt', 'Air start over Gheluvelt', 3800, -2800, 1100, 'albatros-b2', 180)
    + flight('the Passchendaele pair', 'Air start over Passchendaele', 'albatros-b2', 2, 'airmen-germany airmen-germany',
             path('north'))
    + flight('the Gheluvelt two-seater', 'Air start over Gheluvelt', 'albatros-b2', 1, 'airmen-germany', path('south'), 20)
    + route('north', [(3600, 2600, 1300), (2000, 1200, 1250), (3800, 1400, 1200)])
    + route('south', [(2800, -2600, 1100), (1200, -2200, 1100), (2400, -3600, 1150)]),
    '// The army\'s airships lay in Belgian sheds that year, and went out at dusk to raid behind the lines by night. One\n'
    '// crosses as the light goes: the Zeppelin L 30, of 1916, stands in for it.\n'
    + airship('Air start over Passchendaele', (7600, -4800, 1800), (0, -5000, 1800), (-7600, -4600, 1800)),
], parts=('_world', '_landmarks', '_vegetation'), flak=False)

# 25 September 1915: the day Loos opened, and V Corps attacked at Bellewaarde in the rain

MISSIONS['campaign-britain-1915-09-25'] = dict(map='flanders', header='''// Flanders, 25 September 1915: a mission of the British campaign, on flanders.
//
// On the 25th of September 1915 the British attacked at Loos, and to hold the Germans about Ypres, V Corps attacked at
// Bellewaarde, east of the town, at dawn and in rain; the air was thick, and little could be seen. Hawker had gone home
// that month to raise No. 24 Squadron.
//
// The player drives off the German two-seaters that range their batteries on the attack: shoots one down, and lands.
// That there were two-seaters over Bellewaarde that morning is ours. They are Albatros B.IIs, which carry no gun, the
// Albatros C.III being of 1916.
''', body=lambda: [
    worldspawn('Bellewaarde: 25 Sept 1915', '''Captain Hawker has been sent home to form No. 24
Squadron, and command it. He says he will send
for you.
This morning we attack at Bellewaarde, in the rain,
and German two-seaters are ranging their guns on our
men. Find them under the cloud.
Shoot one down, and land.''',
               dict(time_limit=20, season='autumn', time='06:40', sky='overcast', rain=0.3, wind_speed=6, wind_angle=45,
                    wind_gust=2, wind_turbulence=1, clouds=0.5, cloud_base=1100, cloud_top=1700, cloud_seed=925),
               mission_downs=1, mission_home=1),
    '// the player starts in the air behind Ypres, and lands at Vlamertinge or any field of ours\n'
    + air_start('team1', 'behind_ypres', 'Air start behind Ypres', -4600, -1400, 800, 'bristol-scout', 0, 2),
    aerodromes('flanders', {'f3': 'bristol-scout'}),
    '// the German two-seaters, which range their guns on Bellewaarde and on the salient\'s north\n'
    + air_start('team2', 'east_of_bellewaarde', 'Air start east of Bellewaarde', 3400, -1600, 800, 'albatros-b2', 180)
    + air_start('team2', 'over_langemarck', 'Air start over Langemarck', 800, 4400, 900, 'albatros-b2', 180)
    + flight('the Bellewaarde two-seater', 'Air start east of Bellewaarde', 'albatros-b2', 1, 'airmen-germany',
             path('bellewaarde'))
    + flight('the Langemarck two-seater', 'Air start over Langemarck', 'albatros-b2', 1, 'airmen-germany',
             path('salient'), 30)
    + route('bellewaarde', [(1400, -1500, 800), (-900, -1300, 750, SPOT), (-1100, -2700, 750), (900, -2500, 800)])
    + route('salient', [(-600, 3000, 850), (-2600, 1900, 800, SPOT), (-2400, 300, 800), (-400, 1800, 850)]),
    '// One of the army\'s airships comes home late from a night\'s raid behind the lines, under the cloud as the day\n'
    '// breaks: the Zeppelin L 30, of 1916, stands in for it.\n'
    + airship('Air start east of Bellewaarde', (-7600, -4800, 1000), (0, -5000, 1000), (7600, -5200, 1000)),
], parts=('_world', '_landmarks', '_vegetation'), flak=False)

# January 1916: the Fokker scourge, and a reconnaissance with an escort

MISSIONS['campaign-britain-1916-01-17'] = dict(map='flanders', header='''// Flanders, 17 January 1916: a mission of the British campaign, on flanders.
//
// The Fokker Eindecker, whose gun fired through its propeller, had the British corps squadrons suffering that winter, and
// on the 14th of January the Royal Flying Corps ordered that no reconnaissance go over without three fighting machines in
// close company. A reconnaissance was lost by Passchendaele on the 17th.
//
// The player and another of No. 6 escort a two-seater of another squadron there and back, one short of the three that the
// order asked: the mission is won when it is home, and the player too. The B.E.2c that such a crew would fly is not in the
// game, and the Caudron G.3 stands in.
''', body=lambda: [
    worldspawn('Fokkers: 17 January 1916', '''A new German single-seater fires through its own
propeller, and nobody goes over alone.
A two-seater is to photograph Passchendaele.
Our third scout has a bad engine, so it is up to you and one
other to take it there and back.
Hawker writes that there will be a place for you in
his squadron.
Bring the two-seater home, and yourself.''',
               dict(time_limit=30, season='winter', time='11:30', sky='overcast', wind_speed=4, wind_angle=0, wind_gust=1,
                    wind_turbulence=0.8, clouds=0.45, cloud_base=1700, cloud_top=2400, cloud_seed=117),
               mission_escort='the reconnaissance', mission_home=1),
    '// the player meets the reconnaissance in the air behind Ypres, and lands at Vlamertinge or any field of ours\n'
    + air_start('team1', 'rendezvous', 'Air start behind Ypres', -5400, -1800, 1080, 'bristol-scout', 0, 2)
    + air_start('team1', 'two_seater', 'Air start over Vlamertinge', -4600, -1000, 1000, 'caudron-g3', 0, 1),
    aerodromes('flanders', {'f3': 'bristol-scout'}),
    '// the reconnaissance, which waits a moment for its escort, and its other escort\n'
    + flight('the reconnaissance', 'Air start over Vlamertinge', 'caudron-g3', 1, 'airmen-britain', path('recon'))
    + flight('the escort', 'Air start behind Ypres', 'bristol-scout', 1, 'airmen-britain', path('recon'))
    + route('recon', [(-4200, -1300, 1100, dict(wait=15)), (-600, 900, 1200), (3000, 2700, 1200, SPOT),
                      (2600, 500, 1200, SPOT), (-1200, -600, 1100), (-4600, -1400, 1100)], loop=False),
    '// the Fokkers, a pair that meets the reconnaissance as it crosses, and another that comes later; they hunt, with no\n'
    '// route, since a flight on a route attacks only what comes close\n'
    + air_start('team2', 'fokkers_east', 'Air start beyond Zonnebeke', 6200, -200, 1700, 'fokker-e3', 180)
    + air_start('team2', 'fokkers_north', 'Air start beyond Langemarck', 1200, 6400, 1600, 'fokker-e3', 180)
    + flight('the Fokker pair', 'Air start beyond Zonnebeke', 'fokker-e3', 2, 'airmen-germany airmen-germany',
             delay=150)
    + flight('the Langemarck Fokkers', 'Air start beyond Langemarck', 'fokker-e3', 2, 'airmen-germany airmen-germany',
             delay=240),
], parts=('_world', '_landmarks', '_vegetation'), flak=False)

# 1 July 1916: the first day of the Somme, a big one

MISSIONS['campaign-britain-1916-07-01'] = dict(map='cappy', header='''// The Somme, 1 July 1916: a mission of the British campaign, on cappy, and a big one.
//
// On the first morning of the Somme No. 24's D.H.2s, with three Bristol Scouts and two Moranes, patrolled a line from
// Peronne through Pys to Gommecourt, the first out at 6.45, and kept German machines off the corps aircraft that watched
// the infantry. Hawker's whole order of the 30th of June was "Attack Everything".
//
// The player, lent to No. 70 and its Strutters, the first of which had come to France that spring, holds the air over
// Peronne for three minutes, shoots down one of the enemy and lands. That the player was lent is ours. The French, who
// attacked south of the river, have their Nieuports up; Caudron G.3s stand in for the corps aircraft. Both armies' guns
// are firing.
''', body=lambda: [
    worldspawn('Somme: 1 July 1916', '''Our whole line goes over at half past seven.
Major Hawker has lent you to No. 70 and its new
two-seaters. His order goes with you: attack
everything. Hold the air over Peronne for three
minutes, shoot one down, and come home.
Your observer guards your tail.''',
               dict(time_limit=30, season='summer', time='07:00', sky='clear', wind_speed=3, wind_angle=0, wind_gust=1,
                    wind_turbulence=0.6, clouds=0.15, cloud_base=2600, cloud_top=3200, cloud_seed=701),
               mission_downs=1, mission_home=1, mission_objective='Peronne'),
    ent('func_objective', name='Peronne', count=3)
    + ent('func_cap', name='Peronne', origin='2400 -3000 2000', radius=1500, height=2200, objective='Peronne')
    + '// the player starts in the air with No. 70 behind our lines, and lands at Bertangles or any field of ours\n'
    + air_start('team1', 'no_70', 'Air start, No. 70', -2800, -2200, 1900, 'sopwith-strutter', 0, 4),
    aerodromes('cappy', {'bertangles': 'sopwith-strutter airco-dh2'}),
    '// No. 24, and the others that are up this morning\n'
    + air_start('team1', 'b_flight', 'Air start, B Flight', -3600, -3800, 1900, 'airco-dh2 bristol-scout', 0, 8)
    + air_start('team1', 'french', 'Air start, the French', -3000, -6200, 1800, 'nieuport-11', 30)
    + air_start('team1', 'corps', 'Air start, the corps aircraft', -2200, 600, 900, 'caudron-g3', 0)
    + air_start('team1', 'no_24', 'Air start, No. 24', -3400, -1600, 2000, 'airco-dh2', 0, 4)
    + flight('A Flight, No. 24', 'Air start, No. 24', 'airco-dh2', 3, ' '.join(['airmen-britain'] * 3), path('patrol'))
    + flight('B Flight, No. 24', 'Air start, B Flight', 'airco-dh2', 4, ' '.join(['airmen-britain'] * 4), path('patrol'))
    + flight('the Bristols', 'Air start, B Flight', 'bristol-scout', 3, ' '.join(['airmen-britain'] * 3), path('cover'),
             30)
    + flight('the corps aircraft', 'Air start, the corps aircraft', 'caudron-g3', 3, ' '.join(['airmen-britain'] * 3),
             path('contact'))
    + flight('the French', 'Air start, the French', 'nieuport-11', 4, ' '.join(['airmen-france'] * 4), path('french'))
    + flight('No. 70\'s Strutters', 'Air start, No. 70', 'sopwith-strutter', 3, ' '.join(['airmen-britain'] * 3),
             path('patrol'))
    + route('patrol', [(0, -2400, 2000), (2400, -2600, 2000, dict(wait=40)), (2600, -3900, 2100),
                       (1400, -2600, 2000, dict(wait=40))])
    + route('cover', [(200, 200, 2300), (2200, 1200, 2300), (2400, -2200, 2300), (400, -1800, 2300)])
    + route('contact', [(-300, -2800, 900, SPOT), (-600, 2000, 850), (200, 3800, 900, SPOT), (-900, -600, 850)])
    + route('french', [(0, -5200, 1900), (2800, -4800, 2000), (3200, -3000, 2000), (800, -3600, 1900)]),
    '// the Germans: two-seaters from Bapaume and over the battle, and the scouts that come to clear the way for them\n'
    + air_start('team2', 'bapaume', 'Air start from Bapaume', 4600, 5200, 1500, 'albatros-c3', 225)
    + air_start('team2', 'clery', 'Air start over Clery', 3600, -400, 1400, 'albatros-c3', 180)
    + air_start('team2', 'flers', 'Air start, the B.IIs', 3200, -6400, 1000, 'albatros-b2', 135)
    + air_start('team2', 'fokkers', 'Air start, the Fokkers', 6000, -2200, 2300, 'fokker-e3', 180, 8)
    + air_start('team2', 'halberstadts', 'Air start, the Halberstadts', 6400, 1800, 2400, 'halberstadt-d3', 180)
    + flight('the Bapaume two-seaters', 'Air start from Bapaume', 'albatros-c3', 3, ' '.join(['airmen-germany'] * 3),
             path('bapaume'))
    + flight('the two-seaters over Clery', 'Air start over Clery', 'albatros-c3', 3, ' '.join(['airmen-germany'] * 3),
             path('clery'))
    + flight('the B.IIs', 'Air start, the B.IIs', 'albatros-b2', 3, ' '.join(['airmen-germany'] * 3), path('flers'))
    + flight('the Fokkers', 'Air start, the Fokkers', 'fokker-e3', 4, ' '.join(['airmen-germany'] * 4),
             path('hunt'), 30)
    + flight('the Halberstadts', 'Air start, the Halberstadts', 'halberstadt-d3', 4, ' '.join(['airmen-germany'] * 4),
             path('sweep'), 90)
    + flight('the second Fokkers', 'Air start, the Fokkers', 'fokker-e3', 4, ' '.join(['airmen-germany'] * 4),
             path('hunt'), 270)
    + route('bapaume', [(1400, 3600, 1500), (400, 1200, 1400, SPOT), (1600, 2800, 1500)])
    + route('clery', [(1000, -800, 1400), (400, -3600, 1300, SPOT), (2000, -2000, 1400)])
    + route('flers', [(600, -5200, 1000, SPOT), (400, -4000, 1000), (1800, -5600, 1000)])
    + route('hunt', [(2400, -2600, 2200), (1000, -4200, 2200), (600, -1400, 2200)])
    + route('sweep', [(2600, 1600, 2400), (1200, -600, 2400), (2600, -3000, 2400)])
    + ent('func_balloon_team1', origin='-3500 -3200 1500', angle=190, height=800)
    + ent('func_balloon_team1', origin='-3500 3300 1500', angle=190, height=800)
    + ent('func_balloon_team2', origin='3600 -5200 1500', angle=170, height=800)
    + ent('func_balloon_team2', origin='3600 3200 1500', angle=170, height=800),
    '// One of the army\'s airships comes home late from a night\'s raid behind the lines, high over the opening of the\n'
    '// battle: the Zeppelin L 30 stands in for it.\n'
    + airship('Air start from Bapaume', (-7600, -600, 2900), (0, -400, 2900), (7600, -200, 2900)),
], parts=('_world', '_landmarks', '_ambience', '_vegetation'), flak=True)

# 23 November 1916: Hawker's last patrol. The player flies with another flight, and Hawker is not in the mission, so
# that nothing the player does touches his death

MISSIONS['campaign-britain-1916-11-23'] = dict(map='cappy', header='''// The Somme, 23 November 1916: a mission of the British campaign, on cappy.
//
// At one that afternoon Major Lanoe Hawker left Bertangles with No. 24's A Flight, attacked two German two-seaters over
// Achiet, was come down upon by the Albatros scouts of Jasta 2, and after a long fight with Manfred von Richthofen was
// killed.
//
// The player flies with another flight, and shoots down two of the enemy and lands: a two-seater over Dompierre and the
// Albatros D.I's above it. Hawker is not in the mission, and no German here is named. The flight and its enemies are
// ours; the D.I stands in for the D.II that Richthofen flew.
''', body=lambda: [
    worldspawn('B Flight: 23 November 1916', '''Major Hawker has gone on ahead with A Flight.
You fly with B Flight over Dompierre, where a
two-seater is working with the new Albatros
scouts above it. They are faster than we are,
but we turn tighter.
Shoot down two, and land.''',
               dict(time_limit=25, season='autumn', time='13:00', sky='clear', wind_speed=6, wind_angle=0, wind_gust=2,
                    wind_turbulence=1, clouds=0.3, cloud_base=2400, cloud_top=3000, cloud_seed=1123),
               mission_downs=2, mission_home=1),
    '// the player starts in the air with B Flight behind our lines, and lands at Bertangles or any field of ours\n'
    + air_start('team1', 'b_flight', 'Air start over Proyart', -3400, 1800, 1800, 'airco-dh2', 0, 3),
    aerodromes('cappy', {'bertangles': 'airco-dh2'}),
    '// B Flight\n'
    + flight('B Flight', 'Air start over Proyart', 'airco-dh2', 2, 'airmen-britain airmen-britain', path('b_flight'))
    + route('b_flight', [(-2600, 1900, 1800, dict(wait=15)), (1200, 2600, 1900), (2400, 400, 1900),
                         (-200, 900, 1850)]),
    '// the two-seater over Dompierre, and Jasta 2 above it\n'
    + air_start('team2', 'over_dompierre', 'Air start over Dompierre', 3400, 2600, 1500, 'albatros-c3', 180)
    + air_start('team2', 'jasta_2', 'Air start beyond Eclusier', 5800, 5200, 2500, 'albatros-d1', 225)
    + flight('the Dompierre two-seater', 'Air start over Dompierre', 'albatros-c3', 1, 'airmen-germany',
             path('photo'))
    + flight('Jasta 2', 'Air start beyond Eclusier', 'albatros-d1', 3,
             'airmen-germany airmen-germany airmen-germany', path('jasta'), 45)
    + route('photo', [(1400, 3000, 1500), (1500, 600, 1500), (3600, 1800, 1500)])
    + route('jasta', [(2600, 3000, 2300), (800, 1600, 2300), (2800, 400, 2300), (4200, 3600, 2300)]),
], parts=('_world', '_landmarks', '_ambience', '_vegetation'))

# April 1917: the worst month the Royal Flying Corps had, and a big one

MISSIONS['campaign-britain-1917-04-07'] = dict(map='cappy', header='''// The Somme, 7 April 1917: a mission of the British campaign, on cappy, and a big one.
//
// In April 1917, while the British attacked at Arras, the Royal Flying Corps lost more aircraft than in any month before.
// Its corps and reconnaissance machines had to cross the lines whatever waited for them, and Richthofen's Jasta 11, on
// Albatros D.IIIs, waited. No. 66 Squadron had brought its Sopwith Pups to Vert Galant on the 12th of March.
//
// The player leads A Flight of No. 66, sees two camera two-seaters over the German lines and back, shoots down one of the
// enemy and lands. The mission, its day and its flights are ours, and the battle it stands in was fought to the north of
// this map. The camera machines are unarmed Caudron G.4s, which stand in for the corps squadrons' two-seaters, and
// Strutters escort them; No. 8 (Naval)'s Triplanes and No. 60's Nieuports are up too. Both armies' guns are firing.
''', body=lambda: [
    worldspawn('Bloody April: 7 April 1917', '''You have a flight of your own now, in No. 66,
and this is the worst month the Corps has had.
Two two-seaters go over to photograph the German
lines, and Jasta 11 will be waiting for them.
Bring at least one of them home, shoot down one
of theirs, and land.
The wind is from the west, and strong: chase too
far east and it is a long way back.''',
               dict(time_limit=25, season='spring', time='16:40', sky='clear', wind_speed=9, wind_angle=0, wind_gust=2,
                    wind_turbulence=1, clouds=0.45, cloud_base=2800, cloud_top=3500, cloud_seed=407),
               mission_escort='the camera', mission_escort_home=1, mission_downs=1, mission_home=1),
    '// the player starts in the air at the head of A Flight behind our lines, and lands at Vert Galant or any field of '
    'ours\n'
    + air_start('team1', 'a_flight', 'Air start, A Flight', -3600, -1500, 2100, 'sopwith-pup', 0, 4),
    aerodromes('cappy', {'vert_galant': 'sopwith-pup'}),
    '// the camera machines and two of No. 70 close about them, which fly their route, and A Flight, which hunts\n'
    + air_start('team1', 'camera', 'Air start, the camera', -3000, -1400, 1700, 'caudron-g4 sopwith-strutter', 0, 4)
    + flight('the camera', 'Air start, the camera', 'caudron-g4', 2, 'airmen-britain airmen-britain',
             path('camera'))
    + flight('the close escort', 'Air start, the camera', 'sopwith-strutter', 2, 'airmen-britain airmen-britain',
             path('camera'))
    + flight('A Flight, No. 66', 'Air start, A Flight', 'sopwith-pup', 3, ' '.join(['airmen-britain'] * 3))
    + route('camera', [(-1200, -1300, 1700), (1800, -1800, 1700, SPOT), (3000, 0, 1700, SPOT),
                       (2000, 1400, 1700, SPOT), (-800, -600, 1700), (-3600, -1400, 1700)], loop=False),
    '// the rest of the Corps that is up this afternoon: B Flight, No. 60, the Triplanes of No. 8 (Naval) and the\n'
    '// machines that spot for the guns\n'
    + air_start('team1', 'b_flight', 'Air start, B Flight', -3800, -4200, 2300, 'sopwith-pup', 0, 4)
    + air_start('team1', 'no_60', 'Air start, No. 60', -3600, 3000, 2400, 'nieuport-17', 0, 4)
    + air_start('team1', 'naval_8', 'Air start, the Triplanes', -5200, 400, 2700, 'sopwith-triplane', 0, 3)
    + air_start('team1', 'corps', 'Air start, the corps aircraft', -2400, 4600, 1000, 'raf-be12', 0, 3)
    + flight('B Flight, No. 66', 'Air start, B Flight', 'sopwith-pup', 4, ' '.join(['airmen-britain'] * 4))
    + flight('No. 60', 'Air start, No. 60', 'nieuport-17', 4, ' '.join(['airmen-britain'] * 4), delay=90)
    + flight('the Triplanes', 'Air start, the Triplanes', 'sopwith-triplane', 3, ' '.join(['airmen-britain'] * 3),
             delay=300)
    + flight('the corps aircraft', 'Air start, the corps aircraft', 'raf-be12', 3, ' '.join(['airmen-britain'] * 3),
             path('contact'))
    + route('contact', [(-600, 4000, 1000, SPOT), (-400, 1600, 900), (-1200, 5200, 1000, SPOT)]),
    '// Jasta 11, its leader\'s flight first, and the Germans that come after: their scouts hunt, with no route\n'
    + air_start('team2', 'jasta_11', 'Air start, Jasta 11', 4800, 800, 2600, 'albatros-d3', 180)
    + air_start('team2', 'jasta_11b', 'Air start, the second flight', 5200, -2600, 2700, 'albatros-d3', 180)
    + air_start('team2', 'halberstadts', 'Air start, the Halberstadts', 5600, 4400, 2300, 'halberstadt-d3', 180)
    + air_start('team2', 'jasta_2', 'Air start, Jasta 2', 4600, 3200, 2400, 'albatros-d3', 200)
    + air_start('team2', 'two_seaters', 'Air start, the two-seaters', 3000, -4600, 1200, 'albatros-c3', 180, 3)
    + air_start('team2', 'rumplers', 'Air start, the Rumplers', 5800, 2200, 3600, 'rumpler-c4', 180, 2)
    + flight('Jasta 11', 'Air start, Jasta 11', 'albatros-d3', 4, 'Richthofen Lothar Wolff Schaefer', delay=30)
    + flight('the second flight', 'Air start, the second flight', 'albatros-d3', 4, ' '.join(['airmen-germany'] * 4),
             delay=120)
    + flight('the Halberstadts', 'Air start, the Halberstadts', 'halberstadt-d3', 4, ' '.join(['airmen-germany'] * 4),
             delay=200)
    + flight('Jasta 2', 'Air start, Jasta 2', 'albatros-d3', 4, ' '.join(['airmen-germany'] * 4), delay=210)
    + flight('the two-seaters', 'Air start, the two-seaters', 'albatros-c3', 3, ' '.join(['airmen-germany'] * 3),
             path('spot'))
    + flight('the Rumplers', 'Air start, the Rumplers', 'rumpler-c4', 2, ' '.join(['airmen-germany'] * 2),
             path('photo'), 360)
    + route('spot', [(800, -4400, 1100, SPOT), (400, -2800, 1100), (2400, -5200, 1200)])
    + route('photo', [(-1200, 600, 3600), (-1000, -2800, 3600), (2600, -800, 3600)])
    + ent('func_balloon_team1', origin='-3500 -3200 1500', angle=190, height=800)
    + ent('func_balloon_team1', origin='-3500 3300 1500', angle=190, height=800)
    + ent('func_balloon_team2', origin='3600 -5200 1500', angle=170, height=800)
    + ent('func_balloon_team2', origin='3600 3200 1500', angle=170, height=800),
], parts=('_world', '_landmarks', '_ambience', '_vegetation'), flak=True)


# 7 June 1917: Messines, with No. 10 (Naval)'s Black Flight

MISSIONS['campaign-britain-1917-06-07'] = dict(map='flanders', header='''// Flanders, 7 June 1917: a mission of the British campaign, on flanders, and a big one.
//
// At ten past three on the 7th of June 1917 the British fired the mines under the Messines ridge and took it. No. 10
// (Naval) Squadron, at Droglandt, west of this map, flew Sopwith Triplanes in the battle, and its B Flight, Raymond
// Collishaw's, all Canadians, painted theirs black: the Black Flight, with Reid's Black Roger, Sharman's Black Death,
// Alexander's Black Prince and Nash's Black Sheep. Collishaw's own was Black Maria, the
// Triplane as modelled.
//
// The player, lent to Naval Ten, flies Nash's aircraft beside the others, holds the air over St Eloi, the north shoulder
// of the attack, for three minutes, shoots down two of the enemy and lands. The mission, the flights and their times are
// ours, and the ridge itself lies south of the map. Both armies' guns are firing.
''', body=lambda: [
    worldspawn('Messines: 7 June 1917', '''The mines went up at ten past three, and our
infantry are on Messines ridge. Naval Ten has
borrowed you for Collishaw's Black Flight.
Nash is grounded: you fly his Black Sheep.
Keep the Germans off our spotters. Hold the air
over St Eloi for three minutes, shoot down two,
and land.''',
               dict(time_limit=25, season='summer', time='05:00', sky='clear', wind_speed=4, wind_angle=0, wind_gust=1,
                    wind_turbulence=0.7, clouds=0.25, cloud_base=2100, cloud_top=2700, cloud_seed=607),
               mission_objective='St Eloi', mission_downs=2, mission_home=1, mission_livery='black-sheep'),
    ent('func_objective', name='St Eloi', count=3)
    + ent('func_cap', name='St Eloi', origin='-2800 -5200 1700', radius=1500, height=2200, objective='St Eloi')
    + '// the player starts in the air with the Black Flight behind Ypres, and lands at Vlamertinge or any field of ours\n'
    + air_start('team1', 'black_flight', 'Air start, B Flight', -5800, -3000, 1800, 'sopwith-triplane', 340, 5),
    aerodromes('flanders', {'f3': 'sopwith-triplane'}),
    '// the Black Flight, A Flight of Naval Ten, No. 56\'s S.E.5s and No. 1\'s Nieuports, which all hunt\n'
    + air_start('team1', 'a_flight', 'Air start, A Flight', -6500, -600, 2200, 'sopwith-triplane', 340, 4)
    + air_start('team1', 'no_56', 'Air start, No. 56', -7000, -5000, 2400, 'raf-se5a', 0, 4)
    + air_start('team1', 'no_1', 'Air start, No. 1', -6600, 1400, 2000, 'nieuport-17', 320, 4)
    + flight('the Black Flight', 'Air start, B Flight', 'sopwith-triplane', 4, 'Collishaw Reid Sharman Alexander')
    + flight('A Flight, Naval Ten', 'Air start, A Flight', 'sopwith-triplane', 4, ' '.join(['airmen-britain'] * 4))
    + flight('No. 56', 'Air start, No. 56', 'raf-se5a', 4, ' '.join(['airmen-britain'] * 4), delay=120)
    + flight('No. 1', 'Air start, No. 1', 'nieuport-17', 4, ' '.join(['airmen-britain'] * 4), delay=240),
    '// the machines that spot for our guns on the ridge\n'
    + air_start('team1', 'spotters', 'Air start, the spotters', -6000, -5600, 1000, 'raf-be12', 0, 3)
    + flight('the spotters', 'Air start, the spotters', 'raf-be12', 3, ' '.join(['airmen-britain'] * 3), path('ridge'))
    + route('ridge', [(-3600, -5600, 1000, SPOT), (-3200, -6600, 900), (-4600, -5000, 1000, SPOT)]),
    '// the German scouts, which come over the salient and up from the south-east, and hunt\n'
    + air_start('team2', 'jasta_8', 'Air start, Jasta 8', 2600, -4800, 2200, 'albatros-d3', 180)
    + air_start('team2', 'jasta_18', 'Air start, Jasta 18', 1000, -7000, 2500, 'albatros-d3', 150)
    + air_start('team2', 'halberstadts', 'Air start, the Halberstadts', 4200, -1800, 2300, 'halberstadt-d3', 200)
    + air_start('team2', 'jasta_4', 'Air start, the last scouts', 4800, 1400, 2500, 'albatros-d3', 210)
    + flight('Jasta 8', 'Air start, Jasta 8', 'albatros-d3', 4, ' '.join(['airmen-germany'] * 4), delay=20)
    + flight('Jasta 18', 'Air start, Jasta 18', 'albatros-d3', 4, ' '.join(['airmen-germany'] * 4), delay=90)
    + flight('the Halberstadts', 'Air start, the Halberstadts', 'halberstadt-d3', 4, ' '.join(['airmen-germany'] * 4),
             delay=200)
    + flight('the last scouts', 'Air start, the last scouts', 'albatros-d3', 4, ' '.join(['airmen-germany'] * 4),
             delay=330),
    '// their two-seaters, which come to see how far we are on, and one high up\n'
    + air_start('team2', 'two_seaters', 'Air start, the two-seaters', 400, -6600, 1200, 'albatros-c3', 180, 3)
    + air_start('team2', 'rumplers', 'Air start, the Rumplers', 5600, -3600, 3400, 'rumpler-c4', 180, 2)
    + flight('the two-seaters', 'Air start, the two-seaters', 'albatros-c3', 3, ' '.join(['airmen-germany'] * 3),
             path('look'))
    + flight('the Rumplers', 'Air start, the Rumplers', 'rumpler-c4', 2, ' '.join(['airmen-germany'] * 2),
             path('high'), 300)
    + route('look', [(-2400, -5200, 1200, SPOT), (-1400, -6400, 1200), (600, -4800, 1300)])
    + route('high', [(-2400, -3600, 3400), (-4800, -1600, 3400), (-1000, -1000, 3400)])
    + ent('func_balloon_team1', origin='-6200 -4200 1000', angle=190, height=700)
    + ent('func_balloon_team1', origin='-6200 2000 1000', angle=190, height=700)
    + ent('func_balloon_team2', origin='1800 -4200 1000', angle=170, height=700)
    + ent('func_balloon_team2', origin='1400 1800 1000', angle=170, height=700),
], parts=('_world', '_landmarks', '_vegetation'), flak=True)



# 23 September 1917: the lone triplane

MISSIONS['campaign-britain-1917-09-23'] = dict(map='flanders', header='''// Flanders, 23 September 1917, evening: a mission of the British campaign, on flanders.
//
// That evening Captain J. T. B. McCudden of No. 56 Squadron had just destroyed a German two-seater when he saw an
// S.E.5 in combat with a Fokker triplane. Its pilot, Werner Voss of Jasta 10, fought seven of No. 56 alone, a
// red-nosed Albatros with him for a time, and would not leave, until he was shot down near Poelcappelle.
//
// The player, in McCudden's flight, shoots down one of the enemy, sees the triplane brought down, by anyone, and
// lands. The triplane is a flight of one, whose crew counts toward the mission's objective when it is shot down.
// The places, the times and the other flights are ours. Both armies' guns are firing.
''', body=lambda: [
    worldspawn('The Triplane: 23 September 1917', '''Evening patrol with McCudden's flight of
No. 56. Their two-seaters are still at work over
our lines: go and put a stop to it.
One of their scouts today is a triplane, and
whoever flies it does not run. It is not to get
home. Shoot down one of theirs yourself, see the
triplane fall, and land.''',
               dict(time_limit=25, season='autumn', time='16:40', sky='clear', wind_speed=6, wind_angle=0, wind_gust=1.5,
                    wind_turbulence=0.8, clouds=0.5, cloud_base=2600, cloud_top=3200, cloud_seed=923),
               mission_objective='triplane', mission_downs=1, mission_home=1, mission_livery='default'),
    ent('func_objective', name='triplane', count=1)
    + '// the player starts in the air with McCudden, and lands at Vlamertinge or any field of ours\n'
    + air_start('team1', 'b_flight', 'Air start, B Flight', -5400, -1400, 2300, 'raf-se5a', 20, 3),
    aerodromes('flanders', {'f3': 'raf-se5a'}),
    '// McCudden\'s flight, A Flight, and the SPADs of No. 23, which all hunt\n'
    + air_start('team1', 'a_flight', 'Air start, A Flight', -6800, 400, 2800, 'raf-se5a', 10, 4)
    + air_start('team1', 'no_23', 'Air start, No. 23', -6600, -4200, 2500, 'spad-s7', 30, 4)
    + flight('B Flight', 'Air start, B Flight', 'raf-se5a', 2, 'McCudden Rhys-Davids')
    + flight('A Flight', 'Air start, A Flight', 'raf-se5a', 4, ' '.join(['airmen-britain'] * 4), delay=90)
    + flight('No. 23', 'Air start, No. 23', 'spad-s7', 4, ' '.join(['airmen-britain'] * 4), delay=240),
    '// their two-seaters, spotting over our side of Ypres\n'
    + air_start('team2', 'two_seaters', 'Air start, the two-seaters', 1600, 600, 1700, 'rumpler-c4', 180, 3)
    + flight('the two-seaters', 'Air start, the two-seaters', 'rumpler-c4', 3, ' '.join(['airmen-germany'] * 3),
             path('look'))
    + route('look', [(-2600, 200, 1700, SPOT), (-3000, -2600, 1700), (-800, -1600, 1800, SPOT), (-600, 2000, 1800)]),
    '// the triplane, which hunts and does not go home, its companion, and Jasta 10 behind them\n'
    + air_start('team2', 'triplane', 'Air start, the triplane', 1800, 5400, 2500, 'fokker-dr1', 220, 1)
    + air_start('team2', 'red_nose', 'Air start, the Albatros', 2600, 5000, 2700, 'albatros-d5', 220, 1)
    + air_start('team2', 'jasta_10', 'Air start, Jasta 10', 5200, 2600, 2600, 'albatros-d5', 190, 4)
    + flight('the triplane', 'Air start, the triplane', 'fokker-dr1', 1, 'Voss', delay=60, objective='triplane', single_life=1)
    + flight('the Albatros', 'Air start, the Albatros', 'albatros-d5', 1, 'airmen-germany', delay=75)
    + flight('Jasta 10', 'Air start, Jasta 10', 'albatros-d5', 4, ' '.join(['airmen-germany'] * 4), delay=270)
    + ent('func_balloon_team1', origin='-6200 -4200 1000', angle=190, height=700)
    + ent('func_balloon_team2', origin='3800 2600 1000', angle=170, height=700),
], parts=('_world', '_landmarks', '_vegetation'), flak=True)


# 3 December 1917: a balloon over the Piave with Barker

MISSIONS['campaign-britain-1917-12-03'] = dict(map='grappa', header='''// Italy, 3 December 1917, midday: a mission of the British campaign, on grappa.
//
// After the Italian defeat at Caporetto, British squadrons went to Italy to help hold the Piave. No. 28 Squadron's
// Sopwith Camels moved to Grossa, west of this map, and William Barker led one of its flights. On the 3rd of December
// 1917 he shot down an Albatros north east of Conegliano, and on the 29th of December he burnt a German balloon.
//
// The player, in Barker's flight, burns the German balloon beyond Alano, shoots down one of the enemy and lands. The
// mission, its place and the other flights are ours: the real fighting that day was east of this map.
''', body=lambda: [
    worldspawn('Over the Piave: 3 December 1917', '''The line broke at Caporetto, and No. 28 has
come to Italy to help hold what is left. You
fly with Captain Barker. A German balloon
beyond Alano has been watching every gun we
move. Burn it. Their scouts will come down
from the north: shoot one down, and come home
to Asolo.''',
               dict(time_limit=25, season='winter', time='12:10', sky='clear', wind_speed=4, wind_angle=0, wind_gust=1,
                    wind_turbulence=1, clouds=0.2, cloud_base=2900, cloud_top=3400, cloud_seed=1203),
               airmen='airmen-italy airmen-britain airmen-austria airmen-germany',
               mission_objective='balloon', mission_downs=1, mission_home=1, mission_livery='default'),
    ent('func_objective', name='balloon', count=1)
    + '// the player starts in the air with Barker, and lands at Asolo or any field of ours\n'
    + air_start('team1', 'c_flight', 'Air start, C Flight', -400, -5600, 2300, 'sopwith-camel', 75, 3),
    aerodromes('grappa', {'f2': 'sopwith-camel'}),
    '// Barker\'s flight, the rest of No. 28, and an Italian flight over the mountain, which all hunt\n'
    + air_start('team1', 'b_flight', 'Air start, B Flight', 2600, -6800, 2500, 'sopwith-camel', 90, 4)
    + air_start('team1', 'italians', 'Air start, the Italians', -6000, -4200, 3000, 'spad-s7', 45, 4)
    + flight('C Flight', 'Air start, C Flight', 'sopwith-camel/barker sopwith-camel', 2, 'Barker airmen-britain')
    + flight('B Flight', 'Air start, B Flight', 'sopwith-camel', 4, ' '.join(['airmen-britain'] * 4), delay=120)
    + flight('the Italians', 'Air start, the Italians', 'spad-s7', 3, 'Baracca airmen-italy airmen-italy',
             delay=240),
    '// their two-seaters, which work along the Piave\n'
    + air_start('team2', 'two_seaters', 'Air start, the two-seaters', 6200, 5200, 2000, 'albatros-c3', 200, 2)
    + flight('the two-seaters', 'Air start, the two-seaters', 'albatros-c3', 2, ' '.join(['airmen-germany'] * 2),
             path('spot'))
    + route('spot', [(3600, 2400, 1800, SPOT), (6200, 1600, 1600, SPOT), (6400, 4600, 1900)]),
    '// the German scouts of Jasta 39 and Jasta 1, and the Austrians from Feltre, which hunt\n'
    + air_start('team2', 'jasta_39', 'Air start, Jasta 39', 6400, 6600, 2600, 'albatros-d5', 220, 4)
    + air_start('team2', 'jasta_1', 'Air start, Jasta 1', 800, 7800, 3000, 'albatros-d5', 270, 4)
    + air_start('team2', 'flik', 'Air start, the Austrians', -3800, 7600, 2800, 'albatros-d3', 290, 3)
    + flight('Jasta 39', 'Air start, Jasta 39', 'albatros-d5', 4, ' '.join(['airmen-germany'] * 4), delay=45)
    + flight('Jasta 1', 'Air start, Jasta 1', 'albatros-d5', 3, ' '.join(['airmen-germany'] * 3), delay=180)
    + flight('the Austrians', 'Air start, the Austrians', 'albatros-d3', 3, ' '.join(['airmen-austria'] * 3),
             delay=300)
    + ent('func_balloon_team2', origin='2200 4200 2000', angle=180, height=700, objective='balloon')
    + ent('func_balloon_team1', origin='-1800 -3200 2000', angle=0, height=600),
], parts=('_world', '_landmarks', '_vegetation'), flak=True)


# 27 October 1918: alone in a Snipe over stacked Fokkers

MISSIONS['campaign-britain-1918-10-27'] = dict(map='cappy', header='''// The Somme, 27 October 1918: a mission of the British campaign, on cappy.
//
// On the 27th of October 1918 Major William Barker, attached to No. 201 Squadron in a new Sopwith Snipe, took a
// German two-seater at great height and was then set upon by formation after formation of Fokker D.VIIs, one above
// another. He shot down four, wounded three times, and crashed by a British balloon. His fight was over the forest of
// Mormal, far east of this map.
//
// The player, alone in a Snipe, meets a day like his: shoots down three of the enemy, the two-seater or the Fokkers,
// and lands. The mission, its place and its times are ours.
''', body=lambda: [
    worldspawn('Alone: 27 October 1918', '''A new Snipe, and you have the sky to
yourself. Their two-seater is very high over
our side, taking pictures: get up to it. Their
Fokkers will not be far below, more of them
than you would like. Shoot down three, and get
back to a field of ours. Any field will do.''',
               dict(time_limit=20, season='autumn', time='08:25', sky='clear', wind_speed=8, wind_angle=0, wind_gust=2,
                    wind_turbulence=1, clouds=0.35, cloud_base=1900, cloud_top=2400, cloud_seed=1027),
               mission_downs=3, mission_home=1, mission_livery='default'),
    air_start('team1', 'snipe', 'Air start, the Snipe', -3200, -600, 3500, 'sopwith-snipe', 0, 2),
    aerodromes('cappy', {'bertangles': 'sopwith-snipe', 'vert_galant': 'sopwith-camel'}),
    '// the two-seater, high over our side\n'
    + air_start('team2', 'rumpler', 'Air start, the Rumpler', 200, 800, 3900, 'rumpler-c4', 180, 1)
    + flight('the Rumpler', 'Air start, the Rumpler', 'rumpler-c4', 1, 'airmen-germany', path('high'))
    + route('high', [(-2000, 1600, 3900, SPOT), (-2400, -1800, 3900, SPOT), (200, -600, 3900)]),
    '// the Fokkers, one formation above another, which hunt\n'
    + air_start('team2', 'jasta_top', 'Air start, the upper Fokkers', 1600, 600, 3200, 'fokker-d7', 190, 4)
    + air_start('team2', 'jasta_middle', 'Air start, the middle Fokkers', 2600, -1800, 2400, 'fokker-d7f', 170, 4)
    + air_start('team2', 'jasta_low', 'Air start, the lower Fokkers', 2200, 2600, 1600, 'fokker-d7', 200, 4)
    + flight('the upper Fokkers', 'Air start, the upper Fokkers', 'fokker-d7', 4, ' '.join(['airmen-germany'] * 4),
             delay=20)
    + flight('the middle Fokkers', 'Air start, the middle Fokkers', 'fokker-d7f', 4, ' '.join(['airmen-germany'] * 4),
             delay=90)
    + flight('the lower Fokkers', 'Air start, the lower Fokkers', 'fokker-d7', 4, ' '.join(['airmen-germany'] * 4),
             delay=170),
    '// the Camels of No. 201, which were lower down, and come up late\n'
    + air_start('team1', 'no_201', 'Air start, No. 201', -5200, -3600, 1600, 'sopwith-camel', 30, 3)
    + flight('No. 201', 'Air start, No. 201', 'sopwith-camel', 3, ' '.join(['airmen-britain'] * 3), delay=240)
    + ent('func_balloon_team1', origin='-4200 1600 1000', angle=180, height=800)
    + ent('func_balloon_team2', origin='4200 0 1000', angle=180, height=800),
], parts=('_world', '_landmarks', '_ambience', '_vegetation'), flak=True)


# 11 November 1918: the last patrol

MISSIONS['campaign-britain-1918-11-11'] = dict(map='cappy', header='''// The Somme, 11 November 1918: the last mission of the British campaign, on cappy.
//
// The war ended at eleven o'clock on the 11th of November 1918, and squadrons flew that morning until it did.
//
// The player leads a flight of S.E.5as on the last patrol, and wins by bringing two of its three home, and landing. Their flight flies its route out over the lines and back. The mission is ours.
''', body=lambda: [
    worldspawn('Eleven O\'Clock: 11 November 1918', '''It ends at eleven. Everybody knows it, and
their scouts are still up. One more patrol
over the lines with your flight, and home.
I do not care how many of theirs you shoot
down. Bring yourself back, and at least two
of the three who fly with you.''',
               dict(time_limit=20, season='autumn', time='10:30', sky='clear', wind_speed=4, wind_angle=0, wind_gust=1,
                    wind_turbulence=0.8, clouds=0.45, cloud_base=2600, cloud_top=3200, cloud_seed=1111),
               mission_escort='your flight', mission_escort_home=2, mission_home=1, mission_livery='default'),
    air_start('team1', 'a_flight', 'Air start, your flight', -3000, -400, 2000, 'raf-se5a', 0, 4),
    aerodromes('cappy', {'bertangles': 'raf-se5a'}),
    '// the player\'s flight, out over the lines and back\n'
    + flight('your flight', 'Air start, your flight', 'raf-se5a', 3, ' '.join(['airmen-britain'] * 3), path('patrol'))
    + route('patrol', [(-600, 600, 2000), (1400, 600, 2000), (1400, -2000, 1900), (-800, -2200, 1900),
                       (-3000, -400, 2000)], loop=False),
    '// their last scouts, which hunt, and do not come back once shot down\n'
    + air_start('team2', 'fokkers', 'Air start, the Fokkers', 3400, 1200, 2500, 'fokker-d7', 190, 3)
    + air_start('team2', 'pfalz', 'Air start, the Pfalz', 3200, -3600, 2000, 'pfalz-d3', 150, 2)
    + flight('the Fokkers', 'Air start, the Fokkers', 'fokker-d7', 3, ' '.join(['airmen-germany'] * 3), single_life=1)
    + flight('the Pfalz', 'Air start, the Pfalz', 'pfalz-d3', 2, ' '.join(['airmen-germany'] * 2), delay=90,
             single_life=1),
    '// B Flight, which comes out to meet you\n'
    + air_start('team1', 'b_flight', 'Air start, B Flight', -3600, 2400, 2400, 'raf-se5a', 340, 4)
    + flight('B Flight', 'Air start, B Flight', 'raf-se5a', 4, ' '.join(['airmen-britain'] * 4))
    + ent('func_balloon_team1', origin='-4200 1600 1000', angle=180, height=700),
], parts=('_world', '_landmarks', '_ambience', '_vegetation'), flak=True)


# 26 March 1918: the German spring offensive, low, against the guns that have come up with it

def overrun(text):
    """Cappy's machine guns but for the British ones south of the Somme, which the advance has passed."""
    text, count = re.subn(r'\{\n\t"classname" "func_machine_gun_nest_team1"\n\t"origin" "-(546 -4369|335 -1717) 850"\n'
                          r'\t"angle" "\d+"\n\}\n', '', text)
    assert count == 2
    return text


def battery(number, x, y, targets):
    """A German field battery of two guns that has come forward, each shelling the British ground behind it."""
    text = ''
    for i, (tx, ty) in enumerate(targets):
        keys = dict(model='models/mapobjects/artillery/light-gun/light-gun.obj',
                    origin='%d %d 1000' % (x, y + 20 * i), angle=180, objective='guns', points=5,
                    target='forward_%d_%d' % (number, i))
        if not i:
            keys['name'] = 'Forward battery %d' % number
        text += ent('func_artillery_team2', **keys)
        text += ent('info_notnull', targetname='forward_%d_%d' % (number, i), origin='%d %d 1000' % (tx, ty))
    return text


MISSIONS['campaign-britain-1918-03-26'] = dict(map='cappy', header='''// The Somme, 26 March 1918: a mission of the British campaign, on cappy, and a big one.
//
// On the 21st of March 1918 the German army broke through on the Fifth Army front, and for days the Royal Flying Corps
// went down low with bombs and machine guns against the troops, guns and transport that came on. Dolphin squadrons were
// among the scouts that carried small bombs.
//
// The player leads a flight of Dolphins against the German field guns that have come up west of the old lines, south of
// the Somme, puts three of them out of action, shoots down one of the enemy and comes home. The mission and the guns'
// places are ours. The British machine guns that the advance has passed are gone, and German ones stand by the guns,
// which scripts/aces/nestline.py would put back and this script takes out again.
''', nests=overrun, body=lambda: [
    worldspawn('Stem the Advance: 26 March 1918', '''The Germans broke through five days ago, and
they are still coming. Everything that will carry
a bomb goes out this morning. Their field guns
have come up over the old lines, south of the
river: find them and knock out three. Shoot down
one of theirs, and come home. Do not hang about
low: they have brought machine guns too.''',
               dict(time_limit=25, season='spring', time='09:00', sky='clear', wind_speed=4, wind_angle=40, wind_gust=1,
                    wind_turbulence=0.8, clouds=0.4, cloud_base=1800, cloud_top=2400, cloud_seed=326),
               mission_objective='guns', mission_downs=1, mission_home=1, mission_livery='default'),
    ent('func_objective', name='guns', count=3)
    + '// the German batteries that have come forward, and the machine guns with them\n'
    + battery(1, -900, -1900, [(-2600, -1500), (-2900, -2300)])
    + battery(2, -1500, -3300, [(-3200, -3000), (-2800, -3900)])
    + battery(3, -1100, -5000, [(-2900, -4600), (-2500, -5500)])
    + ent('func_machine_gun_nest_team2', origin='-700 -2500 850', angle=180)
    + ent('func_machine_gun_nest_team2', origin='-1300 -4100 850', angle=170)
    + ent('func_machine_gun_nest_team2', origin='-500 -700 850', angle=190)
    + '// the player starts in the air at the head of the flight, and lands at Bertangles or any field of ours\n'
    + air_start('team1', 'dolphins', 'Air start, your flight', -3800, -2600, 900, 'sopwith-dolphin', 0, 4),
    aerodromes('cappy', {'bertangles': 'sopwith-dolphin'}),
    '// your flight, and everything else that the Corps has up: they hunt, and strike what guns are not yours\n'
    + flight('your flight', 'Air start, your flight', 'sopwith-dolphin', 3, ' '.join(['airmen-britain'] * 3))
    + air_start('team1', 'no_24', 'Air start, No. 24', -4200, -600, 1400, 'raf-se5a', 0, 3)
    + air_start('team1', 'no_24b', 'Air start, the second flight', -4000, -5400, 1400, 'raf-se5a', 0, 3)
    + air_start('team1', 'camels', 'Air start, the Camels', -4800, 2600, 1700, 'sopwith-camel', 340, 4)
    + air_start('team1', 'camels_b', 'Air start, more Camels', -4400, 4600, 1500, 'sopwith-camel', 320, 4)
    + air_start('team1', 'contact', 'Air start, the contact patrol', -3000, 800, 800, 'raf-be12', 300, 2)
    + flight('No. 24', 'Air start, No. 24', 'raf-se5a', 3, ' '.join(['airmen-britain'] * 3))
    + flight('the second flight', 'Air start, the second flight', 'raf-se5a', 3, ' '.join(['airmen-britain'] * 3))
    + flight('the Camels', 'Air start, the Camels', 'sopwith-camel', 4, ' '.join(['airmen-britain'] * 4), delay=60)
    + flight('more Camels', 'Air start, more Camels', 'sopwith-camel', 4, ' '.join(['airmen-britain'] * 4), delay=240)
    + flight('the contact patrol', 'Air start, the contact patrol', 'raf-be12', 2, ' '.join(['airmen-britain'] * 2),
             path('contact'))
    + route('contact', [(-1600, -600, 800, SPOT), (-600, -2400, 800, SPOT), (-1800, -4200, 800, SPOT)]),
    '// the German scouts over the advance, and the two-seaters that work ahead of their infantry\n'
    + air_start('team2', 'triplanes', 'Air start, the triplanes', 2800, -800, 1600, 'fokker-dr1', 180, 5)
    + air_start('team2', 'albatros', 'Air start, the Albatros', 3800, -3800, 1900, 'albatros-d5', 180, 6)
    + air_start('team2', 'pfalz', 'Air start, the Pfalz', 3400, 2800, 1500, 'pfalz-d3', 200)
    + air_start('team2', 'rumplers', 'Air start, the two-seaters', 2400, -2600, 900, 'rumpler-c4', 180, 3)
    + flight('the triplanes', 'Air start, the triplanes', 'fokker-dr1', 5, ' '.join(['airmen-germany'] * 5), delay=30)
    + flight('the Albatros', 'Air start, the Albatros', 'albatros-d5', 6, ' '.join(['airmen-germany'] * 6), delay=90)
    + flight('the Pfalz', 'Air start, the Pfalz', 'pfalz-d3', 4, ' '.join(['airmen-germany'] * 4), delay=210)
    + flight('the two-seaters', 'Air start, the two-seaters', 'rumpler-c4', 3, ' '.join(['airmen-germany'] * 3),
             path('infantry'))
    + route('infantry', [(-800, -2600, 800, SPOT), (1400, -4200, 900), (600, -800, 900)])
    + ent('func_balloon_team1', origin='-4400 3300 1500', angle=190, height=800)
    + ent('func_balloon_team2', origin='3600 -5200 1500', angle=170, height=800),
], parts=('_world', '_landmarks', '_ambience', '_vegetation'), flak=True)


# 31 July 1917: the first day of Third Ypres, low, with bombs, against a German field and the lorries that leave it

MISSIONS['campaign-britain-1917-07-31'] = dict(map='flanders', header='''// Flanders, 31 July 1917: a mission of the British campaign, on flanders.
//
// At ten to four on the morning of the 31st of July 1917 the Fifth Army went over north of Ypres, in rain and low cloud, and
// the Royal Flying Corps flew low over the battle, in contact patrols, and attacked the German fields and the roads
// behind it.
//
// The player, in a Camel with bombs, closes the German field at Hollebeke, with the lorries that leave it, for three of
// these, and lands. The mission, its place and its times are ours.
''', body=lambda: [
    worldspawn('Hollebeke: 31 July 1917', '''The infantry went over at ten to four, and the
Germans are bringing their reserves up by lorry
from Hollebeke, and their scouts from its field.
Load bombs. Close the field, and shoot up the
lorries that leave it: three of the four will
do. Then land at a field of ours.''',
               dict(time_limit=20, season='summer', time='07:10', sky='overcast', wind_speed=5, wind_angle=90,
                    wind_gust=2, wind_turbulence=1, clouds=0.7, cloud_base=1500, cloud_top=2100, cloud_seed=731),
               mission_objective='Hollebeke', mission_home=1, mission_livery='default'),
    ent('func_objective', name='Hollebeke', count=3)
    + '// the player starts in the air behind Ypres, and lands at Vlamertinge or any field of ours\n'
    + air_start('team1', 'camels', 'Air start, the Camels', -5600, -1800, 1300, 'sopwith-camel', 330, 3),
    marked(aerodromes('flanders', {'f3': 'sopwith-camel'}), 'g1', objective='Hollebeke', health=600),
    '// the lorries that leave the field, which count toward the objective, as the field does\n'
    + traffic('flanders', 'the convoy from Hollebeke', objective='Hollebeke'),
    '// our other Camels, which hunt, and the scouts that the German field sends up, and a kite balloon each\n'
    + air_start('team1', 'no_70', 'Air start, No. 70', -6500, 800, 1600, 'sopwith-camel', 340, 4)
    + air_start('team2', 'jasta_26', 'Air start, Jasta 26', 1200, -5400, 1800, 'albatros-d5', 160, 4)
    + air_start('team2', 'jasta_11', 'Air start, Jasta 11', 2600, -2400, 2000, 'albatros-d5', 190, 4)
    + flight('No. 70', 'Air start, No. 70', 'sopwith-camel', 4, ' '.join(['airmen-britain'] * 4), delay=30)
    + flight('Jasta 26', 'Air start, Jasta 26', 'albatros-d5', 4, ' '.join(['airmen-germany'] * 4), delay=60)
    + flight('Jasta 11', 'Air start, Jasta 11', 'albatros-d5', 4, ' '.join(['airmen-germany'] * 4), delay=240)
    + ent('func_balloon_team1', origin='-6200 -4200 1000', angle=190, height=700)
    + ent('func_balloon_team2', origin='1800 -4200 1000', angle=170, height=700),
], parts=('_world', '_landmarks', '_vegetation'), flak=True)


# 9 August 1918: the day after Amiens, low, against the columns on the roads east of the Somme

MISSIONS['campaign-britain-1918-08-09'] = dict(map='cappy', header='''// The Somme, 9 August 1918: a mission of the British campaign, on cappy.
//
// On the 8th of August 1918 the Fourth Army attacked east of Amiens and broke the German line, and the Royal Air Force
// flew low all the next day over the roads behind it: the squadrons of the Fifth Brigade bombed and machine-gunned the
// columns and the Somme crossings, in the Camels' work of the last year of the war.
//
// The player, in a Camel, shoots up the German columns on the roads out of Cappy and Cartigny, five of the six
// lorries, and lands. The mission, its place and its times are ours.
''', body=lambda: [
    worldspawn('The Road East: 9 August 1918', '''The Germans are falling back, and their
lorries are on the roads out of Cappy and
Cartigny, two columns of three. Go down
after them: they will not have much to
shoot back with but rifles. Five of the
six will do. Their Fokkers will come,
so keep an eye up. Then land at a field of ours.''',
               dict(time_limit=20, season='summer', time='09:10', sky='clear', wind_speed=3, wind_angle=270, wind_gust=1,
                    wind_turbulence=0.7, clouds=0.3, cloud_base=2300, cloud_top=2900, cloud_seed=809),
               mission_objective='Column', mission_home=1, mission_livery='default'),
    ent('func_objective', name='Column', count=5)
    + '// the player starts in the air over our side of the river\n'
    + air_start('team1', 'camels', 'Air start, the Camels', -1800, -1200, 1500, 'sopwith-camel', 0, 3),
    aerodromes('cappy', {'bertangles': 'sopwith-camel', 'vert_galant': 'sopwith-camel'}),
    '// the two columns, which count toward the objective\n'
    + traffic('cappy', 'the convoy from Cappy', objective='Column')
    + traffic('cappy', 'the convoy from Cartigny', objective='Column'),
    '// our Camels, which hunt, and the Fokkers that come for them, late\n'
    + air_start('team1', 'no_46', 'Air start, No. 46', -2600, 1600, 1700, 'sopwith-camel', 340, 4)
    + air_start('team2', 'jasta_top', 'Air start, the Fokkers', 4400, 200, 2600, 'fokker-d7', 190, 4)
    + air_start('team2', 'jasta_low', 'Air start, the second Fokkers', 3800, -2600, 2200, 'fokker-d7', 170, 4)
    + flight('No. 46', 'Air start, No. 46', 'sopwith-camel', 4, ' '.join(['airmen-britain'] * 4), delay=20)
    + flight('the Fokkers', 'Air start, the Fokkers', 'fokker-d7', 4, ' '.join(['airmen-germany'] * 4), delay=150)
    + flight('the second Fokkers', 'Air start, the second Fokkers', 'fokker-d7', 4, ' '.join(['airmen-germany'] * 4),
             delay=330)
    + ent('func_balloon_team1', origin='-4200 1600 1000', angle=180, height=800)
    + ent('func_balloon_team2', origin='4200 0 1000', angle=180, height=800),
], parts=('_world', '_landmarks', '_ambience', '_vegetation'), flak=True)


# 1 September 1918: Peronne falls, and their supply train and the balloon that watches its line

MISSIONS['campaign-britain-1918-09-01'] = dict(map='cappy', header='''// The Somme, 1 September 1918: a mission of the British campaign, on cappy.
//
// The Australians took Mont St Quentin and Peronne on the 1st and 2nd of September 1918, and the German army behind
// them went back to the Hindenburg Line, its railways crowded and its kite balloons up to watch the roads. The Royal
// Air Force attacked both.
//
// The player, in an S.E.5a, shoots up the train on the railway east of Peronne and the kite balloon that watches its
// line, three of the four, and lands. The mission, its place and its times are ours.
''', body=lambda: [
    worldspawn('The Railway: 1 September 1918', '''We are into Peronne, and the Germans are going
back by the railway east of it. Their train is
coming up the line with a kite balloon watching
it. Bring the balloon down and shoot the train
to pieces, locomotive and trucks: any three of the
four. Fokkers will be about. Then land at a field
of ours.''',
               dict(time_limit=20, season='autumn', time='08:40', sky='clear', wind_speed=4, wind_angle=270, wind_gust=1,
                    wind_turbulence=0.8, clouds=0.35, cloud_base=2500, cloud_top=3100, cloud_seed=901),
               mission_objective='Railway', mission_home=1, mission_livery='default'),
    ent('func_objective', name='Railway', count=3)
    + '// the player starts in the air over the river\n'
    + air_start('team1', 'se5as', 'Air start, the S.E.5as', 200, -2600, 1800, 'raf-se5a', 0, 3),
    aerodromes('cappy', {'bertangles': 'raf-se5a', 'vert_galant': 'raf-se5a'}),
    '// their train, from the end of the line, with its kite balloon by the line, which both count toward the objective\n'
    + traffic('cappy', 'the east line, from its end at east1', objective='Railway')
    + ent('func_balloon_team2', origin='5000 -4300 1000', angle=180, height=800, objective='Railway'),
    '// our S.E.5as, which hunt, and the Fokkers that rise from the German fields, late\n'
    + air_start('team1', 'no_56', 'Air start, No. 56', -2600, -400, 1900, 'raf-se5a', 350, 4)
    + air_start('team2', 'jasta_a', 'Air start, the Fokkers', 5200, -1800, 2400, 'fokker-d7', 190, 4)
    + air_start('team2', 'jasta_b', 'Air start, the second Fokkers', 4600, 1800, 2200, 'fokker-d7', 200, 4)
    + flight('No. 56', 'Air start, No. 56', 'raf-se5a', 4, ' '.join(['airmen-britain'] * 4), delay=20)
    + flight('the Fokkers', 'Air start, the Fokkers', 'fokker-d7', 4, ' '.join(['airmen-germany'] * 4), delay=120)
    + flight('the second Fokkers', 'Air start, the second Fokkers', 'fokker-d7', 4, ' '.join(['airmen-germany'] * 4),
             delay=300)
    + ent('func_balloon_team1', origin='-4200 1600 1000', angle=180, height=800),
], parts=('_world', '_landmarks', '_ambience', '_vegetation'), flak=True)



# 24 June 1918: a German tow on the Somme, under the front's guns

MISSIONS['campaign-britain-1918-06-24'] = dict(map='cappy', header='''// The Somme, 24 June 1918: a mission of the British campaign, on cappy.
//
// After the German offensive in March 1918 the Somme, from Bray down to the Amiens front, was German water, and
// their stores came down it by barge. The Royal Air Force attacked what moved on the roads, the railways and the canal
// behind the front.
//
// The player, in a Camel, sinks a German tug and the two barges that it tows, on the river east of the lines, and
// lands. The mission, its place and its times are ours.
''', body=lambda: [
    worldspawn('The Tow: 24 June 1918', '''A tug and two barges are bringing stores
down the Somme from Bray to the front. It is
slow work for them, and they have no guns
worth the name. Find them on the river east
of our lines and sink all three. Their
Fokkers will be about, and the flak. Then land
at a field of ours.''',
               dict(time_limit=20, season='summer', time='06:50', sky='clear', wind_speed=2, wind_angle=270, wind_gust=1,
                    wind_turbulence=0.6, clouds=0.25, cloud_base=2400, cloud_top=3000, cloud_seed=624),
               mission_objective='Tow', mission_home=1, mission_livery='default'),
    ent('func_objective', name='Tow', count=3)
    + '// the player starts in the air over our side of the river\n'
    + air_start('team1', 'camels', 'Air start, the Camels', -1800, -1200, 1500, 'sopwith-camel', 0, 3),
    aerodromes('cappy', {'bertangles': 'sopwith-camel', 'vert_galant': 'sopwith-camel'}),
    '// the tug and its two barges, in the river, which count toward the objective; the tug is slow, and the barges are slower\n'
    + ent('func_vessel_team2', consist='tug barge barge', origin='4103.8 -95.1 229.3', angle=162, target='river107',
          objective='Tow'),
    '// our Camels, which hunt, and the Fokkers that rise to meet them, late\n'
    + air_start('team1', 'no_46', 'Air start, No. 46', -2600, 1600, 1700, 'sopwith-camel', 340, 4)
    + air_start('team2', 'jasta_a', 'Air start, the Fokkers', 4400, 1200, 2600, 'fokker-d7', 190, 4)
    + air_start('team2', 'jasta_b', 'Air start, the second Fokkers', 3800, -2600, 2200, 'fokker-d7', 170, 4)
    + flight('No. 46', 'Air start, No. 46', 'sopwith-camel', 4, ' '.join(['airmen-britain'] * 4), delay=20)
    + flight('the Fokkers', 'Air start, the Fokkers', 'fokker-d7', 4, ' '.join(['airmen-germany'] * 4), delay=140)
    + flight('the second Fokkers', 'Air start, the second Fokkers', 'fokker-d7', 4, ' '.join(['airmen-germany'] * 4),
             delay=320)
    + ent('func_balloon_team1', origin='-4200 1600 1000', angle=180, height=800)
    + ent('func_balloon_team2', origin='4200 0 1000', angle=180, height=800),
], parts=('_world', '_landmarks', '_ambience', '_vegetation'), flak=True)


# 26 October 1917: the railway behind Passchendaele, and its train

MISSIONS['campaign-britain-1917-10-26'] = dict(map='flanders', header='''// Flanders, 26 October 1917: a mission of the British campaign, on flanders.
//
// The Second Battle of Passchendaele opened on the 26th of October 1917, in mud and rain, and the German reserves and
// their supplies came up by the railways of Roulers and Menin. The Royal Flying Corps flew low against the railways
// and roads behind the battle.
//
// The player, in a Camel, stops a German train on the railway east of the salient by shooting up its locomotive and
// two of its three trucks, and lands. The mission, its place and its times are ours.
''', body=lambda: [
    worldspawn('The Train: 26 October 1917', '''It is raining at Ypres, and the mud is up to
the axles. The Germans are bringing their
reserves up the railway behind Passchendaele,
and a train is on the line east of us. Shoot up
the locomotive and two of the three trucks behind
it, and stop it. Their scouts will not be far.
Then land at a field of ours.''',
               dict(time_limit=20, season='autumn', time='08:20', sky='overcast', wind_speed=6, wind_angle=240, wind_gust=2,
                    wind_turbulence=1.1, clouds=0.75, cloud_base=1400, cloud_top=2000, cloud_seed=1026),
               mission_objective='Train', mission_home=1, mission_livery='default'),
    ent('func_objective', name='Train', count=3)
    + '// the player starts in the air behind Ypres, and lands at Vlamertinge or any field of ours\n'
    + air_start('team1', 'camels', 'Air start, the Camels', -2600, -800, 1300, 'sopwith-camel', 0, 3),
    aerodromes('flanders', {'f3': 'sopwith-camel'}),
    '// their train, on a straight stretch of its line east of the front, which counts toward the objective\n'
    + ent('func_train_team2', consist='jinty closed-rail-car closed-rail-car closed-rail-car', origin='4186.0 -678.0 56.9',
          angle=248, target='east269', objective='Train'),
    '// our Camels, which hunt, and the scouts that come up to protect the line, late\n'
    + air_start('team1', 'no_70', 'Air start, No. 70', -5400, 1200, 1600, 'sopwith-camel', 340, 4)
    + air_start('team2', 'jasta_a', 'Air start, the German scouts', 3200, 1800, 1900, 'albatros-d5', 190, 4)
    + air_start('team2', 'jasta_b', 'Air start, the second scouts', 3800, -2800, 1700, 'albatros-d5', 170, 4)
    + flight('No. 70', 'Air start, No. 70', 'sopwith-camel', 4, ' '.join(['airmen-britain'] * 4), delay=30)
    + flight('the German scouts', 'Air start, the German scouts', 'albatros-d5', 4, ' '.join(['airmen-germany'] * 4),
             delay=150)
    + flight('the second scouts', 'Air start, the second scouts', 'albatros-d5', 4, ' '.join(['airmen-germany'] * 4),
             delay=330)
    + ent('func_balloon_team1', origin='-6200 -4200 1000', angle=190, height=700)
    + ent('func_balloon_team2', origin='1800 -4200 1000', angle=170, height=700),
], parts=('_world', '_landmarks', '_vegetation'), flak=True)



def write(name):
    mission = MISSIONS[name]
    body = mission['body']()
    nests = mission.get('nests', str)(part(mission['map'], '_nests'))
    flak = mission.get('flak')
    parts = mission['parts'] + (('_stations',) if os.path.exists(os.path.join(ROOT, mission['map'], '_stations.ent')) else ())
    text = mission['header'] + NOTE + '\n' + body[0] + ''.join(part(mission['map'], p) for p in parts) + \
        ('' if flak is None else guns(mission['map'], flak)) + ''.join(body[1:]) + '\n' + NESTS_BEGIN + nests + NESTS_END
    out = os.path.join(ROOT, mission['map'], name + '.ent')
    open(out, 'w').write(text)

    # a mission's parked aircraft are the last of it, as place_parked_aircraft.py puts them: one run is the shipped file
    place_parked_aircraft.place(out, TABLE)
    print(out)


TABLE = place_parked_aircraft.aircraft_table()

for name in sys.argv[1:] or MISSIONS:
    write(name)
