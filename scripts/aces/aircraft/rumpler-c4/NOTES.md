# rumpler-c4: where its polishing stands, 25 December 2026

- **State:** the last pass on `polish-rumpler` (after 7a546ef1) (worktree `~/Coding/aces-data-rumpler-polish`), merged to main. Five-colour
  lozenge (dark above, pale below), olive-grey nose and cowl in an even coat, a dark walnut propeller by its own painter, black crosses with white borders, as the Deutsches Museum's
  machine; 20 of 64 surfaces, no rod, engine or gun part on a skin, ribs faint.
- **Rebuild**, from the worktree's root, about 9 minutes, through the heavy queue:
  `ACES_SOURCES=~/Coding/aces-sources ACES_PYTHON=~/Coding/quetoo/src/tools/.venv/bin/python3 scripts/aces/tools/heavy.sh bash scripts/aces/aircraft/rumpler-c4/convert.sh`
  then `git checkout target/aces/docs/models-rumpler-c4.txt`, then
  `ACES_DATA=$PWD/target/aces <python> -I -B scripts/aces/acaudit.py rumpler-c4` and `<python> -I -B scripts/aces/acmaps.py --list`.
  Always the whole convert.sh: `acweapon.py` cannot run twice on one conversion, and the steps' order matters
  (mgg8, struts.py, lozenge.py, acwheels … acsurfaces, acdetail, finishes.py, acocclusion). Never delete
  `parabellum.*`: the Zeppelin L 30's gun.obj wears `aircraft/rumpler-c4/parabellum`. `finishes.py` imports the AEG's
  `metals.py` and `struts.py`: when main changes those, the crankcase comes out different (the propeller is painted here) (and it has
  broken once: a name the AEG dropped). A second identical-files rebuild and `check_aces` were never run.
- **Left to do:**
  1. (done) The struts wear the lozenge: `thin()` is 1.75 cm of mean radius (wires 0.2, small rods to 1.3, struts from 1.9).
  2. Cockpit: untouched, but for its column, bar and pipes on the wire's steel (`lay_bay`). The audit now says the nose
     wears the wings' picture over 4.0 m2 (was 1.6); not looked into.
  3. Wheel covers are plain dark discs (the museum's wheels are spoked, uncovered); cylinders read as stacked rings.
  4. The audit's ribs line says 18 degrees against a limit of 8: the rest is weave and stitching times roughness 2.
  5. From straight below the undersides are still dim in the viewer's shade, though `UNDER` is now x1.16.
- **Tried, and no good:** rib tapes painted into the colour by `lozenge.py` at 10% (white strokes on dark cloth; now
  2.5%, `acsurfaces` draws the real ones); the D.Va's dark set unchanged (as bright as the pale set in the sun; now x0.72);
  negating the painter's normals (pale on top: `N['y'] > 0` is up, as written); wear, scratches, soot and full grime on the
  cloth (blur and streaks); the tail's skin at 1024 (coarse bumps on the fin); the old green, mauve and ochre-brown
  paint as a second livery (let go, with the Orchestrator's leave); `scratchpad/refin.sh`, `rebuild2.sh` (quick loops
  that restored old OBJs; gone with the scratch folder, don't rewrite them).
- **Decisions that must survive:** Jay: the default wears lozenge with the olive-grey nose, as Munich's machine. The
  unit's arrow and "3" are removed (`spec.REMOVE`, axes x, sideways, up): a plain machine of its nation. Values:
  `OLIVE`/`COWL_PAINT` (76, 78, 62); `TAPES` 0.075; `RIB_LIMIT` 8; weave 0.008; `GRIME` 0.5, `EXHAUSTS` [];
  cloth `wear=0, scratches=0`; skins 4096 (wings, fuselage) and 2048 (tail). No value was saved from the viewer.
- **Outside the repository:** the source model `~/Coding/aces-sources/rumper-c4/` (spelled so);
  photographs, looked at only,
  `~/Coding/aces-sources/photos/rumpler-c4/` with `sources.md` (12 frames, one machine); pictures
  `~/Coding/aces-sources/pictures/rumpler-c4-7a546ef1/` (before: `-71a7ac61`); audits
  `plans/aircraft-polish/pictures/rumpler-audit-before.txt` and `-after.txt`.

- **28 December: the fuselage's seams are welded.** Its skin is in sheets whose edges lay 0.1 to 0.8 mm apart along
  the fuselage's corners, in the airframe and on into `tail.obj`: a dotted line of sky from close by, as the
  Staaken's hull had. `../../acweld.py rumpler-c4` welds them, by its row in `WELDS`: 1,400 vertexes in the airframe and 456 in the tail, none moved more than 0.35 mm;
  no triangle is added. `least` is 1 m, which takes the tail's sheet (1.25 m) and the decking (2.5 m) and leaves the cross on the right flank (0.53 m), a piece of its own. It is in convert.sh, before the bake: after a conversion, `acweld.py`, then
  `acocclusion.py`. The bake changed a few dozen greys by 0.01. Checked offline: each crack looked at from 6 cm
  against a yellow sky (29 of 160 places showed it before, about 6 m of seam, and 1 of 160 after, in a wing); six whole views against
  the unwelded model, which differ by some twenty pixels in 700,000; `check_aces`. Not seen in the game.
