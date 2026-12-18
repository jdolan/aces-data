# aces-data

The game content for Aces, the First World War flight game built from the
[Quetoo](https://github.com/jdolan/quetoo) engine: its maps, terrain, aircraft, liveries, scenery,
textures, sounds and scenarios, and the scripts that make them. The engine and the aces game code
live in `../quetoo`; Quetoo's own content lives in `../quetoo-data`.

This file is the shared instruction set for coding agents. It records only what the files do
**not** reveal: rules that fail silently, and constraints that live outside this repository. For
anything else, read the files and the `README.md`. The engine's own rules are in
`../quetoo/AGENTS.md`.

## Layout

The paths are those the content had in `quetoo-data`, from which it was split with its history
on 2026-12-18:

- `target/aces/` is what ships and what the engine loads as the `aces` game directory.
- `src/aces/` holds authoring sources: the heightmaps, terrain maps and hand-placed entities that
  `src/aces/maps/Makefile` builds `target/aces/maps/*.map` from, with the tools in
  `../quetoo/src/tools`.
- `scripts/aces/` holds the conversion scripts for aircraft, liveries, pilots, scenery and seasons.
- `scripts/map-fu/` and `manifest.py` are copied from `quetoo-data`. A fix to either belongs in
  both.

## Aces still falls back on Quetoo's content

The engine mounts `default/` beneath every game directory, so an asset that is not in
`target/aces/` silently loads from `../quetoo-data/target/default/`. Nothing fails while both
checkouts are installed. Until Aces ships as its own product, with its own copy of everything it
needs, a file removed here may still load from there, and a file aces needs may exist only there.

## A push to `main` will be a release

`.github/workflows/publish.yml` runs on every push to `main`. It regenerates and commits
`target/aces/manifest.mf`. Once the repository variable `ACES_DATA_S3_BUCKET` names a bucket, it
also runs `aws s3 sync --delete target/` to it, and every installer that reads that bucket picks
the push up at its next start-up.

- You MUST NOT push to `main` unless Jay asks you to.
- You MUST NOT edit `manifest.mf` by hand. CI owns it.
- A tag `v*` runs `release.yml`, which builds `aces-data.zip`.
- The engine's installer does not sync `aces` yet: `installerGames` in
  `../quetoo/src/common/installer.c` lists `default` and `ctf`.

## Maps ship as pk3s

`make` compiles each `target/aces/maps/<name>.map` to `build/aces/maps/<name>.bsp` (not committed),
and packs that BSP and its `.mf` into `target/aces/map-<name>.pk3`.

These rules fail silently:

- **`/usr/local/share/quetoo/aces` MUST be a symbolic link to this `target/aces`**, and
  `/usr/local/share/quetoo/default` to `../quetoo-data/target/default`. quemap leaves out of a
  pk3 only the assets that resolve into the data dir's game directories. If either link is
  missing or points elsewhere, each pk3 silently holds every texture, sound and model its map
  uses.
- **The `quemap` on `PATH` is what runs.** After a quemap change in `../quetoo`, install it
  before `make`.
- **A loose BSP or manifest shadows the build.** A `maps/<name>.bsp` or `maps/<name>.mf` anywhere
  on the search path, including the user directory, wins over `build/`. You MUST NOT commit
  `target/aces/maps/*.bsp` or `target/aces/maps/*.mf`.

After a rebake, check the pk3: `unzip -l target/aces/map-<name>.pk3` MUST list exactly
`maps/<name>.bsp` and `maps/<name>.mf`.

## Constraints that live outside this repository

- **BSP format changes pair releases** with the engine's, as in `quetoo-data`.
- **Map doc names are read by quemap.** `docs/maps-<name>.txt` and `docs/maps-<name>.license.txt`
  are spelled in `../quetoo/src/quemap/manifest.c`.
- **Material keywords are a content format**, parsed by `Material_Load` in `../quetoo`.
- **An entity is defined in four places across three repositories:** the QUAKED comment beside its
  spawn function in `../quetoo/src/game/aces/` (or `src/game/common/` for one every game shares),
  `target/aces/scripts/entities.def`, `target/aces/scripts/Aces.fgd`, and TrenchBroom's own copy
  of that `.fgd`. A shared entity is also defined in `../quetoo-data`'s `entities.def` and
  `Quetoo.fgd`. A map names its definitions in its worldspawn: `_tb_def
  "external:../scripts/Aces.fgd"`, which TrenchBroom resolves from `target/aces/maps`.

## Conventions

The commit rules in `../quetoo/AGENTS.md` and `../quetoo/CONTRIBUTING.md` apply here. In
particular, a commit MUST NOT carry a `Co-Authored-By:` trailer that names Claude, Copilot or any
other agent.

Binaries are tracked in git without LFS, so each committed BSP, pk3 or texture stays in the history
for good, and GitHub refuses any file over 100 MB. Commit generated content only when it is final.
