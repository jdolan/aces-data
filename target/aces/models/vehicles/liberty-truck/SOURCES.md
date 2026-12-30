# The Liberty truck

`liberty-truck` is the US Army's Liberty Class B lorry, in service in 1917 and 1918. It was made by Jay Dolan with
Meshy.ai (https://www.meshy.ai), and given to this repository as a glTF binary, one mesh with one material and three
2048 by 2048 maps. It is Jay Dolan's, and licensed CC BY 4.0 (https://creativecommons.org/licenses/by/4.0/): credit
Jay Dolan, Aces: Wind in the Wires. `scripts/aces/vehicle_glb.py` converts it:

    src/tools/.venv/bin/python3 -I scripts/aces/vehicle_glb.py liberty-truck <the .glb>

Its `vehicle.json` says `served` 1914 to 1918, though the Liberty was in service in 1917 and 1918 alone: it is the Entente's one
finished lorry, so until 1917 it stands in for the lorries that the Entente drove before it, as the closest aircraft stands in
before an aircraft's debut. A match of 1915 or 1916 then has lorries for both teams. `vehicle_glb.py` carries the same years,
for a conversion writes the whole `vehicle.json`, which can hold no comment.

| File | SHA-256 |
|---|---|
| `liberty-truck-low-poly.glb` (8,834 triangles) | `f16b1e5e35a62a23ee0c0fb846897b727d3317803cc9c4cd316d64c03816bc8d` |

## What the script changed

- The glTF's axes (y up, the front toward -x) are the game's (x ahead, y left, z up), a rotation, and the model is
  scaled, the same in every direction, so that its wheelbase is the Liberty's 144 in, 3.66 m. It is then 6.2 m long,
  2.1 m wide and 2.7 m high, and its origin is on the ground, midway between its axles, on its centreline.
- The model is one material, `body`, its tarpaulin included, which is left as the model has it: no roundel or cross is painted
  on it. A truck is one team's, and has its own model.
- The glTF's base colour is the `diffusemap`, brightened, as the model's is dark; its OpenGL normal map has its green
  inverted, to the DirectX-style that the engine reads; and its roughness, inverted, is the `specularmap`.
- The material `body` is the model's own olive drab, and the Entente's skin names it as it is; the other skin is a burnt-out
  wreck's. The Liberty served the Entente alone, and has no skin of the Central Powers' or a civilian's.
- Its wheels are cut out of the mesh, as the faces within the tyres' radius of each axle, in the band of the track that
  the tyres are in: `wheels_front.obj` and `wheels_rear.obj` are the two axles' tyres and hubs, which the client turns as
  the truck rolls, and `hull.obj` is what is left. `liberty-truck.obj` is the whole of it, which is drawn from afar.
