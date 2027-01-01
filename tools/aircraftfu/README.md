# aircraftfu: from an original model to a finished aircraft

aircraftfu is a baseline import tool: it takes a random model of a plane from the internet to something that flies in Aces and doesn't look terrible.
It does not make a finished aircraft. A person (with scripts, or GIMP) does the rest.

## `aircraftfu --import SETTINGS.json [--out FOLDER] [--no-finish]`

An original in any of four formats (FlightGear `.ac`, X-Plane `.obj`, `.fbx`, `.glb`) and one small settings file, and it gives an aircraft folder
that the game loads and a bot can fly. In order: the pieces, the parts (control surfaces, wheels and the propeller, by name, the format's own
animation, or shape, else a box in the settings), the OBJs, the hinges, `aircraft.json` and `model.cfg`, normal and specular maps (matfu), the checks
(cracks, loose pieces, each surface on its hinge, the wheels on the ground, the seat, the assembled picture), the ambient-occlusion bake, the livery
templates and the thinning. It ends with one report: what was told, guessed and defaulted, which checks failed, what is missing, the triangles. The report
also says plainly what is left for a person: bad unwraps, coarse round parts, missing textures, shared texels, no gun model, wings and tail that can't
break off, the flight figures that are copies of another aircraft's.

A random model is messy: no useful names, odd units and axes, missing textures, one mesh for everything, a million triangles. For each, the tool carries on
with a default and says so, or stops with one sentence on what to put in the settings. It should never end in a Python traceback: where it does, that is a bug in the tool.
It does not make grime, leather, wood, liveries or borrowed parts, and it does not tune what it cannot measure: that is the Flight agent's.

The importers are `importer/ac.py` (FlightGear's AC3D), `glb.py` (glTF) and `xplane.py` (an X-Plane `.acf` and the OBJ8 meshes it names; it runs
`tools/aircraftfu/convert/xp2obj.py`, and the settings' `xplane` list passes that script's own options, `--flatten` for a SketchUp export), behind the one interface in
`importer/__init__.py`. There is no FBX or Blender importer: open an `.fbx` or a `.blend` in Blender and export it as `.glb`, which the tool reads.
The settings: see `importer/example/` for the D.III's and the Bristol's. Every figure goes through one rule: told in the settings, it is written as told
(never scaled) and marked `told`; missing, it is copied from `like` (speeds scaled by the root of the wing-loading ratio for a told mass) and marked
`estimated`. A key that nothing reads is refused, with the nearest known name, so that no told setting is ignored in silence. The keys and their units
(power in kW, speeds in m/s, lengths in metres, masses in kg, fuel in litres) are in `KEYS` in `importer/settings.py`.

The committed files in `target/aces/models/aircraft/` are the masters: `aircraftfu` refuses an aircraft already committed there, unless `--force` is given, and then only in a worktree of your own.

The tools that build and check an aircraft. The conversion scripts themselves are `scripts/aces/ac*.py`, which each
aircraft's recipe (`scripts/aces/aircraft/<name>/convert.sh` or `rebuild.sh`, with its `NOTES.md`) calls in order.
The tools here are the ones that make and judge them. Run them with Python 3 and numpy, scipy, Pillow, pygame and PyOpenGL (check.py, seat.py, probe.py, compare.py and persp.py draw with OpenGL), as
`PYTHON=... bash tool.sh`. Where they need a scratch folder they use `$ACES_SCRATCH` (default `/tmp/aircraftfu`), and
`$WORKTREE` names the checkout whose models they change (default: this one).

## The steps, in order

