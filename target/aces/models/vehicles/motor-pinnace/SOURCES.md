# The motor pinnace

`motor-pinnace` is a ship's boat of 17 m. The model is "17m Motor Pinnace" by sayoend (https://www.cgtrader.com/sayoend), from
CGTrader:
https://www.cgtrader.com/items/4943633

It is licensed under CGTrader's Royalty Free License: credit sayoend, "17m Motor Pinnace", from CGTrader, and Aces: Wind in the
Wires for what was changed. `scripts/aces/pinnace_fbx_bl.py` builds a glTF of the FBX and its four maps, in Blender, and
`scripts/aces/vehicle_glb.py` converts that:

    /Applications/Blender.app/Contents/MacOS/Blender -b --python scripts/aces/pinnace_fbx_bl.py -- <the .fbx> <the folder of its maps> motor-pinnace.glb
    src/tools/.venv/bin/python3 -I scripts/aces/vehicle_glb.py motor-pinnace motor-pinnace.glb

| File | SHA-256 |
|---|---|
| `17m_Motor_Pinnace_ver_01.fbx` (1,831 polygons of hull, 3,514 triangles, and a glass pane) | `c7d8f0e7d455028997851025cddaf649678655eb138f2fe796c7fcc16b7eff48` |
| `Pinnace_Base_color.tga` (1024 by 1024) | `06e18894589bfdd7c57e1368d267357fe5d43d68caa77ea083e8d30244266775` |
| `Pinnace_Metallic.tga` | `c7106abb397ec60391d057325009c493b14d43f15a1a73a62755ed0052094bfa` |
| `Pinnace_Normal_OpenGL.tga` | `b7a34b7bd27b0f6c399f23cbcdb2a82b139a391639d88946782d8921a8ec981a` |
| `Pinnace_Roughness.tga` | `4137782f148c01ed17efd75dd838de14905099f88bdb6510cb970d2350bb4a12` |

## What the scripts changed

- The FBX has no pictures linked: Blender builds its one material of the four maps, the roughness and the metallic in one picture
  as a glTF's are, and writes a glTF. The pane of glass, a single quad, is left out. The mesh keeps its size: it is 17.8 m
  long, from the bow to the fender at the stern, and 3.4 m in the beam.
- The glTF's nodes are applied, and the axes are made the game's (x ahead, y to the left, z up), a rotation. Its origin is at the
  waterline, amidships, on its centreline, where a vessel's is. The waterline is the model's own height of nought, from which its
  keel is 1.4 m down.
- The base colour, brightened, is the `diffusemap`, darkened where the surface is metal; the OpenGL normal map has its green
  inverted, to the DirectX-style that the engine reads; and the roughness, inverted, is the `specularmap`.
- The skins are the model's own colours (`team1`, which Aces has the boat serve the Entente's with, alone) and a burnt-out wreck's.
