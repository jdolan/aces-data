#!/usr/bin/env python3
"""
Parks aircraft at each field of each scenario: a misc_aircraft in front of each of its hangars, of an aircraft that
the field keeps, so that a field is easier to spot from afar, and its bombs have something to find.

A scenario's field is a func_aerodrome with a box, `mins` and `maxs`, and an `aircraft` list; an air start, which has
no box, an idle field, which keeps none, and a field that keeps only airships, are left alone. The game sets each
parked aircraft down on the ground beneath its origin, so its origin is the field's height, and no more.

Each field has a row of hangars at the back of it, and a row of spawn points in front of them, each in the heading
that its spawns face: they are the same distance from the field's middle on every field of a map, and their rows run
across the heading. An aircraft stands in front of each hangar, between the hangars' doors and the spawn points, its
nose to the field, a few degrees to one side or the other as parked aircraft stand, clear of both. A field's large
hangar is for the largest aircraft that it keeps. The rest stand in the order that the field lists them, from where its
name and its scenario's name begin, so that two fields of a scenario do not park the same four.

Each scenario's file is given a section of its own, at its end, between two marker lines; the next run replaces it. A
scenario's parts, its sortie and its template are left alone, as they have no aircraft of their own to park. Run it
again whenever a field's `aircraft` list or hangars change: check_g_aces's scenario test fails on a parked aircraft that
its field no longer keeps.

Usage: python3 -I scripts/aces/place_parked_aircraft.py [SCENARIOS]
SCENARIOS is this checkout's target/aces/scenarios unless given.
"""
import glob, json, math, os, re, sys, zlib

HERE = os.path.dirname(os.path.abspath(__file__))
DATA = os.path.dirname(os.path.dirname(HERE))
AIRCRAFT = os.path.join(DATA, 'target', 'aces', 'models', 'aircraft')

BEGIN = '// Parked aircraft, placed by scripts/aces/place_parked_aircraft.py: do not edit between these lines.'
END = '// End of the parked aircraft.'

BLOCK = re.compile(r'\{\n[^{}]*?\n\}\n', re.S)

# how far, in metres, an aircraft's nose stands behind the field's spawn points, and its tail in front of the hangars' doors
NOSE = 12.0
TAIL = 3.0

# the most, in degrees, that a parked aircraft's heading is turned from the field's
TURN = 14.0

# a field's hangars, as hangar.py makes them: the depth of each size, along its doors
DEPTH = {'S': 30.0, 'M': 30.0, 'L': 45.0}


def keys(block):
    return dict(re.findall(r'(?m)^\t"([^"]+)" "([^"]*)"$', block))


def vec(s):
    return [float(v) for v in s.split()]


def number(x):
    return ('%.2f' % x).rstrip('0').rstrip('.')


def strip_comments(text):
    """A // comment is dropped where it is not in a string."""
    out, quoted, i = [], False, 0
    while i < len(text):
        if text[i] == '"':
            quoted = not quoted
        if not quoted and text.startswith('//', i):
            i = text.find('\n', i)
            if i < 0:
                break
            continue
        out.append(text[i])
        i += 1
    return ''.join(out)


def aircraft_table():
    """Each aircraft's name, and how long and wide it is, and whether it is an airship, from its aircraft.json."""
    table = {}
    for name in sorted(os.listdir(AIRCRAFT)):
        path = os.path.join(AIRCRAFT, name, 'aircraft.json')
        if not os.path.exists(path):
            continue
        with open(path, encoding='utf-8') as f:
            text = re.sub(r',(\s*[}\]])', r'\1', strip_comments(f.read()))
        a = json.loads(text)
        boxes = a['hitBoxes']
        xs = [x for b in boxes for x in (b['mins'][0], b['maxs'][0])]
        ys = [y for b in boxes for y in (b['mins'][1], b['maxs'][1])]
        table[name] = {
            'airship': 'gasVolume' in a,
            'length': max(xs) - min(xs),
            'span': max(ys) - min(ys),
            'nose': max(xs),
            'tail': -min(xs),
        }
    return table


def frame(origin, heading, point):
    """A point's distance ahead of origin along the heading, and to its left."""
    a = math.radians(heading)
    dx, dy = point[0] - origin[0], point[1] - origin[1]
    return dx * math.cos(a) + dy * math.sin(a), -dx * math.sin(a) + dy * math.cos(a)


def world(origin, heading, ahead, left):
    a = math.radians(heading)
    return (origin[0] + ahead * math.cos(a) - left * math.sin(a), origin[1] + ahead * math.sin(a) + left * math.cos(a))


def hash_of(*parts):
    return zlib.crc32('/'.join(parts).encode('utf-8'))


def heading_of(spawn):
    """The way a spawn point faces, in degrees."""
    if 'angles' in spawn:
        return vec(spawn['angles'])[1]
    return float(spawn.get('angle', 0))


