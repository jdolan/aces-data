# The closed van

`closed-rail-car` is a British railway's closed goods van of 10 tons, in service before the war and through it. It was made by Jay Dolan
with Meshy.ai (https://www.meshy.ai), and given to this repository as a glTF binary, one mesh with one material. It is Jay Dolan's, and
licensed CC BY 4.0 (https://creativecommons.org/licenses/by/4.0/): credit Jay Dolan, Aces: Wind in the Wires.
`scripts/aces/vehicle_glb.py` converts it:

    src/tools/.venv/bin/python3 -I scripts/aces/vehicle_glb.py closed-rail-car <the .glb>

| File | SHA-256 |
|---|---|
| `closed-rail-car.glb` | `1f3c671eeaaa0208c2254e8cdd3e11928f3b632f56220adf5e8dfe89b5f1cd68` |

## What the script changed

- The glTF's axes (y up, the front toward -x) are the game's (x ahead, y left, z up), a rotation, and the model is scaled, the same
  in every direction, so that it is 6.2 m over its buffers, 2.27 m wide and 3.36 m high. Its two axles are 2.96 m apart, and its
  origin is on the rails, midway between them, on its centreline.
- The glTF's base colour is the `diffusemap`, brightened; its OpenGL normal map has its green inverted, to the DirectX-style that the
  engine reads; and its roughness, inverted, is the `specularmap`.
- The model is lettered in white on each side, B98832 and XP over 10 TON: a number of British Railways' own building, from
  1948, and a mark that vans wore from 1938. The script paints the four out of the base colour, the letters' own pixels
  alone, from the paint about each stroke (`unlettered` in its entry), so no skin wears them and the planks between the
  letters are as they were: the van has no number and no lettering.
- Its wheels are cut out of the mesh: `wheels_front.obj` and `wheels_rear.obj` are the two axles' wheels, which the client turns as
  the van rolls, and `hull.obj` is what is left, with the axle boxes and the springs, which do not turn. `closed-rail-car.obj` is the
  whole of it, which is drawn from afar.
- The skins are the model's own oxide red (`team1`), a grey for a van that the Central Powers took (`team2`), the civilian's, which
  is the model's colour turned, and a burnt-out wreck's. It comes also in five other hues of its body, `variant1.skin` to
  `variant5.skin`: bauxite brown, ochre, dark green, slate blue and grey, which the client draws a van in by its number, so that
  a train's cars are not all of one colour.
