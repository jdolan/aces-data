# spad-s13: where its polishing stands, 25 December 2026

- **State:** branch `polish-spad-s13` (worktree `~/Coding/polish-spad-s13`); 9495ff24 is merged in main (round one
  b6aca39d, round two after it). A plain French default with no ghost markings, amber taped struts, cream legs and
  wheel covers, a cowl in camouflage brown, metal parts on shared materials, linen cockpit walls. One later commit,
  `pieces.py` (a lister, changes no asset), is on the branch only.
- **Rebuild:** `scripts/aces/aircraft/spad-s13/rebuild.sh` from the worktree, nothing else: it runs `plain.py`,
  `cockpit.py`, `finishes.py`, `exhaust_normals.py` (turns the long pipes' inward faces; idempotent), `hinge.py` (rounds the elevator's leading edge; idempotent), then through `heavy.sh` `acsurfaces.py build surfaces/spad-s13.py` and
  `acdetail.py build detail/spad-s13.py`, then `acmaps.py --list` (must print nothing). Never edit it while it runs.
  - `finishes.py` classifies only from the ORIGINAL OBJs: on shipped OBJs it says "the parts have their materials"
    and moves nothing. To re-classify after changing `kind()`:
    `git checkout 08c40344 -- 'target/aces/models/aircraft/spad-s13/*.obj'`, then the whole rebuild.
  - Do NOT rerun the 4x upscales of the package skins; `plain.py` and `cockpit.py` only repaint them.
  - The second proving rebuild and `check_aces` were NOT run for round two, nor the audit (round one: 228 checks, 0
    failures; rods on a skin 64 to 7, engine 49 to 5, guns 76 to 4, ribs 38 to 21 degrees, stretched 12% to 7%).
- **28 December: the elevator's leading edge is round** (`hinge.py`, in `rebuild.sh`, which now ends with
  `acocclusion.py spad-s13`). Jay saw a long thin strip along the hinge that stayed put as the elevator moved. The
  package's elevator ended square, in a flat wall lying on the tailplane's own: deflected, its corner swung clear and
  the tailplane's wall stood in the gap. The wall is out of `elevator.obj` (60 faces) and a half-round about the hinge
  is in (256), with its own points, so that the skin's greys stay as they were; the elevator's pivot went up 5.6 mm,
  onto the line midway between the skins, so that the round turns in place. The tailplane keeps its wall, hidden.
  - Tried, and no good: taking the tailplane's wall out alone (the gap then shows the inside of the tailplane's lower
    skin, a pale line); sharing the round's points with the skin's edge or with the caps (the bake leaves the
    two-faced skin unshaded, and a shared point carries the round's shade onto it, 0.57 at the root).
  - The bake that follows also lit the long exhaust pipes, 167 vertexes: their greys were of before
    `exhaust_normals.py` turned them, 0.34 where 0.95 is right.
  - Not run: the whole `rebuild.sh`. `hinge.py` and the bake were each run twice, the second changing nothing.
  - Not looked at: the S.VII's tail, which is the package's too and square at the hinge in the same way. A check of
    every aircraft for faces of a fixed part that lie on its moving part's names, after this elevator, the ailerons
    of the Nieuport 17, the SVA, the Pfalz D.III and the Albatros D.I.
- **Left to do, worst first:**
  2. Manifold bends faceted: the mesh is coarse (normals are already shared); needs subdivision, not smoothing.
  3. Underside still a little grey of the photographs' cream (GRIME is now 0.3; lift `PALE`/`LINEN` in `plain.py`).
  4. Dark flecks on the belly behind the legs, and a dark smudge by the exhaust on the fuselage side: package paint;
     paint out in `plain.py`'s `fuso()`.
  5. Strut bindings every 32 cm (`BANDS` in `finishes.py`); real struts have 3 to 5. Tape still reads rather white.
  6. Tailplane trailing edge irregular; upper-wing roundels soft (package resolution).
  7. Cockpit walls still faintly blotched in the tan floor and wall islands (dentro now lays `linen` wear, not `wood`).
  8. Propeller not yet compared with the photographs (dark brown, satin). No close photograph of the instrument board.
- **Tried, and no good:** inpainting the wing stripe and number by box (smears the camouflage: mask the markings' own
  colours only); recolouring all white to blue in the cockades (blue rim on the white underside: centres only);
  wheel mud at the default reach and amount (covers and legs speckle like concrete: keep `reach=1.0, amount=0.45`);
  smoothing the manifold's normals (already shared); mid-grey tape (reads white in the viewer's sun).
- **Decisions that must survive:** default is a plain French machine; `rickenbacker` keeps the 94th's hat, 1, serial
  and wheel star whole; `luke` keeps American roundels (its no-op `AMERICAN_WINGS` step stops it wearing the
  default's); `guynemer`, `fonck` as before. Cowl painted in camouflage, never pale yellow or orange (all five
  photographed machines). `fuso_glass.mat` roughness 0 as Jay saved it (a MATERIALS rule keeps it). No `ai.lst` or
  `aircraft.json` change. Nothing made for this aircraft goes into another: ask Aircraft why.
- **Outside the repository:** `~/Coding/aces-sources/spad13/up/`: the package upscales, and what the rebuild writes
  and reads there: `FUSO_bare.png`, `ALI_bare.png`, `FUSO_bare_ultrasharp-4x.png`, `ALI_bare_ultrasharp-4x.png`,
  `DENTRO_plain.png`, `DENTRO_plain_ultrasharp-4x.png`. Shared `materials/` and `woods/spruce*` in the repository.
  Photographs (to look at only): `~/Coding/aces-sources/photos/spad-s13/` with `sources.md`. Pictures:
  `~/Coding/aces-sources/pictures/spad-s13-08c40344/` (before), `spad-s13-fe27a129/` (round two).
- **Metal and canvas (Jay, 25 December):** `acnose.py` puts the fuselage sheet's cowling, panels and radiator ring on
  `nose`, a material of their own (rebuild.sh runs it last); `fuso` is the canvas. Tune `nose.mat` and its liveries'.
