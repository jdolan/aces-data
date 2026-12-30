# fokker-d8: where its polishing stands, 25 December 2026
- **Relief (25 Dec):** `acrelief.py fokker-d8` (in rebuild.sh, before acocclusion.py) adds the wing's ply joints, with
  no pins, and the tubes' paint.
- **State:** branch `polish-fokker-d8` (worktree `~/Coding/polish-fokker-d8`). Dark printed fabric in bolts with soft edges,
  narrow crosses the whole depth of the side and of the rudder, even olive cowl, grey-green steel tubes, honey propeller and
  skid, Spandaus in gun steel, pilot inside the coaming. Tree and scripts agree.
- **Rebuild:** from the source, `ACES_PYTHON=<python> heavy.sh bash scripts/aces/aircraft/fokker-d8/convert.sh`, which ends with
  `rebuild.sh`; after a change to a recipe or to finishes.py, `rebuild.sh` alone, which run again changes nothing. A conversion
  drops the Spandau paragraph from `target/aces/docs/models-fokker-d8.txt` (acborrow.py's, not convert.py's): restore that
  file from git afterwards. convert.py reads the Fokker Dr.I's built folder for the cockpit's fittings: if the Dr.I comes to
  wear another shared material, the conversion stops and says so; name it in `DR1_SHARED`.
- **Left to do:** see the end of this list; each item that was here is closed below.
  - Conversion stopping at the Dr.I's shared material: **fixed** (`DR1_SHARED`), reconverted, the three waiting changes seen.
  - Cockpit (#1342), firewall, frame, wall strip: **fixed before this polishing** (7f5768eb), measured: the frame is centred
    and 2 cm inside the hull at every station, the firewall stands upright. The bare alloy wall: **fixed** (`bulkhead()`).
  - Guns near-black: **fixed**: gun steel (36, 38, 42), the muzzles' facets show. The jackets keep the D.III's cut-out, whose
    holes are its alpha: **dropped**, the photographs show a perforated jacket.
  - Propeller: **fixed**: a set honey-brown and ply contrast (`HONEY`, `PLIES`), all of its picture wood, bolts on casting.
  - Pale patch on the cowl: **dropped**: it is the sun's glint on the lacquer; it moves with the view and the maps are
    uniform there (diffuse 65 to 75, tilt 1 of 127). Scratches are off the fuselage skin so that it is cleaner.
  - Second rebuild changing files: **fixed**: acborrow.py set a second pair of Spandaus over the first, since
    `finishes.py --guns` moves them off the material it knows them by; rebuild.sh now borrows once.
  - Audit: spring and tail read white: **dropped** (the rudder is white by its marking; the spring is 5 cm in the cockpit).
    29 rods without grain: **dropped** (painted steel tube). Propeller-hub 4.2 mm off its axis: **dropped** (2% of the boss,
    under a spinning disc).
- **Tried, and no good:** the AEG propeller's grain relief on this propeller (pale flecks along the blades: its charts are
  slivers; the normal map is flat on purpose); `acdetail` wear or relief on the cowl (white chips, stone); multiplying
  the AEG painter's propeller colours (bright orange, and it follows that painter's changes: set the colour instead); the wing's underside in olive from the replicas (Jay said no); editing a
  recipe's MATERIALS while a build runs.
- **Decisions that must survive:** the wing is **pale blue underneath, Jay's choice** (24 Dec), though replicas are olive
  there: `WING_UNDER` in convert.py. The wing was plywood: **no ribs**. Hardness 1.0 on the skins is Jay's saved value; a
  skin's `specularity` is computed by acdetail, not saved. Tubes dark grey-green as Trento's; cowl painted olive, glossy;
  fuselage cross narrow-armed and the side's whole depth, as E.V 138/18. Liveries (`jasta6`) kept whole.
- **Outside the repository:** `$ACES_SOURCES/fokker-d8/fokker-d8.zip` (`~/Coding/aces-sources/fokker-d8/fokker-d8.zip`), which
  convert.py reads; photographs and their `sources.md` in `~/Coding/aces-sources/photos/fokker-d8/`; pictures in
  `~/Coding/aces-sources/pictures/fokker-d8-<commit>/ (08c40344 is before the polish)`. Inside the repository but not its own:
  the Dr.I's built folder (cockpit), `acpainters.py` (propeller, skid), `acgunmetal.py`, `acborrow.py`.
- **28 December: the ailerons' leading edges are round.** Each ended square at its hinge, in a flat wall that lay on the
  wing's own, and held over it showed that wall as a strip along the hinge that stood still. `../../achinge.py fokker-d8
  aileron-left aileron-right` took the walls out (32 faces each) and laid a half-round about each hinge (80 faces each),
  with the pivots and axes in `aircraft.json` on the lines midway between the skins. The hinges moved 8 mm and turned
  0.8 degrees, onto the middle of the walls. The occlusion is baked again. After a conversion: then `achinge.py`, then
  `acocclusion.py`. Checked in renders with the ailerons held over each way, from above and below, and by `check_aces`;
  not in the game. The hit boxes are as they were.

- **29 December: thinned.** `tools/aircraftfu/convert/acthin.py fokker-d8`, as rebuild.sh ends now: 118,905 triangles to 113,714 in all its
  parts, in 51 seconds. Triangles are only taken out, those that each part hides itself; no corner is moved. The
  airframe had 23,352 and has 19,830. The rotary keeps 74,332 of 75,574: nearly all of it shows. Looked at in 543
  pictures before and after: 3 pixels of 375 million differ; from 49 places of the seat, none of 4,050 pictures shows
  sky. Not seen in the game.
- **30 December: thinned anew, with a look from beside.** Before anything goes, `acthin.py` now also looks from 0.5 to 4
  m off at what it did not see from far off, as a wing, a hull or a neighbour can hide from afar what shows from close
  by. It gives back 492 triangles: 118,905 to 114,206, where the thinning before left 113,714. Thinned from the OBJs of
  db49091c. Looked at old against new from 3,444 places round all that went, 0.5 to 4 m off: 15 pixels of 2,756 million
  differ in all the 3,987 pictures, none in patches, no pixels of sky through the skin; from the seat, no pixels of sky
  in 4,050 pictures. The figures above are the thinning before this one. Not seen in the game.
