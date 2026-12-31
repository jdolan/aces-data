# The field stone wall

Four pieces, `wall1.obj`, `wall2.obj`, `wall3.obj` (partly tumbled, with loose stones) and `wall-end.obj`, made by
`scripts/aces/hedges.py`, which sweeps a section along each piece and lays the picture on it. The geometry is
ours. The picture is a photograph.

The maps are made from **Stone Wall** by Dario Barresi (processing) and Charlotte Baglioni (photography),
published by Poly Haven under the CC0 1.0 Universal Public Domain Dedication
(https://polyhaven.com/license, https://creativecommons.org/publicdomain/zero/1.0/), page
https://polyhaven.com/a/stone_wall. Fetched on 30 December 2026 at 2k, as PNG, from
`https://dl.polyhaven.org/file/ph-assets/Textures/png/2k/stone_wall/<file>`, and cut down to 1024 px:

| Poly Haven file | SHA-256 | Made into |
|---|---|---|
| `stone_wall_diff_2k.png` | `92a4fe145a02dbbf22c1a349a13900a42c851aed1e761fb478960bde71d7d07a` | `stonewall.jpg` |
| `stone_wall_nor_dx_2k.png` | `d8b17610fbbb2ee5f435693afd384a7dee4fb4d22f208045d8289186b5f19865` | `stonewall_norm.png` (the DirectX map, whose green runs down the image as Quetoo's does) |
| `stone_wall_rough_2k.png` | `191d5eb91968b234560b8ccdfe50346b1a3d115890e7e7cf5dcf291e0a875799` | the gloss in `stonewall_spec.png`'s alpha (one minus the roughness) |

`scripts/aces/hedges.py wall` reads them from `~/Coding/aces-sources/hedges/dl/`.
