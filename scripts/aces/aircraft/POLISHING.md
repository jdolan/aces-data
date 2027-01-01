# Polishing an aircraft

For anyone who takes a converted aircraft the rest of the way, or who adds a new one. `README.md` beside this file
explains conversion; an aircraft's own `NOTES.md` says how to rebuild it and what is left to do on it. This file holds
the rules, the traps that others fell into, and the scripts worth borrowing. Keep it short: a lesson goes here, in a
line or two, in the section it belongs to; a long story goes in the aircraft's `NOTES.md`.

## The standard

The **Nieuport 28** and the **Fokker D.VII** are the two to hold pictures beside, from the same angles. They are to look
at: copy nothing from the N.28 or the SPAD S.XIII into another aircraft. A review fails on any one of these:

1. **Materials.** Fabric, painted wood, bare wood, bright metal, blued steel, brass, rubber, leather and radiator core
   are each a material of their own, from the shared set where it fits. No engine part, gun or strut wears the fabric's.
   Never drop a part to save one.
2. **Maps.** Every material has a normal and a specular map at its diffuse's size. `acmaps.py --list` prints nothing.
3. **Nothing stark.** No part flat white or flat black; a gun shows its shape, a cowl looks like metal, a ring sight
   isn't white noise. Two things are black on purpose: a tyre, all round, and a ring sight, as black as its gun.
4. **Wood.** Grain runs along each strut and spar, at true scale.
5. **Sharpness.** Nothing stretched. Crosses, roundels, numbers and lozenge have clean edges from as near as the viewer
   goes. 2048 for a single-seater, 4096 for the big ones where 2048 shows.
6. **Paint.** No fans, wedges, ticks or zipper seams from the weathering. No ghost of another pilot's markings under a
   livery, in the normal and specular maps either. The default is a plain machine of its nation.
7. **Shape.** No saw-teeth, spikes, holes, loose wires or floating struts. Propeller and wheels turn about their
   middles (`acaxes.py`). Nobody sees into a wing from the cockpit. A control wire meets the hole it leaves by.
8. **Cockpit and crew.** Nothing pokes through the skin, the pilot included. The board has instruments that can be read
   and stands on a bulkhead. The gunsight's view is clear.
9. **Every livery**, not the default alone.
10. **What Jay has approved or tuned stays**, in the recipe too, so that a rebuild keeps it.

## How to work

- Work in a worktree and a branch of your own; touch your aircraft alone: `target/aces/models/aircraft/<name>/`,
  `scripts/aces/aircraft/<name>/`, and `<name>.py` in `surfaces/`, `detail/` and `liveries/`. A shared script or
  material needs a word with whoever owns it. `aircraft.json` changes only for what your work moves, never how it flies.
- Change everything by script, so that a rebuild gives the same files: run it twice, and the second run changes nothing.
- Never press Save in the viewer, and never edit `manifest.mf`.
- Python is quetoo's `src/tools/.venv/bin/python3 -I -B` (numpy, scipy, Pillow, cv2). Sources are read from
  `ACES_SOURCES` (`~/Coding/aces-sources`) and never changed. Download no models or textures.
- Order of work, what shows most first: anything broken (holes, saw-teeth, one ace's markings on the default, ragged
  crosses) → materials (engine, guns, struts, tyres, wires, exhausts off the fabric) → nose and cowl → fabric and
  plywood (smooth) → markings and lozenge → propeller, wheels, tyres → cockpit.

## How the engine lights a surface

Most mistakes come from here.

- Specular colour = the specmap's RGB, the surface's reflectance at normal incidence, sRGB-encoded (paint, dope, wood and
  rubber about 59 of 255, bare steel about 0.55 linear, aluminium 0.9). Sharpness p = (1 + `specularity` × specmap alpha)^4,
  and the highlight is normalized by (p + 2) / 8, so a tighter lobe is brighter.
  `roughness` scales the normal map.
- The viewer's sun is strong: **a mid grey (140) reads near white.** Metal wants a base far darker than paint looks,
  with a higher reflectance and a broad highlight. The viewer uses the game's light, so judge brightness in it, not in a render.
- Grain a texel or two across, in colour, shine or relief, sparkles from a few metres. Keep metal smooth: broad
  clouding, a faint streak along the part, real features (rivets, seams, fins). Check a texel's world size: "fine"
  noise on a small face becomes centimetre blotches.
