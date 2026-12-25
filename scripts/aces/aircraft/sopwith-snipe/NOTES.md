# sopwith-snipe: where its polishing stands, 25 December 2026

- **State:** branch `polish-sopwith-snipe` at 396d0b34 (worktree `~/Coding/polish-sopwith-snipe`); 781bb488 is merged
  (main 881f9470), af2d3249 and 396d0b34 were handed to Aircraft. It looks like E6655 "B" at Hendon: silver dope,
  bare aluminium cowl, grey-silver struts, grey blades with a varnished boss, yellow fin and wheel covers, black tyres.
  Pictures: `~/Coding/aces-sources/pictures/sopwith-snipe-396d0b34/` (before: `sopwith-snipe-08c40344/`).
- **Rebuild**, from the worktree's root, one command:
  `ACES_SOURCES=~/Coding/aces-sources ACES_PYTHON=~/Coding/quetoo/src/tools/.venv/bin/python3 ~/Coding/aces-sources/tools/pictures/heavy.sh scripts/aces/aircraft/sopwith-snipe/convert.sh`
  then `git checkout target/aces/models/aircraft/sopwith-snipe/aircraft.json`: the conversion resets the wheel radius
  (0.35415 to 0.35031), and main's value must stay. convert.sh runs, in order: mgg8.py, `sopwith-snipe/cowl.py` (repaints
  the clean skins), acwheels, acround, acbreak, acsurfaces build, acdetail, acsurfaces mats, `sopwith-snipe/finishes.py`
  (splits the materials), acocclusion. Don't run cowl.py or finishes.py out of that order; finishes.py alone, run again,
  changes nothing. The second rebuild that proves sameness was never run on af2d3249 or 396d0b34.
- **Left to do**, worst first:
  1. Cockpit: no instrument board in the pilot's view (`sopwith-snipe-cockpit.png`); the board is the thin `alloy` panel
     at x about 1.72 and the `dials` material (256 px). Build a board as `caudron-g3/bulkhead.py` does. No photograph of
     a Snipe's board was found: it is a guess whatever is done.
  2. Underside (04): a faint dark mottle, and olive in the viewer's light from below. The skins are neutral (140-150);
     the mottle is acdetail's GRIME (0.15): try 0.05.
  3. Aldis tube lies on top of the centre section as the maker modelled it; E6655 has it between the guns
     (`hendon-l3.jpg`). Move the piece in finishes.py, or drop it.
  4. Hub plate dark; E6655's is bright steel with twelve bolts (`hendon-2025.jpg`): lighten it in the propeller texture
     after `A.propeller` paints it.
  5. Roundel's blue in stepped bands, fin's weave coarse close up (08, 10), seen on the first version, not checked
     since: the fabric class's `detail` 1.5 and the 1024 tail skin; an upscale of `tail` would cure the weave.
  6. Top-wing rib bays still band under a low sun (03). RIBS scale is 0.35, RIB_LIMIT 14; E6655's ribs do show from
     above (`hendon-2.jpg`), so this may be right.
  7. Audit: the nose wears the wings' picture over 0.3 m2; median 191 texels/m; gunsteel stretched over 1.3 m2.
  8. Guns read black in the nose view (05) though they show form from the side; blade dashes close up.
- **Tried, and no good:** RIB_LIMIT alone (20, then 14) against the bands: the sag between ribs made them, `scale`
  cured most. Blurring the propeller's relief (`calm`) against the blocky blade: the cause was the atlas's tiny charts
  (`lay_airscrew` cures it). Grey paint on the cowl (from the Washington and airworthy machines): E6655's is bare metal.
  The shared blued steel on the guns: one black block.
- **Decisions that must survive:** ours is E6655, RAF Museum, by its photographs: cowl GREY (134,136,139) in cowl.py,
  read by acdetail as aluminium; struts (116,120,124), blades (90,95,100), wheel covers (200,158,30) in finishes.py;
  OIL 0, GRIME 0.15, PATCHES 0, wings wear 0.2 in `detail/sopwith-snipe.py`; cockpit wood (104,72,38); fuselage grid
  kept at 0.35. Grey blades with a wooden boss, not a laminated propeller: that is E6655; Jay has not ruled on it.
- **Outside the repository:** `~/Coding/aces-sources/sopwith-snipe/` (the maker's download, read by mgg8.py);
  `~/Coding/aces-sources/photos/sopwith-snipe/` (24 photographs and `sources.md`, looked at only);
  `~/Coding/aces-data-polish/scripts/aces/acaudit.py` (the audit). finishes.py imports `scripts/aces/aircraft/aeg-g4/metals.py`
  from the repository: a change there changes the Snipe.
