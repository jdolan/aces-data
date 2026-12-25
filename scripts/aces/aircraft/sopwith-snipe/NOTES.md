# sopwith-snipe: where its polishing stands, 25 December 2026

- **State:** branch `polish-sopwith-snipe` (worktree `~/Coding/polish-sopwith-snipe`); its last pass is handed to
  Aircraft. It looks like E6655 "B" of No 1 Squadron at the RAF Museum, Hendon: silver dope, a bare aluminium cowl,
  grey-silver struts, grey blades with a varnished boss on a bright steel hub, yellow fin and wheel covers, black tyres,
  the Aldis between the guns, a board with dials in the pilot's view.
- **Rebuild**, from the worktree's root, one command:
  `ACES_SOURCES=~/Coding/aces-sources ACES_PYTHON=~/Coding/quetoo/src/tools/.venv/bin/python3 ~/Coding/aces-sources/tools/pictures/heavy.sh scripts/aces/aircraft/sopwith-snipe/convert.sh`
  then `git checkout target/aces/models/aircraft/sopwith-snipe/aircraft.json`: the conversion resets the wheel radius
  (0.35415 to 0.35031), and the shipped value must stay. convert.sh runs, in order: mgg8.py, `cowl.py` (repaints the
  clean skins: the cowl to aluminium, the cockpit's wood darker, the fuselage's drawn grid softer), acwheels, acround,
  acbreak, acsurfaces build, acdetail, acsurfaces mats, `finishes.py` (splits the materials, paints the airscrew, lowers
  the Aldis, and moves the board onto `board.py`'s picture), acocclusion. Don't run cowl.py or finishes.py out of that
  order; finishes.py alone, run again, changes nothing. The second rebuild that proves sameness has not been run.
- **The AEG's painter:** finishes.py borrows the AEG G.IV's laying (`aeg-g4/metals.py`: `move`, `lay_tile`, `pieces`,
  `box`, `raster`, `faces_of`, `skid`), and a change there still changes the Snipe. It paints the airscrew with its own
  `propeller()`, in the dark walnut and ash (WALNUT, ASH) that the AEG's gave before it changed on 24 December.
- **Left to do**, worst first:
  0. The undersides mottle, and read olive in the viewer's light from below (picture 04). GRIME 0.05 did not cure it:
     it is mostly the maker's own clouding in the clean skin (`src/aces/aircraft/sopwith-snipe/wings.jpg`), with faint
     chordwise streaks from acdetail's wear. Next: the wings' wear and scratches to 0, or calm the clean skin's
     clouding in cowl.py.
  1. Roundel's blue in stepped bands, the fin's weave coarse close up (pictures 08, 10): the fabric class's `detail`
     1.5 and the 1024 tail skin; an upscale of `tail` would cure the weave.
  2. Top-wing rib bays band under a low sun (03). RIBS scale is 0.35, RIB_LIMIT 14; E6655's ribs do show from above
     (`hendon-2.jpg`), so this may be right.
  3. Audit: the nose wears the wings' picture over 0.3 m2; median 191 texels/m; gunsteel stretched over 1.3 m2.
  4. Guns read black in the nose view (05), though they show their form from the side; short dashes on the blades.
  5. The maker's own dials (material `dials`, x 1.57) stand behind the board, where nobody sees them: left alone.
- **Tried, and no good:** RIB_LIMIT alone (20, then 14) against the bands: the sag between ribs made them, RIBS
  `scale=0.35` cured most. Blurring the airscrew's relief (`calm`) against a blocky blade: the cause was the atlas's
  tiny charts (`lay_airscrew` cures it). Grey paint on the cowl, from the Washington and airworthy machines: E6655's
  is bare metal. The shared blued steel on the guns: one black block.
- **Decisions that must survive:** ours is E6655, by its photographs. cowl.py: cowl GREY (134,136,139), which acdetail
  reads as aluminium; cockpit wood (104,72,38); the grid kept at 0.35. finishes.py: struts (116,120,124), blades
  (90,95,100) beyond 0.19 m, wheel covers (200,158,30), boss WALNUT and ASH, hub plate PLATE (150,153,158) and its bolts
  on `hub`, a smooth bright steel of its own (the shared steel's grain speckled on a plate seen this close), the Aldis's feet on the decking at DECK 0.797. Detail recipe: OIL 0, GRIME 0.05,
  PATCHES 0, the wings' wear 0.2. Surfaces recipe: RIB_LIMIT 14, RIBS scale 0.35. Grey blades with a wooden boss, not a
  laminated propeller: that is E6655; Jay has not ruled on it.
- **The board is a guess:** no photograph of a Snipe's instrument board was found on any machine. `board.py` draws a
  fair guess at a Sopwith board of 1918, as the Triplane's `fittings.py` does: altimeter, air speed in knots,
  revolution counter, air pressure gauge and two magneto switches, on varnished ply, on the maker's own wooden panel
  at x 1.54, which the pilot sees 35 to 45 degrees below his eye.
- **Outside the repository:** `~/Coding/aces-sources/sopwith-snipe/` (the maker's download, read by mgg8.py);
  `~/Coding/aces-sources/photos/sopwith-snipe/` (24 photographs and `sources.md`, looked at only);
  `~/Coding/aces-data-polish/scripts/aces/acaudit.py` (the audit).