| Step | What | Script |
|---|---|---|
| 1 Import | the original (AC3D, X-Plane, GLB; an FBX or a Blender file is exported as GLB first) to OBJ in our axes | `importer/ac.py`, `xplane.py`, `glb.py` (over `tools/aircraftfu/convert/ac2obj.py`, `xp2obj.py`); look at it with `convert/acinfo.py`, `convert/render.py` |
| 2 Weld | close cracks in the skin; survey those that remain | `acweld.py`; `seams/fleet.py` finds them, `seams/probe.py` looks at each against a yellow sky, `seams/seams.py`, `seams/cracks.py` |
| 3 Split | control surfaces, wheels, propellers, wings, tail, each its own OBJ | `achinge.py`, `acparts.py`; `convert/hubsplit.py` (hub from blades), `convert/disc.py` and `convert/spindisc.py` (a propeller disc to round blades), `convert/acturn.py` |
| 4 Materials | each part split by material; normal and specular maps | `acsurfaces.py`, `acmaterials.py`; `convert/normalgen.py` with `convert/jobs.py`; `convert/upscale.py`, `convert/halve.py`, `convert/uvraster.py` |
| 5 Hinges | the gap at each hinge, and a surface at the end of its travel | `hinge/gaps.py` measures, `hinge/hold.py` turns a surface, `hinge/aim.py` draws it, `thin/pose.py` |
| 6 Occlusion | bake ambient occlusion into the vertex greys | `acocclusion.py`; `mend/controlbake.sh` says whether a bake is current, `mend/greys.py` and `greysdrawn.py` compare two |
| 7 Thin | delete the triangles that nobody sees | `acthin.py` (see the rules); `thin/again.sh` thins anew from an earlier commit, `thin/putback.py` gives a model what it lost, `thin/superset.py` proves that nothing committed went |
| 8 Check | old against new, from all round, close to, from beside, and from the seat | `thin/check.py`, `thin/seat.py`, run by `thin/alone.sh`; `mend/sheet.sh`, `look.py`, `cracksheet.py`, `side.py` draw the places; `thin/fan.py` fans views at one place |
| 9 Write up | `aircraft.json`, the notes, the figures in docs | `acjson.py`; `thin/again_writeup.py`; the unit tests `check_aces` and `check_g_aces` |

`thin/jay.sh` succeeds, and prints the process, when a game runs that is not an agent's (an agent's has `-w /private/tmp`).
`thin/yield.sh PID` pauses a chain's Python while that is so. `occlusion/` launches a scratch game for before and after
pictures of a bake: it needs a window, so ask first.

## Passes every aircraft takes, and where each goes

These add or repair what every import needs. They go in the recipe, in this order.

| Pass | What | Where |
|---|---|---|
| **Welds** | `acweld.py` closes cracks in the skin; `acmend.py` ties down a leg or wire that ends in the air | on the source's OBJs, before the split |
| **Lewis gun** | `aclewis.py`: the one Lewis gun every aircraft wears | after the parts |
| **Detail** | `acdetail.py` (`classes`, then `detail`): grime, wear and shade over the clean skins and liveries | after `acsurfaces.py` |
| **Bleed** | `acbleed.py NAME SKIN`: paint runs out past each face's edge, so a seam shows no zipper | after `acdetail.py` |
| **Ring sight** | `acringsight.py NAME`: the card as black as a gun, with a dull specularmap | after the finishes, before the check |
| **Maps** | `acmaps.py`: a normal and a specular map for any material that lacks them | last of the materials |
| **Saved finishes** | `acsaved.py NAME`: puts back the roughness and specularity Jay saved in viewAircraft | after everything that writes a `.mat` |
| **Axes** | `acaxes.py NAME` must exit 0: round parts round about the axis they turn on | after the shapes, before the bake |

## If the original's textures are poor

These passes replace the original's artwork. They are case by case, not steps. The Nieuport 28 and the Fokker D.VII came with
fine textures; many FlightGear and mgg8 models did not. **Look at the original's own rims, wood and panels first, and keep them if they are good.**
Reach for a pass only where they are not (an artist would paint them by hand).

- **Leather** (`acleather.py SURFACES`): gives the cockpit's rims a padded roll of their own, material `coaming`, with leather laid along it and a grain
  normal map. `RIMS` in `scripts/aces/surfaces/NAME.py` says where each rim is. Runs before `acsurfaces.py`; `acdetail.py` then treats it as the `leather` class.
  The D.III's recipe calls it.
- **Wood** (`rewood.py NAME`): moves the wooden faces (struts, decking, propeller, boards) off the few texels the source gave them onto the shared
  `models/aircraft/common/pine` or `spruce`, at scale, grain along each part. `woods.py` makes the woods. The surfaces recipe says `rewooded=True` for such a sheet.
  Runs before `acsurfaces.py`, after Leather.
