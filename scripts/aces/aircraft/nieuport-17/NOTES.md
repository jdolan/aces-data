# nieuport-17: where its polishing stands, 25 December 2026

- **State:** branch `polish-nieuport-17`, worktree `~/Coding/polish-nieuport-17`. Handed over: `f126919a` (merged to main by
  the Orchestrator), then `52f2cc9c` (second version; I don't know whether it was merged), then `d81c22fe`, which only adds
  `pieces.py`. Merge `d81c22fe`. It looks like a plain French machine in pale aluminium dope with its parts in their own
  materials; clearly better than main was, but its fabric reads as woven linen and its struts are too dark.
- **Rebuild:** from a clean checkout, `bash scripts/aces/aircraft/nieuport-17/rebuild.sh` (mend.py, finishes.py, clean.py,
  `acsurfaces.py build`, `acdetail.py classes`, `acdetail.py build`, then it restores `screen_glass.mat` and `shade.mat`),
  and after it `python3 -I -B scripts/aces/aircraft/nieuport-17/finishes.py` once more (it writes cowl, dope and propeller
  pictures; a second run must print "the parts have their materials"). The liveries are painted by `acdetail.py build`.
  **Not rebuildable from the branch's own OBJs when a rule in finishes.py changes:** faces that an earlier run moved are no
  longer on a skin, so the new rule finds nothing. First `git checkout 08c40344 -- target/aces/models/aircraft/nieuport-17/*.obj`
  (main before this work), then rebuild. Nobody has yet run the whole rebuild twice and compared the files.
  `pieces.py` lists every connected piece of the skins (box, count, UV, colour); its folder path is written into it.
- **Left to do**, worst first:
  1. The wings' ribs may now be too faint from above (RIB_LIMIT 12): the photographs show thin faint lines. Try 18.
  2. Rudder: stair-stepped band edges: `rudder()` in `liveries/nieuport-17.py` cuts the thirds hard at a texel.
  3. Cowl: no rivets at its rim, facets show. It has no relief at all; a rivet line in its normal map would do.
  4. Cockpit: `dentro` wood orange and untouched; from the seat you see into two open wood-lined boxes in the upper
     wing (the aileron pulleys' wells): close or darken them.
  5. The panels ahead of the cockpit (x > 1.55) are class metal but look like the fabric; photographs show brushed
     aluminium, a little darker and shinier, with rivets.
  6. Rust on the ring behind the crankcase (faces beyond CRANK 0.2 on `materials/engine`); the airscrew's boss shows
     plies as orange stripes (aeg.propeller's picture, varnished by VARNISH).
- **Fixed, 25 Dec:** the broad dark bands along the ribs (RIB_LIMIT 12: acsurfaces softens every rib set to the limit,
  so the limit is the only number that thins them); the fabric as smooth silver dope (weave a third, GRIME 0.15,
  FADE 0.3, SCRATCHES 0.4); the struts, sticks and skid on `strut`, honey varnish with four tapes and a shoe.
- **Tried, and no good:** halving what clean.py keeps of the source's rib lines on the wings (RIBS 0.3 for 0.6) did not
  change the dark bands, nor did a rib set's strength: only RIB_LIMIT does. Bare cowl at 104 read stark white, at 60 dark grey with a mirror's highlight; 116 is right.
  Testing a wheel cover by its farthest corner sent the whole wheel to rubber (`.min() < COVER` is right). `marks.side`
  could not tell the rudder's sides apart: they shared texels until `rudder_sides()`.
- **Decisions that must survive:** the default is plain French (`DEFAULT_LIVERY = 'french'`, N 1831), at the Orchestrator's
  word; liveries baracca, italian (plain, for Scaroni and Piccio), nungesser, rfc (A213), rfc2 (A6718), at Aircraft's word,
  which changed ai.lst at the merge. Aluminium dope DOPE (150,152,150): the Orchestrator called it right. Cowl satin
  aluminium, after the Brussels N5024. No `.mat` value here is Jay's own: the skins' specularity is computed by acdetail.
- **Outside the repository** (read-only): `~/Coding/aces-sources/nieuport-n17/x/Nieuport XVII_12_0_4/objects/FUSO.png`,
  `FUSO_NML.png`, `DENTRO_NML.png`, `motore.png` (the engine's swatches, read by finishes.py), and the rest of that folder
  as `surfaces/nieuport-17.py` names it; `~/Coding/aces-sources/nieuport-n17/up/ALI_ultrasharp-4x.png` and its neighbours.
  clean.py writes `build/aircraft/nieuport-17/{FUSO,ALI}.png` in the worktree (ignored by git), which the recipe reads.
  Photographs and `sources.md`: `~/Coding/aces-sources/photos/nieuport-17/`. Pictures: `~/Coding/aces-sources/pictures/`
  `nieuport-17-08c40344/` (before), `-f126919a/`, `-52f2cc9c/`.
