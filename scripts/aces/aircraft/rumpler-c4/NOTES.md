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
  `spinner.mat` and `cowl.mat` must keep one finish, line for line: the nose's sheets are of the two mixed face by
  face (the last entry below), which shows the moment they differ.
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
- **29 December: mended, as the Dolphin and the Pup were (Jay found theirs in the viewer; `../../acmend.py --report`
  then found the same kinds of loose end on every one of mgg8's models).** `../../acmend.py rumpler-c4` ties down, by
  its row in `MENDS` (wires of `wire` and `crankcase` no thicker than 8 mm), what the source leaves hanging in the
  air; 155 points move, in the airframe, the tail and both wings, and no triangle is added.
  - Twelve of the wings' wires stopped 9 to 32 mm short of the wing they are made fast to, at the centre section,
    the lower wing's roots and the outer bays: carried on. The elevator's cables' front ends hung 19 mm outside the
    fuselage: led into it. Two undercarriage wires came 150 mm out of the far side of a strut: cut back into it.
  - Left as modelled: the rudder's cables come 90 mm out of the fuselage's end, and a fitting 40 mm long carries each
    on to the rudder's horn, which is right; `acmend.py` lists them as loose at every run and leaves them.
  - It runs after `acweld.py` and before `acocclusion.py`, which bakes the changed places afresh, and the thinning.
    Checked offline, by the processor's own pictures (`aces-sources/tools/mend/look.py`: no GPU, so not the game's
    light), each kind of place before and after. Not seen in the game.
