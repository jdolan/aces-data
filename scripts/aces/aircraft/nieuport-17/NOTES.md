# nieuport-17: where its polishing stands, 25 December 2026

- **State:** branch `polish-nieuport-17`; everything to its last commit was handed to the Orchestrator on 25 Dec. A plain
  French machine in smooth aluminium dope with faint ribs, honey struts bound with tape, and a riveted satin cowl.
- **Rebuild:** from a clean checkout, `bash scripts/aces/aircraft/nieuport-17/rebuild.sh` (mend.py, finishes.py, clean.py,
  `acsurfaces.py build`, `acdetail.py classes`, `acdetail.py build`, then it restores `screen_glass.mat` and `shade.mat`),
  and after it `python3 -I -B scripts/aces/aircraft/nieuport-17/finishes.py` once more (it writes cowl, dope and propeller
  pictures; a second run must print "the parts have their materials"). The liveries are painted by `acdetail.py build`.
  **Not rebuildable from the branch's own OBJs when a rule in finishes.py changes:** faces that an earlier run moved are no
  longer on a skin, so the new rule finds nothing. First `git checkout 08c40344 -- target/aces/models/aircraft/nieuport-17/*.obj`
  (main before this work), then rebuild. Nobody has yet run the whole rebuild twice and compared the files.
  `pieces.py` lists every connected piece of the skins (box, count, UV, colour); its folder path is written into it.
- **Left to do:** one fault. Close to, and from the rear quarter (view 10), the rudder shows faint dark bands across
  its colours, at the ribs' spacing; from the side (01) it is clean. GRIME 0.06 for 0.15 did not remove them, so they
  are not the grime's streaks: try the rudder's rib set off (RUDDER_STRENGTH 0, a flat `fuso_norm` over the rudder) and
  then acdetail's layers one at a time. No blind second look was taken after the last batches (Jay wound the
  sessions down on 25 Dec); the whole rebuild has not been run twice and compared.
- **Fixed, 25 Dec**, each seen in a picture: the broad dark bands along the ribs (RIB_LIMIT, now 18: acsurfaces softens
  every rib set to the limit, so the limit is the only number that thins them; from above they are regular soft lines,
  as the Fantasy of Flight machine's); the fabric as smooth silver dope (weave a fifth, GRIME 0.06, FADE 0.3,
  SCRATCHES 0.4); the struts, sticks and skid on `strut`, honey varnish with four tapes and a shoe; the airscrew by a
  painter of its own in finishes.py, with main's two woods (the AEG's painter, once borrowed, changed its woods); two
  rows of rivets on the cowl; the liveries' colours about the rudder's rim (its rim is in the `rudder` part, and every
  livery ends with a `bleed`); the cockpit's wood calmer (clean.py's `cockpit()` writes build/.../DENTRO.png).
- **Dropped:**
  - The two open wells in the upper wing, seen from the seat: the type has them, beside the centre section's cutout
    (photos/nieuport-17/fof-above-rear.jpg shows the same slots), and the model's hold the aileron pulleys.
  - The cowl's corners in outline: they are the model's shape, and rounding it is modelling. Its shading is smooth.
  - The panels ahead of the cockpit as darker brushed aluminium: they are class metal, without weave, with their
    rivets and the access panel's line; a darker sheet would need the skin's texels told apart by place in clean.py.
  - Rust on the ring behind the crankcase: inside the cowl, in shadow, behind the airscrew.
- **Tried, and no good:** halving what clean.py keeps of the source's rib lines on the wings (RIBS 0.3 for 0.6) did not
  change the dark bands, nor did a rib set's strength: only RIB_LIMIT does. Bare cowl at 104 read stark white, at 60 dark grey with a mirror's highlight; 116 is right.
  Testing a wheel cover by its farthest corner sent the whole wheel to rubber (`.min() < COVER` is right). `marks.side`
  could not tell the rudder's sides apart: they shared texels until `rudder_sides()`.
- **Decisions that must survive:** the default is plain French (`DEFAULT_LIVERY = 'french'`, N 1831), at the Orchestrator's
  word; liveries baracca, italian (plain, for Scaroni and Piccio), nungesser, rfc (A213), rfc2 (A6718), at Aircraft's word,
  which changed ai.lst at the merge. Aluminium dope DOPE (150,152,150): the Orchestrator called it right. Cowl satin
  aluminium, after the Brussels N5024. No `.mat` value here is Jay's own: the skins' specularity is computed by acdetail.
