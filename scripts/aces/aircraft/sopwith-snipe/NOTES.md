# sopwith-snipe: where its polishing stands, 25 December 2026

- **State:** Jay's pass of 25 December, on branch `snipe-sights`. A Snipe in France in 1918: PC10 as the Camel's, on
  top and sides, clear-doped linen under, the nose's metal in grey aluminium, white letters and ringed roundels on the
  olive, varnished spruce struts, black undercarriage legs, olive wheel covers, a mahogany airscrew; no Aldis, a
  ring-and-bead foresight, and a windscreen with rounded corners. (Until then it was the RAF Museum's E6655 in silver,
  which Jay rejected: "an accurate livery for the RAF museum's E6655 snipe, it's just not how they were painted in WW1".
  His photographs: E6938 at Ottawa and the flying F2367, `ottawa-2025.jpg` and `f2367-wb-4.jpg`.)
- **Rebuild**, from the worktree's root, one command:
  `ACES_SOURCES=~/Coding/aces-sources ACES_PYTHON=~/Coding/quetoo/src/tools/.venv/bin/python3 scripts/aces/tools/heavy.sh scripts/aces/aircraft/sopwith-snipe/convert.sh`
  then `git checkout target/aces/models/aircraft/sopwith-snipe/aircraft.json`: the conversion resets the wheel radius
  (0.35415 to 0.35031), and the shipped value must stay. convert.sh runs, in order: mgg8.py, `cowl.py` (repaints the
  clean skins: the cowl to aluminium, the cockpit's wood darker, the fuselage's drawn grid softer), `livery.py` (the
  maker's silver dope to PC10 and linen, by place), acwheels, acround, acbreak, acsurfaces build, acdetail, acsurfaces
  mats, `finishes.py` (splits the materials, paints the airscrew, and moves the board onto `board.py`'s picture),
  `sights.py` (the Aldis out, the foresight and windscreen), `acnose.py` (the nose and cowl's faces to `nose`, a material
  of their own on the fuselage's sheet, Jay 25 December: tune `nose.mat`, the canvas is `fuselage.mat`), acocclusion. Don't run these out of order; cowl.py,
  livery.py, finishes.py and sights.py, run again, change nothing. fuselage.mat and wings.mat were as Jay saved them
  until 1 January 2027; relief.py, the last step, sets them now (below).
- **The shared painters:** finishes.py takes its laying from `acpainters.py` (`move`, `lay_tile`, `pieces`,
  `box`, `raster`, `faces_of`, `skid`, `grain`), and a change there still changes the Snipe. It paints the airscrew with
  its own `propeller()`, in two tones of mahogany (WALNUT, ASH).
- **Left to do**, worst first:
  1. Roundel's blue in stepped bands, the fin's weave coarse close up: the fabric class's `detail` 1.5 and the 1024
     tail skin; an upscale of `tail` would cure the weave.
  2. Audit: the nose wears the wings' picture over 0.3 m2; median 191 texels/m; gunsteel stretched over 1.3 m2.
  3. Guns read black in the nose view, though they show their form from the side.
  4. The maker's own dials (material `dials`, x 1.57) stand behind the board, where nobody sees them: left alone.
  5. The serial is still E6655 and the letter "B", from the maker's markings.
- **Tried, and no good:** RIB_LIMIT alone (20, then 14) against the bands: the sag between ribs made them, RIBS
  `scale=0.35` cured most. Blurring the airscrew's relief (`calm`) against a blocky blade: the cause was the atlas's
  tiny charts (`lay_airscrew` cures it). Grey paint on the cowl, from the Washington and airworthy machines: E6655's
  is bare metal. The shared blued steel on the guns: one black block.
- **Decisions that must survive:** Jay's (25 December): PC10 in the Camel's colour, the cowl solid grey as the nose's
  aluminium; no Aldis sight; the foresight's wire thinner and round, its post a spike above the ring's edge with a bead
  dead-centre; the windscreen's corners rounded as the Camel's. cowl.py: cowl GREY (134,136,139), which acdetail reads
  as aluminium; cockpit wood (104,72,38); the grid kept at 0.35. livery.py: PC10 (79.5,80,64.5), CREAM (212,202,178),
  white rings on olive only. finishes.py: legs BLACK, wheel covers PC10, hub plate PLATE and its bolts on `hub`, a
  smooth bright steel of its own (the shared steel's grain speckled on a plate seen this close). Detail recipe: OIL
  0.25, GRIME 0.2, WEAR 0.6, SCRATCHES 0.4, no patches, no mud: at the fleet's full weathering the olive streaked and
  the grey cowl turned muddy. Surfaces recipe: RIB_LIMIT 14, RIBS scale 0.35.
- **The board is a guess:** no photograph of a Snipe's instrument board was found on any machine. `board.py` draws a
  fair guess at a Sopwith board of 1918, as the Triplane's `fittings.py` does: altimeter, air speed in knots,
  revolution counter, air pressure gauge and two magneto switches, on varnished ply, on the maker's own wooden panel
  at x 1.54, which the pilot sees 35 to 45 degrees below his eye.
- **Outside the repository:** `~/Coding/aces-sources/sopwith-snipe/` (the maker's download, read by mgg8.py);
  `~/Coding/aces-sources/photos/sopwith-snipe/` (24 photographs and `sources.md`, looked at only);
  `~/Coding/aces-data-polish/scripts/aces/acaudit.py` (the audit).
- **Guns (Jay, 25 December: the old ones were bad):** its two Vickers are the Sopwith Camel's, set forward to 2.78 so that their breeches stop ahead of the windscreen. `acborrow.py` does it, in convert.sh; the donor's
  materials are worn as they are, so a change to their textures shows here too.

- **28 December: the fuselage's seams are welded.** Its skin is in sheets whose edges lay 0.1 to 0.8 mm apart along
  the fuselage's corners, in the airframe and on into `tail.obj`: a dotted line of sky from close by, as the
  Staaken's hull had. `../../acweld.py sopwith-snipe` welds them, by its row in `WELDS`: 1,528 vertexes in the airframe, with 5 drawn onto an edge, and 420 in the tail, none moved more than 0.44 mm;
  no triangle is added. It is in convert.sh, before the bake: after a conversion, `acweld.py`, then
  `acocclusion.py`. The bake changed a few dozen greys by 0.01. Checked offline: each crack looked at from 6 cm
  against a yellow sky (58 of 160 places showed it before, about 5.5 m of seam, and 4 of 51 after, 0.1 m at the nose's ring and the wings); six whole views against
  the unwelded model, which differ by some twenty pixels in 700,000; `check_aces`. Not seen in the game.
- **29 December: mended, as the Dolphin and the Pup were (Jay found theirs in the viewer; `../../acmend.py --report`
  then found the same kinds of loose end on every one of mgg8's models).** `../../acmend.py sopwith-snipe` ties down,
  by its row in `MENDS` (wires of `gunsteel` no thicker than 8 mm: the Vickers' barrels are of the same steel), what
  the source leaves hanging in the air; 154 points move, in the airframe, the tail and both wings, and no triangle is
  added.
  - The elevator's four cables stopped 4 to 5 mm short of the horns' tips: made fast to them. The upper pair's front
    ends hung 70 mm outside the fuselage behind the cockpit: led into it. The rudder's two cables ended 42 mm to
    either side of the plate at the rudder's foot: made fast to it.
  - The tailplane's four bracing wires stopped 25 and 33 mm short of it, and the two landing wires 36 mm short of
    the nose's side: carried on.
  - `../../acnose.py sopwith-snipe --line` finds nothing to cut: the nose's paint ends along the faces' edges here.
  - It runs after `acweld.py` and before `acocclusion.py`, which bakes the changed places afresh, and the thinning.
    Checked offline, by the processor's own pictures (`aces-sources/tools/mend/look.py`: no GPU, so not the game's
    light), each kind of place before and after. Not seen in the game.
- **29 December: the rims of the hub's plates straightened** (the Orchestrator asked, after the Pup's decking: the
  survey for teeth found them here). `finishes.py` gives the hub's two plates their bright steel face by face, by
  each face's middle: the plate aft is what lies 65 to 79 mm behind the airscrew's middle. That plate is 13 mm thick
  (x 2.837 to 2.850), and of the two triangles of each face of its rim one's middle is within that and the other's
  behind it: 40 teeth round the rim, bright and blued by turns, seen behind the airscrew. Two faces of the fore
  plate's rim stood where `finishes.py`'s reach about the axis ends, and stayed blued. `mend.py`, this aircraft's
  own, gives the hub each face of the blued steel that has the hub on two of its sides (`../../acteeth.py`), laid on
  the hub's tile: 42 faces, 50 cm2. The plate's back, which faces the engine, stays blued. No point moves.
  `convert.sh` runs it after `acmend.py`. Drawn before and after by the processor; not seen in the game.
- **29 December: the nose's edge against the canvas levelled** (the Orchestrator saw it in the game, in the thinned
  model and the one before alike: "a ragged, stepped edge down the whole side, seen from 1.7 m out", in the open on
  every Snipe). The nose's metal ends against the canvas all round the fuselage, aslant: x 1.41 at the keel, 1.67 at
  the top. The model's maker gave the metal its part of the skin by whole faces, and the faces' rows run upright, so
  the edge went down each side in steps: 3.89 m of edge, 42 steps, 1.38 m of them, as much as 23 mm to either side of
  the plane that it follows. The two materials lie on different parts of the fuselage's skin, the one grey and the
  other olive, so the steps were in the paint and not in the finish alone (the earlier line here, that only the finish
  differed, was wrong; `../../acnose.py --line` found nothing to cut because the paint ends along the faces' edges).
  `acteeth.straighten()` does not help: few of these faces have the other material on two sides.
  - `../../acteeth.py` has `level()` for it, and `mend.py` calls it with the plane `NOSE`, fitted to the edge as it
    was (left x = 0.255 y + 1.487, right x = 0.253 y + 1.488, OBJ axes). It cuts the faces that the plane crosses
    within 5 cm of the edge, and gives each piece on the wrong side to the other material, in the paint of the face
    beside it: that face's own texture coordinates at the corners they share, the third a quarter of the piece's depth
    inside that face. 174 edges cut, 178 faces made 522, 81 pieces to the nose (57 cm2) and 99 to the canvas (81 cm2).
    The edge is 3.21 m now, with 4 steps left, 1.5 cm of them: 5.5 mm over 12 mm at (1.43, -0.21, 0.46), under the
    lower wing's root, 2.9 mm over 34 mm at the keel, 1.4 mm over 3 mm on the right side.
  - No point of the model moves: the cuts are in the faces' own planes. The airframe has 87,624 triangles, 344 more,
    and the aircraft 144,241. The edges that one face alone uses went from 14,126 to 14,130: four of the cut edges
    were open already. It was done on the thinned model, which stays marked as thinned; a rebuild does it before the
    thinning.
  - A piece's paint is its neighbour's, turned over along their common edge, so the normal map's grain is mirrored on
    a strip 5 to 23 mm wide at the edge. On sheet metal and doped canvas that was not seen in the processor's pictures.
  - Drawn before and after by the processor (`aces-sources/tools/mend/look.py`), from the Orchestrator's eye on both
    sides and from below, and square from the left with each face's material and its paint: one straight edge, no
    streak in the paint. Not seen in the game.
- **29 December: the aircraft is thinned whole.** It had 220,685 triangles all-in. `tools/aircraftfu/convert/acthin.py sopwith-snipe` takes
  out what nobody can see and the corners that a flat area does not need, of every part: it has 143,897. The airframe
  went from 141,343 to 87,280, the tail from 8,989 to 6,135, the wings from 16,729 and 16,739 to 11,118 and 11,221,
  the rudder from 4,548 to 2,942, each of the four ailerons from about 4,200 to between 3,095 and 3,194, the elevator
  from 3,358 to 2,488, the wheels from 6,160 to 4,820 and the propeller from 6,007 to 5,312. No lip is laid at a
  hinge, so no hinge is closed, and no part is dropped. No skin is named for it beyond its `WELDS` row's (`fuselage`,
  `nose`): its `wings` have no inner faces (0% twins), and the one material with many twins, `gunsteel` (26%), is
  iron. Every part's surface stays within 0.20 mm of where it was read.
  - It was thinned twice. The first time (82c0e931) the gun jackets lost their inner faces behind the louvres, and
    from the seat the sky showed through the jackets' slots in three slivers, bright on the guns, which is where a
    pilot looks for the whole flight. `acthin.py` shut every gap of two cells in its pictures from the pilot's eye,
    as it shuts a hairline crack in those from outside; from the eye two cells are a millimetre and a half at the
    guns, a slot's width. It shuts nothing from an eye now, and looks from where the eye rests at the scale of the
    game's zoom, and from 4,096 places within 20 cm of that. The aircraft was thinned again from the models of
    5351c8b7, and kept 1,701 triangles more than the first time (143,464).
  - And twice more, from the mended models (d0c6b4f0). The third time (143,457, set aside) a shadow 3 cm by 17 cm
    lay on the centre section's top beside the trim of its cut-out, about (1.995, 1.046, -0.219): 11,529 of
    `check.py`'s 11,601 pixels in patches. A corner in full light at the trim's edge had been merged into one in
    its shade 6 mm off: `flatten()` held the occlusion to an even run about the corner, fitted over three
    dimensions, and where the surface bends by a degree or two beside the corner the fit took the bend for the
    cause of the step. It now measures the occlusion at the corner under the triangles drawn over it (71210376).
    The fourth time, with that and with the hub's rims straightened (52870613), is what ships: the corner stands,
    and the aircraft keeps 440 triangles more. The figures below are the fourth's.
  - Checked by `aces-sources/tools/thin/check.py` against the mended models: of 406 million pixels in 588 pictures (the
    whole aircraft, every part from 1.6 m, the pilot's eye, the seat; control surfaces at rest and hard over each way)
    10,944 differ, 65 of them in patches; 1,827 show sky where none was, 65 of them through the skin, none of those
    from the pilot's eye or into the seat: about 12 between the engine's cylinder fins from one close eye, under
    the cowl, the rest a pixel or three each.
  - Checked from the seat by `aces-sources/tools/thin/seat.py`: the eye at rest, 48 other places within 20 cm of it,
    and the eye that the fault was filmed from (1.33, 0, 1.024), six ways each at 107 pixels a degree, with the
    control surfaces at rest and hard over. The first thinning shows the sky through the jackets in 66 pixels from
    the rest eye and in 102 from the filmed one. The second showed none from either. The fourth: 56 pixels of
    sky from 49 eyes, none in patches and none from where the eye rests, 40 of them along the rudder's hinge edge,
    3.7 m off, where a sliver a pixel wide moved within the 0.2 mm, and the rest one to three pixels each.
  - The crack survey (`aces-sources/tools/seams`) finds 1.8 m of crack before and 6.4 m after, and sky through 0.1 m
    of it before and 0.7 m after, the fourth time as the second. The rise is not sky that anyone sees: a sheet whose
    inner wall went now ends in an open rim, and the survey counts rims. The places where it finds sky after are
    those of the first thinning (the tyres' 14, and one fitting), each
    of which was drawn with the models before and after (`cracklook.py`): it is main's own, the same picture on
    both, or it is seen from an eye inside the airframe, under the cockpit's rim or inside the cowl. One, a fitting
    at the cockpit's left rim, about (1.58, 0.65, 0.26), was drawn from 81 eyes above it as well
    (`aces-sources/tools/thin/fan.py`): the same before and after from each but one, which stands under the decking
    between the guns. The tyres' places in the survey (0.6 m of its 0.7) are main's own: the sky beside the wheel.
  - Not in the game.
  - `convert.sh` runs it last, after `acocclusion.py`: about 30 minutes of the GPU. A thinned OBJ is marked and is not
    thinned again: to change anything earlier, bring back the OBJs from 52870613, mended and not thinned.
- **30 December: what the thinning should not have lost is back.** `acthin.py` now also looks from 0.5 to 4 m off, as a
  wing or a hull can hide from afar what shows from close by. 5,021 triangles that it sees are back, each whole, by
  `aces-sources/tools/thin/putback.py`: 144,241 to 149,262. Nothing else is changed, and the cracks that were closed
  stay closed. Against the models before any thinning, 211 pixels of new sky through the skin in 5,907 pictures; from
  the seat, 56 pixels of sky, none in patches. The figures above are from before this. Not seen in the game.

- **1 January 2027: the cloth's relief (`relief.py`, the last step of convert.sh).** The wings, the tail and the
  fuselage have normal and specular maps drawn from where the members lie, on `../sopwith.py`, as the Pup and the
  Triplane have; relief.py's docstring says where each member is and why. Run again it changes nothing.
  - The model's trailing edges are straight, so the ribs' stations are the paint's, every 0.30 m from 0.148 m, which
    nasm-10195.jpg bears out (seven bays along an aileron).
  - The fuselage's sides are taut (`taut` 2: twice life's sag, no upright drawn), as Jay asked after the Camel; the
    paint's grid is out of them. Their lacing lies at one height of the model, 0.36 m (`lace_y`, new in sopwith.py):
    the sides are rounded, and by a share of their height it broke into steps from chart to chart.
  - fuselage.mat (roughness 4.51, specularity 2.75), wings.mat (2.55, 2) and tail.mat (2, 1.25) are now roughness 1
    and specularity 4: the Snipe is out of acsaved.py, and convert.sh no longer calls it.
  - `nose` is left as Jay tuned it: its texels of the fuselage's normal map are kept from
    `src/aces/aircraft/sopwith-snipe/nose_norm.png`, cut once from the shipped map. It is bare aluminium over 99% of
    its faces and texels, and reflects 0.2 or more on 98% of them, but with `surface "metal"` it turned pale, near
    white on the cowl, in the sun (pictures/relief/sopwith-snipe/trial-nose-metal-above-without-below.jpg), so it
    has no flag: Jay's to decide, with a retune of nose.mat.
  - `strut`, the black-painted legs, had `surface "metal"` and a reflectance of 0.2 since the fleet's bare metal was
    flagged: paint is no bare metal, so relief.py writes it a paint's specular map and no flag.
  - `fittings` is the cockpit's wood and leather, with no bare metal on it.
  - What fell in the measured contrast: the wings' upper surfaces in the sun. The old maps held a coarse weave and
    the paint a square grid, which are gone; the ribs read from above and against the light, less where the sun
    lies along them. The paint's lines along the span still show under the wings, where a median of 9 texels does
    not take them out and a wider one would take the roundels' white rings.
