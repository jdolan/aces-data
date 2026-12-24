#!/usr/bin/env python3
"""
Gives each aerodrome's hangars their sizes (hangar.py makes them), in every file of a map's scenarios
that stands them, its parts and its sortie among them, so that a field looks the same in every season.

Each field has a row of four. PLAN says each hangar's size, S, M or L, along the row, from the end that
a pilot at its doors, facing out, has on their right; and for the field's large one, at an end of its
row, how far back it stands from where the plan of its field put it. Each map has a large hangar at one
field or more of each team, where its bombers or two-seaters fly from. A large hangar is wider and
deeper than the others, so it is set back off the line of the field's spawns, by as much as leaves them
as clear as the smaller hangars did, or 10 m. It takes the first end of the row, but at Colmar the last:
a ditch between two fields runs under the first.

A size is its hangar's `model` and its box, `mins` and `maxs`; S is misc_hangar's own, and takes no key.
The files are rewritten in place, only these keys and a large hangar's `origin`, and a file whose hangars
are sized already is left as it is.

Usage: python3 -I scripts/aces/place_hangars.py [SCENARIOS]
SCENARIOS is this checkout's target/aces/scenarios unless given.
"""
import glob, math, os, re, sys

HERE = os.path.dirname(os.path.abspath(__file__))
DATA = os.path.dirname(os.path.dirname(HERE))
MODELS = 'models/mapobjects/buildings/hangar/'
SIZES = {
    'M': ('hangar-medium.obj', '-14.97 -11.36 0', '14.97 11.36 10.8'),
    'L': ('hangar-large.obj', '-22.5 -26 0', '22.5 26 12.8'),
}
PLAN = {
    'argonne': {'f1': 'SMSS', 'f2': 'MSSM', 'f3': ('LSMS', 20.0), 'f4': 'SSMS',
                'g1': 'MSMS', 'g2': 'SMMS', 'g3': 'SSSM', 'g4': ('LMSS', 11.0)},
    'cappy': {'bertangles': 'MSSM', 'allonville': 'SSMS', 'vert_galant': ('LSMS', 6.5), 'villers_bretonneux': 'SMMS',
              'cappy': ('LMSS', 6.5), 'bernes': 'SMSS', 'peronne': 'MSMS', 'cartigny': ('LSSM', 6.5)},
    'flanders': {'f1': 'SMSS', 'f2': 'MSSM', 'f3': ('LSMS', 15.5), 'f4': 'SSMS',
                 'g1': 'MSMS', 'g2': 'SMMS', 'g3': 'SSSM', 'g4': ('LMSS', 18.0)},
    'grappa': {'f1': ('LMSS', 12.0), 'f2': 'MSSM', 'f3': 'SMSS', 'f4': 'SSMS',
               'g1': ('LSMS', 12.0), 'g2': 'SMMS', 'g3': 'SSSM', 'g4': 'MSMS'},
    'london': {'f1': 'SMSS', 'f2': 'MSSM', 'f3': ('LSMS', 12.0), 'f4': 'SSMS'},
    'st-mihiel': {'f1': 'SMSS', 'f2': 'MSSM', 'f3': 'SSMS', 'f4': ('LSMS', 20.0),
                  'g1': 'MSMS', 'g2': 'SMMS', 'g3': 'SSSM', 'g4': ('LMSS', 20.0)},
    'verdun': {'f1': 'SSMS', 'f2': 'MSMS', 'f3': 'SMSS', 'f4': ('LSMS', 14.0),
               'g1': 'MSSM', 'g2': 'SSSM', 'g3': 'SMMS', 'g4': ('LSMM', 20.0)},
    'vosges': {'f1': 'SMMS', 'f2': 'SMSS', 'f3': 'MSSM', 'f4': ('LMSS', 13.5),
               'g1': 'SSMS', 'g2': 'MSMS', 'g3': 'SSSM', 'g4': ('SMSL', 18.5)},
}

BLOCK = re.compile(r'\{\n[^{}]*?\n\}\n', re.S)


def keys(block):
    return dict(re.findall(r'(?m)^\t"([^"]+)" "([^"]*)"$', block))


def number(x):
    return ('%.2f' % x).rstrip('0').rstrip('.')


def fields_of(directory):
    """Each field's targetname and where it lies, from the map's part _aerodromes.ent."""
    out = {}
    with open(os.path.join(directory, '_aerodromes.ent'), encoding='utf-8') as f:
        for block in BLOCK.findall(f.read()):
            d = keys(block)
            if d.get('classname', '').startswith('func_aerodrome'):
                out[d['targetname']] = tuple(map(float, d['origin'].split()[:2]))
    return out


def size_hangars(path, fields, plan):
    """Gives the file's hangars their sizes; returns how many of them it changed."""
    with open(path, encoding='utf-8', newline='') as f:
        text = f.read()
    rows = {}
    for m in BLOCK.finditer(text):
        d = keys(m[0])
        if d.get('classname') != 'misc_hangar':
            continue
        origin = [float(v) for v in d['origin'].split()]
        field = min(fields, key=lambda t: math.dist(origin[:2], fields[t]))
        rows.setdefault(field, []).append((m, d, origin))
    changes = []
    for field, row in rows.items():
        entry = plan[field]
        sizes, back = entry if isinstance(entry, tuple) else (entry, 0.0)
        if len(row) != len(sizes):
            sys.exit('%s: %s has %d hangars, not %d' % (path, field, len(row), len(sizes)))
        angle = math.radians(float(row[0][1].get('angle', 0)))
        door = (math.cos(angle), math.sin(angle))
        row.sort(key=lambda h: h[2][1] * door[0] - h[2][0] * door[1])
        for size, (m, d, origin) in zip(sizes, row):
            block = m[0]
            was_large = d.get('model') == MODELS + SIZES['L'][0]
            for key in ('model', 'mins', 'maxs'):
                block = re.sub(r'(?m)^\t"%s" "[^"]*"\n' % key, '', block)
            if (size == 'L') != was_large:
                shift = -back if size == 'L' else back
                origin = [origin[0] + shift * door[0], origin[1] + shift * door[1], origin[2]]
                block = re.sub(r'(?m)^(\t"origin" ")[^"]*(")',
                               lambda o: o[1] + ' '.join(map(number, origin)) + o[2], block)
            if size != 'S':
                model, mins, maxs = SIZES[size]
                block = block[:-2] + '\t"model" "%s%s"\n\t"mins" "%s"\n\t"maxs" "%s"\n}\n' % (MODELS, model, mins, maxs)
            if block != m[0]:
                changes.append((m.start(), m.end(), block))
    for start, end, block in sorted(changes, reverse=True):
        text = text[:start] + block + text[end:]
    if changes:
        with open(path, 'w', encoding='utf-8', newline='') as f:
            f.write(text)
    return len(changes)


def place(directory):
    """Sizes the hangars of the map whose scenarios are in `directory`."""
    name = os.path.basename(os.path.normpath(directory))
    fields = fields_of(directory)
    for path in sorted(glob.glob(os.path.join(directory, '*.ent'))):
        n = size_hangars(path, fields, PLAN[name])
        if n:
            print('%s/%s: %d hangars sized' % (name, os.path.basename(path), n))


def main():
    root = sys.argv[1] if len(sys.argv) > 1 else os.path.join(DATA, 'target', 'aces', 'scenarios')
    for name in PLAN:
        place(os.path.join(root, name))


if __name__ == '__main__':
    main()
