# albatros-d5: where its polishing stands, 25 December 2026

**State:** `polish-dva` at b54de515, merged to aces-data main by the Orchestrator; nothing unmerged. Clean varnished
plywood, grey-green nose metal, lozenge wings at 4096, crosses whole, no line through the rudder's cross. check_aces
228 of 228. acaudit was last run at c8491b2f, not after; checkcredits and acaxes were never run by me.

**Rebuild** (10 to 20 min; it takes the heavy-job lock itself; run twice, it changes nothing):
`cd <worktree> && ACES_PYTHON=~/Coding/quetoo/src/tools/.venv/bin/python3 bash scripts/aces/aircraft/albatros-d5/rebuild.sh`
Order inside: runup.sh (plywood, upscale, seam, tapes), finishes, level_wheels, tailplane, rudder_seam, lozenge,
`acsurfaces.py build`, `acdetail.py classes` and `build`, varnish, `centreline.py`, then `acocclusion.py albatros-d5`,
which MUST stay
last: rudder_seam.py rewrites points in tail.obj, and check_aces refuses an unbaked point. Don't run the steps singly
out of order, and don't edit a recipe while it runs. Never edit `manifest.mf`.

**The line down the upper wing** (25 Dec) was the centre section, both halves of which wear `wings_right`: the rib tape
and the relief's rib on the centre line, split between two charts, and the unpainted texels between the charts.
lozenge.py lays no tape or bolt's join there, and centreline.py flattens the relief about the line and fills the texels.
A rebuild also moves a few texels of the fuselage's sheets and a point of rudder.obj each time: keep what you meant to
change and `git checkout` the rest.

**Left to do,** worst first (last pass, 25 Dec, fixed: the fin in the fuselage's own panels, `plywood.py`; the data plate
painted out of the plain skin, `STENCIL` box widened; item 3 below not touched):
1. Rib tapes still read as short bright streaks (07, 10), even with `NEAR` 42 in `tapes.py` (was 34): they need to be
   found across the whole chord, not only where a run is under `WIDEST`; try drawing them from the rib positions.
2. A small pink triangle under the upper wing's leading edge by the cut-out (10), and a pale chip at the cut-out's
   right corner (03): a few folded faces in a small panel; place them by hand in `lozenge.py`'s small-panel rule.
3. The tail skid's black shoe and band are still black: `skid()` in `finishes.py` (dark parts-skin faces aft of
   x = -2.4) did not catch them, so they are not on the parts skin; find which skin and material they take.
4. A faint pale mark remains low on the right flank where the data plate was.
5. Wingtips smear edge-on; the audit counts 92 rods, 1 engine part and 23 gun parts on the parts skin, 5 parts white.
6. The rudder panel's 19 mm step shows as a thin shadow line from the right. It is the model's: left by decision.

**Tried, and no good:**
- Finding folded lozenge texels by rasterising in reverse order: finds none. The rasteriser's pick among folded faces
  differs between runs; decide by panel (majority), never by the winning face.
- Spilling the nose paint from all "metal" texels: the sheet's ground has specks that pass for metal; seam.py then
  recut 521k texels (about 200k is right) and the tailplane's black rectangles returned. Spill from big panels only.
- Curing the rudder's line in the texture: the cause was the fin's coplanar rear edge in tail.obj (now 6 mm a side).
- GRIME above 0.2: brown clouds on the plywood. RIB_LIMIT 30: dark rib bars on the upper wing; 16 is right here.

**Decisions that must survive:** `GRIME = 0.2`, `OIL = 0.2`, fuselage `wear=0.35, scratches=0.2, relief=0.5`
(`detail/albatros-d5.py`); `RIB_LIMIT = 16` (`surfaces/albatros-d5.py`); the engine in the shared black enamel; the
three liveries and their colours as `liveries/albatros-d5.py` has them; the `.mat` values as committed (don't press
Save in the viewer). Brightness is not to be tuned to the viewer: its light is Jay's.

**Outside the repository** (`ACES_SOURCES`, default `~/Coding/aces-sources`):
- `~/Coding/aces-sources/albatros-d5a/x/Albatros_DVa/` : the package's original sheets, `objects/Parts.png` among them;
- `~/Coding/aces-sources/albatros-d5a/up/` : the upscaled sheets, written by runup.sh and read by the later steps;
Pictures of each build: `~/Coding/aces-sources/pictures/albatros-d5-{d58eaf7e,c8491b2f,b54de515}`.

**30 December: thinned.** `tools/aircraftfu/convert/acthin.py albatros-d5`, as rebuild.sh ends now: 107,480 triangles to 88,704 in all
its parts, the airframe's 60,019 to 43,122. Triangles are only taken out, those that each part hides itself; no corner
is moved. Looked at in 573 pictures before and after: 87 pixels of 396 million differ, none in patches and none of sky
through the skin; from 49 places of the seat and the sights, no sky in 4050 pictures. A thinned OBJ is marked, and is
neither baked nor thinned again: to change anything earlier, bring back the OBJs from 462087e0. Not seen in the game.

**30 December: thinned anew, with a look from beside.** Before anything goes, `acthin.py` now also looks from 0.5 to 4 m
off at what it did not see from far off, as a wing, a hull or a neighbour can hide from afar what shows from close by.
It gives back 3,164 triangles: 107,480 to 91,868, where the thinning before left 88,704. Thinned from the OBJs of
462087e0. Looked at old against new from 5,192 places round all that went, 0.5 to 4 m off: 73 pixels of 3,985 million
differ in all the 5,765 pictures, none in patches, no pixels of sky through the skin; from the seat, no pixels of sky in
4,050 pictures. The figures above are the thinning before this one. Not seen in the game.
