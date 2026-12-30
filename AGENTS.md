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
- `src/aces/` holds authoring sources: the layered `.xcf` each map is painted in, from which
  `src/aces/maps/Makefile` makes the map by `tools/acesmap` and its `<map>.json`, with quetoo's tools in `../quetoo/src/tools`. What is no part of a
  build (a map's roads, railways, aerodromes and bridges) is in `src/aces/maps/Makefile.authoring`.
- `scripts/aces/` holds the conversion scripts for aircraft, liveries, pilots, scenery and seasons.
- `scripts/map-fu/` and `manifest.py` are copied from `quetoo-data`. A fix to either belongs in
  both.

## An installed Aces has none of Quetoo's content

The engine mounts `default/` beneath every game directory, so where both checkouts are installed,
an asset that is not in `target/aces/` silently loads from `../quetoo-data/target/default/`. An
installed Aces has no such fallback: its installer syncs `aces` alone (`PRODUCT_DATA_GAMES` in
`../quetoo/configure.ac`), and its `default/` holds only the engine's shaders and menus. A file
that aces needs MUST be here.

Run into cappy against Quetoo's `default/` on 2026-12-19, the Aces client opened nothing from it
but Quetoo's `practice-*.lst` and the footsteps `players/common/step_default_*.wav` and
`step_grass_*.wav`, which every material resolves. Without them each map warns that its footsteps
have no samples, and nothing else changes: a pilot never walks fast enough to make one. They are
quetoo-data's, under CC BY-SA 4.0, so copying them here needs Jay's word.

## A push to `main` will be a release

`.github/workflows/publish.yml` runs on every push to `main`. It regenerates and commits
`target/aces/manifest.mf`. Once the repository variable `ACES_DATA_S3_BUCKET` names a bucket, it
also runs `aws s3 sync --delete target/` to it, and every installer that reads that bucket picks
the push up at its next start-up.

- You MUST NOT push to `main` unless Jay asks you to.
- You MUST NOT edit `manifest.mf` by hand. CI owns it.
- A tag `v*` runs `release.yml`, which publishes `target/` to the bucket too, and makes this
  repository's latest release. It holds only what is committed: a map whose pk3 is not committed is
  not in it.
- A fresh Aces installation starts from that release's archives, `aces-data.zip` and
  `aces-data-maps.zip`, by those names (`PRODUCT_DATA_ARCHIVES` in `../quetoo/configure.ac`), and
  the first MUST hold `aces/manifest.mf` at its root.
- A package-managed Linux installation, a dedicated server's among them, has no installer: it takes
  the release's `.deb` or `.rpm` packages, by `aces-update`. `packages.py` makes them, one for each map
  and others for the rest, and says which file goes in which.
- GitHub holds each file of a release to 2 GiB, on every plan. The largest today are
  `aces-data-maps.zip`, of 1.4 GB, and `aces-data-aircraft`.
- An Aces build syncs `aces` file by file from `https://wickedoldgames-aces-data.s3.amazonaws.com`,
  the bucket `wickedoldgames-aces-data`, which `ACES_DATA_S3_BUCKET` names. An Aces release and a
  data release are independent: the installer takes whatever this repository's latest release is,
  then brings it up to the bucket, which is always `main`.

## Maps ship as pk3s

A map's one source is `src/aces/maps/<name>.xcf`, painted in GIMP, with its settings in the Makefile
beside it. Everything else is made from them, and nothing else is a source: do not commit an image
exported from an `.xcf`, or a script that builds one map alone. An `.xcf` is up to 70 MB, and each
new version adds its whole size to the history for good, so commit one only when it is final.

`make -C src/aces/maps` builds each map whose inputs changed (its `<name>.lock` says what it was last built from): acesmap exports
the images, which needs GIMP 3, paints the ground, chart and masks, and generates `build/aces/maps/<name>.map`. `make` compiles it
to `build/aces/maps/<name>.bsp` and packs that BSP, its `.mf` and the `.map` itself into
`target/aces/map-<name>.pk3`. Neither the `.map` nor the BSP is committed: a terrain's `.map` is
over the 100 MB a file here may be, and compresses to about a tenth of it in the pk3. quemap packs
the `.map` because it lies outside the data dir.

A map's other files are kept by kind, in a directory of its name: `charts/<name>/` holds its chart,
terrain map, grass mask and the grid of whose ground each place is on, `teams.dat`;
`textures/<name>/` its ground, the material `<name>/ground`; and
`scenarios/<name>/` and `mapshots/<name>/` the same. The client game reads the masks and the ground
from these paths when a scenario's `misc_vegetation` and `misc_grass` name none.

A scenario's file name says what it is, and each menu lists only its own kind:

- `_<part>.ent`: a part, which the editor imports into a scenario, and no one plays.
- `multiplayer-<name>.ent`: a match, which Host and the vote for the next match list.
- `sortie-<name>.ent`: the Sortie page's, which copies `sortie-template.ent` to `sortie-tmp.ent` and plays it.
- `campaign-<nation>-<date>.ent`: a mission of a campaign, which the Campaign tab alone lists. Some are written by
  `scripts/aces/campaign.py`, and say so at their head: change those there.

A scenario's mapshot takes its whole name, `mapshots/<map>/multiplayer-<name>.jpg`. A name with none of these, as a
player's own, is a multiplayer match's.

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
  `target/aces/maps/*.bsp`, `*.mf` or `*.map`.

After a rebake, check the pk3: `unzip -l target/aces/map-<name>.pk3` MUST list exactly
`maps/<name>.bsp`, `maps/<name>.map` and `maps/<name>.mf`.

## Constraints that live outside this repository

- **BSP format changes pair releases** with the engine's, as in `quetoo-data`.
- **Map doc names are read by quemap.** `docs/maps-<name>.txt` and `docs/maps-<name>.license.txt`
  are spelled in `../quetoo/src/quemap/manifest.c`.
- **The game's Credits page is `docs/credits.json`.** Whoever's work goes into `target/aces/` is named there, in the
  same commit, as their terms ask to be: `scripts/aces/checkcredits.py` finds what is not covered. The page is
  `CreditsViewController` in `../quetoo`.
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
