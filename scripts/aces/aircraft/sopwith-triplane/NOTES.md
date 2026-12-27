# sopwith-triplane: where its polishing stands, 25 December 2026
- **Cowl (25 Dec, Jay: perfectly flat):** pitted, scratched and scuffed by `finishes.py` `cowl()` (`acrelief.worn`),
  made for his saved roughness of 1.

- **State:** the branch `polish-sopwith-triplane` (worktree `~/Coding/polish-sopwith-triplane`), handed over for aces-data
  main. Khaki-grey default with a plain serial, dull aluminium cowl, varnished struts, laminated airscrew, dark steel
  wires; the Black Flight in dark grey with a sheen, plus `black-maria` (Collishaw) and `dixie` (white fin, name).
- **Rebuild:** from the checkout's root, `scripts/aces/tools/heavy.sh bash
  scripts/aces/aircraft/sopwith-triplane/rebuild.sh` (finishes.py, acsurfaces build, acdetail classes, acdetail build,
  finishes.py again, then a checkout of the six `.mat` files Jay saved). A rerun changes nothing.
  - After ANY `acdetail.py build` (also of one skin) run `finishes.py` again: the build rewrites every livery's
    `.skin` and strips the cowl/fin/covers swap lines that make the Black Flight black.
  - Do NOT rebuild or overwrite `dash.mat gauges.mat pump.mat sight.mat sightglass_glass.mat windscreen_glass.mat`:
    Jay's saved values. `aircraft.json` is untouched and stays so.
  - The model is a palette model (every face samples a swatch; ribs are 6 mm strips of real geometry, 1.36 M
    triangles). Don't decimate, don't try to draw ribs or panel lines into the sheets.
- **Done on 25 Dec:** the board has dials (fittings.py: tachometer, air speed in knots, altimeter, air pressure in the
  model's own ring, the magneto switches' plates), set clear of the gun's wooden handle, which hangs before the
  board's right. The black is (46, 47, 50). Each Black Flight machine has its own serial and letter (the liveries
  recipe's head says from where). The rudder's strips wear the skin under them (`strays()`), once: the file is
  marked. The airscrew is painted by finishes.py itself, with its own woods, no longer by the AEG's painter.
- **Left to do**, worst first:
  1. Dixie II: no white band edged in red round the rear fuselage (those faces need a piece of sheet of their own,
     moved there in finishes.py as `propeller()` moves the airscrew), and no triangle on the fin. Dropped at the
     wind-down, not for a reason of the model's. The "II" stands beside the name, not beneath it, to be legible.
  2. Not settled from sources: 'Black Death' (N6307) wears no letter, as none was found; 'Black Sheep' is N5376,
     which one record gives as N5492. Collishaw's keeps the source's N533 and C.
  3. The bars seen through the windscreen from the seat: unsettled, no photograph of the view was found. The gun's
     wooden handle hangs in front of the board: it is the model's, and was left.
  4. One dark hairline still crosses the rudder's white and red, a third of the way up.
  5. Cowl: facets of the mesh show at the rim. Gun: still near black under the top wing.
  6. Faint darker rectangles on every livery where Collishaw's name, "C" and serial were, and behind the letters.
  7. Audit leftovers: parts that read white (palette), 15% stretched, rods on a skin, wheels 2.2-2.4 mm off their
     axis, tail skid plain. Ribs 10 degrees, left: the photographs don't ask for more.
- **Tried, and no good:**
  - Airscrew laid out by a fitted section per station: fine in the texture, shards on the model. Kept: u by depth
    along the shaft, v along the blades.
  - A texture named `propeller.jpg`: main's installed `propeller.png` shadows it. Hence material `airscrew`.
  - `strays()` by per-corner barycentric onto the nearest face: never settles on a rerun and changes what `kind()`
    classifies. Kept: the middle UV of the nearest pictured face.
  - Borrowing the AEG's propeller painter: it changed with the AEG, and the plies went. Black at 54: the fin read
    mid grey in sun.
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

## 26 December

- Jay: hairline cracks all over. The source leaves neighbouring vertices apart, and 280,000 wing faces with no
  texture place, which showed the sheet's white corner through every seam. `scripts/aces/acweld.py` (last in
  rebuild.sh) welds the wings, repaints those faces and the sheet's white margin, and gives the seam walls their
  surface's normal. Left: one dark slit in the middle left wing and two tiny white slivers on the upper. Its cowl
  rivets are blank fuselage faces and MUST stay white. Look in the game's viewer; the Python one hides all of it.

## 27 December: the triangles

- Jay: three in view took 140 fps to 85. 1,359,546 triangles, the fleet's median 112,000. `scripts/aces/acthin.py`,
  last in rebuild.sh, takes out what nobody sees or needs: **587,732** now. By part, before and after:
  aileron-left-lower 45,234 to 18,007; -left-middle 28,858 to 12,818; -left-upper 30,664 to 14,396; -right-lower
  34,769 to 15,533; -right-middle 46,303 to 20,903; -right-upper 46,286 to 19,597; elevator-2 6,422 to 4,143;
  elevator 1,228 to 1,088; propeller-hub 35,634 to 28,253; propeller 1,689 to 1,558; rudder 6,844 to 5,535;
  sopwith-triplane 308,880 to 156,658; tail 46,974 to 29,884; wheels 25,466 to 15,310; wing-left 377,903 to 130,209;
  wing-right 316,392 to 113,840.
- **What it was:** every face had a twin behind it, wound the other way, that no view shows; a third were exact
  repeats. The look does not change: eight views in the game's viewer, before and after, differ in a few hundred
  pixels of 8 million, by the pilot's breathing.
- **The bake comes before the thinning.** A face and its twin share their `v` lines, whose normals cancel, so the bake
  leaves them in full light. Baked after thinning, the cockpit came out at half its light (the dash 1.00 to 0.48).
  acthin.py carries each vertex's grey, and acocclusion.py leaves a thinned OBJ alone.
- **The hairlines** were sky along the aileron hinges, through the under-wing roundels: the wing's skin stops where
  the aileron's begins, 3 to 5 mm short on the left upper and right lower, and neither is closed behind the edge.
  Each open skin edge along a hinge now runs on 20 mm beneath the aileron's skin (`lips()`), which covers the slot
  with the aileron turned too. As the model was made, and left: the slot at each aileron's inboard end, the 12 to
  20 mm at the elevator hinge, a slit behind the rudder post, the hand hole in the rear fuselage.
- **A thinned model is the end of the line.** rebuild.sh stops at one: run over it, acweld.py reshaded 60,000 faces
  and the painters changed 31 textures. To build again: `git checkout 9dc0b678 --
  target/aces/models/aircraft/sopwith-triplane/*.obj` (aces-data main before the thinning), then rebuild.sh, which
  takes about 25 minutes, 12 of them the thinning (it draws on the GPU, behind a hidden window).
- **Tried, and no good:** covering the 975 gaps in the wing skin (inner faces in the same paint back them; nothing
  showed); a lip only where the edges lie within 1.5 mm (the gaps that show are wider); baking after the thinning.
- **Still to come (Jay, 27 December):** a ceiling of 250,000 triangles an aircraft. 356,000 of these are wing fabric,
  half of them under 10 mm2. Next is Blender's decimate, run headless, by material, the wings first.
- **Not measured yet:** the frame time. A window on this display is shown no faster than 120 Hz, so every play read
  8.33 ms; it wants `r_framebufferScale 2`, and a slot in which Jay allows game windows.
