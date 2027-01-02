#!/usr/bin/env python3
"""
The Front maps' multiplayer scenarios: two a map, each the war on the Western Front.

Each map keeps the kitchen sink that it has, the war of 1917 or 1918, and has a second of an earlier year. A second is written from
the map's kitchen sink, which holds the objectives' members: the balloons, the patrols, the fields, the guns, the machine-gun nests, the
hangars and the traffic; and from its own year's file, which holds the year: its weather, its sun and its trees, and the aircraft that
each of the fields keeps. This puts the sink's members and the year together, and then adds what no match had:

    Bomber Escort   a flight of bombers or reconnaissance planes, each team's, that its crew escorts home and the enemy's shoots down;
    Supply Line     the trains, the lorries and the tows of the traffic (aces_traffic.py keys them when the match names the objective);
    Battery Raid    the artillery, each piece that an enemy pilot destroys.

The sink itself gains the same, and keeps the rest as it is. Every objective is written again on each run, so a run does not add twice.

Each scenario is of the table below. `from_` is the file whose year it takes, `keep` is what it does to its fields, and
`flights` is what each team flies that the sink's flights do not give it, by the aircraft of its year.

Usage: python3 -I scripts/aces/matches.py [<map>/<scenario>...]
Then, for each that it names: python3 -I scripts/aces/place_parked_aircraft.py <file>, and aces_traffic.py.
"""
import math
import os
import re
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
DATA = os.path.dirname(os.path.dirname(HERE))
SCENARIOS = os.path.join(DATA, 'target', 'aces', 'scenarios')
MOVED = os.path.join(DATA, 'src', 'aces', 'scenarios')

LIMIT = 100

# what each of the objectives is worth, and how many of its events complete it
OBJECTIVES = [
    ('Balloon Bust', 5, 4),
    ('Combat Patrol', 5, 10),
    ('Aerodrome Raid', 5, 2),
    ('Bomber Escort', 5, 4),
    ('Supply Line', 1, 12),
    ('Battery Raid', 2, 8),
]

# the weather and the sky of a scenario, the worldspawn's keys that a year's file gives
YEAR_KEYS = ('season', 'time', 'rain', 'snow', 'overcast', 'sky', 'wind_speed', 'wind_angle', 'wind_gust', 'wind_turbulence',
             'fog_color', 'fog_near', 'fog_far', 'fog_haze', 'clouds', 'cloud_base', 'cloud_top', 'cloud_seed', 'aces', 'airmen')

BOMBERS = {'breguet-14', 'gotha-g5', 'aeg-g4', 'staaken-r6', 'caproni-ca3', 'handley-page-o400', 'caudron-g4'}
RECON = {'rumpler-c4', 'albatros-c3', 'albatros-b2', 'ansaldo-sva5', 'caudron-g3', 'sopwith-strutter'}

NAMES = {'breguet-14': 'Breguet', 'gotha-g5': 'Gotha', 'aeg-g4': 'AEG', 'staaken-r6': 'Staaken', 'caproni-ca3': 'Caproni',
         'caudron-g4': 'Caudron G.4', 'caudron-g3': 'Caudron G.3', 'albatros-c3': 'Albatros C.III', 'albatros-b2': 'Albatros B.II',
         'rumpler-c4': 'Rumpler', 'sopwith-strutter': 'Strutter', 'ansaldo-sva5': 'Ansaldo'}

GEN_BEGIN = '// The flights that each team flies that the scenario above does not have, by scripts/aces/matches.py\n'
GEN_END = '// The end of the flights by scripts/aces/matches.py\n'

ENDING = ('The first team to %d objective points wins. Kills count toward your score, not the objectives.' % LIMIT)

BRIEF = """%s
The balloons, the patrols, the airfields, the bombers, the batteries and the supply lines all count toward the match.
Bring down the kite balloons and hold the combat air patrols, bomb the enemy's fields and shell his batteries, escort your bombers and reconnaissance planes home and shoot down his, and destroy his %s.
%s"""


