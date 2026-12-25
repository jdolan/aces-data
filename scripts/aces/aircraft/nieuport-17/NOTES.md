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
  1. Fabric reads as grubby woven linen (01, 05); photographs show smooth silver dope (about 190,195,198). Cure: less weave
     and GRIME in `detail/nieuport-17.py`; the panels ahead of the cockpit (x > 1.55) are class metal but wear the weave.
  2. Broad dark bands along the wings' ribs (03, 07). Not in the clean diffuse (see below): look in the wings' relief
     (RIDGE strength 8 in `surfaces/nieuport-17.py`) and in acdetail's shading of it.
  3. Interplane struts and skid on shared `woods/spruce`, too dark, no tapes. Photographs: honey varnish (215,150,50), four
     pale grey bands a leg, aluminium foot. Cure: a `strut` material of its own in finishes.py, laid along each leg.
  4. Rudder: dark horizontal streaks over its colours and stair-stepped band edges (10): the weathering, and `rudder()` in
     `liveries/nieuport-17.py` cutting the thirds hard at a texel; give it a soft edge.
  5. Cowl: no rivets at its rim, facets show (05). It has no relief at all; a rivet line in its normal map would do.
  6. Cockpit: `dentro` wood orange and untouched (14 rods without grain, 2 across, are there); from the seat you see into two
     open wood-lined boxes in the upper wing (the aileron pulleys' wells): close or darken them.
  7. Pits along the fuselage's lower edge are fainter, not gone: they are in `FUSO_NML.png` (authored strength now 1.2).
  8. Rust on the ring behind the crankcase (faces beyond CRANK 0.2 on `materials/engine`); the airscrew's boss shows plies
     as orange stripes (aeg.propeller's picture, varnished by VARNISH).
- **Tried, and no good:** halving what clean.py keeps of the source's rib lines on the wings (RIBS 0.3 for 0.6) did not
  change the dark bands. Bare cowl at 104 read stark white, at 60 dark grey with a mirror's highlight; 116 is right.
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