- A flat map with no specmap flares on pale surfaces. Every material has both maps.
- A model draws at most **64 surfaces**, and **each `usemtl` block is one**: a script that moves faces appends blocks.
  Gather each material back into one block afterwards (`sopwith-camel/finishes.py` `gather`).

## Looking, and the photographs

`scripts/aces/tools/` (macOS):

- `shot.sh <out> <label> <checkout>/target <aircraft> "yaw pitch zoom" ...`: pictures from the game's viewer, e.g.
  `"90 4 0.5"`, or `"/rfc 55 30 0.45"` for a livery. Yaw 0 is head on, 90 the right side; zoom under 1 is closer. The
  viewer turns about the model's middle, so below 0.3 the nose leaves the frame except at yaw 0 to 15. It refuses while
  the user plays, waits its turn, and uses a scratch write directory. Never launch the game another way.
- `views.sh <checkout>/target <aircraft>`: the fixed ten angles, one per livery, and the pilot's view; `views.sh - nieuport-28`
  for the standard beside it.
- `heavy.sh <command>`: a queue for `acsurfaces.py build`, `acdetail.py build` and upscales when many are running.
- `photo.sh <url> <file>`: one photograph at a time, in a queue shared by all who ask; it backs off when a site says so.
- `faces-under-texels.py`: which faces sample a rectangle of a skin (a hard shape the clean sheet lacks).
  `faces-toward-pilot.py`: what faces the pilot, unlit (dials behind their board). `objparts.py`: the connected parts of
  one material in an OBJ.
- `aircraftfu.py <name> --cockpit --screenshot` (quetoo `src/tools`): the pilot's view in seconds, with no game.

**Photographs settle ribs, colour, finish and which parts are bare metal or wood.** Jay: "we should lean on modern
color photos where available". Before settling a colour, look at six or more good ones, of two machines where two exist
(one restored machine may have been repainted), and search again for each part in doubt. Museums' own pages, replica
builders, Flickr, airhistory.net and Commons (list a category; its search is often busy). Keep them with a `sources.md`
in `ACES_SOURCES/photos/<aircraft>/`, outside the repository. **Look only: copy no pixel into a texture.** With no good
photograph, leave the fleet's defaults.

## Traps, and their cures

### Rebuilds

- A build writes every `.mat` from the recipes' defaults, Jay's saved values too, and raises the roughness of glass and
  dials from 0. The files Jay has tuned are listed in `scripts/aces/acsaved.py`, which puts back the committed roughness,
  specularity; each of those aircraft's builds runs it last. After a single step, run it yourself:
  `acsaved.py <aircraft>`. When he saves another file, commit it and list it there. Older saved values are in the
  recipes' `MATERIALS` rules or kept by the build itself (`sopwith-camel/rebuild.sh`). After every build:
  `git diff -- '*.mat'`.
- A part split off the skin takes the recipe's default `.mat` values, not the skin's saved ones: copy the source's.
- `set -euo pipefail`. A step piped into `tail` or `grep` hides its failure; read the log's last line, not the pictures.
- Don't edit a script or recipe that a build has yet to read: bash reads a script as it runs, and a queued build reads
  its recipe when its turn comes.
- A finishes script skips what it has moved. To test a changed rule, restore the OBJs from the commit before your first
  (not from main once you have merged) and run it twice. Print the pieces first (count, box, parts); ten lines of
  output settle most rules.
- Once the recipe's `DROPS` lists the parts a script moves, `source_objects` no longer returns them: reset
  `recipe.DROPS` inside the script. "UVs are not the OBJ's (IoU …)" means the skin is used unlike its source:
  `rewooded=True` on that skin, or add to `DROPS`.
- acleather.py's block sits after a mark at the OBJ's end. Read and write with `rewood.read_obj`/`write_obj`, which keep
  it last (`read_obj` stops there); count only `vt` before the mark when you number new ones. New `v` lines need the
  three grey values the others carry, or `rewood` fails and check_aces asks for a bake. Run `acocclusion.py` last.
- Drop only `usemtl` lines when you remove empty groups (`materials.emptied`), not comments or `v` lines.
- Every `.mat` in the folder needs a `MATERIALS` rule (full match, first wins; a glass rule before `texture_*`); a
  dropped material's left-over `.mat` stops the build. A new livery needs its rule too (`texture-.*`).
