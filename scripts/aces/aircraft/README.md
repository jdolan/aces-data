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

Every still model ships with its ambient occlusion baked into its vertices, by `tools/aircraftfu/convert/acocclusion.py`, which uses
quetoo's `aofu.py`. **Bake last, what ships.** Whatever writes an OBJ again drops its greys, so run
`tools/aircraftfu/convert/acocclusion.py <aircraft>` after it: the conversions that write into `target/` end with it, as do
`artillery.py`, `balloon.py`, `windsock.py`, `shell.py` and `hangar.py`, and one that writes to `build/` needs it once
its models are copied over and split into their parts. `--all` bakes every still model but the card trees and the grass, whose
corners are all in the open, so that there is nothing to shade.

`../achinge.py <aircraft> <part> ...` comes before it, for a control surface that ends square at its hinge, in a flat
wall that lies on the wall of the wing or tailplane it hangs on: held over, its corners swing clear and that wall
shows in the gaps, a strip that stands still while the surface turns. It lays a half-round in the wall's place, about
the line midway between the skins, and moves the part's pivot and axis in `aircraft.json` onto that line, so that no
gap opens at any angle. It reads the wall and the skins' edges from the OBJ; a surface built another way (a bevelled
nose, as the SPAD S.VII's elevator has, or one that is round already) it refuses or leaves. The ailerons of the Nieuport
17, the SVA, the Pfalz D.III, the Albatros D.I and the Fokker D.VIII are by this. The SPAD S.XIII's elevator was the
first, by its own `spad-s13/hinge.py`, and is no longer round to its skins: a round that large closes the hinge, and the
skins read as one sheet that bends. Its skins now stop 10 mm short of the hinge line, behind a dark groove, with the
round inside it.

`../acmend.py <aircraft>` comes before it too, after `../acweld.py`, for a model whose source leaves things hanging
in the air, as all eight of mgg8's do (Jay, 29 December, of the Sopwith Dolphin and Pup): an undercarriage leg that
ends short of the fuselage is carried into the body nearest it, with the block it ends in and the wires made fast
there; a wire that comes out of a wing and ends in the air beyond it is cut back into the wing; one that stops short
of a body is carried on into it; one that stops beside a horn or a lug is made fast to it; one that ends in the air
beside the fuselage is led into it. It finds the rods by their shape (closed tubes of long narrow triangles,
whichever part files they lie in), and mends only those of the materials in the aircraft's row of `MENDS`, so that
an engine's pushrods and a gun's barrel stay as they are; `--report` lists the ends that hang loose and mends
nothing. Write a new aircraft's row from its report, and look at each mended end in a picture, before and after: a
verdict is a measurement, and what an end was meant for is not in the model (a cable carried by its fitting to a
horn reads as poking out of the fuselage; a short strut carried by its end alone is skewed). What only one aircraft
needs is in a `mend.py` of its own (`sopwith-dolphin/mend.py`: its wing roots, its radiators' frames, its fin's
slots), which runs first. `../acnose.py <aircraft> --line` then cuts the faces that the edge of the nose's paint
crosses along that edge, so that the metal's finish ends where its paint does and not in teeth, a face in and a
face out. Where an aircraft's finishes give each face to a material whole, by its middle, and a row of faces
straddles the material's edge, the edge is in teeth as well, with nothing to cut: `../acteeth.py` gives the material
each face that has it on two sides, called by the aircraft's `mend.py` (`sopwith-pup/mend.py`: the plywood decking
against the cowl; `sopwith-snipe/mend.py`: the rims of the hub's plates). Where the source itself ends a panel by
whole faces along a line that its rows of faces do not follow, the edge goes in steps and no face is a tooth:
`acteeth.level()` cuts the faces along the plane that the edge follows, and gives each piece on the wrong side to the
other material in its neighbour's paint (`sopwith-snipe/mend.py`: the metal nose against the canvas). All of them mark
what they change, and change it once. `../acteeth.py`, run by itself, mends nothing and lists such edges for the whole
fleet, the worst first: read it before an aircraft is called finished, and look at what it lists before mending,
since a part's own shape (a windscreen's frame, an engine's fins) steps as well.

`tools/aircraftfu/convert/acthin.py <aircraft>` comes after it, for every aircraft (Jay, 28 December). It only takes triangles out: no part
is dropped, and no corner is moved. Each part is looked at alone, so a wing that is torn off uncovers nothing that
went: from 600 directions far off; from beside it, 0.5 to 4 m off, wherever something was not seen from far off, as
a wing or a hull hides from afar what shows from two metres; and from the pilot's eye and the bomb sight, wherever
the seat and the head put it. It takes a few minutes. Thin an aircraft from its last OBJs, any later bake included.

