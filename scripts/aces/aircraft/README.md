# Aircraft and building conversion

The scripts that rebuild aces's aircraft and buildings from their originals. The originals are
bulky and are not in this repository: FlightGear's AC3D models and XML, the upscales, the
Meshy zips and the building sources live in a folder beside it, which these scripts find through
`ACES_SOURCES` (default `~/Coding/aces-sources`).

To take a converted aircraft the rest of the way, read [`POLISHING.md`](POLISHING.md): the standard, the traps and
the scripts to borrow. The tools that it uses are in `../tools/`.

| Variable | Meaning | Default |
|---|---|---|
| `ACES_SOURCES` | the folder of originals | `~/Coding/aces-sources` |
| `ACES_PYTHON` | the Python to run, with pillow and numpy (scipy for `normalgen.py` and `merge_glass.py`) | `python3` |
| `ACES_OUT` | where a conversion writes | `build/aircraft` (`build/buildings` for buildings) in this checkout |
| `UPSCAYL` | Upscayl's `Resources` folder, for the upscales | `/Applications/Upscayl.app/Contents/Resources` |

Nothing here writes over `target/`: conversions write to `build/`, which git ignores, and what
ships is copied from there once it is final.

## Ambient occlusion

Every still model ships with its ambient occlusion baked into its vertices, by `../acocclusion.py`, which uses
quetoo's `aofu.py`. **Bake last, what ships.** Whatever writes an OBJ again drops its greys, so run
`../acocclusion.py <aircraft>` after it: the conversions that write into `target/` end with it, as do
`artillery.py`, `balloon.py`, `windsock.py`, `shell.py` and `hangar.py`, and one that writes to `build/` needs it once
its models are copied over and split into their parts. `--all` bakes every still model but the card trees and the grass, whose
corners are all in the open, so that there is nothing to shade.

`../acthin.py <aircraft>` comes after it, for a model with far more triangles than show (as the X-Plane Sopwith Triplane had): it
takes out the repeats, the triangles that nobody can see and the corners that a flat area does not need, closes the
hairlines in the skin that `../acweld.py` welds, lays a lip under each hinge line where a wing's skin stops short of
its aileron's, and carries each vertex's grey. Each part is looked at with its company, the parts it is fixed to
and the control surfaces that hang from it, so thin an aircraft whole. A thinned OBJ is marked, is not thinned again, and
`../acocclusion.py` leaves it as it is. Thinning is the end of the line: the recipes that paint a model read its
triangles, and paint a thinned one differently, so an aircraft's `rebuild.sh` stops at a thinned model. To change
anything earlier, bring back the OBJs from the commit before it was thinned (its `NOTES.md` names it) and rebuild.

`../acdecimate.py <aircraft>` comes last of all, for an aircraft that thinning leaves over 250,000 triangles, its
cockpit's with them, which is the most that one may have (Jay, 27 December). Blender collapses each material's
triangles as far as keeps its surface within the limit that the script's `WITHIN` names for the aircraft, in
millimetres: Jay picks that from pictures at two or three strengths, as it changes what is seen. The rims, the
paint's seams, the cockpit that only its own pilot sees and the glass stay as they are, and no part is
dropped. It needs Blender, leaves the GPU alone, and marks an OBJ so that it isn't collapsed twice: to change a
strength, bring back the thinned OBJs.

The instruments and controls that `../acfittings.py` sets in the Sopwith Triplane, Pup and Dolphin are one file,
`src/aces/aircraft/sopwith-triplane/cockpit.obj`, which `sopwith-triplane/cockpit.py` writes and collapses within
0.25 mm, all but the throttle: once, for the three. Each takes it when it is next converted.

## Aircraft

`<aircraft>/convert.sh [OUT ...]` converts one aircraft with `../ac2obj.py`, at full detail and with
its glass. The folder is the aircraft's name in `target/aces/models/aircraft/`. Options and
defaults are in each script's header: some take a mode (`combined`, `blades`, `left`, `right`)
because `ac2obj.py` writes one `propeller.obj` per run, and the blades alone are a second run, from
which `hubsplit.py` takes the hub. `ac2obj.py` only translates what it adds, so the turned copies
that `panel.xml` and `engine.xml` ask for (a compass, nine cylinder blocks rolled 40 degrees
apart) are made by `acturn.py` into `OUT.prep`.

`mgg8.py` converts the aircraft of mgg8's Sketchfab models, which are built alike, each by the
description in its `<aircraft>/spec.py`, and its `<aircraft>/convert.sh` runs it and every step after,
in the data's own directory.

`halberstadt-d3/convert.sh` is the exception: its model is an FBX of a SketchUp model, whose paint
was lost, so its own `convert.py` gives it texture coordinates and paints it, and the script runs
every step after the conversion too (`acwheels.py`, `acround.py`, `acbreak.py`, `acleather.py`,
`acsurfaces.py` and `acdetail.py`), so that it rebuilds the aircraft as it ships, in the data's own
directory.

`fokker-d8/convert.sh` is another: its model, a Blender mesh from Sketchfab, was never painted and has no
cockpit, so its `convert.py` paints it, takes the Fokker Dr.I's cockpit from the shipped `fokker-dr1.obj`,
and the script runs every step after. What it shares with the Halberstadt's (the UVs, the baked paint and
the proved OBJs) is in `../acatlas.py`.

A flexible gun that the airframe models can be lifted out into a model of its own, which the game
draws in its gunner's hands, and a mount whose airframe models none can borrow another's: `../acweapon.py`.
Run it after a conversion, on what ships, as `albatros-c3/convert.sh` runs it; its other aircraft's
conversions write only to `build/`, so run it again if their airframes are shipped afresh. It prints the
`aircraft.json` mount's `weapon`, `post`, `tip` and `pivot`; `hang`, how the gun hangs when its gunner is
killed, is chosen by looking.

- `acturn.py` writes a turned copy of an AC3D file, with its objects' locations baked in.
- `hubsplit.py` splits a combined propeller into blades and hub.
- `disc.py` and `spindisc.py` make an aircraft's propeller disc.
- `merge_glass.py` adds a conversion's glass to a committed airframe, without changing a line of it.
- `normalgen.py --jobs <aircraft>/jobs.py JOB...` writes the aircraft's tangent-space normal maps.
- `upscale.py`, `upscale4096.py` and `upscale2048.py` upscale a texture with Upscayl, and each
  aircraft's `upscale.sh` or `runup.sh` runs them over its textures. `halve.py` halves a texture.

## Buildings

`../buildings/build_all.sh [name ...]` converts each building from its downloaded source with
`convert.py` and `objio.py`; `build_fg.sh` does the farm buildings from FlightGear's models, once
they have been through `ac2obj.py` into `raw/` in the sources folder.
