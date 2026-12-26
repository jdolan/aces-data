#!/usr/bin/env python3
"""
Gives each aileron of an aircraft a hit box of its own, from its part's OBJ, in place of the aileron boxes in its
aircraft.json.

    acailerons.py AIRCRAFT ...

One box a side that spans two or three wings takes in the air between them, so that a round passing there damages an
aileron, which check_aces refuses. The ailerons are the parts that the aileron drives. Only the aileron lines of
aircraft.json change; run again it changes nothing. Needs nothing but the standard library.
"""
import json, math, os, re, sys

MODELS = os.path.normpath(os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..', 'target', 'aces',
                                       'models', 'aircraft'))
LINE = '    { "zone": "ailerons", "mins": [%s], "maxs": [%s] }'


def parts(of):
    for part in of:
        yield part
        yield from parts(part.get('parts', []))


def bounds(path):
    """The least and most of a model's vertexes, in the aircraft's axes (ahead, left, up): an OBJ's y is up."""
    with open(path) as f:
        v = [[float(a) for a in line.split()[1:4]] for line in f if line.startswith('v ')]
    at = [[p[0] for p in v], [p[2] for p in v], [p[1] for p in v]]
    return [min(a) for a in at], [max(a) for a in at]


def numbers(values, outward):
    """To the millimetre, rounded outward, as an aircraft.json writes them."""
    return ', '.join('%g' % (outward(round(x * 1000, 3)) / 1000) for x in values)


def main(aircraft):
    path = os.path.join(MODELS, aircraft, 'aircraft.json')
    with open(path) as f:
        text = f.read()
    table = json.loads(re.sub(r'//[^\n]*', '', text))
    model = table.get('model', aircraft)
    boxes = [bounds(os.path.join(MODELS, model, part['model']))
             for part in parts(table['parts']) if part.get('driver') == 'aileron' and part.get('model')]
    boxes.sort(key=lambda b: (-b[0][2], -b[0][1]))              # the upper wing's first, the left's before the right's

    lines = text.split('\n')
    old = [i for i, line in enumerate(lines) if re.match(r'\s*\{ "zone": "ailerons",', line)]
    if not old or old != list(range(old[0], old[0] + len(old))):
        sys.exit('%s: its aileron boxes are not lines together' % aircraft)
    last = lines[old[-1]].rstrip().endswith(',')
    new = [LINE % (numbers(lo, math.floor), numbers(hi, math.ceil)) + ',' for lo, hi in boxes]
    if not last:
        new[-1] = new[-1][:-1]
    if lines[old[0]:old[-1] + 1] == new:
        print('%s: a box an aileron already' % aircraft)
        return
    lines[old[0]:old[-1] + 1] = new
    with open(path, 'w') as f:
        f.write('\n'.join(lines))
    print('%s: %d boxes in place of %d, %s m tall' % (aircraft, len(new), len(old),
          ' '.join('%.2f' % (hi[2] - lo[2]) for lo, hi in boxes)))


if __name__ == '__main__':
    for name in sys.argv[1:] or sys.exit(__doc__.strip()):
        main(name)
