# acemap

`acemap MAP.xcf -o MAP.map` builds a map: its `.map`, its charts and its pictures, in one process. Step 1 of `plans/acemap.md`.

- The settings are `<map>.json` beside the `.xcf`. A section is the options of one of the tools, as named values, not a command line: `"ground": {"cell": 184,
  "preset": "picardy", "front_relief": 3.55}` is `terrainfu ground --cell 184 --preset picardy --front-relief 3.55`. A name is the option's, its dashes as
  underscores; a value is a number or a word, a list for an option of several values (`"road_width": [6, 8]`), `true` for an option alone, and a list of lists
  for an option given more than once (`"village": [[247, -2069], [-1233, -3493]]`); `$(GAME)`, `$(IMAGES_DIR)` and `$(SRC)/` are filled in. `z`, `band` and
  `ring_z` are lists of numbers. A section names the options of the tools that it is for (`options.py` lists which), and each tool's own parser says what it has, so a
  name it does not know is an error before anything is built: `cappy.json: "ground" has no option "front_relieff" in terrainfu ground; did you mean "front_relief"?`
  A setting that acemap does not have is one too. A command line in a section is refused.
  `$(GAME)` and `$(IMAGES_DIR)` mean there what they mean in the Makefile. Cappy's and Verdun's are written; a map that sets something `flow.py` does
  not know yet (blocks, houses, a survey, ruins) is refused, not built differently.
- `flow.py` is the build as data: `build(name, settings, dirs)` returns the steps in order, each a pipeline of stages (a program of quetoo's tools and
  its arguments). Nothing is run there. `tests/test_flow.py` compares it with what `make -n -B <map>` prints (`tests/golden`).
- `acemap.py` runs them: each stage is its tool's own `main()` in this process, with the map text that the stage before wrote on its standard input.
  The images that the steps make for one another are in a folder of the run's own, removed at the end (`--keep` or `--work` leave it).
- The tools are quetoo's, `--tools` (default `../quetoo/src/tools`, the sibling checkout). They stay there until step 6.

```
acemap src/aces/maps/cappy.xcf -o build/aces/maps/cappy.map --steps images,ring-heights,map     # the .map: Cappy 1.7 min, Verdun 6.6 min
acemap src/aces/maps/cappy.xcf --steps ground-summer --pixels 1024 --out build/out --work build/acemap-cappy   # one picture, to try
acemap src/aces/maps/cappy.xcf --dry-run                                                          # the steps
python3 -m unittest discover -s tools/acemap/tests                                                # the tests (quetoo's venv has numpy)
```

Steps: `images`, `ring-heights`, `map`, `terrain-chart`, `grass`, `chart`, `teams`, `ring-world`, `treeline`, `grounds`, and, for one picture to try, `ground-<season>` and `ring-<season>`.
`grounds` paints the four seasons of the map and of the ring in tiles, and it alone writes the detail map (`textures/<map>/detail.png`) and the borders' lines (`charts/<map>/borders.dat`). A
`ground-<season>` step is the whole painter's and writes neither: `terrainfu ground` refuses `--detail-image` and `--borders-dat`. Name `grounds` for a bake, with the steps before it, and not a
season's own steps.
Run a later step alone and it reads what an earlier one made: from `--work` for the images, from the game's folder (or `--out`) for the charts.

## What a map needs beyond `acemap <map>.xcf`

acemap makes the `.map`, the charts, the grounds and the BSP from the painting and its `.json`. Of what lies beside them, a map still needs these, made by hand or by the
authoring tools (`make -f Makefile.authoring`, `terrainfu`), none of which acemap runs:

