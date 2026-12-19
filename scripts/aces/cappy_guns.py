#!/usr/bin/env python3
"""Stands cappy's guns in every one of its scenarios: its batteries, its anti-aircraft guns and its machine gun nests.

    cappy_guns.py [--tools DIR] [--dry-run]

Each scenario has guns, as many as its year had at the front, each team's its own: in 1915 a battery of field guns,
an anti-aircraft gun and two or three machine gun nests; in 1916 three or four guns, a 4.5-inch howitzer among
them; in 1917 four, a 6-inch howitzer among them; in 1918 four or five, two of them howitzers; and in winter one
anti-aircraft gun fewer. The night keeps its anti-aircraft guns about the fields, and has batteries too, whose
flashes show. GUNS below sets each, and each scenario takes its own sites, targets and names, so that no two read
alike.

A battery stands at a battery's gun site, src/aces/maps/cappy-sites.txt, which scripts/aces/gun_sites.py found
beside a road and checked its pieces' range, facing and crest from, and shells the enemy's front-line trench, a
round at a time, along the stretch the site is laid for, moved a little north or south in each scenario. Its
targets are an info_notnull every 250 m along the trench, which the front's mask finds, as terrainfu front draws
the trench there. An anti-aircraft gun stands at its gun site; a machine gun nest by a balloon's winch, beside a
field, or, at night, beside a battery. Every battery is checked again here, piece by piece and target by target.

Each scenario's guns are written at its end, after a comment that begins `// The guns`, in place of what was
there; nothing else in it changes. It reads the source front mask, terrain map and heightmap through gun_sites.py,
and the tools in quetoo's src/tools (--tools, or ../quetoo/src/tools beside this repository). Run it with the quetoo
tools' Python, after gun_sites.py:

    ../quetoo/src/tools/.venv/bin/python3 -I scripts/aces/cappy_guns.py

The Central Powers' own pieces are not modelled: the British 18-pounder, 4.5-inch and 6-inch stand in for the 7.7 cm
FK 96 n.A., the 10.5 cm leFH 16 and the 15 cm sFH 13.
"""

import argparse
import math
import os
import re
import textwrap
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import gun_sites  # noqa: E402

SCENARIOS = os.path.join(gun_sites.ROOT, "target", "aces", "scenarios", "cappy")
SITES = os.path.join(gun_sites.MAPS, "cappy-sites.txt")

LIGHT, FIELD, HEAVY = gun_sites.LIGHT, gun_sites.FIELD, gun_sites.HEAVY
MODELS = {piece: f"models/mapobjects/artillery/{piece}/{piece}.obj" for piece in (LIGHT, FIELD, HEAVY)}
PIECES = {LIGHT: ("18-pounder", "18-pounders"), FIELD: ("4.5-inch howitzer", "4.5-inch howitzers"),
          HEAVY: ("6-inch howitzer", "6-inch howitzers")}

# a 6-inch howitzer scores as an aircraft does, a heavier piece, and harder to find, far behind the lines
HEAVY_POINTS = 5

# the machine gun nests' places: by each balloon's winch, which stands only where its balloon does, and beside each
# field, as the squadrons posted their guns about them
NESTS = {
  1: {"winch-south": (-4540, -2750), "winch-middle": (-3400, 660), "winch-north": (-2750, 2830),
      "field-1": (-6800, 3060), "field-2": (-6380, 3580)},
  2: {"winch-south": (4420, -2840), "winch-middle": (3420, 160), "winch-north": (2720, 2660),
      "field-1": (6550, 1040), "field-2": (6250, 1560)},
}
WINCHES = {"winch-south": 0, "winch-middle": 1, "winch-north": 2}
BALLOONS = {1: [(-4300, -2600), (-3400, 400), (-2600, 2900)], 2: [(4300, -2900), (3300, 100), (2600, 2600)]}

S, M, N = "winch-south", "winch-middle", "winch-north"
F1, F2 = "field-1", "field-2"

