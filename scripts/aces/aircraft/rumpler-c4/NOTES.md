# rumpler-c4: where its polishing stands, 25 December 2026

- **State:** 7a546ef1 on `polish-rumpler` (worktree `~/Coding/aces-data-rumpler-polish`), merged to main. Five-colour
  lozenge (dark above, pale below), olive-grey nose and cowl, black crosses with white borders, as the Deutsches Museum's
  machine; 20 of 64 surfaces, no rod, engine or gun part on a skin, ribs faint.
- **Rebuild**, from the worktree's root, about 9 minutes, through the heavy queue:
  `ACES_SOURCES=~/Coding/aces-sources ACES_PYTHON=~/Coding/quetoo/src/tools/.venv/bin/python3 ~/Coding/aces-sources/tools/pictures/heavy.sh bash scripts/aces/aircraft/rumpler-c4/convert.sh`
  then `git checkout target/aces/docs/models-rumpler-c4.txt`, then
  `ACES_DATA=$PWD/target/aces <python> -I -B scripts/aces/acaudit.py rumpler-c4` and `<python> -I -B scripts/aces/acmaps.py --list`.
  Always the whole convert.sh: `acweapon.py` cannot run twice on one conversion, and the steps' order matters
  (mgg8, struts.py, lozenge.py, acwheels … acsurfaces, acdetail, finishes.py, acocclusion). Never delete
  `parabellum.*`: the Zeppelin L 30's gun.obj wears `aircraft/rumpler-c4/parabellum`. `finishes.py` imports the AEG's
  `metals.py` and `struts.py`: when main changes those, the crankcase and propeller come out different (and it has
  broken once: a name the AEG dropped). A second identical-files rebuild and `check_aces` were never run.
- **Left to do**, the Orchestrator's order:
  1. Propeller: a strong orange since the AEG's `propeller()` changed. Paint it by a function of this aircraft's own in
     `finishes.py`, darker walnut (the C.III's copy in its finishes.py is the pattern).
  2. Cowl: mottled, with square tile edges close up (view 05). `cowl()` and `lay_nose` in `finishes.py`: lower the
     mottle's amplitude, and lay the tile continuously by place, not per face box.
  3. Struts: one olive-black coat; the museum's are wrapped in lozenge. `strut()` in `finishes.py`; take
     `lozenge()` from `lozenge.py` over the strut's length and girth.
  4. Undersides: paler than the tops, but still dark from straight below (04). Lighten `UNDER` in `lozenge.py` a step.
  5. Cockpit: untouched.
  6. Wheel covers are plain dark discs (the museum's wheels are spoked, uncovered); cylinders read as stacked rings.
  7. The audit's ribs line says 18 degrees against a limit of 8: the rest is weave and stitching times roughness 2.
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
- **Outside the repository:** the source model `~/Coding/aces-sources/rumper-c4/` (spelled so); the queue
  `~/Coding/aces-sources/tools/pictures/heavy.sh`; photographs, looked at only,
  `~/Coding/aces-sources/photos/rumpler-c4/` with `sources.md` (12 frames, one machine); pictures
  `~/Coding/aces-sources/pictures/rumpler-c4-7a546ef1/` (before: `-71a7ac61`); audits
  `plans/aircraft-polish/pictures/rumpler-audit-before.txt` and `-after.txt`.
