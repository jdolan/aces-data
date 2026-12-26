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
  livery.py, finishes.py and sights.py, run again, change nothing. fuselage.mat and wings.mat are as Jay saved them: convert.sh
  puts them back (acsaved.py); after a step run alone, run that yourself.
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
