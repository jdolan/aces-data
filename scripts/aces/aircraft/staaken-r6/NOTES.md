# staaken-r6: where its polishing stands, 25 December 2026

**State:** the last pass, 25 Dec, on `polish-staaken-r6` (round two, 486426ed, is on main). A dark night bomber in
large hand-painted polygons, satin-black strapped nacelles, laminated propellers,
steel-tube struts; sheets of 4096 for wings and fuselage (96 texels a metre, from 48). Its cabin is lined in ply,
nine dials stand on its board, its windows are open (the pilots see out of all nine panes), and its ribs are faint.

**Rebuild** (about 25 minutes; from the checkout's root):
1. `ACES_PYTHON=~/Coding/quetoo/src/tools/.venv/bin/python3 ~/Coding/aces-sources/tools/pictures/heavy.sh scripts/aces/aircraft/staaken-r6/convert.sh`
2. `git checkout -- target/aces/docs/models-staaken-r6.txt` (the conversion drops the pillars' line; not ours to change).
- convert.sh runs night.py (mgg8 with a painter of its own), then the shared steps, metals.py (its own propeller
  painter, the AEG's woods of 24 Dec), board.py, cabin.py, windows.py, acocclusion, and last restores `wings.mat`
  and `fittings.mat` from git: Jay saved them in the viewer.
- Run twice was NOT proven. board.py, cabin.py and windows.py each leave a file that has their work, and the
  conversion writes the OBJ afresh in any case. The last pass's windows were opened by running windows.py and
  acocclusion on the shipped files, not by a whole rebuild: the same steps convert.sh runs after cabin.py.
- aircraft.json: the wheels' radius became 0.47129 (acwheels' result of 24 Dec); nothing else of it moved.

**Left to do, worst first:**
1. The reveals round the side windows read bright orange from outside in the sun (view 01): the cabin's ply. A
   darker frame, or the hull's paint on their outer half, would sit better.
2. Ribs: at `RIB_LIMIT = 14` the bands across the upper wing's top are softer but still show in a low light (view
   01). Next: 8, or a narrower ridge in `RIBS`; try it on a scratch copy first (knowledge.md, RIB_LIMIT).
3. The cabin's ply: its formers run as rings round the whole cabin, roof included, and its grain is bold; a floor of
   boards and plain roof cloth, as the Zeppelin's `cabin_skin()`, would read better.
4. Nose gunner's coat through the skin below the ring (view from below the nose): lower seat or a ring floor.
5. Tailplane and lower wing tips are stepped. Not checked against `three-view-1919-typ-r6.jpg`: do that first.
6. Audit: "the nose wears the wings' picture over 10.3 m2", never looked into. 6 "white" parts are the crosses' fields.
7. The fuselage's polygons break at each of its corners: each face takes the flat field of the axis it faces most.
   night.py's `hull()` and `unrolled()` lay them round the fuselage instead, but are off (`UNROLL = False`): on the
   cabin's sides they came out as tall slivers, so the sections hull() measures there are wrong (too deep or too
   wide: wing roots or the cabin's floor counted in). Round two's build began before that code, so main never had it.
8. No second livery. R.30 flew in fine printed fabric, an even dark tone: a livery with a photograph behind it.
9. No blind second look since the first version; no full views.sh set since then either.

**Tried, and no good:**
- A 4096 atlas of the source's paint: the paint itself is 48 texels a metre. Paint afresh by position (night.py).
- Hexagons by the corners' smoothed normals: drawn out 5x along leading edges. Use each face's own normal (`flat`).
- Hexagons of 0.34 m with dark seams (SEAM_DARK 0.80): read as leaded glass, and are too small for the photographs.
- acdetail wear and oil on the nacelles and struts: white flecks and rust streaks. Keep `wear=0, scratches=0`.
- Clearing the cabin glass by its colour, its specularity or its sky stage: the panes were pale because the skin and
  the lining ran on behind them. windows.py cuts both away within each pane's outline (the glass's nine pieces),
  splitting the faces along it, and closes each opening's sides with a reveal. The glass is main's, reflecting.
- `from_surfaces(interior='linen')`: a TypeError. Extra rules are positional: `('linen', dict(surf='interior'))`.

**Decisions that must survive:**
- Polygons about 0.75 m, three to the fuselage's depth, soft contrast, no outlines (`r25-16-tail-fuselage-hexagons.jpg`,
  `r27-16-nacelle-wheels-wing-underside.jpg`); colours as night.py `COLOURS`, of the Ottawa AEG's cloth.
- Nacelles black, never blue, with strap hoops and fasteners (`krakow-nacelle-r36-16.jpg`).
- Jay's `.mat` values: wings specularity 1, fittings specularity 2.5. Propeller roughness 0.35 (Orchestrator's word).
- Propellers dark walnut and ash (`r27-16-nacelle-wheels-wing-underside.jpg`, Krakow's broken blade), not the AEG's
  orange brown: metals.py `WALNUT, ASH`. Ribs faint fine lines: `RIB_LIMIT = 14` in surfaces/staaken-r6.py.
- Dark is right for a night bomber: don't lighten it for the viewer.

**Outside the repository:** the rebuild reads the source model named in `scripts/aces/aircraft/staaken-r6/spec.py`
(under `~/Coding/aces-sources/`), and `scripts/aces/aircraft/aeg-g4/metals.py` in the repository. Photographs, looked
at only: `~/Coding/aces-sources/photos/staaken-r6/` with `sources.md`. Pictures: `~/Coding/aces-sources/pictures/`
`staaken-r6-53f4dd36/` (main before), `staaken-r6-cdfab0d3/` (first version), `staaken-r6-round2/`,
`staaken-r6-last/` (the last pass).