def supply(front):
    """What the map's supply line is made of, as words: the lorries that every map has, and its trains and its tows where it has them."""
    traffic = read(os.path.join(SCENARIOS, front, '_traffic.ent'))
    things = ['lorries'] + (['trains'] if 'func_train_team' in traffic else []) + (['tows'] if 'func_vessel_team' in traffic else [])
    return ', '.join(things[:-1]) + ' and ' + things[-1] if len(things) > 1 else things[0]


def sink(lead, flights):
    """A kitchen sink that stays: the sentence that its brief begins with, and the flights that it lacks, {team: [(role, aircraft)]}."""
    return dict(front='', lead=lead, title=None, flights=flights)


def second(sink_name, year, title, header, lead, flights, world=None, add=None, put=None, weather=None):
    """A second scenario: the sink that holds its members, the file whose year it takes (`@` for one of the moved), the title and the
    comment that head it, the sentence that its brief begins with, the flights to add {team: [(role, aircraft)]}, what it changes of
    the year's worldspawn, the aircraft to add to its fields {targetname: [aircraft]}, and the fields to set outright {targetname: text}."""
    return dict(sink=sink_name, year=year, title=title, header=header, lead=lead, flights=flights, world=world or {},
                fields=add or {}, set=put or {}, weather=weather)


#: The kitchen sinks that stay, by '<map>/<scenario>': the sentence that each brief begins with, and the flights that each lacks.
SINKS = {
    'argonne/multiplayer-autumn-1918': sink(
        'Autumn 1918 in the Argonne: the Americans have come, and the Meuse and the Aire valley are theirs to cross.',
        {1: [('recon', 'breguet-14')], 2: [('recon', 'rumpler-c4')]}),
    'cappy/multiplayer-winter-1917': sink(
        'Winter 1917 on the Somme: the Germans are going back to the Hindenburg Line, and the short days are flown low.',
        {1: [('bomber', 'caudron-g4'), ('recon', 'sopwith-strutter')], 2: [('bomber', 'aeg-g4')]}),
    'flanders/multiplayer-spring-1918': sink(
        'Spring 1918 over the Ypres salient: the German offensive is on, and every squadron is in the air.',
        {1: [('recon', 'breguet-14')], 2: [('recon', 'rumpler-c4')]}),
    'grappa/multiplayer-autumn-1918': sink(
        'Autumn 1918 on Monte Grappa and the Piave: the last offensive, with the Capronis out by day.',
        {2: [('bomber', 'gotha-g5')]}),
    'st-mihiel/multiplayer-autumn-1918': sink(
        'September 1918 over the St-Mihiel salient: the Americans attack under low cloud and rain.',
        {1: [('recon', 'breguet-14')]}),
    'verdun/multiplayer-summer-1918': sink(
        'Summer 1918 over Verdun: the D.VII against the SPAD, and the Breguets and the Gothas at their work.',
        {1: [('recon', 'breguet-14')], 2: [('recon', 'rumpler-c4')]}),
    'vosges/multiplayer-summer-1918': sink(
        'Summer 1918 over the Vosges and the Sundgau: a quiet front, and the war in the air goes on over it.',
        {1: [('recon', 'breguet-14')], 2: [('recon', 'rumpler-c4')]}),
}