`--join` does more, and moves corners. The fleet's first thirteen were thinned with it (its header names them), and
no other should be. It takes out the repeats, the
triangles that nobody can see and the corners that a flat area does not need, closes the hairlines in the skin that
`../acweld.py` welds, and carries each vertex's grey. A model whose skin is sheets with an inner face upon each, as
the Siemens-Schuckert D.IV's bays of fabric are, hides the hairlines between its sheets behind the inner faces,
which go: name its skin's materials in the script's `SKIN`, or the sky shows along every rib. The surface stays
within a fifth of a millimetre of where it was, and each run says how far it came. A hinge is left as it is
modelled, its gap open, and what shows through the gap stays; `--lips` lays a lip under each hinge line instead, as
the Caudron G.4 has. A corner that meets another part, as a wing's edge meets its aileron's, is neither moved nor
taken out, so the two go on sharing their corners. What is seen on one side of the aircraft stays on the other
too, and so does a triangle of 10 cm2 or more that borders a seen one. Each part is looked at with its company, the
parts it is fixed to and the control surfaces that hang from it, so thin an aircraft whole. A thinned OBJ is marked,
is not thinned again, and `tools/aircraftfu/convert/acocclusion.py` leaves it as it is.
The pilot's eye is looked from more closely than any place outside, as it is where a player looks for the whole
flight: from where the `model.cfg` rests it, at the scale of the game's zoom, and from some thousands of places
within 20 cm of that each way, as the seat moves and the head leans, until more places find next to nothing more.
Only a place in open air is looked from, but for where the eye rests: one that the head reaches from there
through no surface, with no surface that faces it within 5 cm. From inside a wall, or with a skin that near, which
the game cuts away, the view is broken whatever the model holds, and nothing is kept for it.
From there the airframe is seen alone, and every part that is fixed to it behind its company; nothing within 5 cm
of the eye hides anything, as the game does not draw it; and no hairline is shut, so what shows through a slot or
a crack from the seat stays. The Sopwith Snipe's gun jackets lost their inner faces behind the louvres while a
slot of a millimetre and a half was shut as a crack is, and showed the sky from the seat. The bomb sight of an
aircraft that has one (`bombSight` in its `aircraft.json`) is looked from in the same way, as others see the aircraft.
Thinning is the end of the line: the recipes that paint a model read its triangles, and paint a thinned one
differently, so an aircraft's `rebuild.sh` stops at a thinned model. To change anything earlier, bring back the
OBJs from the commit before it was thinned (its `NOTES.md` names it) and rebuild.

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

`<aircraft>/convert.sh [OUT ...]` converts one aircraft with `tools/aircraftfu/convert/ac2obj.py`, at full detail and with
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

- `merge_glass.py` adds a conversion's glass to a committed airframe, without changing a line of it.
- The tools that the recipes call are in `tools/aircraftfu/convert/`: `acturn.py` writes a turned copy of an AC3D
  file, with its objects' locations baked in; `hubsplit.py` splits a combined propeller into blades and hub;
  `disc.py` and `spindisc.py` make a propeller disc; `normalgen.py --jobs <aircraft>/jobs.py JOB...` writes the
  aircraft's tangent-space normal maps; `upscale.py [--size N]` upscales a texture with Upscayl, capped at 2048
  px or at N (each aircraft's `upscale.sh` or `runup.sh` runs it over its textures); `halve.py` halves a texture.

## Buildings

`../buildings/build_all.sh [name ...]` converts each building from its downloaded source with
`convert.py` and `objio.py`; `build_fg.sh` does the farm buildings from FlightGear's models, once
they have been through `ac2obj.py` into `raw/` in the sources folder.

## Low-poly models (#1367)

`lod.py <aircraft>` makes the `<part>-lod.obj` of every part that stays, drawn past 1 km, and gives `model.cfg` its
`{ "type" "lod" "distance" "1000" }`. Run it with the python of `~/Coding/aces-sources/lod/venv` (meshoptimizer, numpy; `lod.py`
sets the ctypes signature the package leaves out). Read its docstring: what goes, what is fused, what it keeps. An
aircraft whose materials need more deleted than the common patterns names it in `EXTRA`.
`~/Coding/aces-sources/lod/lodview.py` (blender -b -P) draws the full and the low aircraft side by side at 1 km.

## Wires and struts in the distant models

`lodwires.py` takes the wires (flying, landing, bracing and control wires), control horns, turnbuckles and collapsed wire sheets out of every `-lod.obj` and `-lod2.obj`, by the thickness, length and material of each loose piece; run it after `lod.py` and `lod2blender.py`. `lodstruts.py` puts back, from the full model, the struts and undercarriage legs that the simplifying lost, for the aircraft named in its `AIRCRAFT`.

## The distant models' chain (lod-wires)

One aircraft, from `main`'s `-lod` and `-lod2` files, run with the python of `~/Coding/aces-sources/lod/venv`:

1. `lodwires.py <a>`: wires, rods, horns out (`--check` lists what is left; propeller parts are skipped).
2. `lodsym.py <a>`: the 256 m parts mirrored, left to right.
3. `lod2blender.py <a> --target=N` with `LOD2_MODE=collapse` for the small aircraft and `slab` for the big bombers (slab faces are cut into 1 m cells, each keeping its piece of the picture; `LOD2_FLAT=1` takes flat colour in a marking instead), then `lodwires.py`, `lodsym.py <a> --level=-lod2`.
4. `lod2gen.py <a>`: bars for struts, an exhaust bar, wheel prisms. `lodbox.py <a>` puts a box for each airship car.
5. `lodsheet.py <a>`: two sheets on one plane (a rudder drawn twice) are parted by 1.5 mm, so that the back does not show black. `--check` counts, `--lod2` leaves the 256 m parts alone.
6. `lodwires.py <a>`, then `lodlegs.py <a>`: a wheel that touches nothing that reaches the airframe gets legs (the full model's tubes, else a bar to the airframe above it). `--check` lists the wheels that hang.
7. Gates: `lodwires.py --check`, `lodlegs.py --check`, `lodsheet.py --check`, `checklod.py --render`, `checklod.py --render --span=80` (the plain `checklod.py` is not a gate at 768 m). `lodcolour.py` compares the colour by place, full model against distant one; it is a list to look at, and lists faces of a cross as it lists a lost colour.
