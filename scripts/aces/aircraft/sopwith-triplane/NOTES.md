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
- **Still to come (Jay, 27 December):** a ceiling of 250,000 triangles an aircraft. See the second pass, below.
- **Not measured yet:** the frame time. A window on this display is shown no faster than 120 Hz, so every play read
  8.33 ms; it wants `r_framebufferScale 2`, and a slot in which Jay allows game windows.

## 27 December, evening: the second pass

- **381,818** now, of 587,732. By part: aileron-left-lower 6,472; -left-middle 5,085; -left-upper 6,549; -right-lower
  6,858; -right-middle 8,873; -right-upper 7,127; elevator-2 3,090; elevator 761; propeller-hub 19,588; propeller
  1,358; rudder 3,760; sopwith-triplane 131,366; tail 19,348; wheels 11,998; wing-left 80,174; wing-right 69,411.
  By material: wings 199,964; gunsteel 28,101; cockpit 25,842; gun 21,294; enamel 19,568; fuselage 19,395; gauges
  13,066; black 11,702; tank 9,557; rubber 8,928; spruce 6,761; coaming 4,416; covers 3,011; sight 2,821; the rest
  under 2,000 each. The pilot's own cockpit is some 55,000 of them.
- **What took them:** each part is looked at with its company (a wing with the fuselage that closes its root, an
  aileron with its wing), and nothing is seen from far off through a hairline in the skin of 2 mm or less. Half of
  what a wing kept after the first pass lay behind such hairlines. A lapping sheet whose edge ends in the air is
  seated on the sheet beneath. The hairline across the left under-wing roundel is closed by it.
- **A fault of the first pass, put right:** the gun (`gun`) and the pump's pipes (`tank`) are drawn from both sides,
  and of a face and its twin the pass might keep the twin, which the game lights by its own normal: dark from the
  cockpit. The first pass's model had it. Now the face turned to the eye is the one kept.
- **Checked,** offline, against the model before any thinning: twelve views from far off against a bright sky, at
  4 mm a pixel, differ by at most 160 sky pixels of 3 million, and no patch that turned to sky is larger than 5
  pixels; six close views, at 1 to 2.6 mm a pixel, differ in at most 101 pixels of a million, but for the one that
  shows the roundel's hairline closing (728). Not tried: the game, and the frame time.
- **Known, and left:** the last step, which takes the corners a flat area does not need, lets a gently curved sheet
  drift over its rounds: the fuselage's side behind the cockpit lies up to 9 mm inside where it was, under a
  triangle over a metre long. It was so after the first pass, and no picture shows it. acthin.py's head says how
  it is to be put right.
- **Blender, tried and not applied.** `acdecimate.py` (its branch, `acdecimate`) collapses everything but the wings'
  fabric to 363,000, 361,000 or 358,000 at 0.5, 1 or 2 mm, with no change that shows; the strength hardly matters.
  The wings' fabric, 200,000, yields a fifth with its paint smeared: it is hundreds of sheets that do not meet,
  each with a twin behind it, and 77% of its vertexes are rims that must stay. The first try tore the wings and
  called it 0.9 mm: the script now tries what comes back, and leaves a surface it would tear or smear.
- **The source** is an X-Plane package, exported from SketchUp by SketchUp2XPlane. Each wing is one mesh of some
  400,000 triangles with no names in it: nothing says which are spars, ribs or fabric. The twins are SketchUp's
  faces, which have two sides.
- **Jay, 27 December:** 380,000 is still too many for this model, and better than what main had. It stays over the
  ceiling. The ways down from here: each wing's fabric made again as one skin, some 50,000 for all three in place
  of 200,000, which is a day's work and changes the ribs, which are geometry on this model; or another model.
- **To build again:** `git checkout 9dc0b678 -- target/aces/models/aircraft/sopwith-triplane/*.obj`, then
  `acthin.py sopwith-triplane`: 36 minutes, on the GPU, behind a hidden window. Thin it whole: each part is seen
  with what is left of its company.
