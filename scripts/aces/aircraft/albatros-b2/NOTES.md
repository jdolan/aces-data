# albatros-b2: where its polishing stands, 25 December 2026

- **State:** `polish-b2` @ `180201de` (worktree `~/Coding/aces-data-b2`), merged to main by the Orchestrator. Clean cream
  linen with faint ribs, plain varnished plywood, a grey riveted nose, pale radiator slats, an engine by part; a blind
  reviewer still calls it "far" from the N.28. Pictures: `~/Coding/aces-sources/pictures/albatros-b2-3037bb2b+/`.
- **Rebuild:** `~/Coding/aces-sources/tools/pictures/heavy.sh scripts/aces/aircraft/albatros-b2/rebuild.sh` from the
  worktree's root (about ten minutes: run it in the background). It is idempotent: a second run changes nothing. It
  works on the SHIPPED OBJs in place, so never start again from the source model: `finishes.py`, `shared.py`,
  `smooth.py`, `nose.py` and `propeller.py` only move faces that are still on their old materials. `propeller-hub.obj`
  is written from nothing by `propeller.py`. The instrument and glass `.mat` and the interior's maps are restored from
  git at the end, on purpose: acsurfaces would overwrite them.
- **Left to do**, worst first:
  1. Lower wing's leading edge by the root dark and ragged (view 05, lower left): the underside's chart bleeding round.
     Probably the sheet's underside tint under those faces; measure the sheet there, then repaint in `crosses.py tint()`.
  2. Wing undersides dark khaki, no ribs, black scratchy ticks near the roots (04, 09). The ticks are NOT acdetail's oil
     or soot; look for them in the upscaled sheet (`texture.png`) itself.
  3. Louvres: two pale and two dark ticks each side of the nose (05). They are the scoops' top and bottom end caps
     (faces about x 2.72..2.86, up -0.16 and 0.08, |z| 0.43), not holes. Cure: remodel the scoops as pressed ovals.
  4. Wing edges undulate; the crosses' borders wobble with a grey halo (08, 10): redraw in `crosses.py`.
  5. Cowl hatch is a drawn circle, joints hairlines; radiator reads as a roller blind; camshaft cover too white
     (`alloy` is casting x2.2: try 1.6); brass carburettors mottled; stubs fuzzy.
  6. Cockpit: board blurred, dials small, coaming speckled. Tyres polygonal. Windscreen opaque blue. No second livery.
  7. Struts varnished orange; Malmen's Sk 1 has grey ones. Jay's to decide.
- **Tried, and no good:** a rib set's `strength=` past the limit (byte-identical maps: `RIB_LIMIT` is the control);
  `oil=` and `exhausts=None` against the underside ticks; blending the sheet to cure cloudy linen (the cause was
  acdetail's grime: `GRIME = 0.2`); painting the belly on the sheet (its faces have no area there: it has its own
  material `belly`); moving the "louvre" faces of `texture` low on the nose to the cowl (they are the wing-root strip);
  closing the scoops' "gaps" (a rounding crack, 0.1 mm); shared aluminium, casting or copper for a new part without a
  `pick` (the "as it was once" lines in `shared.py main()` swallow them on the next run).
- **Decisions that must survive:** `texture.mat` roughness 2, hardness 1, specularity 3.25 (Jay's). `RIB_LIMIT = 16`,
  `GRIME = 0.2`, `PATCHES = 0`. Colours after Malmen's Sk 1 "04", Vienna's HGM machine and Krakow's B.IIa
  (`~/Coding/aces-sources/photos/albatros-b2/sources.md`): cream linen, plain plywood, pale grey nose, mid grey legs and
  wheel covers, rust-brown stubs, pale radiator. Observer's seat origin x 0.70622 in `aircraft.json`.
- **Outside the repository:** `~/Coding/aces-sources/albatros-b2-up/texture.png` (the upscaled sheet, read by
  `crosses.py`), `interior-orig.jpg` and `panel-orig.jpg` there (read by `interior.py`); Python at
  `~/Coding/quetoo/src/tools/.venv/bin/python3`. `nose.py` imports `scripts/aces/aircraft/aeg-g4/metals.py`.

# Handover: albatros-b2 (paused 24 Dec by the Orchestrator)

Worktree `~/Coding/aces-data-b2`, branch `polish-b2` (main merged in, WIP commit on top). Not reviewed, not pushed.
- Done: `aircraft/albatros-b2/finishes.py` (parts to materials) then `shared.py` (shared metals, wrapped cowl, spruce struts), before acleather's mark; the sheet upscaled to 4096 (`upscale4096.py ... remacri-4x` into `~/Coding/aces-sources/albatros-b2-up/texture.png`) and `crosses.py` (redraws the crosses, seeds the 4096 diffuse); maps rebuilt at 4096 with the shared rib strength.
- Rebuild order: finishes, shared, upscale, crosses, `acsurfaces.py build`, `acdetail.py classes`, `acdetail.py build`, then `git checkout` the instrument and glass `.mat` and interior files that it resets.
- Half done: the last rebuild (cross windows no longer take the metal's colour) is not yet looked at. Check the grey patch above the tail cross is gone (`shot.sh ... "45 20 0.3"`).
- Still wrong: cowl too bright and furred; radiator honeycomb unchecked from close; ~385 wood faces still red; hub blur; saw-toothed trailing edges (smooth curves rib to rib); cockpit board and bulkhead; fabric is smoothed by the upscale; wheels tyre/cover split; no audit "after", no `check_aces`, no MB figure yet.
