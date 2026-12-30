# albatros-d3: where its polishing stands, 25 December 2026
- **State:** `polish-d3` at `14122481` (worktree `~/Coding/aces-data-d3-polish`), handed over and merged to main by the
  Orchestrator. Smooth varnished ply, linen wings with faint ribs, one clean cross on a warm rudder, steel wires, rubber
  tyres; six liveries whole. Pictures: `~/Coding/aces-sources/pictures/albatros-d3-fb91566c` (before: `-0221c410`).
- **Rebuild** (in the worktree; over ten minutes, so run it in the background):
  1. `git checkout 0221c410 -- target/aces/models/aircraft/albatros-d3/{aileron-left,aileron-right,albatros-d3,elevator,propeller-hub,rudder,tail,wheels,wing-left,wing-right}.obj`
     (finishes.py and shape.py rewrite the OBJs; they are proven only from the conversion's OBJs, though a second run
     over their own output changes nothing).
  2. `ACES_PYTHON=~/Coding/quetoo/src/tools/.venv/bin/python3 bash scripts/aces/aircraft/albatros-d3/rebuild.sh`
  3. `$ACES_PYTHON -I -B scripts/aces/acaxes.py albatros-d3` must exit 0; then `views.sh <worktree>/target albatros-d3`.
  Do NOT rebuild `up/` (the upscales under aces-sources): paint.py paints over them, and another upscale gives other files.
  Do NOT touch the cockpit's instruments and board, nor the Spandau (`spandau`, `gunbarrelholes`): five other aircraft
  wear it (fokker-dr1, -e3, -d8, siemens-schuckert-d4, rumpler-c4); it is unchanged from 0221c410.
- **Left to do**, worst first:
  1. (done 937cb4ac) the cowl ('greygreen') is Loop-smoothed by `SMOOTH` in shape.py; its fillets still show some facets at
     a low angle (05), and RIB_LIMIT is 16: the upper wing's bands are softer waves now (07).
  2. Jasta 5's lozenges have ragged edges: the original author's pixels, upscaled. (The crosses and Voss's wreath and
     bow are drawn afresh in paint.py; a painted livery's `border` in FUSES is its author's width, so that none of his
     shows. The bow is strokes traced from his, in BOW_LOOPS.)
  4. Tail cross straddles the elevator's hinge on four liveries: the author's layout; left alone.
  5. Wheel cover keeps a few scratch lines; steepest relief is 31° against the audit's 30, cause not found.
  6. Not run by me: check_aces and the rebuild-twice byte comparison (the Orchestrator's).
- **Tried, and no good:**
  - Fuselage-top black seam: widening the margin outside the wedge, or painting beyond it; the black lay INSIDE the
    wedge's edge. `spine()` in paint.py is the cure.
  - Lowering `grime` to remove dashes under the wings: they were wheel mud (`WHEELS[i]['amount']`).
  - A livery step's `select` to find a painted cross: it tests the clean skin, not earlier steps' paint, so the
    candy-cane lost its crosses for two rounds. Use a `texels` mask (`white_fields`). Look at every livery full size.
  - Outline slivers on a thick wing's curved leading edge: a spike at the tip; skipped where `level < 0.85`.
- **Look at both sides of the tail.** The left side's chart sits higher on the sheet: paint the rudder to its head (row
  126), keeping the maker's badge, or the top of the author's cross shows behind the one drawn again. The viewer's panel
  hides it at `-90 4 0.62`; look at `-90 4 1.2`.
- **Decisions that must survive:** default livery `factory-2`, a plain machine keeping serial D.2958; Richthofen's
  carries no serial. LINEN (226,217,194), BROWN (112,60,40), OLIVE (84,88,52) in paint.py, matched to the photographs
  (the brown has no period colour photo: a judgement). The rudder in shade is grey and is right (Orchestrator).
  Jay's tuned `.mat` values are kept; varnish.py sets only fuse.mat. Detail recipe: weep 0.25, mud 0.2, PATCHES 0.
- **Outside the repository** (all under `ACES_SOURCES`, default `~/Coding/aces-sources`):
  `~/Coding/aces-sources/albatros-d3/up/` (upscaled sheets, read by paint.py),
  `~/Coding/aces-sources/albatros-d3/clean/` (paint.py's output; read by surfaces and liveries, incl. `clean/plain.png`),
  `~/Coding/aces-sources/albatros-d3/dl/Models` (surfaces recipe's SOURCE), `~/Coding/aces-sources/albatros-d3/extra/`,
  photographs in `~/Coding/aces-sources/photos/albatros-d3`.
- The pilot's seat and hit box are 18 cm ahead of the conversion's (Jay, 25 Dec): his back was through the wall behind the seat.

**30 December: thinned.** `tools/aircraftfu/convert/acthin.py albatros-d3`, as rebuild.sh ends now: 11,013 triangles to 9,551 in all its
parts, the airframe's 6,904 to 5,809. Triangles are only taken out, those that each part hides itself; no corner is
moved. Looked at in 534 pictures before and after: none of 369 million pixels differs; from 49 places of the seat and
the sights, no sky in 4050 pictures. A thinned OBJ is marked, and is neither baked nor thinned again: to change
anything earlier, bring back the OBJs from 462087e0. Not seen in the game.

**30 December: thinned anew, with a look from beside.** Before anything goes, `acthin.py` now also looks from 0.5 to 4 m
off at what it did not see from far off, as a wing, a hull or a neighbour can hide from afar what shows from close by.
It gives back 225 triangles: 11,013 to 9,776, where the thinning before left 9,551. Thinned from the OBJs of 462087e0.
Looked at old against new from 2,580 places round all that went, 0.5 to 4 m off: 8 pixels of 2,152 million differ in all
the 3,114 pictures, 1 in patches, 1 pixel of sky through the skin; from the seat, no pixels of sky in 4,050 pictures.
The figures above are the thinning before this one. Not seen in the game.
