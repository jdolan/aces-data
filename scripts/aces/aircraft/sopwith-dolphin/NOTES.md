# sopwith-dolphin: where its polishing stands, 25 December 2026

- **State:** the last pass of 25 December, on `polish-sopwith-dolphin`. PC10 khaki above and cream below, low rib ridges,
  the wings' edges in plain paint, a light grey nose and cabane frame, gun-steel boss, honey spruce struts, all four
  dials on a T-shaped pine board between the guns' breeches, livery `no19`.
- **Rebuild:** `ACES_PYTHON=~/Coding/quetoo/src/tools/.venv/bin/python3
  scripts/aces/tools/heavy.sh scripts/aces/aircraft/sopwith-dolphin/convert.sh`, from the checkout's
  root, then `acmaps.py --list`. One command, proven three times on 25 December: paint.py, finishes.py and board.py run
  inside it. After a change to finishes.py or board.py alone: those two, then `acocclusion.py sopwith-dolphin`.
  Do NOT run `acdetail.py build scripts/aces/detail/sopwith-dolphin.py` alone, without a skin's name, on shipped data:
  its SKINS names `alloy` and `exhaust`, which exist only mid-conversion (finishes.py removes them). paint.py works on
  the clean skins fresh from mgg8.py: run on painted ones it skips the linen, so a change to it needs the whole script.
- **26 December (Jay):** the dummy Aldis sight and the clock dials are gone; its own dash board carries the Triplane's
  panel, with its stick, rudder bar, throttle and trim wheel (`acfittings.py`, which replaced board.py and sight.py),
  and the two Lewis are `aclewis.py`'s. What below speaks of the dial board is history.
- **27 December: converted again, 232,691 triangles (was 278,530).** The instruments' file is 40,263 triangles where
  the Dolphin carried 86,102: `sopwith-triplane/cockpit.py` drops the twins of its two-sided sheets and collapses the
  rest within 0.25 mm, but the throttle (see sopwith-triplane/NOTES.md). Every other face of every OBJ is where it
  was, value for value. **The panel is shaded now:** its baked occlusion was 1.0 by accident (a vertex that a face
  and its twin shared had no way to face, and the bake left it lit); it is 0.36 to 0.42 of the ambient light, as the
  Camel's is. Not seen in the game. If Jay finds it too dark, keep the instruments out of the bake.
- **Fixed in the last pass, each seen in a picture:** the rebuild (the MATERIALS rule gave only the tail a livery's
  suffix); the wings' broad dark bands (the rib ridges of the normal map at RIB_LIMIT 22: now 8); the speckled square
  under each lower wing's root (the wheels' mud, now a sixth); the dials (all four on the board; the lowest shows only
  when the pilot looks down); the wings' edges (plain paint, paint.py's edges()); the airscrew has a painter of its
  own (finishes.py's propeller(), as the Albatros C.III's) and is what it was.
- **Left to do**, worst first:
  1. Soft marbling along the span under the upper wing, behind its leading edge, seen from ahead and below. It is in
     the clean skin's cream (the source's own, at CLOUD 0.15) or the grime: not found which. Try CLOUD = 0 on the
     cream alone, then GRIME 0.1.
  2. Livery `no19` has no photograph of one machine behind it, and the model's serial plate (tail skin) reads C3988 in
     every livery. Jay's or Aircraft's to keep or drop; if kept, 19 Squadron's Carter flies it (ai.lst is Aircraft's).
  3. Dropped, the source's shape: exhausts are capped cylinders, the cowl has no openings.
  4. Dropped, the pilot sits above the wing: the dials are plain clock faces, and small.
  5. Not measured since: the audit (was 35 degrees of relief, 206 texels/m, 17 rods without grain) and check_aces.