- A texture name that main has in another format wins over yours in the viewer (`propeller.png` over your
  `propeller.jpg`): give the material a new name.
- Maps are made at the size of the clean skin in `src/aces/aircraft/<name>/`: enlarge both that and the shipped one
  before going to 4096, and double `rect`s in the recipe, which are in sheet pixels.
- `acdetail.py build RECIPE` with no skin, after a finishing script, overwrites its pictures: name the skins. Building
  one skin rewrites every livery's `.skin`: rerun whatever appended lines to it. `acsurfaces.py mats` alone writes over
  the detail pass's values.
- `acgunmetal.py` appends `vt` lines and reads `gun.jpg` (keep it). `acweapon.py` fails on a second run without a fresh
  conversion. `acborrow.py` finds its Spandaus by material, so moving them off it makes a second pair.
  `acround.py` with no name does every model: pass one, and `--dry-run`.
- **A function that holds colours changes every caller's next rebuild.** `../acpainters.py`'s wood and dope painters
  take the colours as arguments: name yours in your own script. Its metals, and any change to how a painter draws,
  reach every caller. Never borrow a painter from another aircraft's folder. Before reporting, `git diff --stat main`.
- **Before deleting a material's files**, `grep -rl 'usemtl aircraft/<yours>/<name>' target/aces/models`: other aircraft
  wear it. So does a conversion that reads another aircraft's built files: copy what you borrow into your own `src/`.
- Run `check_g_aces` without `CK_FORK=no`.

### Ribs and relief

- **Broad dark bands along the ribs** are the ridges clamped at `RIB_LIMIT` (30° drawn = map slope × roughness).
  Lowering `strength=` or `scale=` does nothing until a ridge is below the limit. Set `RIB_LIMIT = 12..18` in the
  aircraft's surfaces recipe, naming the photograph (some want 3 to 10), then build surfaces and detail. To try a value
  without a build: a scratch copy of the folder with the skin's roughness × N/30.
- Rudder and fin ribs read four times as strong as wings (upright, in the sun): `ridge(ROUGHNESS, 0.12..0.33, …)` there.
- Stucco on fabric, pebbled plywood, rippled tail: the source's painted mottle raised as relief. Lower the class's
  `detail` in the recipe (fabric 1 to 5, ribbed 1.5 to 3, plywood 1). When metal or wood looks like stone, take relief
  away. Cloth woven like sacking: `weave=0.008, tint_weave=0.008`.
- acdetail's chips each have relief, which reads as pocked concrete on painted sheet: `wear=` and `relief=` on the skin.
- A tiling sheet laid face by face turns its slopes from face to face (flecks in a highlight): give it no relief and
  put its pattern in the shine. Same for JPEG blocks in a glossy cowl. Save normals with `acmaterials.save_jpeg`.
- Faceted cowls and leading edges: average the normals across edges under 50° (`smooth` in several finishes scripts).
  Do it once, as faces are first moved, or the rebuild never settles.

### Weathering (acdetail)

- **Dark ticks and speckle under the wings and on the belly behind the wheels are the wheels' mud**, not oil or grime:
  after `places()`, `for wheel in WHEELS: wheel['amount'] = 0.15`, or `WHEELS = []`.
- Brown blots and streaks: `GRIME` (0.2 to 0.5, or `grime=` on a skin or region), `OIL` (0.25 to 0.4), oil weeping about
  an engine (`for e in ENGINES: e['weep'] = 0.25`), exhaust soot (`EXHAUSTS`). Look at the clean skin first: much of
  what looks like weathering is painted there, and much that looks painted is weathering.
- Grey clouds half a metre across on a clean finish are the "shade" layer: `SHADE` below 1.
- White or orange flecks are chips: `wear=0.25, scratches=0.25`. A thin square outline in a roundel is a repair patch:
  `PATCHES = 0`. A clean varnished skin that reads as suede: `PATCHES = 0`, low `OIL` and `grime`; class it `wood`, not
  `lacquer` (which glints white on every grain).
- Weathering mirrored about the centre line reads as an ink blot on a deck: `mirror=False` on the skin.
- A line, a zipper or teeth down a spine or a rim, where faces lie along the edge of their chart: run `acbleed.py`
  after the detail build (`raf-se5a/rebuild.sh`). It takes the texels on a face's very edge for the face's own, so
  where the build leaves those in the sheet's ground it carries the ground outward: fill that band by hand
  (`raf-se5a/spine.py`).
