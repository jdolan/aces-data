# handley-page-o400: where its polishing stands, 25 December 2026

- **State:** branch `polish-o400` (hatch and engines looked at again 25 Dec: the hatch no longer reads pale from astern, the nacelles and pipes show nothing broken); built at e7ddaa58, worktree `~/Coding/aces-data-o400` (b04c1091 is on main; e7ddaa58 adds the
  font and the needles). A wartime O/400 in PC10: painted hull and wings, flat near-black Scarff rings with tube bows on
  nose and dorsal guns, ventral gun, dull steel exhausts, six different dials on a mahogany board.
- **Rebuild**, from the worktree's root (`P=~/Coding/quetoo/src/tools/.venv/bin/python3`, `D=target/aces/models/aircraft/handley-page-o400`):
  1. `for f in $(git ls-tree --name-only c791adf3 $D/ | grep '\.obj$'); do git checkout c791adf3 -- $f; done`
     The scripts mark an OBJ's head when a step is done and skip it afterwards (dials, rings), so a change to those steps
     shows only from the first pass's OBJs (c791adf3), not from main's. `dorsal-post.obj` isn't in c791adf3: leave it.
  2. `ACES_PYTHON=$P scripts/aces/tools/heavy.sh scripts/aces/aircraft/handley-page-o400/polish.sh`
     (wartime.py, finishes.py, wings.py, fittings.py, then acocclusion.py). A second run must change nothing.
  3. Only if a gunner's seat or muzzle moved: `$P -I -B tools/aircraftfu/convert/acarcs.py --write handley-page-o400`, then check_g_aces.
  Do NOT rebuild `alt`, `asi`, `turn`, `pedals`, `yoke`, `glass_ffffff`: they are the model's own, no script makes them.
  Never rerun acarcs for nothing: the ventral arc (bearing 135..180) is the Orchestrator's, from its SWING entry.
- **Left to do**, worst first:
  1. Gunners never seen in a match or turned: seats, soles and bows are measured on the model only. Fly it with a player.
  2. No second livery. Candidates, unverified: C9861 (Ross Smith, No. 1 Sqn AFC, Palestine, Oct 1918; AWM photographs);
     B8811 "A-2" of 207 Sqn (May 1919). `paint_hull()` in wartime.py would need a livery argument and a `.skin`.
  3. The ventral gunner stands; the game has no prone stance.
  4. Dial needles are static; the two end dials' bodies stand proud of the board (accepted).
  5. The nose ring's aft arc is buried in the pilot's cowl (x 8.6 to 8.7): closed, but not all seen.
  6. Propeller root shows a hard diagonal edge: the mesh's own crease; needs the blade's faces re-cut, not paint.
  7. `acsurfaces.json` and `scripts/aces/surfaces/handley-page-o400.py` know nothing of covers, ring, exhaust, gauges, panel.
  8. The quadrant on each bow is a flat arc without teeth.
- **Tried, and no good:** a 17 cm steel collar under a floating ring (read as a bucket); shared gunsteel on the rings (blue
  under the sky); a patchy rust tile on the pipes (bands, read as wicker); copying the altimeter for a new face (its
  numerals are geometry); the nose seat aft of the ring's centre (the bow's feet walk off the ring); a system font.
- **Decisions that must survive:** Jay: wartime variant, no passenger windows, dorsal and ventral gunners, 4k repaint.
  Orchestrator, passed: the exhausts plain as they are (no blueing toward the mouth); the nose seat at [9.05, 0, -0.5553];
  ring colour (19,19,20); rudder ribs at 0.25; hull.mat specularity 3.25. Photographs: ring thin, dark, flat on the rim;
  wheel covers plain fabric; nacelles dark.
- **Outside the repository:** the rebuild reads nothing outside it but the Python venv above and heavy.sh. Photographs
  (looked at only): `~/Coding/aces-sources/photos/handley-page-o400/` with `sources.md`. Pictures:
  `~/Coding/aces-sources/pictures/o400-work/` (h to l) and `pictures/handley-page-o400-4cfc3222`.

# Handover: o400

**30 December: thinned.** `tools/aircraftfu/convert/acthin.py handley-page-o400`, as polish.sh ends now: 48,065 triangles to 45,315 in
all its parts, the airframe's 17,611 to 16,084. Triangles are only taken out, those that each part hides itself; no
corner is moved. Looked at in 1407 pictures before and after: none of 973 million pixels differs; from 58 places of
the seat and the sights, no sky in 5508 pictures. A thinned OBJ is marked, and is neither baked nor thinned again: to
change anything earlier, bring back the OBJs from 462087e0. Not seen in the game.

**30 December: thinned anew, with a look from beside.** Before anything goes, `acthin.py` now also looks from 0.5 to 4 m
off at what it did not see from far off, as a wing, a hull or a neighbour can hide from afar what shows from close by.
It gives back 766 triangles: 48,065 to 46,081, where the thinning before left 45,315. Thinned from the OBJs of 462087e0.
Looked at old against new from 3,531 places round all that went, 0.5 to 4 m off: 2 pixels of 3,413 million differ in all
the 4,938 pictures, none in patches, no pixels of sky through the skin; from the seat, no pixels of sky in 5,508
pictures. The figures above are the thinning before this one. Not seen in the game.

# Relief, 1 January 2027

`relief.py` runs last in polish.sh and draws the normal and specular maps of `wings` and `hull` from where each texel
lies on the aircraft (its docstring says what, and what each choice rests on). It shades each skin once, lightly, and
stamps it in `relief.json`; a second run changes nothing.

- **The sag is 0.65 of the fighters' (SAG).** Tried at 0.5, 0.8 and 0.65 from "215 60 0.6": at 0.5 the tapes read as
  stripes painted on a flat sheet, at 0.8 each bay is a bright and a dark half, banded; at 0.65 the bays have body.
  PC10 is a mid olive, paler than the AEG's night paint, which stands 0.5. The tapes keep the Gotha's step (1.4).
- Ribs are where wings.py paints them: 0.33 m on the wings, 0.25 m on the tail, fins and rudders. Hinges are open.
- The fuselage's linen shows its uprights and longerons faintly, at wartime.py's stations, as a period photograph
  has them (o400-bomber.jpg): FRAMES 0.15 of a wing's sag, no stringers. The laced seam, and the plywood's three
  joints forward of 5.87, each a fine groove.
- **The exhausts carry no metal flag, and reflect 0.04**: burnt steel is not bare. fittings.py writes them so, and
  relief.py sees to it on what ships. They are darker and duller for it, a brown-black pipe where a pale grey one
  mirrored the sky. "The exhausts plain as they are" above was about their look: one even colour, no blueing.
- `roughness` goes from 1.5 to 1 on both skins, as the maps are made for 1. Specularity 3.25 stands on both.
- Both sheets are mirrored, left on right: nothing can be drawn on one side only.
- Not touched: `nacelle`, `covers`, `texture`, `propeller`, the cockpit's sheets, every part and `-lod` file.