VERDUN_1916 = """// Verdun, winter 1916: a scenario on verdun.
//
// On the 21st of February 1916 the Germans opened their offensive at Verdun, and for a few weeks the air over it was theirs. The
// Fokker Eindecker, which had held the front since the summer of 1915, flew in the Fliegerabteilungen's screens; the French had
// only what they had brought, and the first of the Nieuport 11s, the Bebe, was only beginning to reach the escadrilles. The
// British fighters here are from the Somme, where the Airco DH.2 and the Bristol Scout C were answering the Eindecker: this is the tail of
// what the Entente called the Fokker Scourge, and a match of it is fairest when the Entente's Nieuports are few.
//
// A winter morning, overcast, with the snow on the ground and the wind from the south.
//
// - The Entente: the Nieuport 11, the Airco DH.2 and the Bristol Scout C; and the Caudron G.3 and G.4.
// - The Central Powers: the Fokker E.III; the Albatros C.III, which bombs; and the Albatros B.II.
//
// Mission, War on the Western Front: the kite balloons, two to a team; the combat air patrols over the lines, each held for a
// minute by the team with more aircraft in it; the aerodromes, which a team bombs; the bombers and the reconnaissance planes that each
// team sends over, which it escorts home and the enemy shoots down; the batteries, each gun of which is shelled from the air; and
// the supply lines, the {supply}. They all count, 100 points ends the match.
//
// The map is not the real Verdun: its front, which was drawn by hand, runs north and south east of the city, the French to its
// west and the Germans to its east. The fields are named for those that flew there. The forward fields keep the fighters, and the
// rear fields the two-seaters. The overlay's format is described in the aces game's README, under Scenarios.
"""

CAPPY_1916 = """// Cappy, summer 1916: a scenario on cappy.
//
// On the 1st of July 1916 the British and the French attacked on the Somme, after a week's bombardment, and the Royal Flying Corps, which
// had gained the air over the front that spring, held it through the summer with the Airco DH.2, the B.E.12 and the French Nieuports.
// The Germans answered with the Fokker Eindecker and, from the summer, the Halberstadt, in the screens that Boelcke was to make into
// the Jagdstaffeln that autumn, and their Albatros two-seaters flew over the lines to see the ground that the attack had won.
//
// A summer afternoon, hot and hazy, the wind from the west, the crops standing.
//
// - The Entente: the Airco DH.2, the R.A.F. B.E.12 and the Nieuport 11; the Sopwith 1 1/2 Strutter; and the Caudron G.4.
// - The Central Powers: the Fokker E.III and the Halberstadt D.III; the Albatros C.III, which bombs; and the Albatros B.II.
//
// Mission, War on the Western Front: the kite balloons, two to a team; the combat air patrols over the lines, each held for a
// minute by the team with more aircraft in it; the aerodromes, which a team bombs; the bombers and the reconnaissance planes that each
// team sends over, which it escorts home and the enemy shoots down; the batteries, each gun of which is shelled from the air; the
// supply lines, the {supply}. They all count, 100 points ends the match.
//
// The front is painted once, as of the winter of 1917: this is the Somme, with its guns and its nests as of the summer of 1916. The overlay's
// format is described in the aces game's README, under Scenarios.
"""


def plain(year, month, place, who, extra=''):
    return ('// %s, %s %d: a scenario on %s.\n//\n%s// Mission, War on the Western Front: the kite balloons, the combat air patrols, the aerodromes, the bombers and the\n'
            '// reconnaissance planes that each team sends over, the batteries and the supply lines. They all count, %d points ends the match.\n'
            '// The overlay\'s format is described in the aces game\'s README, under Scenarios.\n') % (place, month, year, place.lower(), extra, LIMIT)


