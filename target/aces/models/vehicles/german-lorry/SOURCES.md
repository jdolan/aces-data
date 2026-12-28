# The German lorry

`german-lorry` is a lorry of the German army, in service from 1914, with the eagle on the side of its body. It was made by Jay Dolan
with Meshy.ai (https://www.meshy.ai), and given to this repository as a glTF binary, one mesh with one material and three 2048
by 2048 maps. It is Jay Dolan's, and licensed CC BY 4.0 (https://creativecommons.org/licenses/by/4.0/): credit Jay Dolan, Aces:
Wind in the Wires. `scripts/aces/vehicle_glb.py` converts it:

    src/tools/.venv/bin/python3 -I scripts/aces/vehicle_glb.py german-lorry <the .glb>

| File | SHA-256 |
|---|---|
| `german-lorry.glb` (9,496 triangles) | `539132398d69caba9e58f26e39d06a6cb96212e839ad2f276828ec86d0a71967` |

## What the script changed

- The glTF's axes (y up, the front toward -x) are the game's (x ahead, y left, z up), a rotation, and the model is
  scaled, the same in every direction, so that its wheelbase is 3.9 m, as a lorry of its kind's is. It is then 5.8 m long,
  1.8 m wide and 2.6 m high, and its origin is on the ground, midway between its axles, on its centreline.
- The model is one material, `body`, its tarpaulin included, which is left as the model has it: no roundel or cross is painted
  on it. A truck is one team's, and has its own model.
- The glTF's base colour is the `diffusemap`, brightened, as the model's is dark; its OpenGL normal map has its green
  inverted, to the DirectX-style that the engine reads; and its roughness, inverted, is the `specularmap`.
- The material `body` is the model's own field grey, and the Central Powers' skin names it as it is; the other skin is a
  burnt-out wreck's. The lorry served the Central Powers alone, and has no skin of the Entente's or a civilian's.
- Its wheels are cut out of the mesh, as the faces within the tyres' radius of each axle, in the band of the track that
  the tyres are in: `wheels_front.obj` and `wheels_rear.obj` are the two axles' tyres and hubs, which the client turns as
  the lorry rolls, and `hull.obj` is what is left. `german-lorry.obj` is the whole of it, which is drawn from afar.
