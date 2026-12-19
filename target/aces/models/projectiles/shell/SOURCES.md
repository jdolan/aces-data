# The shell

`shell.obj`, `skin.jpg` and `skin_norm.jpg` are made from "Magazine with 9x39mm cartridges" by
Kutejnikov, from https://opengameart.org/content/magazine-with-9x39mm-cartridges, licensed CC-BY 4.0
(https://creativecommons.org/licenses/by/4.0/). They are the bullet of one of its cartridges, made by
`scripts/aces/shell.py` from the archive, extracted.

The archive is `magazine2.7z`, SHA-256
`a453a7edea3647f53f03f65ef7bca576d29a49ec79a6cabda63cfbde12a8d001`. The files used from it:

| File | SHA-256 |
|---|---|
| `magazine2_tris.obj` | `3aa3d929bde4024686b008725e3f480ab4fa08b946b9f1d1163a35778afecf22` |
| `D.tga` (diffuse) | `4d8b6b62d092f39d4ecc864e6adf70a15afbfaa8f7952fd240f1549a4d72149f` |
| `S.tga` (specular) | `c19c692cdc43f164a0aa0f8d56aa63737451d8a888705d85ab8f197e9c6ffde2` |
| `N.tga` (normal) | `3a46ac576ade7f58ce19be8b00a2641e48b967471dd765c6e53f6f586bed26ba` |

`magazine2.obj`, `magazine2.FBX` and `G.tga` (glossiness) are not used.

What was changed:

- Only the bullet is kept: of the group `cartridge`, the first of the three rounds, which are copies of
  one, the piece that is not the case. The magazine, the other two rounds and the case are left out.
  All 98 of the bullet's triangles are kept as the author triangulated them, and none is decimated.
- The bullet's base, open where it sat in the case's mouth, is closed with 14 triangles about a new
  vertex at its centre. They face aft, and take their UVs from a disc of the jacket's texture.
- The source is y up, with the round along +z, in inches. The bullet is turned so that its nose points
  along +X in Quetoo's game axes (x forward, y left, z up), and written `v X Z Y`, as the engine reads
  it. That is a rotation, so every face keeps its winding, and the source's normals are turned with it.
- It is centred on its bounding box and scaled so that its greatest diameter is 1 (it was 0.3543 in).
  It is then 2.057 long. The client game scales it by each gun's calibre.
- The source's maps are 1024 by 1024, shared by the magazine, the cases and the bullets. They are cropped
  to the bullet's UV island, texels 315 to 473 across and 15 to 130 down, with a margin of 4, which
  gives 158 by 115. The UVs are moved to match, and the texels are not resampled.
- The maps are specular-glossiness: on metal, `D.tga` is near black, and the colour is in `S.tga`. So
  `skin.jpg` is `D.tga` and `S.tga` added together, which gives the jacket's copper.
- `skin_norm.jpg` is `N.tga` with its green inverted. `N.tga`'s green runs up the image, and Quetoo's
  runs down it.
- The maps are converted from TGA to JPEG.
- `skin.mat` and the `usemtl` that names it are this repository's.