#: The second of each map, by '<map>/<scenario>'.
SCENARIOS_TABLE = {
    'verdun/multiplayer-winter-1916': second(
        'multiplayer-summer-1918', '@multiplayer-winter-1917', 'War on the Western Front: Winter 1916', VERDUN_1916,
        'February 1916 over Verdun: the Fokker Scourge at its end, with the first Nieuports come to meet the Eindeckers.',
        {1: [('bomber', 'caudron-g4'), ('recon', 'caudron-g3')], 2: [('bomber', 'albatros-c3'), ('recon', 'albatros-b2')]},
        world={'time': '10:00', 'cloud_seed': '1916', 'aces': 'Guynemer Nungesser Boelcke Immelmann', 'airmen': 'airmen-france airmen-germany'},
        put={'air_west': 'airco-dh2 bristol-scout', 'air_east': 'fokker-e3',
             'f1': 'nieuport-11 airco-dh2', 'f2': 'airco-dh2 bristol-scout', 'f3': 'caudron-g4 caudron-g3 bristol-scout',
             'f4': 'caudron-g4 caudron-g3 airco-dh2',
             'g1': 'fokker-e3', 'g2': 'fokker-e3', 'g3': 'albatros-c3 fokker-e3', 'g4': 'albatros-c3 albatros-b2 fokker-e3'}),
    'cappy/multiplayer-summer-1916': second(
        'multiplayer-winter-1917', 'multiplayer-winter-1917', 'War on the Western Front: Summer 1916', CAPPY_1916,
        'Summer 1916 on the Somme: the DH.2 and the B.E.12 hold the air over the attack, and the Eindecker and the Halberstadt contest it.',
        {1: [('bomber', 'caudron-g4'), ('recon', 'sopwith-strutter')], 2: [('bomber', 'albatros-c3'), ('recon', 'albatros-b2')]},
        world={'time': '15:30', 'cloud_seed': '1916', 'aces': 'Ball McCudden Boelcke Immelmann', 'airmen': 'airmen-britain airmen-france airmen-germany'},
        put={'bertangles': 'airco-dh2 raf-be12 nieuport-11 caudron-g4 sopwith-strutter', 'air_chuignes': 'airco-dh2 raf-be12 nieuport-11',
             'allonville': 'airco-dh2 nieuport-11', 'vert_galant': 'raf-be12 caudron-g4 sopwith-strutter airco-dh2',
             'villers_bretonneux': 'nieuport-11 airco-dh2',
             'cappy': 'fokker-e3 halberstadt-d3 albatros-c3 albatros-b2', 'air_dompierre': 'fokker-e3 halberstadt-d3',
             'bernes': 'fokker-e3 halberstadt-d3', 'peronne': 'albatros-c3 albatros-b2 fokker-e3',
             'cartigny': 'fokker-e3 halberstadt-d3 albatros-b2'}, weather='@multiplayer-summer-1915'),
    'argonne/multiplayer-autumn-1916': second(
        'multiplayer-autumn-1918', 'multiplayer-autumn-1916', 'War on the Western Front: Autumn 1916',
        plain(1916, 'autumn', 'Argonne', '', '// In September 1916 Jasta 2 received the first Albatros D.I, and the German fighters flew in Jagdstaffeln for the first time; the\n// French answered with the Nieuport 17 and the SPAD S.VII. Here the Argonne and the Aire valley are as they were.\n//\n'),
        'Autumn 1916 in the Argonne: the Albatros D.I has come to the Jagdstaffeln, and the Nieuport 17 and the SPAD S.VII meet it.',
        {1: [('bomber', 'caudron-g4'), ('recon', 'sopwith-strutter')], 2: [('bomber', 'albatros-c3'), ('recon', 'albatros-b2')]}),
    'flanders/multiplayer-summer-1917': second(
        'multiplayer-spring-1918', 'multiplayer-summer-1917', 'War on the Western Front: Summer 1917',
        plain(1917, 'summer', 'Flanders', '', '// Summer 1917 was the summer of the Third Battle of Ypres: the Sopwith Camel and the S.E.5a against the Albatros D.V and the\n// Pfalz, over a salient that the guns had been shelling for weeks.\n//\n'),
        'Summer 1917 over Ypres: the guns before the Third Battle, the Camel and the S.E.5a against the Albatros and the Pfalz.',
        {1: [('bomber', 'breguet-14'), ('recon', 'sopwith-strutter')], 2: [('bomber', 'aeg-g4'), ('recon', 'rumpler-c4')]},
        add={'f3': ['breguet-14']}),
    'grappa/multiplayer-winter-1918': second(
        'multiplayer-autumn-1918', 'multiplayer-winter-1918', 'War on the Italian Front: Winter 1918',
        plain(1918, 'winter', 'Grappa', '', '// After Caporetto the Italians held the line of the Piave and Monte Grappa, and the Germans and the Austro-Hungarians, who had\n// broken them, came to the foot of the mountain; the first winter on it was flown by what each team could bring, and the\n// Capronis, a dozen squadriglie of them, bombed by day.\n//\n'),
        'Winter 1918 on the Piave: after Caporetto the line holds at Monte Grappa, and the Capronis bomb by day.',
        {1: [('bomber', 'caproni-ca3'), ('recon', 'ansaldo-sva5')], 2: [('bomber', 'aeg-g4'), ('recon', 'rumpler-c4')]},
        put={'air_1': 'sopwith-camel raf-se5a spad-s13', 'air_2': 'albatros-d5 albatros-d3 pfalz-d3',
             'f1': 'spad-s13 raf-se5a', 'f2': 'caproni-ca3 spad-s13 sopwith-camel', 'f3': 'sopwith-camel sopwith-dolphin ansaldo-sva5',
             'f4': 'sopwith-dolphin raf-se5a spad-s13',
             'g1': 'albatros-d5 albatros-d3', 'g2': 'rumpler-c4 aeg-g4 albatros-d5', 'g3': 'pfalz-d3 albatros-d3',
             'g4': 'fokker-dr1 albatros-d5 gotha-g5'}),
    'st-mihiel/multiplayer-summer-1917': second(
        'multiplayer-autumn-1918', 'multiplayer-summer-1917', 'War on the Western Front: Summer 1917',
        plain(1917, 'summer', 'St-Mihiel', '', '// The St-Mihiel salient was a quiet front in the summer of 1917: the SPADs and the Nieuports flew over it against the Albatros D.V,\n// and the Breguets and the AEGs went out when there was something to bomb.\n//\n'),
        'Summer 1917 over the St-Mihiel salient: a quiet front, and the SPAD and the Nieuport against the Albatros and the Pfalz.',
        {1: [('bomber', 'breguet-14'), ('recon', 'sopwith-strutter')], 2: [('bomber', 'aeg-g4'), ('recon', 'rumpler-c4')]},
        add={'f4': ['breguet-14']}),
    'vosges/multiplayer-autumn-1917': second(
        'multiplayer-summer-1918', 'multiplayer-autumn-1917', 'War on the Western Front: Autumn 1917',
        plain(1917, 'autumn', 'Vosges', '', '// In the autumn of 1917 the Gotha G.V came to the Germans, and the Vosges, the Hartmannswillerkopf and the Sundgau were flown by the\n// French SPAD S.XIII, the Breguet 14, and the Albatros and the Pfalz of the Germans.\n//\n'),
        'Autumn 1917 over the Vosges: the SPAD S.XIII and the Breguet, and the first Gothas of the Germans.',
        {1: [('bomber', 'breguet-14'), ('recon', 'sopwith-strutter')], 2: [('bomber', 'gotha-g5'), ('recon', 'rumpler-c4')]},
        add={'g4': ['gotha-g5']}),
}


