# nieuport-17: where its polishing stands, 25 December 2026

- **State:** branch `polish-nieuport-17`; everything to its last commit was handed to the Orchestrator on 25 Dec. A plain
  French machine in smooth aluminium dope with faint ribs, honey struts bound with tape, and a riveted satin cowl.
- **Rebuild:** from a clean checkout, `bash scripts/aces/aircraft/nieuport-17/rebuild.sh` (mend.py, finishes.py, clean.py,
  `acsurfaces.py build`, `acdetail.py classes`, `acdetail.py build`, then it restores `screen_glass.mat` and `shade.mat`),
  and after it `python3 -I -B scripts/aces/aircraft/nieuport-17/finishes.py` once more (it writes cowl, dope and propeller
  pictures; a second run must print "the parts have their materials"). The liveries are painted by `acdetail.py build`.
  **Not rebuildable from the branch's own OBJs when a rule in finishes.py changes:** faces that an earlier run moved are no
  longer on a skin, so the new rule finds nothing. First `git checkout 08c40344 -- target/aces/models/aircraft/nieuport-17/*.obj`
  (main before this work), then rebuild. Nobody has yet run the whole rebuild twice and compared the files.
  `pieces.py` lists every connected piece of the skins (box, count, UV, colour); its folder path is written into it.
- **Left to do:** one fault. Close to, and from the rear quarter (view 10), the rudder shows faint dark bands across
  its colours, at the ribs' spacing; from the side (01) it is clean. GRIME 0.06 for 0.15 did not remove them, so they
  are not the grime's streaks: try the rudder's rib set off (RUDDER_STRENGTH 0, a flat `fuso_norm` over the rudder) and
  then acdetail's layers one at a time. No blind second look was taken after the last batches (Jay wound the
  sessions down on 25 Dec); the whole rebuild has not been run twice and compared.
- **Fixed, 25 Dec**, each seen in a picture: the broad dark bands along the ribs (RIB_LIMIT, now 18: acsurfaces softens
  every rib set to the limit, so the limit is the only number that thins them; from above they are regular soft lines,
  as the Fantasy of Flight machine's); the fabric as smooth silver dope (weave a fifth, GRIME 0.06, FADE 0.3,
  SCRATCHES 0.4); the struts, sticks and skid on `strut`, honey varnish with four tapes and a shoe; the airscrew by a
  painter of its own in finishes.py, with main's two woods (the AEG's painter, once borrowed, changed its woods); two
  rows of rivets on the cowl; the liveries' colours about the rudder's rim (its rim is in the `rudder` part, and every
  livery ends with a `bleed`); the cockpit's wood calmer (clean.py's `cockpit()` writes build/.../DENTRO.png).
- **Dropped:**
  - The two open wells in the upper wing, seen from the seat: the type has them, beside the centre section's cutout
    (photos/nieuport-17/fof-above-rear.jpg shows the same slots), and the model's hold the aileron pulleys.
  - The cowl's corners in outline: they are the model's shape, and rounding it is modelling. Its shading is smooth.
  - The panels ahead of the cockpit as darker brushed aluminium: they are class metal, without weave, with their
    rivets and the access panel's line; a darker sheet would need the skin's texels told apart by place in clean.py.
  - Rust on the ring behind the crankcase: inside the cowl, in shadow, behind the airscrew.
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
- **28 December: the ailerons' leading edges are round.** Each ended square at its hinge, in a flat wall that lay on the
  wing's own, and held over it showed that wall as a strip along the hinge that stood still. `../../achinge.py
  nieuport-17 aileron-left aileron-right` took the walls out (24 and 28 faces) and laid a half-round about each hinge
  (112 and 120 faces), with the pivots and axes in `aircraft.json` on the lines midway between the skins. The hinges
  moved 11 and 9 mm, and turned 0.8 and 0.5 degrees, onto the middle of the walls, which the old ones crossed. The
  occlusion is baked again. After a conversion: then `achinge.py`, then `acocclusion.py`. Checked in renders with the
  ailerons held over each way, from above and below, and by `check_aces`; not in the game. The hit boxes are as they
  were.
