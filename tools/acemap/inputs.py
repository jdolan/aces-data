#!/usr/bin/env python3
"""inputs.py MAP: the checksum of each file that a map's build reads, a line for each: the checksum, then the file's name.

    inputs.py cappy                 print them: this is what src/aces/maps/cappy.lock holds, written when the map's pk3 is built
    inputs.py cappy --check         print nothing if the map is current, and what differs from its lock if not: "cappy: cappy.json changed"

A map is current when its files have the checksums in src/aces/maps/<map>.lock, which holds what the map's pk3 was last built from. The checksums are of the
files' contents, never their dates, which git does not keep: a fresh clone and a `touch` change nothing. The files are the map's
painting and settings, what its settings name beside them (a survey, a list of bridges, landmarks), the scenario parts that the build keeps clear of
or lays along (the lines, roads, aerodromes, guns and the sortie template), the buildings' manifest and the ground's material. The tools are not
among them: a corrected comment in a tool rebuilds no map, and `make rebuild-<map>` builds one on purpose.
"""
import hashlib
import json
import os
import re
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.normpath(os.path.join(HERE, "..", ".."))
SRC = os.path.join(ROOT, "src", "aces", "maps")
GAME = os.path.join(ROOT, "target", "aces")

SCENARIO_PARTS = ("_rails.ent", "_roads.ent", "_aerodromes.ent", "_guns.ent", "sortie-template.ent")


def files(name, src=SRC, game=GAME):
    """The files that map `name`'s build reads, as paths that exist, in a fixed order."""
    out = [os.path.join(src, name + ".xcf"), os.path.join(src, name + ".json")]
    with open(os.path.join(src, name + ".json")) as f:
        settings = json.load(f)
    beside = set()
    for value in settings.values():
        if isinstance(value, str):
            beside.update(re.findall(r"\$\(SRC\)/([^\s\"']+)", value))
    for extra in ("%s-bridges.json" % name, "%s-landmarks.json" % name):
        if os.path.exists(os.path.join(src, extra)):
            beside.add(extra)
    out += [os.path.join(src, f) for f in sorted(beside)]
    out += [os.path.join(game, "scenarios", name, part) for part in SCENARIO_PARTS]
    out += [os.path.join(game, "models", "mapobjects", "buildings", "buildings.json"),
            os.path.join(game, "textures", name, "ground.mat")]
    return [p for p in out if os.path.exists(p)]


def digest(path):
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for block in iter(lambda: f.read(1 << 22), b""):
            h.update(block)
    return h.hexdigest()


def lines(name, **dirs):
    """The lock's lines for map `name`: each input's checksum and name (the name relative to the repository)."""
    return ["%s %s" % (digest(p), os.path.relpath(p, ROOT)) for p in files(name, **dirs)]


def differences(name, locked, **dirs):
    """What differs between the lines `locked` and the map's files now, as a sentence, or "" if nothing."""
    then = {l.split(" ", 1)[1]: l.split(" ", 1)[0] for l in locked if " " in l}
    now = {l.split(" ", 1)[1]: l.split(" ", 1)[0] for l in lines(name, **dirs)}
    short = os.path.basename
    parts = ["%s changed" % short(p) for p in now if p in then and then[p] != now[p]]
    parts += ["%s is new" % short(p) for p in now if p not in then]
    parts += ["%s is gone" % short(p) for p in then if p not in now]
    return "%s: %s" % (name, ", ".join(parts)) if parts else ""


def main(argv):
    if not argv or argv[0].startswith("-"):
        sys.exit(__doc__)
    name = argv[0]
    if "--check" in argv[1:]:
        lock = os.path.join(SRC, name + ".lock")
        if not os.path.exists(lock):
            print("%s: it has no lock" % name)
        else:
            with open(lock) as f:
                print(differences(name, f.read().split("\n")))
    else:
        print("\n".join(lines(name)))


if __name__ == "__main__":
    main(sys.argv[1:])