def fields_of(blocks):
    """The scenario's fields that keep aircraft, each with its spawns and its hangars, in the order of the file."""
    entities = [(b, keys(b)) for b in blocks]
    fields = []
    for _, d in entities:
        if not d.get('classname', '').startswith('func_aerodrome') or 'mins' not in d or 'maxs' not in d:
            continue
        if not d.get('aircraft', '').split() or 'origin' not in d:
            continue
        origin = vec(d['origin'])
        spawns = [s for _, s in entities if s.get('classname') == 'info_aircraft_spawn' and s.get('target') == d.get('targetname')]
        if not spawns:
            continue
        # its hangars stand across the back of it: behind its spawn points, and within its width
        heading = heading_of(spawns[0])
        back = sum(frame(origin, heading, vec(s['origin']))[0] for s in spawns) / len(spawns)
        hangars = []
        for _, h in entities:
            if h.get('classname') == 'misc_hangar':
                ahead, left = frame(origin, heading, vec(h['origin']))
                if back - 120 < ahead < back and abs(left) < 150:
                    hangars.append(h)
        fields.append((d, origin, spawns, hangars))
    return fields


def size_of(hangar):
    model = hangar.get('model', '')
    return 'L' if model.endswith('hangar-large.obj') else 'M' if model.endswith('hangar-medium.obj') else 'S'


def park(scenario, field, table):
    """The misc_aircraft blocks that stand at the field."""
    d, origin, spawns, hangars = field
    kept = [a for a in d['aircraft'].split() if a in table and not table[a]['airship']]
    if not kept:
        return []

    heading = heading_of(spawns[0])
    team = d['classname'][len('func_aerodrome'):]

    # the spawn points' distance behind the field's middle, which they are all the same
    spawn_ahead = sum(frame(origin, heading, vec(s['origin']))[0] for s in spawns) / len(spawns)

    # a place for each hangar, in front of its doors, in the order of the row
    slots = []
    for h in hangars:
        ahead, left = frame(origin, heading, vec(h['origin']))
        size = size_of(h)
        slots.append({'left': left, 'front': ahead + DEPTH[size] / 2, 'size': size})
    if not slots:
        slots = [{'left': l, 'front': spawn_ahead - 55 + 15, 'size': 'S'} for l in (-105.0, -35.0, 35.0, 105.0)]
    slots.sort(key=lambda s: s['left'])

    seed = hash_of(scenario, d.get('name', ''))
    rest = [a for a in kept]
    by_size = sorted(kept, key=lambda a: (table[a]['span'], a), reverse=True)

    out = []
    for i, slot in enumerate(slots):
        if slot['size'] == 'L':
            name = by_size[0]
        else:
            name = rest[(seed + i) % len(rest)]
        a = table[name]

        # nose behind the spawn points, tail ahead of the doors; the nose, if the doors leave no room, as it may
        ahead = spawn_ahead - NOSE - a['nose']
        ahead = max(ahead, slot['front'] + TAIL + a['tail'])

        x, y = world(origin, heading, ahead, slot['left'])
        turn = ((hash_of(scenario, d.get('name', ''), str(i)) % 2001) / 1000.0 - 1.0) * TURN

        out.append('{\n\t"classname" "misc_aircraft%s"\n\t"origin" "%s %s %s"\n\t"angle" "%s"\n\t"aircraft" "%s"\n}\n' % (
            team, number(x), number(y), number(origin[2]), number((heading + turn) % 360.0), name))
    return out


def clean(text):
    """The file with its parked aircraft taken out."""
    start = text.find(BEGIN)
    if start < 0:
        return text
    stop = text.index(END, start) + len(END)
    # the blank line that the section began after, and the newline that ended it
    head = text[:start].rstrip('\n')
    tail = text[stop:].lstrip('\n')
    return head + '\n' + ('\n' + tail if tail else '')


def place(path, table):
    """Parks aircraft in the scenario's file; returns how many it parked."""
    scenario = os.path.splitext(os.path.basename(path))[0]
    with open(path, encoding='utf-8', newline='') as f:
        text = clean(f.read())

    blocks = BLOCK.findall(text)
    sections = []
    for field in fields_of(blocks):
        parked = park(scenario, field, table)
        if parked:
            sections.append('// %s\n%s' % (field[0].get('name', ''), '\n'.join(parked)))

    if sections:
        text = text.rstrip('\n') + '\n\n' + BEGIN + '\n\n' + '\n'.join(sections) + '\n' + END + '\n'
    with open(path, 'w', encoding='utf-8', newline='') as f:
        f.write(text)
    return sum(s.count('misc_aircraft') for s in sections)


def main():
    root = sys.argv[1] if len(sys.argv) > 1 else os.path.join(DATA, 'target', 'aces', 'scenarios')
    table = aircraft_table()
    total = 0
    for path in sorted(glob.glob(os.path.join(root, '*', '*.ent'))):
        name = os.path.basename(path)
        if name.startswith('_') or name.startswith('sortie'):
            continue
        n = place(path, table)
        total += n
        print('%s/%s: %d parked' % (os.path.basename(os.path.dirname(path)), name, n))
    print('%d parked in all' % total)


if __name__ == '__main__':
    main()