- **The same goes for** `acgunmetal.py` (a flat cut-out gun gets steel), `acborrow.py` (a Spandau, a Vickers or instruments taken from another aircraft),
  `acnose.py` (sheet metal given a finish of its own), `acsights.py` and `acfittings.py` (a sight, windscreen or cockpit built where the source had little), `acunwrap.py`
  and `acatlas.py` (UVs for a model whose paint was lost).

## Rules we learned

- **Hinge gaps stay open.** The gap between a control surface and its neighbour is seen and wanted. No lip, no weld
  across a hinge. Cracks in a part's own skin are closed.
- **Thinning only deletes.** `acthin.py` takes triangles out and moves nothing (`--join`, which also moved corners by up
  to 2 mm and shut hairlines, is how the older twelve were done, and is history). A thinned OBJ is marked
  `# acthin.py: thinned` and is never thinned or baked again.
- **Each part is judged alone**, against itself, from 600 directions outside, then from beside it (0.5 to 4 m off) and
  from the pilot's eye and bomb sight for fixed parts. A look from far off alone loses what shows from close by.
- **Thin from the last commit before any thinning**, later occlusion bakes included. `superset.py` finds a mistake.
- **No dropped parts, no decimation** without Jay's say. A duplicate part may go.
- **The seat check.** Sky that shows through the skin from where the pilot's head can be is a fault; `seat.py` counts it.
  Judge by sky through the skin and by patches, not by raw differing pixels.
- **Triangles are counted as corners less two** (`awk '/^f /{n+=NF-3} END{print n}'`): a file may hold quads.
  The ceiling is **250,000 triangles an aircraft, all in**, cockpit faces included; a model has at most 64 `usemtl` blocks an OBJ.
- **Time one item before a batch**, and run checks four at a time. Over 10 minutes is a message to the Orchestrator.
- **Words:** things are damaged, people are wounded. An aircraft's JSON keeps its published figures.

## Importing the next aircraft: the pattern and the command

The Albatros D.III's recipe is the pattern: `scripts/aces/aircraft/albatros-d3/`. `tools/aircraftfu/aircraftfu NAME` runs a recipe that is written like it,
from the original to the thinned model, with a check and a time after each step, in about 5.5 minutes for the D.III (the bake is 32 s of it, the thinning
119 s, the detail 81 s). `aircraftfu --view NAME` opens the viewer. Run it in a worktree: it writes into that checkout's `target/` and `src/`.

1. **The original first.** Put it in `src/aces/models/aircraft/NAME/` if its licence lets it be public (with LICENSE.txt and CREDITS.md, from the
   licence and the source link), or in aces-data-private under `aircraft/NAME/` if not (`originals.py` lists and copies; it knows the lists). Do not read
   from aces-sources. A recipe finds a file with `tools/aircraftfu/original.sh NAME PATH` (or `original.py`), which tries the public folder and then the private
   one, and says what is missing. An upscale or any other prepared copy goes in the private repository under `aircraft/NAME/prepared/`, with a NOTE.txt.
2. **`convert.sh`** holds what is done once, from the original to the parts: the conversion (`ac2obj.py`, `fbx2obj.py` or `mgg8.py`), the parts and wheels and
   the rest (`acparts.py`, `acwheels.py`, `acround.py`, `acbreak.py`), the leather. It ends by handing over to `rebuild.sh`, as the D.III's does.
3. **`rebuild.sh`** holds what is done again and again: the painting of the sheets, the finishes, the shapes, the surfaces and the detail, the
   fleet's passes that apply (`acringsight.py NAME` is one: look through `git log` for a pass that was run "over every aircraft" and that your aircraft
   would have missed), then the occlusion bake and the thinning, last. A recipe that writes what it paints into `ACES_OUT` or `build/`, and reads
   only the original and the repository, runs from an empty `ACES_SOURCES`: try it so.
4. **Mark the steps.** Give each script a `step()` function and a `step LABEL` line after each command, as the D.III's two scripts do. Under aircraftfu it
   prints the seconds, runs `checks.py` (OBJs, triangles, materials and their .mat files, at most 64 materials an OBJ, under 250,000 triangles) and stops
   after the step named by `--until`. A recipe with no `^step ` line is refused.