- **Outside the repository** (read-only): `~/Coding/aces-sources/nieuport-n17/x/Nieuport XVII_12_0_4/objects/FUSO.png`,
  `FUSO_NML.png`, `DENTRO_NML.png`, `motore.png` (the engine's swatches, read by finishes.py), and the rest of that folder
  as `surfaces/nieuport-17.py` names it; `~/Coding/aces-sources/nieuport-n17/up/ALI_ultrasharp-4x.png` and its neighbours.
  clean.py writes `build/aircraft/nieuport-17/{FUSO,ALI}.png` in the worktree (ignored by git), which the recipe reads.
  Photographs and `sources.md`: `~/Coding/aces-sources/photos/nieuport-17/`. Pictures: `~/Coding/aces-sources/pictures/`
  `nieuport-17-08c40344/` (before), `-f126919a/`, `-52f2cc9c/`.
- **28 December: the ailerons' leading edges are round.** Each ended square at its hinge, in a flat wall that lay on the
  wing's own, and held over it showed that wall as a strip along the hinge that stood still. `../../achinge.py
  nieuport-17 aileron-left aileron-right` took the walls out (24 and 28 faces) and laid a half-round about each hinge
  (112 and 120 faces), with the pivots and axes in `aircraft.json` on the lines midway between the skins. The hinges
  moved 11 and 9 mm, and turned 0.8 and 0.5 degrees, onto the middle of the walls, which the old ones crossed. The
  occlusion is baked again. After a conversion: then `achinge.py`, then `acocclusion.py`. Checked in renders with the
  ailerons held over each way, from above and below, and by `check_aces`; not in the game. The hit boxes are as they
  were.
- **29 December: the aircraft is thinned whole.** It had 198,347 triangles all-in. `tools/aircraftfu/convert/acthin.py nieuport-17` takes
  out what nobody can see and the corners that a flat area does not need, of every part: it has 128,056. The airframe
  went from 65,806 to 48,266 (12,569 of them unseen) and `propeller-hub.obj`, the rotary engine and the largest part,
  from 116,236 to 66,218 (49,662 unseen), the wings from 3,070 and 3,541 to 2,271 and 2,238, the elevator from 812 to
  401, the tail from 772 to 657 and the rudder from 568 to 473. Each aileron has three triangles more (166 to 169, 176
  to 179), where open edges of its skin were parted. No lip is laid at a hinge, so no hinge is closed, and no part is
  dropped. Its `ali`, the fabric of the wings, the ailerons, the tailplane and the elevator, is named in acthin's
  `SKIN`: 43% of it is twins, upon sheets with 3.1 m of hairline between them. The pilot's eye rests 16 mm above the
  decking behind the cockpit, nearer than the game draws, so the sheet under that decking is kept (acthin's `LENSES`).
  The rudder is two sheets of fabric drawn on both faces and open beneath, and its inner faces are fans of a few large
  triangles, seen only through the narrow end of the gap between its bottom cap and its sheets: thirty of them went,
  and the sky showed in a dotted line under the rudder, held over (139 pixels through the skin). acthin now keeps a
  triangle of 10 cm2 or more that borders a seen one (`LARGE`), and the line is gone. Every part's surface stays
  within 0.20 mm of where it was read.
  - It was thinned twice that day. The first thinning (126,655) shut hairlines in the pictures from the pilot's eye, as
    it does in those from outside, and took faces that a head which leans in the cockpit sees: 655 pixels of sky from
    the seat, 602 of them in one picture. acthin shuts no hairline from an eye now, and looks from where the eye rests
    and from places in open air within 20 cm of it, so the airframe keeps 1,354 triangles more. From the seat
    (`aces-sources/tools/thin/seat.py`, the rest eye and 48 places in open air, 4,050 pictures of 16 million pixels),
    against the models before any thinning: no pixel of sky where none was.
  - Checked by `aces-sources/tools/thin/check.py` against the models before: of 398 million pixels in 576 pictures (the
    whole aircraft, every part from 1.6 m, the pilot's eye, the seat; control surfaces at rest and hard over each way)
    9,491 differ, 3,218 of them in patches; 357 show sky where none was, 9 of them through the skin. The crack survey
    (`aces-sources/tools/seams`) finds 7.9 m of crack before and 8.8 m after, and sky through 0.3 m of it before and 0.8
    m after, at nine places. The crack survey's rise is not sky that anyone sees: a sheet whose inner wall went now ends
    in an open rim, and the survey counts rims. Each of the nine was drawn with the models before, with the first
    thinning's and with these (`aces-sources/tools/mend/cracksheet.py`): it is the same picture on all three, or it is
    seen from an eye inside the airframe, under the cockpit's rim or inside the cowl, with no more sky than before. One,
    on the fuselage's front edge within the cowl, about (2.39, 0.54, 0.30), opened a wedge of sky at the first thinning
    and is as it was before now. The largest patch is a wedge of shade at the cockpit's edge, about (1.48, 1.04,
    -0.39), with no sky. Not in the game.
  - `rebuild.sh` runs it last, and it runs after `achinge.py` and `acocclusion.py` (see above): about 44 minutes of the
    GPU. A thinned OBJ is marked and is not thinned again: to change anything earlier, bring back the OBJs from the
    commit before this one.
- **30 December: what the thinning should not have lost is back.** `acthin.py` now also looks from 0.5 to 4 m off, as a
  wing or a hull can hide from afar what shows from close by. 1,614 triangles that it sees are back, each whole, by
  `aces-sources/tools/thin/putback.py`: 128,056 to 129,670. Nothing else is changed, and the cracks that were closed
  stay closed. Against the models before any thinning, 36 pixels of new sky through the skin in 4,651 pictures; from the
  seat, no pixels of sky, none in patches. The figures above are from before this. Not seen in the game.
- **1 January 2027: the skin's relief and shine, from its members (`relief.py`, last of what draws in rebuild.sh).**
  acsurfaces.py gave the wings a broad even wave a rib and the fuselage a weave all over. relief.py draws `ali_norm.jpg`,
  `ali_spec.png`, `fuso_norm.jpg` and `fuso_spec.png` anew from where each texel lies on the aircraft, on acskinbake.py
  with the Albatros's tools. All six liveries share the four maps: their paint differs in markings alone.
  - Upper wing: ribs where surfaces/nieuport-17.py's `N17_UPPER` paints them, two spars. Lower wing: a rib midway
    between each pair of `N17_LOWER` as well, as the photographs of N5024 show it closely ribbed, and one spar at 0.30
    of the chord, where the V strut stands. The sag is 0.0139 of each bay's width, the measure of the D.H.2 and the
    Siemens, so the narrow bays of the lower wing sag less. Inboard of 0.47 m the lower wing is plain: it lies under
    the fuselage.
  - Tail: ribs at 0.33, 0.66 and 0.99 m a side. Its top and its underside share texels, and the elevator's front half
    lies over the tailplane's: there only ribs, tapes and sag are drawn, which are true of both, and no edge or hinge.
    The same rule holds wherever two places of the aircraft 3 cm apart or more in plan (wings) or in side view
    (fuselage) take one texel: such texels are flat.
  - Rudder: cloth on steel tube, flat in its hem, as the Nieuport 11's. Cross ribs at its painted lines, 0.8 mm deep,
    were tried and waved like a flag from the side.
  - Fuselage: sheet aluminium from the cowl back to 1.58 m, where the paint ends its panels, proud of the cloth by 0.8
    mm with a row of screws; aft of it taut cloth with one taped seam at 0.93 m and no frame showing (Jay found the
    Camel's frames overdone). The OBJ's normals are not to be trusted on the fuselage, so side and deck are told apart
    by the faces themselves.
  - Shine: aluminium dope is paint, so no `surface "metal"`; its sheen is in the specular map, a reflectance of 0.13
    where clear dope has 0.04, broad. The sheet is satin aluminium at 0.22, tighter. `fuso` is therefore a mixed
    material: 20% of its texels are the bare sheet, the rest doped cloth.
  - The colour of all twelve skins is shaded once, lightly (relief.json is the stamp; a second run changes nothing).
    Nothing is taken out of the paint. Hue moved 0.31 to 0.48 degrees in the mean; the wings are 4.9 of 255 darker, the fuselage
    0.5.
  - The twelve `.mat`: roughness 1, specularity 2.75 (`ali`) and 3 (`fuso`), in place of 2.25 with 1.5 and 2.5; none
    was Jay's own. surfaces/nieuport-17.py still writes the old ones; relief.py, after it, writes these.
  - The ailerons' open hinges are two straight lines a piece, the front and the inner end, fitted through the texels
    where aileron and wing meet in the picture and drawn from the distance to them: a dark line two texels wide and a
    groove 2 mm deep, whose slopes come from that distance and not from a height. Read texel by texel (`along_edge`)
    the line was a staircase, broke wherever a shared sliver sat on it, and was drawn twice at the inner end. The
    cloth either side is taut at the line by the same distance: on this model the wing's rear edge stands 6 cm ahead
    of the aileron's top and the aileron's nose 7 cm ahead of the line that shows, so a measure by the place on the
    model stepped there. Each line has its own taut band, multiplied: the least of the two distances left a crease
    from the corner, which showed as a pale wedge on the roundel.
  - The upper wing's shared texels are slivers, the faces within the hinge's gap and the tip's end: they take the
    cloth beside them, and the place and size of the texel beside them, and are not left flat, which stood as steps.
    The sag stops 3 to 15 cm short of the upper wing's tip, whose texels are drawn out round its curve, and round
    the tip the cloth is taut by the distance to the piece's edge alone, not by the chord, which changes there from
    texel to texel and came out in stripes and smears.
  - Not touched: `cowl.mat` is bare metal already (`surface "metal"`), which the photographs bear out. It names no
    normal or specular map, and needs none: the engine finds `cowl_norm.jpg` and `cowl_spec.png` by the material's
    name (`Material_ResolveSuffixedAsset`). `ali.mat` and `fuso.mat` name `ali-french` and `fuso-french` as their
    colour, as they did before, so `ali.jpg` and `fuso.jpg` are not what the default shows; nothing is deleted.
    The roundels' paint is stepped at the aileron's inner end, above and below: that is the skins' own.
  The whole rebuild.sh was not run with it: only relief.py, twice, the same. Seen in viewModel, not in the game.
