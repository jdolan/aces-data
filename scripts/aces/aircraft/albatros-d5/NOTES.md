# albatros-d5: where its polishing stands, 25 December 2026

**State:** `polish-dva` at b54de515, merged to aces-data main by the Orchestrator; nothing unmerged. Clean varnished
plywood, grey-green nose metal, lozenge wings at 4096, crosses whole, no line through the rudder's cross. check_aces
228 of 228. acaudit was last run at c8491b2f, not after; checkcredits and acaxes were never run by me.

**Rebuild** (10 to 20 min; it takes the heavy-job lock itself; run twice, it changes nothing):
`cd <worktree> && ACES_PYTHON=~/Coding/quetoo/src/tools/.venv/bin/python3 bash scripts/aces/aircraft/albatros-d5/rebuild.sh`
Order inside: runup.sh (plywood, upscale, seam, tapes), finishes, level_wheels, tailplane, rudder_seam, lozenge,
`acsurfaces.py build`, `acdetail.py classes` and `build`, varnish, then `acocclusion.py albatros-d5`, which MUST stay
last: rudder_seam.py rewrites points in tail.obj, and check_aces refuses an unbaked point. Don't run the steps singly
out of order, and don't edit a recipe while it runs. Never edit `manifest.mf`.

**Left to do,** worst first:
1. Rib tapes read as short bright streaks, not full-chord tapes (07, 10): `tapes.py` draws them; lengthen them there.
2. The fin's wood is darker and more brushed than the fuselage's: give it the fuselage's own plywood, as the D.III
   session did (see its handover note).
3. A small pink triangle under the upper wing's leading edge by the cut-out (10), and a pale chip at the cut-out's
   right corner (03): a few folded faces in a small panel; place them by hand in `lozenge.py`'s small-panel rule.
4. The torn-edged pale data plate low on the right flank (02): paint it out in `plywood.py`, or redraw it square.
5. The tail skid's black shoe and band: `finishes.py` takes them for black from the parts sheet; give them steel.
6. Wingtips smear edge-on; the audit counts 92 rods, 1 engine part and 23 gun parts on the parts skin, 5 parts white.
7. The rudder panel's 19 mm step shows as a thin shadow line from the right. It is the model's: left by decision.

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
- `~/Coding/aces-sources/tools/pictures/heavy.sh` (the lock), `views.sh` and `shot.sh` (pictures).
Pictures of each build: `~/Coding/aces-sources/pictures/albatros-d5-{d58eaf7e,c8491b2f,b54de515}`.
