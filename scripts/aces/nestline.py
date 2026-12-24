"""The machine guns along each map's front: six a team, 100 to 300 m behind their own edge of no man's land, spread
along the whole of it and facing the enemy, where they fire across it from time to time, as a nest within 1,500 m of
the enemy's ground does. Where no man's land is wider than that, as on verdun, they stand forward in it.

It takes the front from charts/<map>/teams.dat, keeps each nest off the water, the villages and the roads of
charts/<map>/terrain.png, and in the open wherever its stretch of the front has open ground, and clear of the map's
other guns and aerodromes. It writes them to the part
scenarios/<map>/_nests.ent, and into every scenario of the map, in place of the ones that it put there before: run it
again after a generator has rewritten a map's scenarios, or after the front is redrawn.

Usage: python3 scripts/aces/nestline.py [target/aces] [<map>...]
with PIL and numpy, as quetoo's src/tools/.venv has them. Every map that has a teams.dat, by default.
"""

import glob
import math
import os
import re
import sys

import numpy as np
from PIL import Image

BEGIN = '// The machine guns along the front, by scripts/aces/nestline.py\n'
END = '// The end of the machine guns along the front\n'
MARKED = re.compile(re.escape(BEGIN) + '.*?' + re.escape(END), re.S)

COUNT = 6
# how far behind the edge each nest of a team stands, in turn, so that they do not stand in a ruled line
BACKS = (150, 250, 200, 280, 120, 220)
# the widest that no man's land is taken to be: an edge farther from the enemy's ground than this does not face them
FACING = 3500
# the most that a nest may be from the enemy's ground, under the game's 1,500 m: where no man's land is too wide for
# that from behind its edge, the nest stands forward in it, an outpost, as near to its own edge as it may
REACH = 1400


def half_and_top(name):
    """The half of the map's side, and the height of its highest ground, as the maps' Makefile gives them."""
    make = open(os.path.join(os.path.dirname(os.path.abspath(__file__)), '../../src/aces/maps/Makefile')).read()
    half = re.search(r'(?m)^%s_HALF = (\d+)' % name, make)
    heights = re.search(r'(?m)^%s_Z = (\d+) (\d+)' % name, make)
    return float(half.group(1)), float(heights.group(2))


def scenarios(game, name):
    return [f for f in sorted(glob.glob(os.path.join(game, 'scenarios', name, '*.ent')))
            if not os.path.basename(f).startswith('_')]


def taken(game, name):
    """Where the map's other guns and its aerodromes stand, each with the room that a nest leaves it."""
    out = []
    for f in scenarios(game, name) + glob.glob(os.path.join(game, 'scenarios', name, '_*.ent')):
        if f.endswith('_nests.ent'):
            continue
        for block in re.findall(r'\{\n(.*?)\n\}', MARKED.sub('', open(f).read()), re.S):
            e = dict(re.findall(r'"([^"]+)" "([^"]*)"', block))
            c = e.get('classname', '')
            if 'origin' not in e:
                continue
            x, y = [float(v) for v in e['origin'].split()[:2]]
            if re.match(r'func_(artillery|flak|machine_gun_nest)', c):
                out.append((x, y, 120.0))
            elif c.startswith('func_aerodrome') and 'mins' in e:
                out.append((x, y, 450.0))
    return out