# each scenario's guns, each team's: its batteries, each a site, its pieces, its name, and how far north of the
# site's stretch it shells, in metres; its anti-aircraft guns' sites; and its machine gun nests' places, or a battery
# site's, beside it
GUNS = {
  "summer-1915": {
    1: ([("entente-north", (LIGHT, LIGHT), "Etinehem battery", 0)], ["entente-flak-north"], [N, M, F1]),
    2: ([("central-dompierre", (LIGHT, LIGHT), "Assevillers battery", 250)], ["central-flak-middle"], [N, M, F2]),
  },
  "autumn-1915": {
    1: ([("entente-middle", (LIGHT, LIGHT), "Cerisy battery", 0)], ["entente-flak-south"], [F1, F2]),
    2: ([("central-north", (LIGHT, LIGHT), "Fay battery", -250)], ["central-flak-north"], [F1, F2]),
  },
  "spring-1916": {
    1: ([("entente-chuignes", (LIGHT, LIGHT), "Morcourt battery", -250),
         ("entente-suzanne", (FIELD,), "Vaux howitzer", 0)], ["entente-flak-south", "entente-flak-middle"], [S, M, N]),
    2: ([("central-middle", (LIGHT, LIGHT), "Flaucourt battery", 0),
         ("central-herbecourt", (FIELD,), "Frise howitzer", 250)], ["central-flak-middle", "central-flak-north"],
        [S, M, N]),
  },
  "summer-1916": {
    1: ([("entente-chuignes", (LIGHT, LIGHT), "Chuignes battery", 0),
         ("entente-suzanne", (FIELD, HEAVY), "Suzanne howitzers", 0)],
        ["entente-flak-south", "entente-flak-middle", "entente-flak-north"], [S, M, N, F1]),
    2: ([("central-dompierre", (LIGHT, LIGHT), "Dompierre battery", 0),
         ("central-herbecourt", (FIELD, HEAVY), "Herbecourt howitzers", 0)],
        ["central-flak-south", "central-flak-middle", "central-flak-north"], [S, M, N, F1]),
  },
  "autumn-1916": {
    1: ([("entente-north", (LIGHT, LIGHT), "Bray battery", -250),
         ("entente-suzanne", (FIELD, FIELD), "Vaux howitzers", 250)],
        ["entente-flak-north", "entente-flak-south", "bertangles-flak-1"], [S, M, N, F2]),
    2: ([("central-north", (LIGHT, LIGHT), "Eclusier battery", 250),
         ("central-middle", (FIELD, FIELD), "Biaches howitzers", -250)],
        ["central-flak-south", "central-flak-middle", "cappy-flak-1"], [S, M, N, F1]),
  },
  "winter-1916": {
    1: ([("entente-middle", (LIGHT, LIGHT), "Proyart battery", 250),
         ("entente-chuignes", (FIELD,), "Chuignes howitzer", 250)], ["entente-flak-middle", "bertangles-flak-1"],
        [M, N, F1]),
    2: ([("central-herbecourt", (LIGHT, LIGHT), "Herbecourt battery", -250),
         ("central-north", (FIELD,), "Eclusier howitzer", 0)], ["central-flak-south", "cappy-flak-2"], [S, M, F2]),
  },
  "spring-1917": {
    1: ([("entente-chuignes", (LIGHT, LIGHT), "Proyart battery", 250),
         ("entente-middle", (FIELD,), "Mericourt howitzer", -250),
         ("entente-heavy", (HEAVY,), "Sailly heavy battery", 0)],
        ["entente-flak-south", "entente-flak-middle", "entente-flak-north"], [S, M, N, F1]),
    2: ([("central-north", (LIGHT, LIGHT), "Eclusier battery", -250),
         ("central-herbecourt", (FIELD,), "Feuilleres howitzer", -250),
         ("central-heavy", (HEAVY,), "Barleux heavy battery", 0)],
        ["central-flak-south", "central-flak-middle", "central-flak-north"], [S, M, N, F2]),
  },
  "summer-1917": {
    1: ([("entente-north", (LIGHT, LIGHT), "Etinehem battery", 250),
         ("entente-suzanne", (FIELD, HEAVY), "Suzanne howitzers", -250)],
        ["entente-flak-middle", "entente-flak-north", "bertangles-flak-2"], [S, M, N, F1, F2]),
    2: ([("central-dompierre", (LIGHT, LIGHT), "Dompierre battery", -250),
         ("central-middle", (FIELD, HEAVY), "Dompierre howitzers", 250)],
        ["central-flak-south", "central-flak-north", "cappy-flak-2"], [S, M, N, F1, F2]),
  },
  "autumn-1917": {
    1: ([("entente-middle", (LIGHT, LIGHT), "Cerisy battery", -250),
         ("entente-chuignes", (FIELD,), "Chuignes howitzer", 0),
         ("entente-heavy", (HEAVY,), "Corbie heavy howitzer", 250)],
        ["entente-flak-south", "entente-flak-north", "bertangles-flak-2"], [S, N, F1, F2]),
    2: ([("central-herbecourt", (LIGHT, LIGHT), "Frise battery", 0),
         ("central-dompierre", (FIELD,), "Assevillers howitzer", 0),
         ("central-heavy", (HEAVY,), "Estrees heavy howitzer", 250)],
        ["central-flak-south", "central-flak-middle", "cappy-flak-2"], [S, M, F1, F2]),
  },
  "winter-1917": {
    1: ([("entente-north", (LIGHT, LIGHT), "Bray battery", 0),
         ("entente-middle", (FIELD,), "Proyart howitzer", 250),
         ("entente-heavy", (HEAVY,), "Corbie heavy battery", -250)],
        ["entente-flak-south", "entente-flak-middle"], [S, M, F1, F2]),
    2: ([("central-dompierre", (LIGHT, LIGHT), "Becquincourt battery", 250),
         ("central-herbecourt", (FIELD,), "Herbecourt howitzer", 0),
         ("central-heavy", (HEAVY,), "Cappy heavy battery", -250)],
        ["central-flak-south", "central-flak-middle"], [S, M, F1, F2]),
  },
  "spring-1918": {
    1: ([("entente-north", (LIGHT, LIGHT), "Bray battery", 0),
         ("entente-middle", (FIELD, FIELD), "Mericourt howitzers", 0),
         ("entente-heavy", (HEAVY,), "Corbie heavy howitzer", -250)],
        ["entente-flak-south", "entente-flak-middle", "entente-flak-north", "bertangles-flak-1"], [S, M, N, F1, F2]),
    2: ([("central-middle", (LIGHT, LIGHT), "Biaches battery", 250),
         ("central-herbecourt", (FIELD, FIELD), "Herbecourt howitzers", -250),
         ("central-heavy", (HEAVY,), "Estrees heavy howitzer", 0)],
        ["central-flak-south", "central-flak-middle", "central-flak-north", "cappy-flak-1"], [S, M, N, F1, F2]),
  },
  "summer-1918": {
    1: ([("entente-chuignes", (LIGHT, LIGHT), "Chuignes battery", 250),
         ("entente-suzanne", (FIELD, FIELD), "Vaux howitzers", -250),
         ("entente-heavy", (HEAVY,), "Sailly heavy battery", 250)],
        ["entente-flak-middle", "entente-flak-north", "bertangles-flak-1"], [S, M, N, F1, F2]),
    2: ([("central-dompierre", (LIGHT, LIGHT), "Becquincourt battery", 0),
         ("central-north", (FIELD, FIELD), "Eclusier howitzers", 250),
         ("central-heavy", (HEAVY,), "Barleux heavy battery", -250)],
        ["central-flak-south", "central-flak-middle", "cappy-flak-1"], [S, M, N, F1, F2]),
  },
  "autumn-1918": {
    1: ([("entente-middle", (LIGHT, LIGHT), "Cerisy battery", 250),
         ("entente-chuignes", (FIELD, FIELD), "Chuignes howitzers", -250),
         ("entente-heavy", (HEAVY,), "Bertangles heavy battery", 0)],
        ["entente-flak-south", "entente-flak-middle", "entente-flak-north", "bertangles-flak-1"], [S, M, N, F1, F2]),
    2: ([("central-north", (LIGHT, LIGHT), "Fay battery", 250),
         ("central-herbecourt", (FIELD, FIELD), "Frise howitzers", 0),
         ("central-heavy", (HEAVY,), "Cappy heavy battery", 250)],
        ["central-flak-south", "central-flak-middle", "central-flak-north", "cappy-flak-1"], [S, M, N, F1, F2]),
  },
  "winter-1918": {
    1: ([("entente-north", (LIGHT, LIGHT), "Etinehem battery", -250),
         ("entente-suzanne", (FIELD, FIELD), "Curlu howitzers", 0)],
        ["entente-flak-south", "entente-flak-middle", "bertangles-flak-2"], [S, M, N, F1, F2]),
    2: ([("central-dompierre", (LIGHT, LIGHT), "Assevillers battery", -250),
         ("central-middle", (FIELD, FIELD), "Biaches howitzers", 250)],
        ["central-flak-middle", "central-flak-north", "cappy-flak-2"], [S, M, N, F1, F2]),
  },
  "night-1918": {
    1: ([("entente-north", (LIGHT, LIGHT), "Etinehem battery", 0),
         ("entente-suzanne", (FIELD, FIELD), "Suzanne howitzers", 250),
         ("entente-heavy", (HEAVY,), "Corbie heavy howitzer", 250)],
        ["bertangles-flak-1", "bertangles-flak-2", "entente-flak-middle"],
        [F1, F2, "battery:entente-north", "battery:entente-heavy"]),
    2: ([("central-middle", (LIGHT, LIGHT), "Flaucourt battery", -250),
         ("central-herbecourt", (FIELD, FIELD), "Herbecourt howitzers", 0),
         ("central-heavy", (HEAVY,), "Barleux heavy battery", 250)],
        ["cappy-flak-1", "cappy-flak-2", "central-flak-middle"],
        [F1, F2, "battery:central-middle", "battery:central-herbecourt"]),
  },
}

