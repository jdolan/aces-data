#!/usr/bin/env python3
"""inputs.py MAP: a checksum of everything that a map's build reads, as one hex line.

    inputs.py cappy                 print it
    inputs.py cappy --list          the files, one a line, each with its own checksum

A map is current when this equals the line in src/aces/maps/<map>.lock, which holds what the map's pk3 was last built from. The checksum is of the files'
contents (their names and their bytes), never their dates, which git does not keep: a fresh clone and a `touch` change nothing. The files are the map's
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


def checksum(name, **dirs):
    top = hashlib.sha256()
    for path in files(name, **dirs):
        top.update(os.path.relpath(path, ROOT).encode() + b"\0" + digest(path).encode() + b"\n")
    return top.hexdigest()


def main(argv):
    if not argv or argv[0].startswith("-"):
        sys.exit(__doc__)
    name = argv[0]
    if "--list" in argv[1:]:
        for path in files(name):
            print(digest(path), os.path.relpath(path, ROOT))
    else:
        print(checksum(name))


if __name__ == "__main__":
    main(sys.argv[1:])
