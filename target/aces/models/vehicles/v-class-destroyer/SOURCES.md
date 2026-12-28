# The V-class destroyer

`v-class-destroyer` is a British destroyer of the Admiralty's V class, which was built from 1916 and went to sea from 1917, 95.1 m
over all and 9.0 m in the beam. The model is "British V-class Destroyer WW1" by fabirbige (https://sketchfab.com/fabirbige), from
Sketchfab:
https://sketchfab.com/3d-models/british-v-class-destroyer-ww1-31c8572cc5e64244b15b0963edbe99cb

It is licensed CC BY 4.0 (http://creativecommons.org/licenses/by/4.0/): credit fabirbige, "British V-class Destroyer WW1", from
Sketchfab, and Aces: Wind in the Wires for what was changed. The file's own metadata says the same. `scripts/aces/vessel_glb.py`
converts it:

    src/tools/.venv/bin/python3 -I scripts/aces/vessel_glb.py v-class-destroyer <the .glb>

| File | SHA-256 |
|---|---|
| `british_v-class_destroyer_ww1.glb` (114,807 triangles, 49 materials, 48 pictures of 2048 by 1024 pixels or less) | `6b885bac000b65aa9b98227bf65a476de5c19786c313b5bd65b84fbf4b39ac16` |

## What the script changed

- The glTF's nodes turn the mesh, Blender's axes made Sketchfab's: they are applied, and the axes are made the game's (x ahead,
  y to the left, z up), a rotation. The ship is scaled, the same in every direction, so that its hull is 95.1 m long; it is then 9.0 m
  in the beam, which is the class's, and 25.1 m from the bottom of its keel to its mast's top. Its origin is at the waterline,
  amidships, on its centreline, where a vessel's is. The waterline is the model's own, a level line where the hull's red below
  meets its grey above.
- Each of the model's materials is a material of the game's, and keeps its picture, which is its base colour, as the `diffusemap`.
  The model has neither a normal map nor a roughness map. A picture of 400 pixels or more, the hull's, a gun's and the torpedo
  tubes', is given a normal map made from its own luminance, and a specularmap that is a sheen of paint, which rust and dirt, being
  dark, take away; the others share a flat one. The hull's wire, which is its rigging, has the hull's picture and is the hull's
  material.
- Eight faces of glass, the bridge's windows, which have a material of their own with a transparent picture, are left out: the
  hull's picture has the windows painted.
- A glTF's picture may be wrapped, its v being any number below zero: each face is moved by the whole turns that put it in the
  picture.
- The skins are the model's own (`team1`, the same materials, as the ship served the Entente alone) and a burnt-out wreck's, which
  the game puts on a ship as it goes down by the head: the hull black with its own relief, and what is on it charred.

The model is one piece, so its propellers and its guns do not turn. Its parts are named for a Vampire and a year of 1942, and its name
plate reads VAMPIRE; the listing calls it a V-class destroyer of the First World War, which is how Aces has it serve, from 1917.
