# sopwith-triplane: where its polishing stands, 25 December 2026

- **State:** `14818ab0` on `polish-sopwith-triplane` (worktree `~/Coding/polish-sopwith-triplane`), all of it on aces-data
  main. Khaki-grey default with a plain serial, dull aluminium cowl, varnished struts, laminated airscrew, dark steel
  wires; the Black Flight in dark grey with a sheen, plus `black-maria` (Collishaw) and `dixie` (white fin, name).
- **Rebuild:** from the checkout's root, `~/Coding/aces-sources/tools/pictures/heavy.sh bash
  scripts/aces/aircraft/sopwith-triplane/rebuild.sh` (finishes.py, acsurfaces build, acdetail classes, acdetail build,
  finishes.py again, then a checkout of the six `.mat` files Jay saved). A rerun changes nothing.
  - After ANY `acdetail.py build` (also of one skin) run `finishes.py` again: the build rewrites every livery's
    `.skin` and strips the cowl/fin/covers swap lines that make the Black Flight black.
  - Do NOT rebuild or overwrite `dash.mat gauges.mat pump.mat sight.mat sightglass_glass.mat windscreen_glass.mat`:
    Jay's saved values. `aircraft.json` is untouched and stays so.
  - The model is a palette model (every face samples a swatch; ribs are 6 mm strips of real geometry, 1.36 M
    triangles). Don't decimate, don't try to draw ribs or panel lines into the sheets.
- **Left to do**, worst first:
  1. Cockpit: the board has no readable dials, and bars cross the sight line. The O/400's `fittings.py` on main draws
     dials by script: borrow that. No photograph of a Triplane's cockpit was found, so the bars are unsettled.
  2. Dixie II: no white band edged in red round the rear fuselage (those faces need a piece of sheet of their own,
     moved there in finishes.py as `propeller()` moves the airscrew); the small "II" is illegible; a strut crosses
     the name; no triangle device on the fin.
  3. Faint lines across the rudder's white stripe (view 16), untraced. Probably rib strips whose UVs sit on a swatch
     edge: `strays()` in finishes.py cured the white dashes, not these.
  4. Black parts are (54,55,58) with shine 62: shape shows in shade, but the fin reads mid grey in sun. One step
     darker (about 46) may be the balance; nobody ruled on it.
  5. Cowl: facets of the mesh show at the rim. Gun: still near black under the top wing.
  6. Faint darker rectangles on the default where Collishaw's name, "C" and serial were (UNDER paints them out
     before wear; a trace survives in the wear).
  7. Audit leftovers: 28 parts read white (palette), 15% stretched, 20 of 90 rods on a skin, wheels 2.2-2.4 mm off
     their axis, tail skid plain. Ribs 10 degrees, left: the photographs don't ask for more.
  8. No full `views.sh` set, audit or `check_aces` on `14818ab0`; last full set is `sopwith-triplane-6d5af990/`,
     last audit and check (228, 0 failures) at `afb44c1b`.
- **Tried, and no good:**
  - Airscrew laid out by a fitted section per station: fine in the texture, shards on the model. Kept: u by depth
    along the shaft, v along the blades.
  - A texture named `propeller.jpg`: main's installed `propeller.png` shadows it. Hence material `airscrew`.
  - `strays()` by per-corner barycentric onto the nearest face: never settles on a rerun and changes what `kind()`
    classifies. Kept: the middle UV of the nearest pictured face.
  - 5% clouding on the cowl: boxed patches per face. Kept 1.2%.
  - acdetail's default grime/fade on the palette wings: dark bands. Kept `fade_amount=0.2`, `grime=0.3` (0.4 under).
  - Black at 24 and at 40: shapeless in shade.
- **Decisions that must survive:** khaki-grey (`KHAKI`) with fin and wheel covers in it, and the bare dull aluminium
  cowl, are from N5912's photographs; struts and tail skid varnished wood on every machine photographed; the Black
  Flight's black is satin. The default is plain, serial N5454, no pilot's name. All six liveries stay whole. Jay's
  six `.mat` files above.
- **Outside the repository:** the rebuild reads nothing from outside the checkout but the Python at
  `~/Coding/quetoo/src/tools/.venv/bin/python3`, and Arial Black from the system fonts for Dixie's
  lettering. Photographs (to look at only): `~/Coding/aces-sources/photos/sopwith-triplane/` with `sources.md`.
  Pictures: `~/Coding/aces-sources/pictures/sopwith-triplane-<commit>/` (`08c40344` is before).
  Nothing of worth is left in a scratch folder: every script that made what is on main is in the repository.
