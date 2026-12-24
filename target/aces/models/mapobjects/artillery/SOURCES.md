# The artillery

The three pieces that `func_artillery` stands were made by Jay Dolan with Meshy.ai
(https://www.meshy.ai), and given to this repository as three zips, each an OBJ, its `.mtl` and one
2048 by 2048 PNG texture. They are Jay Dolan's, and licensed CC BY 4.0
(https://creativecommons.org/licenses/by/4.0/): credit Jay Dolan, Aces: Wind in the Wires.
`scripts/aces/artillery.py` converts them:

    src/tools/.venv/bin/python3 -I scripts/aces/artillery.py <directory of the zips> target/aces/models/mapobjects/artillery

| Zip | SHA-256 | Made into |
|---|---|---|
| `Meshy_AI_Low_Poly_WW1_Light_Cannon_20261219_texture.zip` | `3745d7b9d8f935f5a710ef4c2c3d865c997ca9a4d8e200e01fedad4fb9ec864e` | `light-gun/` |
| `Meshy_AI_Low_Poly_WW1_Field_Howitzer_20261219_texture.zip` | `9ccfa0ef7a094551dc572fd3c1d9c57e5af3e949afee42950efc4100ad3f1d4f` | `field-howitzer/` |
| `Meshy_AI_Low_Poly_WW1_Heavy_Howitzer_20261219_texture.zip` | `ee2a018d34d14ed7b326595a174e0a2639065cd578105f840189bf796b818da9` | `heavy-howitzer/` |

The files in them:

| File | SHA-256 |
|---|---|
| `Meshy_AI_Low_Poly_WW1_Light_Cannon_20261219_texture.obj` | `06d4b86e29d5e4d2d4360fe456d2dcbdb622435d7fc0b2deb277a23a4f8489b8` |
| `Meshy_AI_Low_Poly_WW1_Light_Cannon_20261219_texture.mtl` | `5a2a0425bef6ce0eec7fdd5ad43738aa63ff2c05a413bde1d1c694f19e5a05a1` |
| `Meshy_AI_Low_Poly_WW1_Light_Cannon_20261219_texture.png` | `72d2511894db69b1cdd4bce36d06f9df6bd3f8f3f56b674049ab2403e67ba0e1` |
| `Meshy_AI_Low_Poly_WW1_Field_Howitzer_20261219_texture.obj` | `2df13d0c7811228297a60e51a942d9f6107456755d05892bdf866e6b19af8641` |
| `Meshy_AI_Low_Poly_WW1_Field_Howitzer_20261219_texture.mtl` | `4ee522d7d0b60bf813fc8982df217d2a40bce0d98e3481b5eba0801a50b89a34` |
| `Meshy_AI_Low_Poly_WW1_Field_Howitzer_20261219_texture.png` | `5325ac7aea1b4ca824b7aca73292ee6b26953c025ad207365df8eeae470b469d` |
| `Meshy_AI_Low_Poly_WW1_Heavy_Howitzer_20261219_texture.obj` | `265612bda9e0e4ca512e9fb25fb8c0a482c09002be701e6b49a7dec381ffcada` |
| `Meshy_AI_Low_Poly_WW1_Heavy_Howitzer_20261219_texture.mtl` | `b9939e05195d58455e5b48ab72d51bb5f9b4b815e8bd346a71f5821451f3174c` |
| `Meshy_AI_Low_Poly_WW1_Heavy_Howitzer_20261219_texture.png` | `be4a65ae89274e7bda226cfb010d99779062336ab8a59faba632289f41e0fec5` |

## What each stands for

Each is scaled, the same in every direction, so that its wheels are the real piece's, the one part of a
model whose size is plain, and of a real piece whose size is recorded:

| Piece | Stands for | Its wheels | Its size, long, wide and high |
|---|---|---|---|
| `light-gun` | the QF 18-pounder field gun | 4 ft 8 in, 1.42 m | 4.40 m, 2.05 m, 1.63 m |
| `field-howitzer` | the QF 4.5-inch howitzer | 4 ft 8 in, 1.42 m, the 18-pounder's | 4.99 m, 3.49 m across its trail's spades, 2.22 m |
| `heavy-howitzer` | the BL 6-inch 26 cwt howitzer, on its girdled wheels | 5 ft, 1.52 m | 4.20 m, 2.81 m, 2.23 m |

The real 18-pounder was 1.91 m wide over its wheels, and the 6-inch 2.08 m on bare wheels, which its
girdles, the broad shoes that kept it out of the mud, widened. The game's figures for the pieces, their
muzzle velocities, ranges and rates of fire, are in the quetoo repository's
`src/game/aces/g_aces_flight.c`.

## What was changed

- Each piece is turned 180 degrees about its up axis, so that its barrel, which Meshy points along -x,
  points along +x, the way the game faces it; that is a rotation, so every face keeps its winding, and
  its normals are turned with it.
- It is scaled as above, and moved so that the middle of its footprint is the origin, on the ground.
- Every triangle is kept, and none is decimated.
- Each texture, opaque and 2048 px, is written as `skin.jpg`, a JPEG at quality 92.
- `skin.mat` and the `usemtl` that names it are this repository's; the `.mtl` is not used.

## The anti-aircraft gun and the machine gun nest

`aa-gun/`, a 13-pounder of 9 cwt on its high-angle mounting, and `machine-gun/`, a Vickers on an
anti-aircraft post in a pit of sandbags, are built from nothing by `scripts/aces/groundguns.py`, with their
textures. Each is `base.obj`, which stands still, `mount.obj`, which turns with the piece's yaw, and
`gun.obj`, which turns with it and elevates about its origin, the trunnion, over the piece's origin: 1.55 m
up in the anti-aircraft gun, its muzzle 1.75 m along the barrel, and 1.75 m up in the nest, its muzzle
0.76 m along.