- **A ground material**, `target/aces/textures/<map>/ground.mat`, committed: its diffuse (`diffusemap <map>/ground`, `variant summer`), `roughness`, `parallax`, the two grass
  stages. Without one quemap cannot load `<map>/ground` and divides the texture coordinates by a stand-in's size, so acemap refuses the BSP. The **detail stage** (gravel and rock
  under the eye, `detail <map>/detail SIZE`, `color 0.62 0.6 0.51`) acemap adds itself, at the end of the material, if there is none, before the grounds and the BSP, with the
  map's size from its `.json`; a stage that names `<map>/detail` is left as it is.
- **The seasons**: season textures are named `<name>-<season>`, summer's is the plain `<name>`. acemap paints the four of the ground and of the ring.
- **The scenario's parts**, `target/aces/scenarios/<map>/`: `_aerodromes.ent` (with the aerodromes' `aircraft`, or the field is idle), `_world.ent`, `_guns.ent`, `_nests.ent`,
  `_vegetation.ent`, `_roads.ent` and `_rails.ent` (made by `terrainfu roadnet` and `railnet` from `scripts/aces/vehicles/<map>.json` and `-rails.json`; skinfu reads `_rails.ent`),
  and the scenarios themselves. The painting's `roads-aerodromes` and `forest-aerodromes` layers come from `terrainfu aerodromes`.
- **The masks**: a map with a ring gets `vegetation.png` from acemap's `treeline`; one without (`test`) needs it copied from `terrain.png`.
- **A game's folder the quemap can read**: the pk3 is made by the root Makefile in the main checkout, where the installed `aces` link points.
- **Memory and time** (Cappy): the whole bake is about 12 minutes, the tree's peak 23 GB, quemap's 205 s runs beside the grounds, which take 390 s.

## The Makefile

`make` in `src/aces/maps` builds each map that is not current, one at a time: `acemap`, then the root Makefile's .bsp and pk3 (its stack limit, quemap's
"Empty map" and its check that the pk3 holds the map and nothing else), then `<map>.lock`. A map is current when `inputs.py <map>` equals its lock:
the checksum of the contents of its .xcf, its .json, what the .json names beside them, the scenario parts it lies along, `buildings.json` and the
ground's material. Dates play no part, so a fresh clone and a `touch` build nothing, and a changed painting or setting builds that map alone. A tool's
change builds nothing: `make rebuild-<map>` does. `make -f Makefile.authoring <target>` is what was left of the old Makefile: roads, railways,
aerodromes, bridges and their checks.

## Layers

With `"layers": true` in a map's settings the `.map` is written in TrenchBroom's layers, so that one can be hidden or selected when the map is opened: `terrain`,
`ring`, `buildings`, `bridges` and `rails`. A layer is a `func_group` with `_tb_type` `_tb_layer`, a `_tb_name`, a `_tb_id` and a `_tb_layer_sort_index`; its brushes
are its own, and every other entity in it carries `_tb_layer` with the id. quemap reads them and merges a `func_group`'s brushes into the world, after worldspawn's own, in
the order of the file: worldspawn is left with none, and the layers that hold brushes come in the order that they were in.

What is in which layer is the stage that made it: the runner shows each stage's map to `layers.Marks`, and a layer's brushes are worldspawn's up to the count after
its last stage (not counting the map's own sky box, which the ring takes out), an entity is in the layer of the stage after which it first stood. It is done as the
last act of the `map` step, so a map's layers need its whole pipeline in one run.

## Water, rails and bridges from the painting

Verdun's file holds them (a map is converted by `retrofit.py`, once): `"xcf": {"water_depth": true}` reads the layer `water`'s opacity as the water's depth and
`"terrain": {"water_depth": 5}` lays the brushes from it: the heightmap under the water is its surface, the bed lies 5 units under it where the opacity is full. Nothing is
planned, and `terrainfu brushes` says where water stands over its bank. `"rails_grade": "layer"` has the cuttings and banks in the layer `heightmap-rails`, and
`"bridges": "layer"` makes the decks from the strokes of the layer `bridges` (`terrainfu bridges --strokes`, with its warnings) instead of `<map>-bridges.json`.
