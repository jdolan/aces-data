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
- **29 December: the aircraft is thinned whole.** It had 232,691 triangles all-in. `../../acthin.py sopwith-dolphin`
  takes out what nobody can see and the corners that a flat area does not need, of every part: it has 148,193. The
  airframe went from 159,492 to 93,158 (44,810 of them unseen), the tail from 10,781 to 7,971, the wings from 16,735
  each to 12,119 and 12,194, the elevator from 5,024 to 3,200, the rudder from 1,972 to 1,358, each of the four ailerons
  from 2,244 to between 1,658 and 1,698, the wheels from 6,080 to 5,128, the propeller from 6,080 to 5,629 and its hub
  from 816 to 732. No lip is laid at a hinge, so no hinge is closed, and no part is dropped. No skin is named for it
  beyond its `WELDS` row's (`fuselage`, `nose`): its `wings` have no inner faces (0% twins), and the one material with
  twins, `gunsteel` (32%), is iron. Every part's surface stays within 0.20 mm of where it was read.
  - Checked by `aces-sources/tools/thin/check.py` against the models before: of 469 million pixels in 678 pictures (the
    whole aircraft, every part from 1.6 m, the pilot's eye, the seat; control surfaces at rest and hard over each way)
    6,675 differ, 60 of them in patches; 1,613 show sky where none was, 12 of them through the skin. The crack survey
    (`aces-sources/tools/seams`) finds 0.2 m of crack before and 1.3 m after, and sky through 0.0 m of it before and 0.2
    m after. The crack survey's rise is not sky that anyone sees: a sheet whose inner wall went now ends in an open rim,
    and the survey counts rims. Each place where it finds sky after was drawn with the models before and after
    (`cracklook.py`): it is main's own, the same picture on both, or it is seen from an eye inside the airframe, under
    the cockpit's rim or inside the cowl. What is in patches is single pixels. Not in the game.
  - `convert.sh` runs it last, after `acocclusion.py`: about 15 minutes of the GPU. A thinned OBJ is marked and is not
    thinned again: to change anything earlier, bring back the OBJs from the commit before this one.
