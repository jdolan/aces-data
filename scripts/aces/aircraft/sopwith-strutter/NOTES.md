# sopwith-strutter: where its polishing stands, 25 December 2026

**State:** branch `polish-sopwith-strutter`, last pass after `b1c0cb67` (roundels' blue true, cockpit wood dark ply, cream wheel covers, a redder propeller) (worktree `~/Coding/polish-sopwith-strutter`), handed to
Aircraft. Engine, guns, struts, wires, wheels and cockpit wood have materials of their own, the cowling is dull bare
aluminium, the frame lines are soft: clearly better than the old main, not yet the N.28. Pictures:
`~/Coding/aces-sources/pictures/sopwith-strutter-b1c0cb67/`; before: `sopwith-strutter-08c40344/`.

**Rebuild** (about 8 minutes; one command does it all, in order: mgg8.py, seams.py, acsurfaces, acdetail, acweapon,
metals.py, acocclusion):
`ACES_SOURCES=$HOME/Coding/aces-sources ACES_PYTHON=$HOME/Coding/quetoo/src/tools/.venv/bin/python3 scripts/aces/tools/heavy.sh bash scripts/aces/aircraft/sopwith-strutter/convert.sh`
- Don't run `metals.py` alone after changing how it lays faces: the faces have moved already, so it only rewrites the
  textures. A change of laying needs the whole convert.sh.
- `seams.py` must run once, after mgg8.py and before `acsurfaces.py build`; it keeps a digest in
  `build/aircraft/sopwith-strutter.work/seams.json` and does nothing to skins it softened already.
- The values in `metals.py` FINISH and in `surfaces/sopwith-strutter.py` MATERIALS must stay the same, pair by pair.
- The proving second convert.sh was not run on b1c0cb67; check_aces was not run on it either (both passed on 621005a8,
  check_g_aces on 41bc448b).

**Left to do,** worst first:
1. (DONE 31 Dec, #1321: the Triplane's panel, throttle and trimming wheel by acfittings.py, panel up 0.32 at the plywood board's face, its own stick and rudder bar kept; the shipped, thinned OBJ was fitted in place and the new vertices given the median shade of the six nearest baked ones, as a full convert.sh no longer runs here: it names scripts/aces/acjson.py, which is in tools/aircraftfu/convert now. convert.sh has the acfittings step for the next full run.) Cockpit: no instrument shows from the eye: the source's three dials lie at up 0.33 on a board at x 2.5, 0.43 m below
   and 0.42 m ahead of the eye (about 45 degrees down), under the coaming. A board raised to up ~0.52 needs `PANEL` in
   spec.py (mgg8.py `panel()` builds one) and a look from the seat; not tried. The woodwork is now the dark ply `cabin`.
2. Geometry: the Clerget's pushrods are square sticks; one tail control wire ends short of the fuselage skin (view 05,
   near 1568,1174 of 3840x2160). Try `aircraft/fokker-e3/wires.py`.
3. Flying wires read as thick black cord in shade (shared casting); the propeller lacks its tips' brass sheathing.
4. The wings' khaki (80,68,40) is browner than the fuselage's (72,72,56); the upper wing's paint is soft toward the
   leading edge (the source's 110 texels/m); wheel covers are all cream (the RAF Museum's are half red, half white); no second livery.
5. Audit leftovers: 3 engine parts on the fuselage skin (the cowl cheeks' rims), 0.01 m2 of the tail reads white.

**Tried, and no good:** shared `gunsteel` on the Vickers (flat light grey) and on wires (thick black cord); shared
`casting` on the crankcase and undercarriage legs (white in the sun); spruce on the centre-section struts (they are
metal tube); `fabric` detail at 6.0 (a smeared weave: 3.0 now); rib `ridge` at full scale (dark bands: 0.5 wings, 0.33
tail); cowl aluminium at colour 86, its reflectance carrying a gain of 1.5 (white); judging the wing tops' colour from a render (they are dark
khaki in the skin; the sun lightens them).

**Decisions that must survive:** photographs settle these. Cowling and nose panels bare dull aluminium (both originals,
`lebourget-4.jpg`, `brussels-nose.jpg`; only the RAF Museum reproduction paints them: Jay has not said he prefers
paint). Centre-section struts dark painted metal tube; interplane struts varnished wood; propeller red-brown mahogany.
Default serial A.8226 stays. `.mat` values come from the recipes, but for cowl.mat, as Jay saved it (acsaved.py).

**Outside the repository:** the source model `~/Coding/aces-sources/sopwith-strutter/sopwith_1_12_strutter.glb`
(spec.SOURCE, under ACES_SOURCES); photographs and `sources.md` in `~/Coding/aces-sources/photos/sopwith-strutter/`
(36, read by no script). `metals.py` imports `scripts/aces/acpainters.py`: a change there changes this.

- **28 December: the fuselage's seams are welded.** Its skin is in sheets whose edges lay 0.1 to 0.8 mm apart along
  the fuselage's corners, in the airframe and on into `tail.obj`: a dotted line of sky from close by, as the
  Staaken's hull had. `../../acweld.py sopwith-strutter` welds them, by its row in `WELDS`: 1,744 vertexes in the airframe and 412 in the tail, none moved more than 0.29 mm;
  no triangle is added. Only `fuselage` is welded: a trial that welded `wings` too closed none of theirs. `least` is 0.7 m, which takes the tail's sheet (0.72 m) and leaves the wing roots' fairings (0.63 m). It is in convert.sh, before the bake: after a conversion, `acweld.py`, then
  `acocclusion.py`. The bake changed a few dozen greys by 0.01. Checked offline: each crack looked at from 6 cm
  against a yellow sky (25 of 113 places showed it before, about 12 m of seam, and 6 of 69 after, about 3 m by the estimate: the lower centre section under the fuselage and the fairings at the wing roots); six whole views against
  the unwelded model, which differ by some twenty pixels in 700,000; `check_aces`. Not seen in the game.
- **29 December: mended, as the Dolphin and the Pup were (Jay found theirs in the viewer; `../../acmend.py --report`
  then found the same kinds of loose end on every one of mgg8's models).** `../../acmend.py sopwith-strutter` ties
  down, by its row in `MENDS` (legs of `paint`, wires of `casting` no thicker than 8 mm), what the source leaves
  hanging in the air; 485 points move, in the airframe, the tail and both wings, and no triangle is added.
  - The undercarriage's four legs ended in blocks 35 mm under the fuselage (the front pair) and 20 mm under the
    lower wing's centre section (the rear): each goes up by about 4 cm with its block and the wires made fast there
    (78 points a leg).
  - The tail's cables: two front ends hung 49 mm outside the fuselage's lower sides, and are led into it; the
    rudder's two ended 52 mm to either side of the plate at the rudder's foot, and are made fast to it.
  - Two wires came 104 mm out of the far side of the cabane's front struts: cut back into them. Two landing wires
    passed the rear struts' feet and stopped 103 mm short of the fuselage's deck: carried on into it, 12 cm past the
    foot, which is where they are made fast in truth; cutting them back to the foot would be better, and is not done.
  - Left: two rods of the tail skid's fitting, of `paint` too, which `acmend.py` lists as loose at every run.
  - It runs after `acweld.py` and before `acocclusion.py`, which bakes the changed places afresh, and the thinning.
    Checked offline, by the processor's own pictures (`aces-sources/tools/mend/look.py`: no GPU, so not the game's
    light), each kind of place before and after. Not seen in the game.
- **29 December: thinned.** It had 179,910 triangles all-in (175,070 without the observer's gun and post, which
  `check.py` leaves out). `tools/aircraftfu/convert/acthin.py sopwith-strutter` takes out what nobody can see and the corners that a flat
  area does not need: it has 133,840 (129,004). The airframe went from 93,321 to 69,016 (7,654 of them unseen), the
  tail from 13,559 to 10,219, the wings from 19,158 and 18,998 to 13,288 and 13,023, the four ailerons from 11,098 to
  8,442, the elevator from 4,844 to 2,838, the rudder from 2,040 to 1,396, the wheels from 6,080 to 5,174, the
  propeller from 5,972 to 5,608; the observer's gun keeps its 3,822 and his post has 1,014 of 1,018. No lip is laid
  at a hinge, so no hinge is closed, and no part is dropped. Every part's surface stays within 0.20 mm of where it
  was read. Thinned from the mended models (d0c6b4f0), by acthin as it stood at 71210376; 954f9a2a, which came
  while it ran, joins fewer corners along the fuselage's open edges, so a rebuild's count will differ by a little.
  - Checked by `aces-sources/tools/thin/check.py` against the mended models (735 pictures, the close eyes that stand
    inside the structure left out): of 508 million pixels 11,466 differ, 21 of them in patches; 1,804 show sky where
    none was, 21 of them through the skin, a pixel at a time.
  - From the seat (`seat.py`: 49 eyes, 4,050 pictures): 19 pixels of sky, none in patches, none from where the eye
    rests.
  - The crack survey (`aces-sources/tools/seams`): 32.6 m of open rim before and 11.2 m after; sky through 2.7 m at 6
    places before and through 2.1 m at 20 after. Seven of the new places are the rails of `fittings` along the
    cockpits' floors: each lay 3 mm above the floor, its underside went as unseen, and the survey's eye looks
    along the floor under it. From the seat and three places a head can lean to, rays cast at one of them meet no
    sky. The rest are the cowl's rim, the centre section and the wing roots, drawn before and after: the same.
  - The mended ends drawn before and after the thinning (`aces-sources/tools/mend/sheet.sh`: an undercarriage leg's
    head, a tail cable, a cabane wire, a wing wire at the fuselage): the same.
  - `convert.sh` runs it last, after `acocclusion.py`: about 24 minutes of the GPU. A thinned OBJ is marked and is
    not thinned again. Not seen in the game.
- **30 December: what the thinning should not have lost is back.** `acthin.py` now also looks from 0.5 to 4 m off, as a
  wing or a hull can hide from afar what shows from close by. 3,232 triangles that it sees are back, each whole, by
  `aces-sources/tools/thin/putback.py`: 133,840 to 137,072. Nothing else is changed, and the cracks that were closed
  stay closed. Against the models before any thinning, 153 pixels of new sky through the skin in 5,536 pictures; from
  the seat, 19 pixels of sky, none in patches. The figures above are from before this. Not seen in the game.

## Relief and shine, 1 January 2027 (relief.py)

The wings', the tail's and the fuselage's normal and specular maps are drawn from where the members lie, by
`relief.py` on `../sopwith.py`, as the Pup's, the Triplane's, the Snipe's and the Dolphin's are; it runs last in
convert.sh. What it settles:

- ribs every 0.30 m from 0.171 m out, seventeen bays a wing. The model's trailing edges are straight and give no
  station; the paint's tapes (two thin lines 44 mm apart) and the photographs (`cosford-4.jpg`, `brussels-6.jpg`)
  agree. The tail's every 0.20 m;
- the paint's weave and its thin dark lines are taken out of the three pictures, which are then shaded lightly. On
  the tail and the fuselage's sides only what is a little darker than its surroundings goes, so the serial and the
  rings keep their edges. The hues against the shipped pictures, by number: a mean shift of 0.60 degrees on the
  wings, 0.52 on the tail, 0.26 on the fuselage, and no patch past 6 degrees larger than 105 texels;
- the fuselage's painted sides are taut, with no frame showing (Jay, of the Camel); the belly keeps its bays, and
  the decking behind the observer its stringers;
- the nose's panels are part of the fuselage's sheet and are painted brown there, as on the RAF Museum's A8226,
  whose serial this is; they shine as paint. Both originals have them bare (above);
- `cowl` is bare aluminium: its picture is a neutral grey (saturation 0.03) with a brushed grain, no paint's
  colour, and it reads as dull sheet in the sun without turning white. It keeps `surface "metal"` and Jay's saved
  values, and relief.py does not touch it;
- `cylinder` and `steel` are bare dark steel and keep their flag; `paint`, `cover`, `cabin`, `tyre`, `fittings` and
  `propeller` are paint, cloth, rubber, wood and varnish, and have none.

`fuselage.mat`, `tail.mat` and `wings.mat` now say roughness 1, specularity 4, which the maps are made for (they
were 2 and 2.5, 2 and 1.25, 2 and 1.75, none of them Jay's saved).
