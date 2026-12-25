# spad-s13: where its polishing stands, 25 December 2026

- **State:** branch `polish-spad-s13` (worktree `~/Coding/polish-spad-s13`); 9495ff24 is merged in main (round one
  b6aca39d, round two after it). A plain French default with no ghost markings, amber taped struts, cream legs and
  wheel covers, a cowl in camouflage brown, metal parts on shared materials, linen cockpit walls. One later commit,
  `pieces.py` (a lister, changes no asset), is on the branch only.
- **Rebuild:** `scripts/aces/aircraft/spad-s13/rebuild.sh` from the worktree, nothing else: it runs `plain.py`,
  `cockpit.py`, `finishes.py`, then through `heavy.sh` `acsurfaces.py build surfaces/spad-s13.py` and
  `acdetail.py build detail/spad-s13.py`, then `acmaps.py --list` (must print nothing). Never edit it while it runs.
  - `finishes.py` classifies only from the ORIGINAL OBJs: on shipped OBJs it says "the parts have their materials"
    and moves nothing. To re-classify after changing `kind()`:
    `git checkout 08c40344 -- 'target/aces/models/aircraft/spad-s13/*.obj'`, then the whole rebuild.
  - Do NOT rerun the 4x upscales of the package skins; `plain.py` and `cockpit.py` only repaint them.
  - The second proving rebuild and `check_aces` were NOT run for round two, nor the audit (round one: 228 checks, 0
    failures; rods on a skin 64 to 7, engine 49 to 5, guns 76 to 4, ribs 38 to 21 degrees, stretched 12% to 7%).
- **Left to do, worst first:**
  1. Long exhaust pipes (`aircraft/spad-s13/exhaust`, in `spad-s13.obj`) near-black with no form: only about 35% of
     their faces point outward. Cure: flip the inward faces' winding and write new `vn`; `rewood.write_obj` renumbers
     `vt` only, and the edit must go before acleather's MARK at the OBJ's end.
  2. Manifold bends faceted: the mesh is coarse (normals are already shared); needs subdivision, not smoothing.
  3. Underside greyer than the photographs' clear-doped cream: lift `PALE`/`LINEN` in `plain.py`, or cut `GRIME` (0.55).
  4. Dark flecks on the belly behind the legs, and a dark smudge by the exhaust on the fuselage side: package paint;
     paint out in `plain.py`'s `fuso()`.
  5. Strut bindings every 32 cm (`BANDS` in `finishes.py`); real struts have 3 to 5. Tape still reads rather white.
  6. Tailplane trailing edge irregular; upper-wing roundels soft (package resolution).
  7. Cockpit walls carry wear blotches: `'dentro': classes=['wood']` in `detail/spad-s13.py`; tan/green islands unchecked.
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