TEAMS = {1: ("the Entente", "the Entente's"), 2: ("the Central Powers", "the Central Powers'")}

# what a scenario's guns are besides: its time, its weather, its balloons
NOTES = {
  "night-1918": "By night each team's anti-aircraft guns stand about its aerodrome against the raids, as they stood "
                "about the railheads, the dumps and the fields behind the Somme, and its machine gun nests beside "
                "its field and its batteries, against a raider that comes down low. By the light of the full moon "
                "their crews see a bomber some 1,200 m off, or farther by the flashes of its guns, or as it burns; "
                "no searchlight is modelled. The kite balloons are hauled down, and none is guarded. The batteries "
                "fire on through the night, and their flashes show for kilometres.",
  "autumn-1918": "In the last autumn of the war, when both sides raided the other's fields, an anti-aircraft gun "
                 "stands by each team's aerodrome too.",
  "winter-1917": "The balloons hang at 800 m, beneath the cloud, nearer the nests' reach than in the summer.",
}
MARKER = "// The guns"


def read_sites():
  """The gun sites, by name: x, y, angle and guns."""
  sites = {}
  for line in open(SITES):
    words, _, name = line.partition("#")
    if len(words.split()) == 4 and name.strip():
      x, y, angle, guns = words.split()
      sites[name.strip()] = (float(x), float(y), float(angle), int(guns))
  return sites