def line(game, name):
    """The nests of the map: (team, x, y, z, angle) for each."""
    half, top = half_and_top(name)
    ground = np.frombuffer(open(os.path.join(game, 'charts', name, 'teams.dat'), 'rb').read(), np.uint8).reshape(512, 512)
    cell = 2 * half / 512
    terrain = np.array(Image.open(os.path.join(game, 'charts', name, 'terrain.png')).convert('RGB'))
    bare = terrain.sum(axis=2) == 0
    size = bare.shape[0]
    others = taken(game, name)

    def team_at(x, y):
        col, row = int((x + half) / cell), int((half - y) / cell)
        return ground[row, col] if 0 <= col < 512 and 0 <= row < 512 else -1

    red = terrain[:, :, 0] > 100
    water = (terrain[:, :, 2] > 200) & ~red

    def around(x, y, metres):
        """The slices of the terrain's picture that hold the ground within `metres` of the point, or None if it
        lies off the map."""
        col, row = int((x + half) / (2 * half) * size), int((half - y) / (2 * half) * size)
        r = max(1, int(round(metres * size / (2 * half))))
        if col - r < 0 or row - r < 0 or col + r >= size or row + r >= size:
            return None
        return np.s_[row - r:row + r + 1, col - r:col + r + 1]

    def stands(x, y):
        """0 where a nest stands in the open, 1 where it stands among trees or hedges, which is better than leaving
        a stretch of the front without one, and None where it may not stand."""
        if not all(math.hypot(x - ox, y - oy) > room for ox, oy, room in others):
            return None
        near = around(x, y, 25.0)
        if near is None:
            return None
        if bare[near].all():
            return 0
        near = around(x, y, 10.0)
        return None if red[near].any() or water[near].any() else 1

    def edge(team):
        """The cells of the team's ground that border ground not its own, as x, y."""
        own = ground == team
        border = np.zeros_like(own)
        border[1:, :] |= ~own[:-1, :]
        border[:-1, :] |= ~own[1:, :]
        border[:, 1:] |= ~own[:, :-1]
        border[:, :-1] |= ~own[:, 1:]
        margin = int(300 / cell)
        inside = np.zeros_like(own)
        inside[margin:-margin, margin:-margin] = True
        rows, cols = np.nonzero(own & border & inside)
        return np.stack([-half + (cols + .5) * cell, half - (rows + .5) * cell], axis=1)

    edges = {1: edge(1), 2: edge(2)}
    out = []
    for team in (1, 2):
        mine, theirs = edges[team], edges[3 - team]

        # where a nest may stand behind each cell of the edge, for each distance back
        places = []
        for b in mine:
            d = np.hypot(*(theirs - b).T)
            near = int(d.argmin())
            if d[near] > FACING:
                continue
            away = (b - theirs[near]) / d[near]
            for turn in sorted(set(BACKS)):
                back = min(turn, REACH - d[near])
                p = b + away * back
                if team_at(*p) == team or (back < 0 and team_at(*p) == 0):
                    where = stands(*p)
                    if where is not None:
                        places.append((p, turn, away, where))

        if not places:
            print('%s: no room for a nest of team %d' % (name, team))
            continue

        # spread them along the front's own length, and set the two teams' apart from one another
        at = np.array([place[0] for place in places])
        axis = np.linalg.svd(at - at.mean(axis=0))[2][0]
        if axis[np.abs(axis).argmax()] < 0:
            axis = -axis
        t = (at - at.mean(axis=0)) @ axis
        step = (t.max() - t.min()) / COUNT
        chosen = []
        for i in range(COUNT):
            want = t.min() + (i + (.35 if team == 1 else .65)) * step
            free = [j for j, place in enumerate(places)
                    if all(np.hypot(*(place[0] - q)) > 600 for q in chosen)]
            if not free:
                break
            # in the open if its stretch of the front has any open ground, and at the distance back that is its turn,
            # unless that would take it far from its place along the front
            own = [j for j in free if abs(t[j] - want) < step / 2 and places[j][3] == 0]
            j = min(own or free, key=lambda k: abs(t[k] - want) + (0 if places[k][1] == BACKS[i] else step / 8))
            p, _, away, _ = places[j]
            chosen.append(p)
            angle = math.degrees(math.atan2(-away[1], -away[0])) % 360
            out.append((team, int(round(p[0])), int(round(p[1])), int(top) + 50, int(round(angle)) % 360))

    return out


def write(game, name):
    nests = line(game, name)
    body = ''.join('{\n\t"classname" "func_machine_gun_nest_team%d"\n\t"origin" "%d %d %d"\n\t"angle" "%d"\n}\n' % n
                   for n in nests)
    title = '-'.join(w.capitalize() for w in name.split('-'))
    open(os.path.join(game, 'scenarios', name, '_nests.ent'), 'w').write(
        '// %s\'s machine guns along the front, a part that scripts/aces/nestline.py writes, and puts into each of\n'
        '// the map\'s scenarios.\n\n' % title + body)
    block = BEGIN + body + END
    for f in scenarios(game, name):
        text = open(f).read()
        if MARKED.search(text):
            text = MARKED.sub(lambda m: block, text, count=1)
        else:
            text = text.rstrip('\n') + '\n\n' + block
        open(f, 'w').write(text)
    print('%s: %d nests of team 1, %d of team 2, into %d scenarios'
          % (name, sum(n[0] == 1 for n in nests), sum(n[0] == 2 for n in nests), len(scenarios(game, name))))


def main(args):
    game = args.pop(0) if args and os.path.isdir(os.path.join(args[0], 'charts')) else 'target/aces'
    maps = args or sorted(os.path.basename(os.path.dirname(f))
                          for f in glob.glob(os.path.join(game, 'charts', '*', 'teams.dat')))
    for name in maps:
        write(game, name)


if __name__ == '__main__':
    main(sys.argv[1:])
