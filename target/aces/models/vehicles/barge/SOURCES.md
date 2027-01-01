# The péniche barge

`barge` is a Freycinet péniche, the standard canal and river barge of France and Belgium, 38.5 m by 5.05 m, built from 1880 to
carry 300 tonnes. The model is "peniche" by JohanC, from Sketchfab:
https://sketchfab.com/3d-models/peniche-f00ac841ac38495aa1bdf763d342e287

It is licensed CC BY 4.0 (http://creativecommons.org/licenses/by/4.0/): credit JohanC, "peniche", from Sketchfab, and Aces: Wind in
the Wires for what was changed. `scripts/aces/rivervessels.py barge` makes the folder; Blender does the cutting
(`scripts/aces/vessels/barge_bl.py`):

    src/tools/.venv/bin/python3 -I scripts/aces/rivervessels.py barge
    scripts/aces/lodmodels.py vehicles/barge       (with the LOD venv)

| File | SHA-256 |
|---|---|
| `peniche.glb` (15,596 triangles, one small picture, unused) | `1f0dea7a17c390751185f45b4d6e96112965a784590e04ac7d17df573a8882c8` |

## What the script changed

- A barge of 1914 is towed and has no engine: the water, the wheelhouse and its glass, the exhaust, the railings, the chairs and
  table on the cabin's roof, the ladder and steps, and the propeller are left out. The low cabin aft, the hatch boards, the bollards
  and the fenders are kept. The hull's inside is a skin of its own, and a big rudder with a tiller is new, made of boxes.
- Scaled 1:1 and turned to the game's axes, origin at the waterline amidships. 8,894 triangles.
- Every picture of the folder is ours, as the tug's, with a normal map and a specularmap: tarred black sides, weathered decks, hatches
  painted grey, a cabin of painted boards. The tarpaulin over the hold carries the teams' marks, and is burnt in `wreck.skin`.
