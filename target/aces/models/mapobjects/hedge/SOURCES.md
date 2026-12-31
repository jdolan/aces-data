# The hedge

Three upright hedges, `hedge1.obj`, `hedge2.obj` and `hedge3.obj`, each with a far version, `hedgeN-far.obj`, made by
`scripts/aces/laurel.py` from **HedgeLongRound** in Nobiax's *Free Hedges*, by Nobiax (yughues), published under the
CC0 1.0 Universal Public Domain Dedication (https://creativecommons.org/publicdomain/zero/1.0/; the readme in the
archive says so, and asks for nothing). The archive, `Free_Hedges.7z` (SHA-256
`6e4433d228277234ac3b9f783491af7d8f250f143bf0b54906aae62af4599f59`), was given to us by Jay on 30 December 2026.

| File in the archive (`x/LongRound/`) | SHA-256 | Made into |
|---|---|---|
| `HedgeLongRound.obj` | `6fa9d6281768717732215bffdb7d32d6924125125aafbef187ecbdf4fe657c15` | the six OBJs: scaled to 1.7 m wide and stretched 1.2 times upward (2.28 m above the ground), its foot sunk 0.3 m, the sprigs under the ground deleted; hedge2 and hedge3 are turned 120 and 240 degrees about the vertical; the far versions keep the core and its 40 most prominent sprigs |
| `diffuse.tga` | `c386391001752cfa6f0c5856cf975805150d5867b344b091b09c217bc5bfc45c` | `hedge1.png`: 80% of its saturation, and its brightness two thirds of the way to the bushes' green |
| `normal.tga` | `58436bdcb13b6821b9df63d6a4f434076d4ec9c97dc6715f0c27643034df0495` | `hedge1_norm.png`, as it is (taken to be DirectX's, its green running down the image) |

`hedge1_spec.png` is ours, made from the diffuse map's lightness. `scripts/aces/laurel.py` reads the archive's
`x/LongRound/` from `~/Coding/aces-sources/hedges/free-hedges/`.