5. **Run it.** `tools/aircraftfu/aircraftfu NAME`. If a step is over a minute, say which. If it fails, the failing check says what. Then `git status`: the diff
   of `target/` is the model, and the remake is what ships only when the recipe has been tried against it, as the D.III's was (same vertices, UVs and
   faces as the commit before its thinning; the textures differ a little where the recipe has moved on since they were made).
6. **What to know about the cost.** The thinning is on the GPU and takes most of it: 99 of its 119 s are one function, `draw`, which is 54,889 GPU draws
   at about 1.8 ms each; the reads of the pictures are 4 s and the Python around them under 10. It was profiled and left alone: cutting it means drawing less, which
   changes what is deleted. The bake (aofu, CPU) is linear in the vertices and the directions: minutes for any aircraft. Do not start a thinning while a game
   of Jay's runs.

## The viewer: `aircraftfu --view`

View the aces aircraft as the game draws them, and place each pilot's eye and each seat:

```sh
aircraftfu --view                  # every aircraft; Tab, PgUp and PgDn cycle them
aircraftfu --view 'sopwith-camel' 'spad-*' --screenshot out.png
```

The aircraft are names or globs. `-p PATH` adds a data root to search, repeatable. `--cockpit` starts in the cockpit
view and `--markers` with the eye and gun markers shown; `--yaw` (default 35) and `--pitch` (default 20) are the
external camera's starting angles in degrees. `--screenshot PATH` renders one frame of the first aircraft into a
hidden window, saves it and exits.

The aircraft are the game's roster: every `models/aircraft/<name>/aircraft.json` in the data roots
(`-p`, by default this checkout's `target/aces` and quetoo-data's `target/default`), sorted by name. Propellers,
guns, hit boxes and seats come from each aircraft's own `aircraft.json`; its airframe, propeller
models, `model.cfg` and parts from its model's directory, which is its own unless its `model` names
another's (the D.VIIF, `fokker-d7f`, is drawn as `fokker-d7`). Its crew is the pilot model,
`players/pilot`'s `head`, `upper` and `lower` OBJs in its `default.skin`, drawn whole at each seat, as
the client game seats it; the first seat is the pilot's, which the cockpit view leaves out. The guns'
convergence is `PM_GUN_CONVERGENCE`, read from quetoo's `src/game/aces/g_aces_flight.h` (the quetoo checkout beside this one, or `$QUETOO`).

`V` toggles the external and cockpit views, `M` the eye and gun markers, `B` the hit boxes (the
aircraft's own, its parts' and its gunners', as the game collects them). The arrow keys and `R`/`F`
nudge the eye (`Shift` for coarse steps), `0` resets it and `Ctrl+S` writes it into the model's
`model.cfg`, changing only the eye's origin. Propellers are drawn at rest.

Control surfaces are the `parts` of the model's `aircraft.json`, turned about their hinges as the
client game turns them. `K`/`I` work the elevator (stick aft and forward), `L`/`J` the ailerons
(stick right and left) and `.`/`,` the rudder, a quarter of its travel at a time; `C` centres them.
`N` selects the aircraft's seats one after another, and then the eye again: the pilot's first, then
the rest of its crew's, the figure in it boxed in red and the seat marked (the pilot's is not drawn in the
cockpit view, as in the game). The nudge keys, `0` and `Ctrl+S` then work on that seat instead of the eye,
and the view updates live. Saving writes the seat's `origin` into the `aircraft.json` it was read from,
changing nothing else of the file, and moves the matching seat of the `CREW` table in aces-data's
`scripts/aces/pilots.py` by the same shift, found by matching the seats to CREW's, so that a later run of
`pilots.py` keeps it. An aircraft that `CREW` does not list, which `pilots.py` does not seat, has its
`aircraft.json` alone written; if the table cannot be read, or its entry does not fit the seats, nothing is
written.

`--deflect elevator=1,aileron=-1,rudder=.5` sets them, each from -1 to 1, which is how to take a
`--screenshot` of a surface at full travel. A `--screenshot` renders into a hidden window. The
wheels, which the game turns by the distance an aircraft rolls on the ground, and the wings and tail
it breaks into, are drawn at rest.

It runs with quetoo's `src/tools/.venv` (pygame and PyOpenGL), at `viewer/viewer.py`. Its tests need neither: `cd tools/aircraftfu/viewer; python3 -B -m unittest test_viewer`.
