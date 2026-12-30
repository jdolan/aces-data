# acesmap

`acesmap MAP.xcf -o MAP.map` builds a map: its `.map`, its charts and its pictures, in one process. Step 1 of `plans/acesmap.md`.

- The settings are `<map>.json` beside the `.xcf`: what the map's lines in `src/aces/maps/Makefile` hold, under their names in lower case.
  `$(GAME)` and `$(IMAGES_DIR)` mean there what they mean in the Makefile. Cappy's and Verdun's are written; a map that sets something `flow.py` does
  not know yet (blocks, houses, a survey, ruins) is refused, not built differently.
- `flow.py` is the build as data: `build(name, settings, dirs)` returns the steps in order, each a pipeline of stages (a program of quetoo's tools and
  its arguments). Nothing is run there. `tests/test_flow.py` compares it with what `make -n -B <map>` prints (`tests/golden`).
- `acesmap.py` runs them: each stage is its tool's own `main()` in this process, with the map text that the stage before wrote on its standard input.
  The images that the steps make for one another are in a folder of the run's own, removed at the end (`--keep` or `--work` leave it).
- The tools are quetoo's, `--tools` (default `../quetoo/src/tools`, the sibling checkout). They stay there until step 6.

```
acesmap src/aces/maps/cappy.xcf -o build/aces/maps/cappy.map --steps images,ring-heights,map     # the .map: Cappy 1.7 min, Verdun 6.6 min
acesmap src/aces/maps/cappy.xcf --steps ground-summer --pixels 1024 --out build/out --work build/acesmap-cappy   # one picture, to try
acesmap src/aces/maps/cappy.xcf --dry-run                                                          # the steps
python3 -m unittest discover -s tools/acesmap/tests                                                # the tests (quetoo's venv has numpy)
```

Steps: `images`, `ring-heights`, `map`, `terrain-chart`, `grass`, `chart`, `teams`, `ring-world`, `treeline`, `ground-<season>`, `ring-<season>`.
Run a later step alone and it reads what an earlier one made: from `--work` for the images, from the game's folder (or `--out`) for the charts.

## The Makefile

`make` in `src/aces/maps` builds each map that is not current, one at a time: `acesmap`, then the root Makefile's .bsp and pk3 (its stack limit, quemap's
"Empty map" and its check that the pk3 holds the map and nothing else), then `<map>.lock`. A map is current when `inputs.py <map>` equals its lock:
the checksum of the contents of its .xcf, its .json, what the .json names beside them, the scenario parts it lies along, `buildings.json` and the
ground's material. Dates play no part, so a fresh clone and a `touch` build nothing, and a changed painting or setting builds that map alone. A tool's
change builds nothing: `make rebuild-<map>` does. `make -f Makefile.authoring <target>` is what was left of the old Makefile: roads, railways,
aerodromes, bridges and their checks.