# ------------------------------------------------------------------------------------------------------ the text of a file

BLOCK = re.compile(r'^\{\n.*?^\}\n?', re.S | re.M)
PAIR = re.compile(r'\t"([^"]+)" "([^"]*)"\n')


def read(path):
    with open(path) as f:
        return f.read()


def keys(raw):
    return dict(PAIR.findall(raw))


def emit(pairs):
    return '{\n' + ''.join('\t"%s" "%s"\n' % item for item in pairs.items()) + '}\n'


def with_key(raw, key, value):
    """The block with `key` set, in place if it has it and else last."""
    pair = '\t"%s" "%s"\n' % (key, value)
    if re.search(r'\t"%s" "[^"]*"\n' % re.escape(key), raw):
        return re.sub(r'\t"%s" "[^"]*"\n' % re.escape(key), lambda m: pair, raw, count=1)
    return raw[:raw.rindex('}')] + pair + '}\n'


def without_key(raw, key):
    return re.sub(r'\t"%s" "[^"]*"\n' % re.escape(key), '', raw)


def entities(text):
    """Every top-level block of the text, as (start, end, classname, keys)."""
    return [(m.start(), m.end(), keys(m.group(0)).get('classname', ''), keys(m.group(0))) for m in BLOCK.finditer(text)]


