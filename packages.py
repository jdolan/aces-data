#!/usr/bin/env python3
"""
packages.py - divide the game data into the parts that it is released in

GitHub holds each file of a release to 2 GiB, which the data as a whole is over, so it is released in parts: one for each
map, with the ground, the chart, the scenery and the scenarios that are that map's alone; `aircraft`; and `common`, for
the rest. A file belongs to a map if the map names it, as `map-cappy.pk3`, or a directory that it is in, as
`textures/cappy/`, so a new map takes a part of its own with nothing to change here.

Usage:
    packages.py list [part ...]     the files of the parts named, or of `maps`, which is every map's
    packages.py versions <version>  each part's version, for a release of <version>
    packages.py linux <version>     builds linux/target/*.deb and *.rpm. Requires fpm

The Linux packages are aces-data-<part> for each part, and aces-data, which holds nothing and depends on them all, at the
versions that it was released with. A part's version is that of the release that last changed it, so aces-update
downloads only the parts that have changed since a server was last updated.
"""

import argparse
import os
import shutil
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent
GAME = "target/aces"

# Where the engine looks for the data of a package-managed installation: beneath the directory that holds its bin/
INSTALL_DIR = "usr/lib/aces/share/quetoo/aces"

# Written as the data is published, and read by the installer alone, which a package-managed installation does without
IGNORE = {"manifest.mf", ".DS_Store"}


def git(*args):
  return subprocess.run(["git", "-C", str(ROOT), *args], check=True, capture_output=True, text=True).stdout


def map_names(paths):
  """The maps among the files of the game directory: `cappy` for `map-cappy.pk3`."""
  return {path[len("map-"):-len(".pk3")] for path in paths if path.startswith("map-") and path.endswith(".pk3")}


def part_of(path, maps):
  """The part that a file of the game directory is released in."""
  *directories, name = path.split("/")
  for a_map in maps:
    if a_map in directories or name == f"map-{a_map}.pk3" or name.startswith(f"maps-{a_map}."):
      return a_map
  return "aircraft" if path.startswith("models/aircraft/") else "common"


def files():
  """The files of the game directory, by part."""
  game = ROOT / GAME
  paths = sorted(str(p.relative_to(game)) for p in game.rglob("*") if p.is_file() and p.name not in IGNORE)
  maps = map_names(paths)
  parts = {}
  for path in paths:
    parts.setdefault(part_of(path, maps), []).append(path)
  return parts, maps


def contents(commit):
  """What each part holds as of a commit, and this script, which decides how it is packaged."""
  blobs = {}
  for line in git("ls-tree", "-r", "-z", commit, "--", f"{GAME}/").split("\0")[:-1]:
    blob, path = line.split("\t")
    blobs[path[len(GAME) + 1:]] = blob
  maps = map_names(blobs)
  script = git("ls-tree", commit, "--", Path(__file__).name)
  parts = {}
  for path, blob in blobs.items():
    if path.split("/")[-1] not in IGNORE:
      parts.setdefault(part_of(path, maps), {"script": script})[path] = blob
  return parts


def versions(version):
  """Each part's version for a release: that of the first of the releases, up to this one, that hold it as it is now."""
  now = contents("HEAD")
  found = {part: version for part in now}
  same = set(now)
  for tag in git("tag", "--list", "v*", "--merged", "HEAD", "--sort=-v:refname").split():
    if tag == f"v{version}":
      continue
    then = contents(tag)
    same = {part for part in same if then.get(part) == now[part]}
    for part in same:
      found[part] = tag[1:]
    if not same:
      break
  return found


def fpm(kind, name, version, description, *args):
  target = ROOT / "linux/target"
  package = f"{name}_{version}_all.deb" if kind == "deb" else f"{name}-{version}-1.noarch.rpm"
  subprocess.run([
    "fpm", "-t", kind, "-n", name, "-v", version, "--log", "warn",
    "--architecture", "all" if kind == "deb" else "noarch",
    "--description", description,
    "--url", "https://wickedoldgames.com/aces",
    "--license", "GPL-2.0",
    "--maintainer", "jdolan <jdolan@jdolan.net>",
    "-p", str(target / package), *args], check=True)
  print(f"{package}: {(target / package).stat().st_size / 1048576:.0f} MB")


def linux(version):
  target = ROOT / "linux/target"
  shutil.rmtree(target, ignore_errors=True)
  parts, maps = files()
  part_versions = versions(version)
  for part, paths in parts.items():
    stage = target / part
    for path in paths:
      staged = stage / INSTALL_DIR / path
      staged.parent.mkdir(parents=True, exist_ok=True)
      os.link(ROOT / GAME / path, staged)
    what = f"the map {part}" if part in maps else "the aircraft" if part == "aircraft" else "what every map shares"
    for kind in "deb", "rpm":
      fpm(kind, f"aces-data-{part}", part_versions[part], f"Game data for Aces: Wind in the Wires ({what})",
          "-s", "dir", "-C", str(stage), ".")
    shutil.rmtree(stage)
  depends = [arg for part in parts for arg in ("--depends", f"aces-data-{part} = {part_versions[part]}")]
  for kind in "deb", "rpm":
    fpm(kind, "aces-data", version, "Game data for Aces: Wind in the Wires", "-s", "empty", *depends)


def main():
  parser = argparse.ArgumentParser(description=__doc__.strip().splitlines()[0])
  commands = parser.add_subparsers(dest="command", required=True)
  commands.add_parser("list").add_argument("parts", nargs="*")
  commands.add_parser("versions").add_argument("version")
  commands.add_parser("linux").add_argument("version")
  args = parser.parse_args()

  if args.command == "list":
    parts, maps = files()
    wanted = set(parts) if not args.parts else {p for name in args.parts for p in (maps if name == "maps" else [name])}
    if wanted - set(parts):
      sys.exit(f"No such part: {', '.join(sorted(wanted - set(parts)))}. There are {', '.join(sorted(parts))}, and maps")
    for part in sorted(wanted):
      print("\n".join(parts[part]))
  elif args.command == "versions":
    for part, version in sorted(versions(args.version).items()):
      print(part, version)
  else:
    linux(args.version)


if __name__ == "__main__":
  main()