def balloons(text):
  """The balloons that stand in a scenario, each team's: the map's, but where it removes them, its own."""
  out = {1: list(BALLOONS[1]), 2: list(BALLOONS[2])}
  for body in re.findall(r"\{(.*?)\}", text, re.S):
    keys = dict(re.findall(r'"([^"]+)"\s+"([^"]*)"', body))
    cls = keys.get("classname", "")
    if cls.startswith("misc_balloon_team"):
      team = int(cls[-1])
      if keys.get("remove"):
        out[team] = []
      elif "origin" in keys:
        out[team].append(tuple(float(v) for v in keys["origin"].split()[:2]))
  return out


def nest_beside(land, site, taken):
  """A place for a machine gun nest beside a battery's site, past either end of its line of guns, clear of roads,
  rivers, woods and no man's land."""
  from terrainfu.sites import SIDE, SPACING
  x, y, angle, guns = site
  a = math.radians(angle)
  across = (-math.sin(a), math.cos(a))
  reach = (guns - 1) * SPACING / 2 + SIDE + 14.0
  for sign in (1, -1, 2, -2):
    px, py = x + across[0] * reach * sign, y + across[1] * reach * sign
    if (land.sample(land.road, px, py)[0] > 12.0 and land.sample(land.water, px, py)[0] > 25.0 and
        land.sample(land.wood, px, py)[0] > 15.0 and land.sample(land.front, px, py)[0] < 0.02 and
        all(math.hypot(px - tx, py - ty) > 30.0 for tx, ty in taken)):
      return round(px), round(py)
  raise SystemExit(f"cappy_guns: no place for a machine gun nest beside the site at {x:.0f} {y:.0f}")


NUMBERS = {1: "one", 2: "two", 3: "three", 4: "four", 5: "five", 6: "six"}


