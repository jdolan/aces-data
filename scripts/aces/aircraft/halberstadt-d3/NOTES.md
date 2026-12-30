# halberstadt-d3: where its polishing stands, 25 December 2026

- **State:** branch `polish-halberstadt-d3`, the last pass of 25 Dec (worktree `~/Coding/polish-halberstadt-d3`), on
  `3a2f703e`, which the Orchestrator merged. Seven rounds. It reads as a clean two-colour camouflaged scout with a white
  fuselage field, a slotted grey gun jacket, drawn dials, the nose's underside in the fuselage's sky blue, and a second
  livery `althaus` (umber fuselage and cowl, white octagon on the rudder, yellow A). Last pictures:
  `~/Coding/aces-sources/pictures/halberstadt-d3-16d3be2f+/`, Althaus in `-257fed94+/`.
- **Rebuild:** from a clean checkout, one command, which runs every step in order (convert.py, acwheels, acround,
  acbreak, acleather, acsurfaces build, acdetail classes and build, acsurfaces mats, skins.py, acocclusion):
  `scripts/aces/tools/heavy.sh scripts/aces/aircraft/halberstadt-d3/convert.sh`
  Everything in the aircraft's target folder is made by it; nothing is hand-edited and nothing must be kept back. Do
  not run a single step alone after it but acocclusion last: whatever writes an OBJ again drops the occlusion. Do not
  edit a recipe while it runs (it failed twice so). The rebuild-twice proof was never run by me (skipped that night).
- **The fuselage's relief** (Jay: flat) is drawn by place: `fuselage_relief` in surfaces/halberstadt-d3.py, after the
  photographs period-40 and period-01 (plywood, hatches, nails, the laced seam at SEAM_X, longerons and frames aft).
- **Left to do**, worst first:
  2. Gun breech flat black: the shared `materials/gunsteel`. Stays, by the Orchestrator's word.
  3. Exhaust runs aft along the side where most photographs show a vertical stack: the model's shape. Stays.
  4. Aileron's trailing edge stands above the wing's: the model's; kept (German ailerons were often so; no drawing).
  5. #1346's saw-tooth ahead of the cockpit and the propeller's spikes at the hub: seen in no view since round 2, but
     not proven gone by a measure.
- **Tried, and no good:**
  - Painting the wing crosses into the cloth and dropping their plates (`take_marks`): the plates ARE the wing's
    surface there, so the wing got holes. Removed.
  - Alpha-tested slots in the gun jacket with light texels beneath: at distance the mips average the alpha away and
    the jacket goes solid. The holes' own RGB must be dark (14,14,15).
  - Cutting the weave on class `fabric` alone: the white field and crosses are class `ribbed`. Cut on both.
  - Moving the tank onto the `wings` skin: no gain; it is on the `cowl` paint.
  - `acaxes.py --fix-report`: no such flag. The wheels' 2.7 mm are cured in convert.py (`centre_wheels`).
  - The wheel covers ship in wing-left.obj and wing-right.obj (acbreak.py), not in wheels.obj: look there for
    them. Their fan was flat facets, cured by `wheel cover` in SMOOTH; the hard edge left across them is the tyre's
    shadow.
  - The dark rectangle under the exhaust is the pipe's cast shadow, not a bad normal. Leave it.
- **Decisions that must survive:** `RIBS = 0.25`, weave 0.005 / tint_weave 0.004 on fabric and ribbed; detail recipe
  PATCHES 0, OIL 0.15, GRIME 0.12, FADE 0.3, SCRATCHES 0.15; paints `tube` (98,108,94), `cowl` (56,66,44),
  `exhaust` (66,50,42), `cowl-under` SKY (164,182,192) below COWL_UNDER -0.55;
  gun jacket steel (88,89,92), one step darker at the Orchestrator's word; Althaus's umber
  BROWN (70,62,58), A yellow (236,204,60), octagon 0.50 m; under-wing rib shade 10%; `SMOOTH_ANGLE = 50`.
  The `.mat` values come from `surfaces/halberstadt-d3.py`'s MATERIALS (rules are full-match regexes), never by hand.
- **Outside the repository:** `~/Coding/aces-sources/halberstadt/Halberstad+D.fbx` and
  `~/Coding/aces-sources/halberstadt/txt.zip` (the rebuild reads both); `assimp`; the Python at
  `~/Coding/quetoo/src/tools/.venv/bin/python3`. Photographs (look only):
  `~/Coding/aces-sources/photos/halberstadt-d3/` with `sources.md`.

**30 December: thinned.** `../../acthin.py halberstadt-d3`, as convert.sh ends now: 94,755 triangles to 79,792 in all
its parts, the airframe's 64,073 to 51,224. Triangles are only taken out, those that each part hides itself; no corner
is moved. Looked at in 567 pictures before and after: 141 pixels of 392 million differ, 84 in patches and 84 of sky
through the skin; from 49 places of the seat and the sights, no sky in 4050 pictures. Those
84 are along a seam near OBJ (2.0, 0.44, 0.10), which showed a dotted line of sky before and shows a few centimetres more
of it now: a weld would close both. A thinned OBJ is marked, and is neither baked nor thinned again: to change
anything earlier, bring back the OBJs from 462087e0. Not seen in the game.
