# sopwith-dolphin: where its polishing stands, 25 December 2026

- **State:** `0dd53dab` on `polish-sopwith-dolphin`, merged into aces-data main (rounds one and two before it: bfbe6491 +
  ce7543cf, d408aca5). PC10 khaki above and cream below with the source's rib lines faded, a light grey nose and cabane
  frame, gun-steel boss, honey spruce struts, a small pine board with two dials on the centre line, livery `no19`.
- **Rebuild:** `ACES_PYTHON=~/Coding/quetoo/src/tools/.venv/bin/python3
  ~/Coding/aces-sources/tools/pictures/heavy.sh scripts/aces/aircraft/sopwith-dolphin/convert.sh`, from the checkout's
  root, then `acmaps.py --list`. One command: paint.py, finishes.py and board.py run inside it and are idempotent.
  **Round three was never proven by a full conversion**: board.py and the livery were patched onto the shipped files,
  `no19.skin` was written by hand and the `acdetail.json` key renamed by sed. Diff those two after the first full run.
  Do NOT run `acdetail.py build scripts/aces/detail/sopwith-dolphin.py` alone, without a skin's name, on shipped data:
  its SKINS names `alloy` and `exhaust`, which exist only mid-conversion (finishes.py removes them), so it rewrites
  propeller, fittings and dials and then dies with a KeyError. Name the skin: `... build RECIPE wings`.
- **Left to do**, worst first:
  1. Broad dark rib shading on both wings from above: the source skin's own painted shading, only faded 0.4
     (`LINES` in paint.py). Cure: flatten the khaki to PC10 outright in `fabric()` and let RIBS draw the ribs.
  2. Streaks across the upper wing's leading edge: the source unwrap stretches there. Cure: repaint those texels from
     position (as `aeg-g4/metals.py` rasters), or re-unwrap the leading-edge strip.
  3. Audit's relief at 35 degrees (limit 30) on the ribs; `RIB_LIMIT = 22.0` and RIBS scale 0.65 did not move it. Cause
     not found: look at which skin the audit measures (the tail at 2048?) before touching the wings again.
  4. Speckle and a faint grid under the lower wing's root. Not the oil (see below); suspect GRIME/DIRT at 0.3 or the
     detail normal at 1.5.
  5. Cockpit: only two dials show, plain clock faces of the model's own; the other two stay under the decking's lip.
  6. Livery `no19` has no photograph of one machine behind it, and the model's serial plate (tail skin) reads C3988 in
     every livery. Aircraft may drop it; if kept, 19 Squadron's Carter flies it (ai.lst is Aircraft's).
  7. Model shape, not paint: exhausts are capped cylinders, the cowl has no openings; coarse ply stripes at blade root.
  8. Median 206 texels/m (wings 2048); 17 rods show no grain; no blind second look on rounds two or three.
- **Tried, and no good:** halving OIL (0.3 to 0.15) for the root speckle; RIB_LIMIT 22 for the 35 degrees; shared
  copper on the boss plate (hammered orange: now gunsteel); the dial board at (1.80, 0.70) and (1.80, 0.74), hidden by
  the gun breeches (final: 1.84, 0.87, tilt 56); a painted serial on the fuselage (the plate is on the tail skin and
  contradicts it); squashing with `git reset --soft main` after main moved (reverted two other aircraft).
- **Decisions that must survive:** RAF Museum Hendon's C3988 is the one to go by. `PC10 = (64, 62, 43)`; nose and
  cabane grey (112, 118, 120), flat paint and not bare metal; spruce `early=(190,140,70) late=(150,105,48)`; boss in
  gunsteel; the EYE and Lewis guns of #1333 in spec.py/model.cfg untouched; aircraft.json equals main's. Jay saved no
  `.mat` value of this aircraft by hand.
- **Outside the repository:** `$ACES_SOURCES/sopwith-dolphin/sopwith_5f.1_dolphin.glb`
  (`~/Coding/aces-sources/sopwith-dolphin/`), read by mgg8.py. Photographs, looked at only:
  `~/Coding/aces-sources/photos/sopwith-dolphin/` (13 JPEGs, sources.md). Pictures:
  `~/Coding/aces-sources/pictures/sopwith-dolphin-{08c40344,d29de125,d408aca5,0dd53dab}/`.
- No script was left in the scratch folder that made anything on main: only throwaway probes.