- **29 December: the aircraft is thinned whole.** It had 207,216 triangles all-in. `tools/aircraftfu/convert/acthin.py rumpler-c4` takes
  out what nobody can see and the corners that a flat area does not need, of every part: it has 148,693 (205,850 to
  147,331 without the observer's gun and post, which `check.py` leaves out). The airframe went from 52,741 to 40,112,
  the tail from 52,107 to 35,492, the wings from 20,364 and 20,396 to 14,804 and 14,927, the elevator from 23,157 to
  16,301, the rudder from 11,257 to 4,848, the ailerons from 4,746 and 4,740 to 3,632 and 3,623, the wheels from 8,832
  to 7,119, the airscrew from 6,358 to 5,325, and the observer's gun and post (`observer-gun.obj` and
  `observer-post.obj`, named in `aircraft.json`'s `mounts`) from 348 and 1,018 to 348 and 1,014, each thinned alone,
  in its own axes. No lip is laid at a hinge, so no hinge is closed, and no part is dropped. Its `wings` are named in
  acthin's `SKIN`, beside its `WELDS` row's (`fuselage`, `spinner`, `cowl`): they are sheets with an inner face on
  each, and without that a hairline of 0.7 mm in the lower wing showed sky once the inner faces went. Every part's
  surface stays within 0.20 mm of where it was read.
  - Thinned twice that day: the second time from the mended models (d0c6b4f0), with the pilot's eye looked from the
    26 corners of its box and 4,096 places in it. The first (148,721) is what the figures above replace.
  - Checked by `aces-sources/tools/thin/check.py` against the mended models: of 442 million pixels in 639 pictures,
    without the observer's gun and post (the whole aircraft, every part from 1.6 m, the pilot's eye, the seat; control
    surfaces at rest and hard over each way) 9,363 differ, 702 of them in patches; 1,258 show sky where none was, 9 of
    them through the skin. The patches are shade on the axle fairing, about (2.15, -1.19, +-0.08), and a triangle of
    shade at a corner of the tail, about (-3.98, 1.10, -0.20), as the first time; no sky.
  - The crack survey (`aces-sources/tools/seams`) finds 6.0 m of crack before and 10.7 m after, and sky through one
    place before and one after (0.1 m). The rise is not sky that anyone sees: a sheet whose inner wall went now ends
    in an open rim, and the survey counts rims. The one place after, (1.62, 0.54, 0.29), is the underside of the
    cockpit's rim seen from an eye inside the fuselage at knee height, drawn on three models
    (`aces-sources/tools/mend/cracksheet.py`): main's first thinning shows the same.
  - **From the seat** (`seat.py`: 49 eyes within 20 cm of where the eye rests, 4,050 pictures): 395 pixels of sky
    that were not, 293 of them in patches, in 9 pictures from the two lowest eyes; none from where the eye rests. It
    is one hairline on each side, about (1.33, 0.49, +-0.29): with the head 18 cm down, the eye looks along the
    underside of the rail of the cockpit's rim, between its lower edge and the member beside it, at the fuselage's
    skin from inside, which is drawn from outside alone. Rays cast there (0.1 mrad apart, back faces left out) find
    the slit 0.17 to 0.21 mm wide at 0.35 m along the whole rail on the thinned model, and along two thirds of it on
    the model before: the thinning straightened the rail's edge by up to its 0.20 mm and opened the rest. It is
    under a pixel at the game's size. Not mended: the cure is an inner face for the skin there, which is not a weld.
  - The mended ends drawn before and after the thinning (`aces-sources/tools/mend/sheet.sh`: a wire at the
    undercarriage, a tail wire, a wire at the lower wing's root and one at the upper wing): the same.
  - Main's own gap stays at the lower wing roots, 3.7 mm between wing and fuselage, about (1.09, -0.49, +-0.50).
  - This thinning was by acthin before 71210376 (the occlusion measured at a merged corner); its patches say it
    did not need it. Not in the game.
  - `convert.sh` runs it last, after `acocclusion.py`: about 29 minutes of the GPU. A thinned OBJ is marked and is not
    thinned again: to change anything earlier, bring back the OBJs from d0c6b4f0.
- **29 December: an edge that looked ragged in the game, and is paint.** The Orchestrator's film showed "the green
  nose against the lozenge", ragged, low on the fuselage's side ahead of the pilot, from an eye over the gunner's
  ring (OBJ (0.7, 1.5, -0.9) toward (1.5, 0.45, 0)), in the thinned model and the one before alike. Nothing there is
  in teeth: `../../acteeth.py rumpler-c4` finds no step between the nose's panel (`spinner`) and the canvas
  (`fuselage`), whose edge is one straight line at x 2.15, and the faces about the place are all `fuselage`. What
  shows is the laced seam that the source's skin paints 11 cm behind that edge, at x 2.04: two rows of dark eyelets
  in a zigzag, with a sunlit strip on one side of it and shade on the other in that picture (whose shade, and why
  its edge lies at the lacing, was not worked out: the processor's pictures have no sun). Left as it is; if the
  lacing reads as a fault, that is the skin's paint and Jay's to say.
  - The survey lists one edge here: `spinner` against `cowl` at the nose, x 2.89 to 3.79, 131 steps in 11 m of
    edge. The source's two colours for those sheets are mixed face by face. Both draw the same olive (2 of 255 apart)
    and their `.mat` files give one finish, so it cannot show. It would, if one of the two were tuned apart from the
    other: tune them together, or give both sheets one material first.

- **29 December: the wings are thinned anew.** The thinning before seated corners of the wings' stacked sheets on one
  another, 2 mm off, whatever paint each wears: a thin white streak, about 5 cm long, showed in the black of the lower
  left cross, near OBJ (1.44, -0.20, 4.73). They are again the mended wings of d0c6b4f0, less what each hides itself, by
  `tools/aircraftfu/convert/acthin.py rumpler-c4 wing-left.obj wing-right.obj`: 19,699 and 19,753 triangles, from 14,804 and 14,927, and
  the aircraft has 158,414. Drawn again by the processor: no streak. Every other part is as it was, and convert.sh
  thins it with `--join`, as it shipped. Against the mended models 8,268 pixels differ where 9,363 did. Not seen in
  the game.
- **30 December: what the thinning should not have lost is back.** `acthin.py` now also looks from 0.5 to 4 m off, as a
  wing or a hull can hide from afar what shows from close by. 1,868 triangles that it sees are back, each whole, by
  `aces-sources/tools/thin/putback.py`: 158,414 to 160,282. Nothing else is changed, and the cracks that were closed
  stay closed. Against the models before any thinning, 5 pixels of new sky through the skin in 5,313 pictures; from the
  seat, 395 pixels of sky, 293 in patches. The figures above are from before this. Not seen in the game.
- **1 January 2027: the relief and gloss pass** (`relief.py`, last in `convert.sh`; the fleet's brief is
  `aces-sources/plans/relief-brief.md`). The wings', the tail's and the fuselage's normal and specular maps are drawn
  from where each texel lies on the model, in place of those of `acsurfaces.py` and `acdetail.py`.
  - What the fuselage is skinned with, from the twelve frames of the Deutsches Museum's machine (c/n 310) in
    `aces-sources/photos/rumpler-c4`, taken together: the nose bowl and the engine's panels are sheet in olive paint,
    none of it bare; from there back to a laced seam under the observer's ring the sides are hard, flat olive panels
    with butt joints, a joint along the upper longeron, a square hatch and few fasteners; aft of the seam printed
    cloth is laced on over a wire-braced frame, its uprights about 0.55 m apart. The decking round the cockpits and
    the last bay under the tailplane are plain olive plywood there.
  - So `cowl` and `spinner` are painted, and stay without `surface "metal"`. Their maps are not touched: they keep
    one finish, line for line, as above. Only `wire` is flagged, as before. No material is mixed bare and painted.
  - Stations, all measured on the model or on the paint: uprights at x 1.846 to -3.098 (pitch 0.548, the two under
    the crosses by interpolation), the longeron's joint at y 0.377, the hatch at x 1.759 to 1.901, the seam at
    x 0.6075 with eyelets 0.0586 m apart; ribs 0.322 m apart from 0.248 m out, where the paint's tapes are (the
    model's own stations, 0.15 and 0.166 m, are mesh lines); hinges at x 1.45 (ailerons, upper wing alone), -3.388
    (elevator), -3.547 (rudder), all open. The fin's posts and the rudder's tubes are by eye.
  - **Against what was saved here.** `roughness` goes from 2 to 1 on the three sheets, as the brief asks, and the
    tail's specularity from 1.25 to 1.75, the wings'. "Ribs barely show" and `RIB_LIMIT` 8 are the paint's, and
    stand; the relief's sag is 3.05 mm a bay (the Albatros D.III's 3.6 mm in 0.38 m, by the bay's width), five times
    as deep in the map as the brief has it. At the Pfalz D.III's 2.2 mm the ribs did not read through the lozenge.
  - The painted lacing at x 2.04 is left, as the entry of 29 December has it, and given no relief: the museum's
    machine has no lacing there. It still shows on the olive nose. Jay's to say.
  - Jay's paint prints lozenge on the decking and on the last bay, where the museum's machine is olive plywood: they
    are flat, without a bay's sag, under the cloth's gloss. The paint is not changed.
  - Not drawn: the short vertical lacings near the cross and the lacing along the lower longeron, which the
    photographs show and the paint does not.
  - The colour takes the hollows' shade once (`relief.json`). By `achue.py` against the commit before: fuselage 0
    texels of hue moved; wings 578 in 9 patches, tail 206 in 4, greatest 0.14, each of them an open hinge line or
    the aileron's chart edge drawn dark, none a lozenge's colour.
  - `worn.py`: two wearers a texel on the wings' and the tail's sheets, none past the fourth; on every surface 0
    texels shared with another surface, 0 ribs that differ, 0 rims left out. The fuselage has one wearer a texel.
    UVs run one way on every surface. A second run writes the same bytes.
  - Seen in the game's viewer, 13 views before and after at 3840 x 2160, each looked at in native quarters
    (`aces-sources/pictures/relief/rumpler-c4`). Not good yet: the highlight on the fuselage cross's upper arm shows
    the model's triangles (the deck's roll has faceted vertex normals; the old map hid them under wrinkles); from
    behind, the tailplane's rear edge at the elevator's hinge catches a broken bright line, where the paint has its
    hinge dashes and the rolled edge has the crests' gloss; the undersides in the wing's own shade show little relief.
- **1 January 2027: the fuselage's vertex normals are made fair** (`relief.py`'s `smooth`, before it bakes). The
  triangles in the highlight on the cross's upper arm were the skin's own unevenness, a degree or two from face to
  face, and 763 corners about the crosses that kept several normals each, up to 15 degrees apart, from when the
  crosses were cut in. Every corner of the fuselage's material, in `rumpler-c4.obj` and `tail.obj`, takes the mean of
  the face normals within 10 cm of it, of those within 30 degrees of its own face: 13,392 normals written, 3
  corners left with more than a degree between their normals, no corner moved, the cockpits' rims still edges. The
  distant models are not touched. Seen in the viewer from each side (`cross-before-*`, `cross-after-*`): gone.
