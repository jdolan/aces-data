# spad-s7: where its polishing stands, 25 December 2026
**State:** branch `polish-spad-s7` at `0dc6add8` (worktree `~/Coding/polish-spad-s7`), handed to the Orchestrator in three
rounds; rounds one and two were merged, round three was handed over at 22:45 and I never saw it confirmed. It looks good at
the nose (riveted cowl, radiator core, dark exhausts, red-brown propeller, beige legs) and soft on the fabric.

**Rebuild:** from the aces-data root, `bash scripts/aces/aircraft/spad-s7/rebuild.sh`. It runs, in order: `plain.py`
(paints the source painting), `finishes.py`, `cowl.py`, `acsurfaces.py build surfaces/spad-s7.py`, `acdetail.py classes`,
`acdetail.py build detail/spad-s7.py`, then restores every `.mat` but `texture*.mat` from git.
- A second full run left every OBJ and `.mat` unchanged. Whether the pictures come out byte-identical was never compared.
- Do NOT let the builders rewrite the other `.mat` files: they hold values saved in the viewer (the script restores them).
- `finishes.py` and `cowl.py` classify faces by their source UVs. To change what they move, first restore the OBJs from
  the commit before my work (`git checkout 08c40344 -- target/aces/models/aircraft/spad-s7/*.obj`), then run both.
  Run on OBJs already moved, they change nothing, which is right for a rebuild and wrong for a change.

**Left to do, worst first:**
1. Skin soft: 167 texels a metre at 2048 (the N.28 has 300). Cure: a 4096 skin, or a second sheet for the fuselage.
2. Fuselage belly and turtle deck stretched 2 to 1 (belly 617 faces, 2.3 m2, 228 by 121 texels a metre). Cure: lay them
   out again, as `aircraft/nieuport-11/belly_uvs.py` does. Not started.
3. Undersides speckled brown. It is in the source painting, not acdetail's grime (0.15 now). Cure: flatten the cream
   areas in `plain.py`.
4. Cockpit rim and headrest read orange: the rim is dark leather already; the orange is the `interior` wood behind it.
5. Left upper cockade keeps pink flecks: `plain.py`'s red mask (`r-g > 60`) misses the palest texels. Close the mask.
6. A pale hump on the cowl's top left sits on the upper wing's texels (ailesH), so it stays skin-coloured.
7. Tail skid dark; wires jet black and heavy (shared gun steel); elevator hinge a hard line; rudder faintly banded.
8. Wing ribs broad and uneven, lower trailing edge saw-toothed: the model's shape. Wheel covers flat. Propeller grain coarse.
9. No third livery; the two (guynemer, baracca) were rebuilt each round but looked at closely only in round one.

**Tried, and no good:**
- Inpainting the source's V-and-bird as a livery step: left a ghost in the relief. It is painted out in `plain.py` instead.
- Grain added to the inpainted patch: showed as a V of speckle (the source is flat colour).
- Exhaust at a warm dark brown (58,47,40): salmon in the sun. `materials/casting` on the propeller boss: reads as stone.
- `trous` in the recipe's DROPS: the tail's and ailerons' holes need it on the skin.

**Decisions that must survive:**
- The default is plain national camouflage; Guynemer's yellow and "Vieux Charles" are a livery, never the default.
- Skin `.mat`: roughness 1.5, hardness 1.0, specularity 3.25 (Jay's saved values, in both recipes). Wood, struts,
  bindings and gauges are Jay's and Aircraft's: untouched.
- By the photographs: chocolate-brown riveted cowl and pale legs (Kbely 11583), black radiator honeycomb and matt
  exhausts (Le Bourget S.254), rudder ribs at a third, wing ribs at the limit of 30. Nothing from the S.XIII.

**Outside the repository:**
- `~/Coding/aces-sources/up/spad7_texture.png` (the 4096 upscaled source painting; `plain.py` reads it, or `$ACES_SOURCES/up/`).
- `~/Coding/aces-sources/photos/spad-s7/` (13 photographs and `sources.md`; looked at only).
- `build/aircraft/spad-s7/texture_plain.png` is made by `plain.py` and git-ignored.
- Pictures: `~/Coding/aces-sources/pictures/spad-s7-08c40344/` (before), `-3bae7724/`, `-8b14e87a/`, `spad-s7-round3/`.