- **Tried, and no good:** halving OIL for the root speckle (it was mud); RIB_LIMIT 22 and `scale=` on the ribs for the
  bands (acsurfaces.soften brings any ridge to the limit, so only the limit counts); shared copper on the boss plate
  (hammered orange: now gunsteel); the dial board lower than (1.84, 0.87) (hidden by the gun breeches: see board.py's
  window); a painted serial on the fuselage; aeg.propeller() for the airscrew (the AEG's colours moved under it);
  squashing with `git reset --soft main` after main moved (reverted two other aircraft).
- **Metal and canvas (Jay, 25 December):** `acnose.py` puts every grey-painted face of the fuselage's sheet on `nose`
  (nose, sides, and the decking behind the pilot, as C3988's grey runs); the olive and cream stay `fuselage`. The cover
  between the guns was `cowl` already, and now has the same finish and as bright a specular map. `nose` and `cowl`
  start at the Camel's nose values.
- **Decisions that must survive:** RAF Museum Hendon's C3988 is the one to go by. `PC10 = (64, 62, 43)`; nose and
  cabane grey (112, 118, 120), flat paint and not bare metal; spruce `early=(190,140,70) late=(150,105,48)`; boss in
  gunsteel; the EYE and Lewis guns of #1333 in spec.py/model.cfg untouched; aircraft.json equals main's. Jay saved no
  `.mat` value of this aircraft by hand.
- **Outside the repository:** `$ACES_SOURCES/sopwith-dolphin/sopwith_5f.1_dolphin.glb`
  (`~/Coding/aces-sources/sopwith-dolphin/`), read by mgg8.py. Photographs, looked at only:
  `~/Coding/aces-sources/photos/sopwith-dolphin/` (13 JPEGs, sources.md). Pictures:
  `~/Coding/aces-sources/pictures/sopwith-dolphin-{08c40344,d29de125,d408aca5,0dd53dab}/`.
- **Guns:** its two Vickers are the Sopwith Camel's (muzzles to 2.76), by `acborrow.py`, and the two Lewis this
  repository's own, by `aclewis.py`, at the same muzzles and tilt; both in convert.sh. The Camel's
  materials are worn as they are, so a change to their textures shows here too.

- **28 December: the fuselage's seams are welded.** Its skin is in sheets whose edges lay 0.1 to 0.8 mm apart along
  the fuselage's corners, in the airframe and on into `tail.obj`: a dotted line of sky from close by, as the
  Staaken's hull had. `../../acweld.py sopwith-dolphin` welds them, by its row in `WELDS`: 1,532 vertexes in the airframe and 388 in the tail, none moved more than 0.30 mm;
  no triangle is added. It is in convert.sh, before the bake: after a conversion, `acweld.py`, then
  `acocclusion.py`. The bake changed a few dozen greys by 0.01. Checked offline: each crack looked at from 6 cm
  against a yellow sky (77 of 160 places showed it before, about 8.5 m of seam, and after it 4 of 29, all at the wings' tubes); six whole views against
  the unwelded model, which differ by some twenty pixels in 700,000; `check_aces`. Not seen in the game.
- **29 December: mended (Jay, in the viewer: the lower wings and the undercarriage did not touch the fuselage, the
  radiators' frames were see-through, two wide slots stood at the fin and the rudder's horn, the decking's paint ended
  in teeth behind the cockpit, and the airscrew was not wood).** All but the airscrew's grey is in mgg8's model: the
  .glb, laid on ours, is 0.05 mm from it, and the pictures of the model before any thinning (5351c8b7) are the same.
  - `mend.py`, this aircraft's own. The lower wings ended in the air, 4 to 7 cm from the fuselage at the spars and
    9 to 15 cm at the leading edge: each root's row of 50 points, and the rib that closes it, which lives in the
    airframe's file (102 points; left behind it showed as a dark line under the wing), go to the aircraft's middle,
    under the belly, which is deeper than the root at every station. Each radiator's frame, a thin rectangle 1 cm off
    the skin and 2 cm outside the core, is walled in as a box: a face that laps 8 mm over the core, whose corners are
    round, and four sides in to 25 cm from the middle, 16 triangles a side, in the frame's `tubes`. The fin's two
    slots at the horn, 35 mm wide, are 10 mm: its trailing edge beside the horn goes aft, and the corners of its
    skin's triangles that reach under the horn go to 10 mm below it (54 points). The fin's top under the horn was the
    tail of its shoulder, a ridge that rose into the horn: at rest the two touched (0.2 mm). Now the horn stays 6.8 mm
    or more from the fin through the rudder's 25 degrees each way. The hinge line itself is as it was.
  - `../../acmend.py sopwith-dolphin` then finds nothing loose: with the roots carried in, the legs' blocks lie on
    the wing's underside and on the belly. Before, the front legs ended 82 mm short of the nose and the rear 33 mm.
  - `../../acnose.py sopwith-dolphin --line`. The teeth were the `nose` material's finish, not its paint and not two
    skins fighting: a face is `nose` or `fuselage` whole, and along the decking's lower edge and its rear end the
    paint's edge crosses a row of faces, one in and one out. 232 edges are cut where the paint ends along them, 263
    faces become 727, and each piece goes to the material its paint is: the canvas-painted area that wore the
    metal's finish goes from 211 cm2 to 33, the metal-painted area on canvas from 95 to 23.
  - The airscrew is varnished wood from boss to tip: `finishes.py` painted its blades grey beyond the boss, as C3988's
    are, and that read as a fault. `blades()` is gone; only `propeller.jpg`, `_spec.png` and `_norm.jpg` were painted
    again (`finishes.propeller()` alone), no other material.
  - Then `acocclusion.py`, which bakes the changed places afresh, and the thinning below. Checked offline, by the
    processor's own pictures (`aces-sources/tools/mend/look.py`: no GPU, so not the game's light): each of Jay's places
    before and after. Not seen in the game.
- **29 December: the aircraft is thinned whole.** It had 233,187 triangles all-in, mended (232,691 before: the paint
  line's cuts and the radiators' boxes are 496). `tools/aircraftfu/convert/acthin.py sopwith-dolphin`
  takes out what nobody can see and the corners that a flat area does not need, of every part: it has 150,992. The
  airframe went from 159,988 to 95,967 (42,355 of them unseen), the tail from 10,781 to 7,969, the wings from 16,735
  each to 12,137 and 12,168, the elevator from 5,024 to 3,200, the rudder from 1,972 to 1,358, each of the four ailerons
  from 2,244 to between 1,658 and 1,698, the wheels from 6,080 to 5,128, the propeller from 6,080 to 5,629 and its hub
  from 816 to 732. No lip is laid at a hinge, so no hinge is closed, and no part is dropped. No skin is named for it
  beyond its `WELDS` row's (`fuselage`, `nose`): its `wings` have no inner faces (0% twins), and the one material with
  twins, `gunsteel` (32%), is iron. Every part's surface stays within 0.20 mm of where it was read.
  - Checked by `aces-sources/tools/thin/check.py` against the models before: of 469 million pixels in 678 pictures (the
    whole aircraft, every part from 1.6 m, the pilot's eye, the seat; control surfaces at rest and hard over each way)
    7,054 differ, 60 of them in patches; 1,686 show sky where none was, 12 of them through the skin. The crack survey
    (`aces-sources/tools/seams`) finds 0.2 m of crack before and 1.3 m after, and sky through 0.0 m of it before and 0.1
    m after, at six places. The crack survey's rise is not sky that anyone sees: a sheet whose inner wall went now ends in an open rim,
    and the survey counts rims. Each place where it finds sky after was drawn with the models before and after
    (`cracklook.py`): it is main's own, the same picture on both, or it is seen from an eye inside the airframe, under
    the cockpit's rim or inside the cowl. What is in patches is single pixels. At this second thinning the six places
    were drawn with the mended models, with main's and with these (`aces-sources/tools/mend/cracksheet.py`): the same
    picture on all three. Each of Jay's places was drawn again, mended and thinned beside mended alone
    (`aces-sources/tools/mend/sheet.sh`): the roots, the legs, the radiators' boxes, the fin's slots and the paint's
    edge are as the mends left them. Not in the game.
  - **Thinned twice.** The first thinning (148,193, in main for some hours) was of the model before its mends, and
    shut hairlines in the pictures from the pilot's eye, as it does in those from outside: 1,050 pixels of sky from the
    seat, in 28 pictures. `acthin.py` shuts no hairline from an eye now, and looks from where the eye rests and from
    some 4,000 places in open air within 20 cm of it, so the airframe keeps 2,809 triangles more. This thinning is of
    the mended models (b74fbcb4). From the seat (`aces-sources/tools/thin/seat.py`, the rest eye and 48 places in open
    air, 4,050 pictures of 16 million pixels), against those models: 160 pixels of sky where none was, in 24 pictures,
    none in a patch and none from where the eye rests.
  - `convert.sh` runs it last, after `acocclusion.py`: about 25 minutes of the GPU. A thinned OBJ is marked and is not
    thinned again: to change anything earlier, bring back the OBJs from b74fbcb4, the mended models before the thinning.
- **30 December: what the thinning should not have lost is back.** `acthin.py` now also looks from 0.5 to 4 m off, as a
  wing or a hull can hide from afar what shows from close by. 3,727 triangles that it sees are back, each whole, by
  `aces-sources/tools/thin/putback.py`: 150,992 to 154,719. Nothing else is changed, and the cracks that were closed
  stay closed. Against the models before any thinning, 41 pixels of new sky through the skin in 5,970 pictures; from the
  seat, 160 pixels of sky, none in patches. The figures above are from before this. Not seen in the game.

- **1 January 2027: the cloth's relief (`relief.py`, the last step of convert.sh).** The wings, the tail and the
  fuselage have normal and specular maps drawn from where the members lie, on `../sopwith.py`, as the Pup, the
  Triplane and the Snipe have; relief.py's docstring says where each member is and why. Run again it changes nothing.
  - The model's trailing edges are straight between the mesh's own corners, so the ribs' stations are the paint's,
    every 0.27 m from 0.232 m: seventeen bays a wing, as hendon-wing-top-tail-right.jpg shows on C3988's lower wing.
  - The fuselage's sides are taut (`taut` 2, no upright drawn, no lacing: C3988 shows none), and the paint's grid is
    out of them, in the default and in `no19`.
  - fuselage.mat and fuselage-no19.mat (roughness 2, specularity 2.5), wings.mat (2, 1.25) and tail.mat (2, 1) are
    now roughness 1 and specularity 4. Jay had saved none of them by hand.
  - `nose` is left as it was: its texels of the fuselage's normal map are kept from
    `src/aces/aircraft/sopwith-dolphin/nose_norm.png`, cut once from the shipped map. It is grey paint (96% of its
    texels; the rest the dark louvres and a little olive), and has no flag.
  - `tubes` (dark grey paint on steel) and `cowl` (light grey paint on sheet metal) had `surface "metal"` since the
    fleet's bare metal was flagged: paint is no bare metal, so both lose it. The tubes have a paint's specular map;
    the cover keeps its own, and now matches the nose beside it, which it stood out from, paler.
  - `manifold`, burnt steel, keeps its flag. `fittings` is wood and leather, with no bare metal.
  - The sign of the baked normals, by number: each texel's normal against the middle of the surface it lies on.
    Wings and ailerons 0.01 to 0.07% the wrong way, elevator 0.00%, rudder's sides 0.03%; the fin's 3% and the
    tailplane's 0.7% all lie where the fin stands in the tailplane, which the measure cannot tell apart.
  - What fell in the measured contrast: the fuselage's side (the old map's weave is gone, and nothing is drawn on a
    taut side), the near wing from above and the lower wing from below (weave and the paint's grid). The paint's
    lines along the span still show under the wings, as the Snipe's do.
