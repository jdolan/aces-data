# The river tug

`tug` is a steam tug of 1874, the *Aglaé*, 45 horsepower, 22 m over all and 2.9 m in the beam at the hull: a river tug such as
towed barges on the Somme and the Scheldt until 1918. The model is "Type du remorqueur Aglaé de 45 chevaux, 1874" by
Gabrielcambreling, from Sketchfab, built from the tug's drawings:
https://sketchfab.com/3d-models/type-du-remorqueur-aglae-de-45-chevaux-1874-88c558644a3c46a79a8a511b4997e96c

It is licensed CC BY 4.0 (http://creativecommons.org/licenses/by/4.0/): credit Gabrielcambreling, "Type du remorqueur Aglaé de
45 chevaux, 1874", from Sketchfab, and Aces: Wind in the Wires for what was changed. `scripts/aces/rivervessels.py tug` makes the
folder; Blender does the cutting (`scripts/aces/vessels/tug_bl.py`):

    src/tools/.venv/bin/python3 -I scripts/aces/rivervessels.py tug
    scripts/aces/lodmodels.py vehicles/tug       (with the LOD venv)

| File | SHA-256 |
|---|---|
| `aglae.glb` (116,438 triangles, colours only, no pictures) | `d7fa3476f23369f091151e1c045599f3c9a313852e5257a6998cf966409a6318` |

## What the script changed

- The hull is scaled 1:1, turned to the game's axes (x ahead, y to the left, z up) with its origin at the waterline amidships, on the
  centreline. Its vertices are welded, and each part is simplified (the hull, its plating and its rails most) to 24,686 triangles.
- Every part is given one of the game's materials, with texture coordinates projected at real size, so that a plank or a plate has the
  size it had. The model has no pictures of its own: every picture of the folder is ours, made from noise and the lines of plating and
  planking (`scripts/aces/vessels/rivertex.py`), with a normal map and a specularmap as large as it. Only the brass is `surface "metal"`.
- The awning's canvas carries `mark`, a painted roundel or cross of the teams' skins, and a burnt black in `wreck.skin`.