def drop(text, classes):
    """The text without the blocks of the classes, and the comment lines that head each of them."""
    out, last = [], 0
    for start, end, cls, _ in entities(text):
        if cls in classes:
            head = start
            while True:
                line = text.rfind('\n', 0, head - 1) + 1
                if head > last and text[line:head].startswith('//') and line >= last:
                    head = line
                else:
                    break
            out.append(text[last:head])
            last = end
    out.append(text[last:])
    return ''.join(out)


def region(text, begin, end):
    """The text from the line that begins with `begin` to the line that begins with `end`, or the end of the file."""
    i = text.index(begin)
    j = text.find(end, i)
    return i, (j if j != -1 else len(text))


# --------------------------------------------------------------------------------------------------------------- pieces

def objectives_text():
    return ''.join(emit(dict(classname='func_objective', name=name, points=points, count=count)) + '\n'
                   for name, points, count in OBJECTIVES)


def point(x, y, z):
    return '%d %d %d' % (x, y, z)


def route(prefix, team, aircraft, origin, foe, spot):
    """The waypoints of a flight from `origin` over the front to `foe`, as (text, first targetname): a bomber bombs `foe`, and a
    reconnaissance plane spots on its way there and turns for home."""
    front = ((origin[0] + foe[0]) / 2, (origin[1] + foe[1]) / 2)
    if spot:
        at = (origin[0] + (foe[0] - origin[0]) * .7, origin[1] + (foe[1] - origin[1]) * .7)
        return (emit(dict(classname='info_waypoint', targetname=prefix + '_spot', origin=point(at[0], at[1], 1500), spawnflags=2,
                          wait=60, points=5)) + '\n', prefix + '_spot')
    text = emit(dict(classname='info_waypoint', targetname=prefix + '_front', target=prefix + '_bomb',
                     origin=point(front[0], front[1], 1800), spawnflags=2))
    text += '\n' + emit(dict(classname='info_waypoint', targetname=prefix + '_bomb', origin=point(foe[0], foe[1], 1500),
                             spawnflags=1, radius=300)) + '\n'
    return text, prefix + '_front'


def fields(text):
    """The grounds of the scenario that keep aircraft: (targetname, name, team, (x, y), [aircraft])."""
    out = []
    for _, _, cls, k in entities(text):
        m = re.fullmatch(r'func_aerodrome_team([12])', cls)
        if m and 'mins' in k and k.get('aircraft', '').strip():
            x, y, _ = (float(v) for v in k['origin'].split())
            out.append((k.get('targetname', ''), k.get('name', ''), int(m.group(1)), (x, y), k['aircraft'].split()))
    return out


