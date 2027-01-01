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
  2. Gun breech flat black: the shared `aircraft/common/gunsteel`. Stays, by the Orchestrator's word.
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

**30 December: the top corners closed, and thinned.** The flank and the deck are sheets that don't share their
corners. From behind the cockpit to the nose, on both sides, their edges stood 0.1 to 3 mm apart, and showed the sky;
from x 0.2 to 1.7 m the deck ended 6 mm below the flank's edge, which showed it from low astern. `seam.py` parts each
edge where the other's corner lies and joins the two, with acthin.py's zip: 101 triangles more, 37 corners moved, the
farthest 7.3 mm. No hinge is near. acweld.py was tried first, at 3 mm: it moved each edge to where the other had been,
and left dots of sky. Drawn in paint from four places before and after, the shape and the paint look the same; the
flank's shade changes by a few parts in 255 where it has more corners.

**30 December: thinned anew, with a look from beside.** Before anything goes, `acthin.py` now also looks from 0.5 to 4 m
off at what it did not see from far off, as a wing, a hull or a neighbour can hide from afar what shows from close by.
It gives back 4,478 triangles: 94,856 to 82,560, where the thinning before left 78,082. Thinned from the OBJs of
462087e0, with the top corners closed by `seam.py` and the occlusion baked after it. Looked at old against new from
4,866 places round all that went, 0.5 to 4 m off: 162 pixels of 3,755 million differ in all the 5,433 pictures, 1 in
patches, 1 pixel of sky through the skin; from the seat, no pixels of sky in 4,050 pictures. The figures above are the
thinning before this one. Not seen in the game.

Then baked, and `tools/aircraftfu/convert/acthin.py halberstadt-d3`, as convert.sh ends now: 94,755 triangles as it shipped, 94,856 with
its corners closed, 78,082 thinned; the airframe's 64,073, 64,174 and 49,514. Triangles are only taken out, those that
each part hides itself. Looked at in 567 pictures before and after the thinning: 48 pixels of 392 million differ, and
none is sky; from 49 places of the seat and the sights, no sky in 4,050 pictures. A thinned OBJ is marked, and is
neither baked nor thinned again: to change anything earlier, bring back the OBJs from 462087e0 and run seam.py,
acocclusion.py and acthin.py. Not seen in the game.

- **1 January: the cloth has depth** (`relief.py`, last in convert.sh; the fleet's pass,
  `aces-sources/plans/relief-brief.md`). The wings' ribs were a quarter of a millimetre under a weave, made for a
  roughness of 2; the elevator and the rudder were flat.
  - `wings` and `lower`: ribs 0.30 m apart, where the old map had them, 2.2 mm of sag in a bay (the Pfalz D.III's
    measure), taut at the edges, the tips and the ailerons' open hinge. The sheets are an atlas, so nothing is laid
    out in the picture: a texel's place on the model says which rib is nearest and how far the surface's rim is. The
    crosses' plates take the wing's relief. The old weave and `RIBS = 0.25` no longer reach these two maps.
  - Elevator and rudder (on `fuselage`): ribs 0.22 m apart, by eye: none were drawn, and no photograph at hand shows them.
  - The fuselage's own relief (`fuselage_relief`) is not drawn again: its slopes are doubled for roughness 1 and its
    gloss carried from under an exponent of 16 to a median of 34, once, by a stamp (`relief.json`).
  - `wings`, `lower`, `fuselage` and `fuselage-althaus` are at roughness 1, specularity 2.75 and 2.5, written by
    relief.py after surfaces/halberstadt-d3.py's MATERIALS (2 and 1.25, 2 and 1).
  - The colour takes the hollows' shade once, and no pale tape. `achue.py --against` the shipped sheets: no texel's
    hue moved in any of the four (greatest 0.02).
  - Not touched: `cowl`, `cowl-under`, `cowl-althaus`, `cover`, `tube`, `exhaust`, `cockpit`, `dials`, `gun_jacket`,
    `propeller`. The radiator is `aircraft/common/radiator`: a fine, even mesh, with no frame of its own.
  - The white plates of the upper wing's crosses have a fold in them near the leading edge: the model's.