def listed(words):
  """The words as a list in prose: 'a', 'a and b', 'a, b and c'."""
  return words[0] if len(words) == 1 else ", ".join(words[:-1]) + " and " + words[-1]


def block(keys):
  return "{\n" + "".join(f'\t"{k}" "{v}"\n' for k, v in keys.items()) + "}\n"


def pieces_text(pieces):
  """The pieces, in words: 'two 18-pounders', 'a 4.5-inch howitzer and a 6-inch howitzer'."""
  words = {1: "a", 2: "two", 3: "three"}
  if len(set(pieces)) == 1:
    one, many = PIECES[pieces[0]]
    return f"{words[len(pieces)]} {one if len(pieces) == 1 else many}"
  return " and ".join(f"a {PIECES[p][0]}" for p in pieces)


def write(name, scenario, land, sites, dry):
  path = os.path.join(SCENARIOS, f"{name}.ent")
  text = open(path).read()
  present = balloons(text)

  # what was there: the guns written before, or the scenario's own, which this replaces
  cut = text.find(MARKER)
  if cut < 0:
    starts = [m.start() for m in re.finditer(r"^// The (artillery|anti-aircraft defences)", text, re.M)]
    cut = min(starts) if starts else len(text)
  for body in re.findall(r"\{(.*?)\}", text[cut:], re.S):
    cls = dict(re.findall(r'"([^"]+)"\s+"([^"]*)"', body)).get("classname", "")
    if not cls.startswith(("func_artillery", "func_flak", "func_machine_gun_nest", "info_notnull")):
      raise SystemExit(f"cappy_guns: {name} has a {cls} among its guns, which would be lost")
  head = text[:cut].rstrip("\n") + "\n\n"
  head = head.replace("// Fields and air starts only: the weather", "// Fields, air starts and guns: the weather")

  out, summary, entities = [], {}, 0
  for team in (1, 2):
    batteries, flak, nests = scenario[team]
    who, whose = TEAMS[team]
    enemy = TEAMS[3 - team][1]
    taken = []
    counts = {LIGHT: 0, FIELD: 0, HEAVY: 0}

    for site_name, pieces, title, offset in batteries:
      site = sites[site_name]
      stretch = next(s[4] for s in gun_sites.SITES if s[0] == site_name)
      allowed = next(s[5] for s in gun_sites.SITES if s[0] == site_name)
      if any(p not in allowed for p in pieces) or len(pieces) > site[3]:
        raise SystemExit(f"cappy_guns: {name}: {title}'s {pieces} may not stand at {site_name}")
      targets = land.targets(team, stretch, offset)
      from terrainfu.sites import Site
      places = Site(*site).pieces()
      slug = re.sub(r"[^a-z]+", "_", title.lower()).strip("_")
      for piece, (px, py) in zip(pieces, places):
        why = land.reaches(piece, px, py, site[2], targets)
        if why:
          raise SystemExit(f"cappy_guns: {name}: {title}'s {piece} at {px:.0f} {py:.0f} {why}")
        counts[piece] += 1
      taken += places
      out.append(f"// {title}: {pieces_text(pieces)}, shelling {enemy} trench from y {targets[0][1]} to "
                 f"{targets[-1][1]}\n")
      for k, (piece, (px, py)) in enumerate(zip(pieces, places)):
        keys = {"classname": f"func_artillery_team{team}"}
        if k == 0:
          keys["name"] = title
        keys["model"] = MODELS[piece]
        keys["origin"] = f"{px:.0f} {py:.0f} 1000"
        keys["angle"] = f"{site[2]:.0f}"
        keys["target"] = f"{slug}_{1 + 3 * k}"
        if piece == HEAVY:
          keys["points"] = str(HEAVY_POINTS)
        out.append(block(keys))
        entities += 1
      for k, (tx, ty) in enumerate(targets):
        out.append(block({"classname": "info_notnull", "targetname": f"{slug}_{k + 1}", "team": slug,
                          "origin": f"{tx} {ty} 1000"}))
        entities += 1
      out.append("\n")

    out.append(f"// {whose[0].upper()}{whose[1:]} anti-aircraft guns, at their gun sites, and machine gun nests\n")
    for site_name in flak:
      x, y, angle, _ = sites[site_name]
      out.append(block({"classname": f"func_flak_team{team}", "origin": f"{x:.0f} {y:.0f} 1000", "angle": f"{angle:.0f}"}))
      taken.append((x, y))
      entities += 1
    for nest in nests:
      if nest.startswith("battery:"):
        x, y = nest_beside(land, sites[nest.split(":", 1)[1]], taken)
      else:
        x, y = NESTS[team][nest]
        if nest in WINCHES and not any(math.hypot(x - bx, y - by) < 800 for bx, by in present[team]):
          raise SystemExit(f"cappy_guns: {name}: {who}'s {nest} nest stands where no balloon does")
      taken.append((x, y))
      out.append(block({"classname": f"func_machine_gun_nest_team{team}", "origin": f"{x:.0f} {y:.0f} 1000",
                        "angle": "0" if team == 1 else "180"}))
      entities += 1
    out.append("\n")
    summary[team] = (counts, len(flak), len(nests), [b[2] for b in batteries])

  prose = [f"{MARKER[3:]}, which scripts/aces/cappy_guns.py stands at cappy's gun sites beside its roads",
           "(src/aces/maps/cappy-sites.txt), where the ground shows their clearings, tracks and pits from the air."]
  for team in (1, 2):
    counts, nflak, nnests, titles = summary[team]
    guns = sum(counts.values())
    kinds = [(f"a {PIECES[p][0]}" if n == 1 else f"{NUMBERS[n]} {PIECES[p][1]}") for p, n in counts.items() if n]
    prose.append(f"{TEAMS[team][0][0].upper()}{TEAMS[team][0][1:]}: {NUMBERS[guns]} guns, {listed(kinds)}, in "
                 f"{listed(['the ' + t for t in titles])}; {NUMBERS[nflak]} anti-aircraft "
                 f"gun{'s' if nflak != 1 else ''}; and {NUMBERS[nnests]} machine gun nest{'s' if nnests != 1 else ''}.")
  prose.append("Each battery shells the enemy's front-line trench, a round at a time, each piece its own way along "
               "the same chain of targets, and its first piece is named, and marked on the chart and among the "
               "markers. The Central Powers' own pieces are not modelled: the British 18-pounder, 4.5-inch and "
               "6-inch stand in for the 7.7 cm FK 96 n.A., the 10.5 cm leFH 16 and the 15 cm sFH 13. A 6-inch "
               f"howitzer scores {HEAVY_POINTS} points to destroy, as an aircraft does. Each team's anti-aircraft guns "
               "stand behind its kite balloons, as the war guarded them, or by the road past its field; its machine "
               "gun nests by the balloons' winches, against an aircraft that comes down low on one or on the balloon "
               "as it is hauled down, and beside its field, as the squadrons posted their Lewis guns and their Maxims "
               "about them. They are unnamed, and marked by what they are, and the field gun's model stands in for "
               "both until they have their own.")
  if name in NOTES:
    prose.append(NOTES[name])
  prose.append("See func_artillery, func_flak and func_machine_gun_nest in the entity definitions.")

  comment = "".join("// " + line + "\n" for line in textwrap.wrap(" ".join(prose), 105, break_on_hyphens=False))

  new = head + comment + "\n" + "".join(out).rstrip("\n") + "\n"
  if not dry:
    open(path, "w").write(new)
  return summary, entities


def main(argv=None):
  p = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
  p.add_argument("--tools", default=os.path.join(gun_sites.ROOT, "..", "quetoo", "src", "tools"), help="quetoo's src/tools")
  p.add_argument("--dry-run", action="store_true", help="check every scenario's guns, and write nothing")
  args = p.parse_args(argv)
  land = gun_sites.Land(os.path.abspath(args.tools))
  sites = read_sites()

  names = sorted(f[:-4] for f in os.listdir(SCENARIOS) if f.endswith(".ent"))
  missing = [n for n in names if n not in GUNS]
  if missing:
    raise SystemExit(f"cappy_guns: no guns for {', '.join(missing)}")

  for name in names:
    summary, entities = write(name, GUNS[name], land, sites, args.dry_run)
    line = []
    for team in (1, 2):
      counts, nflak, nnests, _ = summary[team]
      line.append(f"{'E' if team == 1 else 'CP'} {counts[LIGHT]}L {counts[FIELD]}F {counts[HEAVY]}H, {nflak} flak, "
                  f"{nnests} nests")
    print(f"{name:12s} {' | '.join(line)}; {entities} entities", file=sys.stderr)
  return 0


if __name__ == "__main__":
  sys.exit(main())
