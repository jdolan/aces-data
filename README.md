# aces-data

The game content for Aces, a First World War flight game built on the
[Quetoo](https://github.com/jdolan/quetoo) engine.

## Layout

| Path | What it holds |
|---|---|
| `target/aces/` | What ships: the `aces` game directory the engine loads |
| `src/aces/` | Map sources: heightmaps, terrain maps and hand-placed entities |
| `scripts/aces/` | Conversion scripts for aircraft, liveries, pilots, scenery and seasons |
| `scripts/map-fu/` | Map source fix-ups run before each compile |

## Installing for development

The engine reads its data from `/usr/local/share/quetoo`. Link this checkout's game directory
there, beside Quetoo's:

```sh
ln -sfn ~/Coding/aces-data/target/aces /usr/local/share/quetoo/aces
ln -sfn ~/Coding/quetoo-data/target/default /usr/local/share/quetoo/default
```

## Building maps

```sh
make -C src/aces/maps     # each map whose inputs changed: acesmap (the .map, ground, charts), the .bsp and the pk3, from <map>.xcf and <map>.json (needs GIMP 3)
make                      # each build/aces/maps/*.map, compiled and packed with its BSP into a pk3
make manifest             # target/aces/manifest.mf
```

`AGENTS.md` records the rules that fail silently.