- A line down the middle of a wing: look at the sheet (a painted panel seam: N.28, `heal` in its convert.py), then at
  the mesh (a gap: Siemens D.IV, `close`), then at what is laid by place (a rib tape or a bolt's join on the centre:
  D.Va, lozenge.py). To mend a shipped JPEG and leave the rest of it alone, `jpegtran -drop` the blocks over the flaw,
  encoded with the file's own tables and subsampling.
- Two faces on one patch of a sheet can't be painted apart. Parts that share texels (a triplane's undersides) get
  `placed=0` in a `regions` entry, drawn round those parts alone. Faint broken shapes in the grime, angular as
  triangles, are such texels with no `placed=0`: their places jump from one part to another.
- A hard dark shape on a sunlit side is often a cast shadow (the pilot's head, a pipe): find what casts it first.

### Materials and finishes

- Shared `aluminium` and `steel` glare or sparkle on thin rods and cowls; `casting` reads as grey steel but as stone on
  large parts and black on thin tubes; `engine` rusts into camouflage on a plain block (use `enamel`); `gunsteel` on
  wires reads as thick cord. An own flat tile with no relief often passes where a shared one fails.
- A dark metal or black with any blue in it reads navy in shade. Black paint at (22,23,25) loses its shape in shade:
  (33,34,36) to (54,55,58) shows it. A dull black that the sun turns brown needs its specular low (14) and gloss high
  (110). A cross's black on a glossy hull wants its own low shine.
- A tile short enough to repeat along a thin pipe must be plain; a repeating tile can't take panel lines or rivets.
- A wheel is split, tyre from cover, at a ring of vertices, not by a face's mean radius (saw-teeth).
- An alpha-tested jacket's holes vanish at a distance (smaller mips average the alpha): colour the hole texels like
  what lies behind.
- A material in `model.cfg`'s `internal` list is drawn for the player's own aircraft alone: no outside part wears it.
- A window that shows painted sky or reads opaque is its `{ envmap sky }` stage, or a skin running on behind the pane.

### Geometry and UVs

- Faces wind either way in converted OBJs: take facing from the corners' normals.
- A hard shape on a wing that the clean sheet lacks is another part's faces on its texels (`faces-under-texels.py`).
  Paint a test colour into a material, or give each UV island its own colour, before chasing coordinates.
- Edge faces with no width on the sheet read as a bar code: give each one point of the surface beside it
  (`albatros-d1/edges.py`). White saw-teeth along an edge are slivers beside pale charts: lap the other paint round.
- Faces with no area on the sheet can't be painted: give them a small material of their own.
- A skin smeared on a deck or belly (drawn from abeam): lay those faces flat into free texels, or paint them plain.
- A two-sided shell on shared vertices bakes the inside's dark onto the outside: `albatros-d1/shells.py`.
- A hull drawn from the inside needs each quad twice (N and -N).
- A propeller with scattered UVs: lay it out afresh, front and back seen along the shaft, or u by depth along the
  airscrew axis so that each face reads the right ply. Judge it on the model: a sheet can look right and the blade not.

### Markings and liveries

- **No swastika in any livery or picture**, though some pilots wore one for luck: a public release could be restricted
  for it. Leave it out in the script, as `albatros-d3/paint.py` `unemblemed` does for Voss.
- Markings in a source skin ghost through every livery in paint, relief and wear. Paint them out of the clean skin
  (`plain.py`s, or `UNDER = {skin: steps}` in the liveries recipe), and paint the default's back as a livery step.
- A livery with no step for a skin wears the DEFAULT's: give it a step that changes nothing.
- aclivery's `select` tests the clean skin, not what earlier steps painted.
- A serial that reads mirrored: both sides share texels; give one side a chart of its own (`nieuport-17` `rudder_sides`).
- Stair-stepped edges on a skin painted by texel: a 0.8-texel Gaussian within the mask.
- Look at every livery at full size, every round. A sheet of thumbnails hides faults.

### Cockpit and crew

- Ray-test from the eye (`model.cfg`'s origin) before building a board (`sopwith-dolphin/sight.py`): dials can sit
  behind a lip or behind the board's face. `faces-toward-pilot.py` shows what faces him.
- A headrest in the head may be a wrong eye: compare `model.cfg`'s eye with `aircraft.json`'s seat (the D.VII has its
  eye 0.12 m behind and 0.865 m above the seat). Elbows through the rim: lower the seat (then check_g_aces).
- A gunner's ring is drawn about the seat: put the seat over the ring's middle, his soles 0.5 m below it, run
  `acarcs.py --write <name>`, then check_aces and check_g_aces. Gunners' guns are modelled at 64 units to the metre.

## Scripts to borrow

Paths are under `scripts/aces/aircraft/` unless they start elsewhere. Laying faces (`move`, `faces_of`, `pieces`,
`lay_tile`, `raster`, `box`) is in `scripts/aces/acpainters.py`, with the engine metals, gun jackets and stocks,
propellers, skids and wheel covers; copy from another aircraft's folder what holds colours.

| You have | Borrow |
|---|---|
| A one-sheet FlightGear model, parts told apart by source UVs | `raf-se5a/finishes.py`; shortest: `ansaldo-sva5/finishes.py`, `nieuport-11/finishes.py`, `fokker-e3/finishes.py` |
| A FlightGear model whose `.ac` names its objects | `raf-be12/finishes.py` (`parts_of`, `metal`, `centre`), `albatros-d1/finishes.py` |
| A FlightGear (Baranger) one-sheet model, cowl cut from the fuselage | `breguet-14/parts.py` (`cut`, `lay_cowl`), `handley-page-o400/finishes.py` (`lay_rods`, `lay_flat`, `lay_tyres`) |
| An X-Plane model with no part names (pieces by face count and box) | `nieuport-17/finishes.py`, `spad-s13/finishes.py`, `pfalz-d3/finishes.py` + `skin.py` |
| A palette model (parts sample colour swatches) | `siemens-schuckert-d4/finishes.py` |
| A converter that bakes its own atlases | `halberstadt-d3/convert.py` (`lay_tiles`, `write_paints`, `rod`) |
| Parts in bands of an atlas | `fokker-d8/finishes.py` (`band`, `move`, `paint`) |
| An mgg8 aircraft's sheet metal on a material of its own, `nose`, to be tuned apart from the canvas | `scripts/aces/acnose.py`, with `also=dict(nose=NOSE)` in the detail recipe: `sopwith-snipe`, `sopwith-dolphin`; a FlightGear skin: `sopwith-camel/nose.py` |
| An mgg8 aircraft (struts and wires in one `fittings` skin) | `sopwith-snipe/finishes.py`, `sopwith-strutter/metals.py` + `seams.py`, `sopwith-dolphin/finishes.py` + `paint.py`, `sopwith-pup/finishes.py` + `pc10.py`; `mgg8.py`, `aeg-g4/spec.py` |
| Coarse source paint painted afresh by place; a night finish | `staaken-r6/night.py`, `aeg-g4/night.py` |
| A surface too large for any sheet; markings on a tiled hull | `zeppelin-l30/convert.py` (`atlas_uv`, `markings_skin`) |
| Flat sides: panel lines, hatches, lacing and frames, drawn by place | a skin's `relief=` in `surfaces/halberstadt-d3.py` |
| Parts that share the fabric's material; shared metals | `materials.py --assign`; `albatros-b2/shared.py`, `finishes.py` |
| Wooden struts from a few texels | `rewood.py` with a table of your own (`caudron-g3/struts.py`, `gotha-g5/struts.py`); own spruce: `sopwith-dolphin/finishes.py` `spruce` |
| A propeller | `acpainters.py` `propeller(paths, woods)`, or your own as `albatros-c3/finishes.py` has; blades laid flat: `albatros-b2/propeller.py` |
| Engines, valve covers, radiators, cylinders | `raf-se5a/engine_bay.py`, `albatros-d1/engine.py`, `albatros-c3/radiator.py`, `acpainters.py` (`cylinder`, `crankcase`) |
| Aileron hit boxes, one to each aileron (`check_aces` refuses open air in one) | `scripts/aces/acailerons.py AIRCRAFT` |
| A Lewis gun, on a wing or a gunner's post: this repository's own, never a source's | `scripts/aces/aclewis.py AIRCRAFT`; its pictures, `aclewis.py --paint` |
| A cockpit with clock faces and no controls | `scripts/aces/acfittings.py AIRCRAFT`: the X-Plane Sopwith Triplane's panel, stick, rudder bar, throttle and trim wheel (`src/aces/aircraft/sopwith-triplane/cockpit.obj`) |
| Hairline cracks, and white slivers in them | `scripts/aces/acweld.py AIRCRAFT`: welds, and repaints faces with no texture place. Look in the game's viewer: the Python viewer hides both. Give the aircraft a row in its `WELDS`; `least` keeps the weld to the skin's large sheets, where markings stand proud of it as small pieces, and `parts` to the OBJs that hold it (the Staaken's hull, three sheets a millimetre apart; mgg8's other fuselages are built the same, and have rows) |
| Bare sheet metal with nothing on it: pits, scratches, scuffs | `acrelief.worn`: the Pup's and the Triplane's `cowl()` |
| A ring sight, or a windscreen with square corners | `scripts/aces/acsights.py`: the Snipe's and the Pup's `sights.py` |
| A flat normal map: plywood joints and pins, sheet-metal seams and rivets, paint's grain | `scripts/aces/acrelief.py`: its TABLE, `ansaldo-sva5/relief.py`, `siemens-schuckert-d4/finishes.py`. A material of roughness 0 shows none. Preview at the roughness the material has: sheet relief over painted seams reads as crumpled foil at 3 |
| Guns, flat or borrowed | `acgunmetal.py`, `acborrow.py` (a Spandau, the Camel's Vickers, the S.E.5a's Lewis), `acweapon.py`; `albatros-c3/stock.py` |
| Gunners' rings, posts and guns on a mounting | `handley-page-o400/fittings.py` (`rings`, `post`, `tube`), `caproni-ca3/guns.py`, `breguet-14/fittings.py` `stanchions` |
| Wires that end in the air, or ribbon wires | `fokker-e3/wires.py`, `albatros-d3/finishes.py` (`wire_of`, `rod`) |
| Spoked wheels from covered ones | `caudron-g3/finishes.py` `wheels`, `breguet-14/fittings.py` `wheels` |
| Instruments, board, bulkhead | `caudron-g3/bulkhead.py` (add to its `AIRCRAFT`), `airco-dh2/board.py` (notched), `sopwith-dolphin/board.py`, `handley-page-o400/fittings.py` `board`, `staaken-r6/board.py` |
| Glass panes that are blind from inside | `staaken-r6/windows.py`, `cabin.py` |
| Crosses: ragged, soft or lost | `fokker-e3/crosses.py`, `albatros-b2/crosses.py`, `albatros-c3/clean.py`, `albatros-d3/paint.py` |
| Plywood or a fuselage drawn afresh, varnished | `albatros-d1/plywood.py`, `ansaldo-sva5/plywood.py`, `albatros-d5/plywood.py`, `varnish.py` |
| Lozenge by place | `albatros-d5/lozenge.py`, `rumpler-c4/lozenge.py` |
| A marked source skin to paint out | `spad-s13/plain.py`, `spad-s7/plain.py`, `albatros-d5/plywood.py` |
| Soft roundels, streaky camouflage, timber-looking cloth | `nieuport-11/mend_skin.py` (`calm`, `roundels`, `timber`), `airco-dh2/skin.py` (`lines`, `rings`, `recolour`) |
| A smeared top deck or belly | `nieuport-11/deck_uvs.py`, `belly_uvs.py`, `gotha-g5/deck.py`, `albatros-b2/smooth.py` |
| Leading edges and nacelle ends seen edge-on by the source | `gotha-g5/edges.py`, `airco-dh2/finishes.py` `edges` |
| A skin laid out again at a set texel density | `handley-page-o400/wartime.py`, `wings.py`; a metal nose drawn by place: `spad-s7/cowl.py` |
| A hand-brushed streaked finish (a livery) | `liveries/fokker-dr1.py` |

## Before you hand over

Take `views.sh`, before and after, and look at each picture yourself. Run `check_aces` (and `check_g_aces` if
`aircraft.json`, `ai.lst`, a `.skin` or a scenario changed) with `ACES_DATA` at your worktree; `acaudit.py <name>` before
and after (its counts are leads, not a target); `acmaps.py --list`. Merge main first, so that what Jay saved in the
viewer is kept. A second look by someone who sees only the pictures, the photographs and this list finds what you have
stopped seeing. Report what you changed, the pictures, what is still wrong, what you couldn't do, and the MB added.