def flight_text(text, team, role, aircraft, index):
    """A flight for `team` of the aircraft's role, from the ground that keeps the aircraft, as its text."""
    mine = [f for f in fields(text) if f[2] == team and aircraft in f[4]]
    foes = [f for f in fields(text) if f[2] != team]
    assert mine and foes, (team, aircraft)
    origin = mine[0]
    foes.sort(key=lambda f: math.hypot(f[3][0] - origin[3][0], f[3][1] - origin[3][1]))
    foe = foes[len(foes) // 2]
    prefix = 't%d_%s_%d' % (team, aircraft.replace('-', '_'), index)
    way, first = route(prefix, team, aircraft, origin[3], foe[3], role == 'recon')
    name = 'the %s %s' % (NAMES.get(aircraft, aircraft), 'sortie' if role == 'recon' else 'raid')
    delay = (150 if team == 1 else 180) + 30 * index + (0 if role == 'bomber' else -60)
    flight = emit(dict(classname='info_flight', name=name, aerodrome=origin[1], target=first, aircraft=aircraft,
                       count=2 if role == 'bomber' else 1, delay=delay, respawn=300, objective='Bomber Escort'))
    return way + flight + '\n'


def flights_of(text):
    """The flights of the text: (team, role, aircraft) of each, by the team that the ground it leaves from belongs to."""
    team_of = {f[1]: f[2] for f in fields(text)}
    out = []
    for _, _, cls, k in entities(text):
        if cls == 'info_flight':
            for ac in k.get('aircraft', '').split():
                role = 'bomber' if ac in BOMBERS else 'recon' if ac in RECON else ''
                if role and k.get('aerodrome') in team_of:
                    out.append((team_of[k['aerodrome']], role, ac))
    return out


def key_flights(text):
    """Every flight of the text counts toward the Bomber Escort."""
    def one(m):
        return with_key(m.group(0), 'objective', 'Bomber Escort') if 'info_flight' in m.group(0) else m.group(0)
    return BLOCK.sub(one, text)


def key_guns(text):
    """Every artillery piece of the text counts toward the Battery Raid."""
    def one(m):
        return with_key(m.group(0), 'objective', 'Battery Raid') if re.search(r'"func_artillery_team\d"', m.group(0)) else m.group(0)
    return BLOCK.sub(one, text)


def key_fields(text):
    """Every ground that keeps aircraft counts toward the Aerodrome Raid."""
    def one(m):
        k = keys(m.group(0))
        if re.fullmatch(r'func_aerodrome_team[12]', k.get('classname', '')) and 'mins' in k and k.get('aircraft', '').strip():
            return with_key(m.group(0), 'objective', 'Aerodrome Raid')
        return m.group(0)
    return BLOCK.sub(one, text)


# -------------------------------------------------------------------------------------------------- the whole of a match

def build(base, year, spec, sink):
    """The text of a match: the sink's members in the year's weather, with the year's aircraft and trees and the new objectives."""
    text = base
    if GEN_BEGIN in text:
        a, b = text.index(GEN_BEGIN), text.index(GEN_END) + len(GEN_END)
        text = text[:a] + text[b:].lstrip('\n')
    ws = next(b for b in BLOCK.findall(text) if '"worldspawn"' in b)
    old = keys(ws)
    new = dict(classname='worldspawn', message=spec['title'], objective_limit=LIMIT)
    new['brief'] = BRIEF % (spec['lead'], supply(spec['front']), ENDING)
    weather = spec.get('weather')
    given = keys(next(b for b in BLOCK.findall(weather if weather else year) if '"worldspawn"' in b))
    given.update(spec['world'])
    for k, v in old.items():
        if k not in new and k not in YEAR_KEYS:
            new[k] = v
    for k in YEAR_KEYS:
        if k in given:
            new[k] = given[k]
    assert len(new['brief'].encode()) <= 900, (spec['title'], len(new['brief'].encode()))
    text = text.replace(ws, emit(new), 1)

    # the objectives, once, right after the worldspawn
    text = drop(text, {'func_objective'})
    i = text.index(emit(new)) + len(emit(new))
    text = text[:i] + '\n' + objectives_text() + text[i:].lstrip('\n')

    if year is not base:
        # the year's fields: each field's aircraft, and the year's sun, landmarks, trees and grass
        a, b = region(text, '// Imported from the parts', '// The machine guns along the front')
        ya, yb = region(year, '// Imported from the parts', '// The machine guns along the front')
        text = text[:a] + year[ya:yb] + text[b:]

        ykeep = {k.get('targetname'): k.get('aircraft', '') for _, _, cls, k in entities(year)
                 if cls.startswith('func_aerodrome_team')}
        for extra in (spec['fields'],):
            for target, more in extra.items():
                have = ykeep.get(target, '').split()
                ykeep[target] = ' '.join(have + [a for a in more if a not in have])
        ykeep.update({t: ' '.join(v) if isinstance(v, (list, tuple)) else v for t, v in spec.get('set', {}).items()})

        def field(m):
            k = keys(m.group(0))
            if re.fullmatch(r'func_aerodrome_team[12]', k.get('classname', '')):
                want = ykeep.get(k.get('targetname'), '').strip()
                raw = without_key(m.group(0), 'objective')
                return with_key(raw, 'aircraft', want) if want else without_key(raw, 'aircraft')
            return m.group(0)
        text = BLOCK.sub(field, text)


    # a flight is of the year, so the sink's own flights are written again for a second, and kept for the sink
    if year is not base:
        text = drop(text, {'info_flight', 'info_waypoint'})
    text = key_flights(text)
    text = key_fields(text)

    # the guns: the map's, where the scenario has none
    if '"func_artillery_team' not in text:
        guns = read(os.path.join(SCENARIOS, spec['front'], '_guns.ent'))
        text = text.rstrip('\n') + '\n\n// The artillery, the anti-aircraft guns and the machine-gun nests of the map, from its part _guns.\n\n' + \
            guns[guns.index('{'):]
    text = key_guns(text)

    # each team flies a bomber and a reconnaissance plane, of its year
    have = flights_of(text)
    extra = ''
    for team in (1, 2):
        for role, aircraft in spec['flights'].get(team, []):
            if (team, role) not in [(t, r) for t, r, _ in have]:
                extra += flight_text(text, team, role, aircraft, len(have))
                have.append((team, role, aircraft))
    if extra:
        marker = '// Imported from the parts'
        text = text.replace(marker, GEN_BEGIN + '\n' + extra + GEN_END + '\n' + marker, 1)

    # the year's region must not have taken a field, or given one, that the sink's has
    def grounds(s):
        return sorted(k.get('targetname', '') for _, _, c, k in entities(s) if c.startswith('func_aerodrome_team'))
    assert grounds(text) == grounds(base), (spec['title'], grounds(text), grounds(base))
    return text


MISSION = """// Mission, %s: the kite balloons, two to a team; the combat air patrols over the lines, each held for a minute by the
// team with more aircraft in it; the aerodromes, which a team bombs; the bombers and the reconnaissance planes that each team
// sends over, which it escorts home and the enemy shoots down; the batteries, each gun of which is shelled from the air; and
// the supply lines, the %s. They all count, %d points ends the match.
//
"""


def header(text, spec):
    """The comment that heads the scenario: its own, for a second, and the sink's with its mission paragraph written again."""
    if spec.get('header'):
        return spec['header'].replace('{supply}', supply(spec['front'])).rstrip('\n') + '\n\n'
    head = text[:text.index('{')].rstrip('\n') + '\n\n'
    front = 'the Italian Front' if 'Italian' in head else 'the Western Front'
    para = MISSION % ('War on ' + front, supply(spec['front']), LIMIT)
    new, n = re.subn(r'(?ms)^// Mission, War on the (?:Western|Italian) Front.*?^//\n', lambda m: para, head, count=1)
    if not n:
        new, n = re.subn(r'(?ms)^// Mission objectives that would suit.*?^//\n', lambda m: para, head, count=1)
    assert n, 'no mission paragraph'
    return new


def write(path, text, head):
    i = text.index('{')
    with open(path, 'w') as f:
        f.write(head + text[i:])


def run(names):
    for front, table in (('sinks', SINKS), ('seconds', SCENARIOS_TABLE)):
        for name, spec in table.items():
            if names and name not in names:
                continue
            path = os.path.join(SCENARIOS, name + '.ent')
            if front == 'sinks':
                text = read(path)
                spec['front'] = name.split('/')[0]
                spec['title'] = re.search(r'"message" "([^"]*)"', text).group(1)
                spec.setdefault('world', {})
                spec.setdefault('fields', {})
                write(path, build(text, text, spec, True), header(text, spec))
                continue
            m = name.split('/')[0]
            sink = read(os.path.join(SCENARIOS, m, spec['sink'] + '.ent'))
            year = read(os.path.join(MOVED if spec['year'].startswith('@') else SCENARIOS, m, spec['year'].lstrip('@') + '.ent'))
            if spec.get('weather'):
                spec = dict(spec, weather=read(os.path.join(MOVED if spec['weather'].startswith('@') else SCENARIOS, m, spec['weather'].lstrip('@') + '.ent')))
            spec['front'] = m
            write(path, build(sink, year, spec, False), header(sink, spec))
            print('wrote', path)


if __name__ == '__main__':
    run(set(sys.argv[1:]))
