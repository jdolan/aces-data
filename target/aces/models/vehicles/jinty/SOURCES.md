# The Jinty

`jinty` is the tank engine of the Midland Railway's design and the LMS's, an 0-6-0T of 9.57 m over its buffers. The model is
"Jinty low poly bake." by pasquill (https://sketchfab.com/pasquill), from Sketchfab:
https://sketchfab.com/3d-models/jinty-low-poly-bake-b96976333b224bf58f82b4f20ed0c4f4

It is licensed CC BY 4.0 (http://creativecommons.org/licenses/by/4.0/): credit pasquill, "Jinty low poly bake.", from Sketchfab,
and Aces: Wind in the Wires for what was changed. The file's own metadata says the same. `scripts/aces/vehicle_glb.py` converts it:

    src/tools/.venv/bin/python3 -I scripts/aces/vehicle_glb.py jinty <the .glb>

| File | SHA-256 |
|---|---|
| `jinty_low_poly_bake.glb` (10,962 triangles, three 4096 by 4096 maps) | `9b8300bce5dec1aeb334e092146472d179635db7ba37fa36f5660e2d45b480ba` |

## What the script changed

- The glTF's nodes turn and scale the mesh, centimetres and Blender's axes: they are applied, and the axes are made the game's
  (x ahead, y left, z up), a rotation. The model is at the real size already: scaled so that it is 9.57 m long, its axles are
  5.04 m apart, the first to the last, where the class's wheelbase is 5.03 m. Its origin is on the rails, midway between the first
  and the last axle, on its centreline.
- The glTF's base colour is the `diffusemap`, brightened, as the model's black is very dark; its OpenGL
  normal map has its green inverted, to the DirectX-style that the engine reads; and its roughness, inverted, is the
  `specularmap`.
- The material `body` is the model's own colours, which the Entente's skin names as they are. The Central Powers' skin
  (`team2`) is a recolour of them, luminance times a grey tint, for an engine that a railway of theirs ran, and the third skin
  is a burnt-out wreck's. Aces has the Jinty pull the trains of both teams, and no civilian's.
- Its wheels are cut out of the mesh, as the faces within the flange's reach of each of the three axles that are in the
  band of the track that the wheels are in: `wheels_front.obj`, `wheels_middle.obj` and `wheels_rear.obj` are the driving
  wheels, which the client turns as the engine rolls, and `hull.obj` is what is left, with the coupling rods, which do not
  turn. `jinty.obj` is the whole of it, which is drawn from afar.
- The model's paint is British Railways' lined black, with the emblem of 1949 on each tank and the number 47606 on each side
  of the cab, neither of which the war saw. The script paints the four out of the base colour, each box filled from the black
  about it with that black's grain (`plain` in its entry), so no skin wears them: the engine has no number and no
  lettering. The red and white lining stays, as the model has it. The class itself was built from 1924, from the Midland's
  design of 1899, which it follows closely: it stands for the Midland's in the war.
