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
  1. Nose cowl behind the spinner is faceted (05, 09): smooth its normals in shape.py, as `SMOOTH` does the spinner
     (find the cowl's group in albatros-d3.obj; centre round parts AFTER smoothing, or acaxes fails).
  2. Upper wing's ribs read as broad bands close above (07): `RIB_LIMIT = 16` in `surfaces/albatros-d3.py`
     (more strength past the limit changes nothing, the B.II found).
  3. Voss's, Krefft's and Jasta 5's crosses and lozenges have ragged edges: they are the original author's pixels,
     upscaled; draw them afresh in paint.py / `liveries/albatros-d3.py` (`draw` ops, as candy-cane's are).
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
- **Decisions that must survive:** default livery `factory-2`, a plain machine keeping serial D.2958; Richthofen's
  carries no serial. LINEN (226,217,194), BROWN (112,60,40), OLIVE (84,88,52) in paint.py, matched to the photographs
  (the brown has no period colour photo: a judgement). The rudder in shade is grey and is right (Orchestrator).
  Jay's tuned `.mat` values are kept; varnish.py sets only fuse.mat. Detail recipe: weep 0.25, mud 0.2, PATCHES 0.
- **Outside the repository** (all under `ACES_SOURCES`, default `~/Coding/aces-sources`):
  `~/Coding/aces-sources/albatros-d3/up/` (upscaled sheets, read by paint.py),
  `~/Coding/aces-sources/albatros-d3/clean/` (paint.py's output; read by surfaces and liveries, incl. `clean/plain.png`),
  `~/Coding/aces-sources/albatros-d3/dl/Models` (surfaces recipe's SOURCE), `~/Coding/aces-sources/albatros-d3/extra/`,
  `~/Coding/aces-sources/tools/pictures/heavy.sh`, photographs in `~/Coding/aces-sources/photos/albatros-d3`.
