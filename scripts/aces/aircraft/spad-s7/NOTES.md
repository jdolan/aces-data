# spad-s7: where its polishing stands, 25 December 2026
**State:** branch `polish-spad-s7` (worktree `~/Coding/polish-spad-s7`), four rounds, the last on 25 Dec (grey wires, tan cockpit timber, RIB_LIMIT 16). It looks good at
the nose (riveted cowl, radiator core, dark exhausts, red-brown propeller, beige legs) and soft on the fabric.

**Rebuild:** from the aces-data root, `bash scripts/aces/aircraft/spad-s7/rebuild.sh`. It runs, in order: `plain.py`
(paints the source painting), `finishes.py`, `cowl.py`, `acsurfaces.py build surfaces/spad-s7.py`, `acdetail.py classes`,
`acdetail.py build detail/spad-s7.py` (with `WHEELS = []`: the wheels' mud was the speckle under the wings), `timber.py` (tans the cockpit's orange wood), then restores every `.mat` but `texture*.mat` from git.
- A second full run left every OBJ and `.mat` unchanged. Whether the pictures come out byte-identical was never compared.
- The propeller is painted by finishes.py's own `propeller()` (the AEG's 24 Dec woods are not borrowed: they come out orange).
- Do NOT let the builders rewrite the other `.mat` files: they hold values saved in the viewer (the script restores them).
- `finishes.py` and `cowl.py` classify faces by their source UVs. To change what they move, first restore the OBJs from
  the commit before my work (`git checkout 08c40344 -- target/aces/models/aircraft/spad-s7/*.obj`), then run both.
  Run on OBJs already moved, they change nothing, which is right for a rebuild and wrong for a change.

**Left to do, worst first:**
1. Skin soft: 167 texels a metre at 2048 (the N.28 has 300). Cure: a 4096 skin, or a second sheet for the fuselage.
2. Fuselage belly and turtle deck stretched 2 to 1 (belly 617 faces, 2.3 m2, 228 by 121 texels a metre). Cure: lay them
   out again, as `aircraft/nieuport-11/belly_uvs.py` does. Not started.
6. A pale hump on the cowl's top left sits on the upper wing's texels (ailesH), so it stays skin-coloured.
7. Tail skid dark; elevator hinge a hard line; rudder faintly banded.
8. Wing ribs broad and uneven, lower trailing edge saw-toothed: the model's shape. Wheel covers flat. Propeller grain coarse.
9. No third livery; the two (guynemer, baracca) were rebuilt each round but looked at closely only in round one.

**Tried, and no good:**
- Inpainting the source's V-and-bird as a livery step: left a ghost in the relief. It is painted out in `plain.py` instead.
- Grain added to the inpainted patch: showed as a V of speckle (the source is flat colour).
- Exhaust at a warm dark brown (58,47,40): salmon in the sun. `aircraft/common/casting` on the propeller boss: reads as stone.
- `trous` in the recipe's DROPS: the tail's and ailerons' holes need it on the skin.

**Decisions that must survive:**
- The default is plain national camouflage; Guynemer's yellow and "Vieux Charles" are a livery, never the default.
- Skin `.mat`: roughness 1.5, specularity 3.25 (Jay's saved values, in both recipes). Wood, struts,
  bindings and gauges are Jay's and Aircraft's: untouched.
- By the photographs: chocolate-brown riveted cowl and pale legs (Kbely 11583), black radiator honeycomb and matt
  exhausts (Le Bourget S.254), rudder ribs at a third, wing ribs RIB_LIMIT 16. Nothing from the S.XIII.

**Outside the repository:**
- `~/Coding/aces-sources/up/spad7_texture.png` (the 4096 upscaled source painting; `plain.py` reads it, or `$ACES_SOURCES/up/`).
- `~/Coding/aces-sources/photos/spad-s7/` (13 photographs and `sources.md`; looked at only).
- `build/aircraft/spad-s7/texture_plain.png` is made by `plain.py` and git-ignored.
- Pictures: `~/Coding/aces-sources/pictures/spad-s7-08c40344/` (before), `-3bae7724/`, `-8b14e87a/`, `spad-s7-round3/`.

**30 December: baked afresh and thinned.** The shipped occlusion was older than the model, so `tools/aircraftfu/convert/acocclusion.py`
ran first; from a few metres it looks as it did. Then `tools/aircraftfu/convert/acthin.py spad-s7`, as rebuild.sh ends now: 78,317
triangles to 74,594 in all its parts, the airframe's 32,047 to 28,364. Triangles are only taken out, those that each
part hides itself; no corner is moved. Looked at in 534 pictures before and after: 3 pixels of 369 million differ,
none in patches and none of sky through the skin; from 49 places of the seat and the sights, no sky in 4050 pictures.
A thinned OBJ is marked, and is neither baked nor thinned again: to change anything earlier, bring back the OBJs from
718e1778. Not seen in the game.

**30 December: thinned anew, with a look from beside.** Before anything goes, `acthin.py` now also looks from 0.5 to 4 m
off at what it did not see from far off, as a wing, a hull or a neighbour can hide from afar what shows from close by.
It gives back 287 triangles: 78,317 to 74,881, where the thinning before left 74,594. Thinned from the OBJs of 718e1778.
Looked at old against new from 2,089 places round all that went, 0.5 to 4 m off: 6 pixels of 1,813 million differ in all
the 2,623 pictures, none in patches, no pixels of sky through the skin; from the seat, no pixels of sky in 4,050
pictures. The figures above are the thinning before this one. Not seen in the game.

**1 January 2027: the skin's relief (relief.py).** The skin sheet's normal and specular maps are drawn from where each
texel lies on the model, and relief.py is the last painter in rebuild.sh; its docstring says what is drawn and after
which photograph. What a later hand must know:
- **Ribs.** The recipe's ribs (surfaces/spad-s7.py: 0.29 m apart, RIB_LIMIT 16) are no longer what ships: relief.py
  writes `texture_norm.jpg` over them. The model's trailing edges are scalloped every 0.155 m, and the Dayton and Kbely
  machines show a fine ridge about every 8 cm, so there is a rib at each cusp and one midway. The tail's ribs are at
  the elevators' cusps (0.2 m), the rudder's at its own.
- **The fuselage's sides are flat on purpose** (Jay, of the Camel: its frames were overdone): the cloth hangs at its
  true depth between the uprights, and the life is in the decking's stringers, the soot behind the exhausts and the
  brushed coat.
- **Values of Jay's that changed:** `roughness` of `texture.mat` 2.26 to 1 and of the two liveries' 1.5 to 1, as the
  maps are made for 1; `specularity` 3.25 stays. `texture` is out of acsaved.py's list, as the script sets it.
- **Contrast** (the spread of luminance between 3 and 24 pixels, before to after, in matched crops of
  ~/Coding/aces-sources/pictures/relief/spad-s7): upper wing from behind 5.5 to 7.3 and from above 4.1 to 7.8,
  tailplane from above 5.5 to 7.5, decking from behind 3.4 to 5.3, side 4.9 to 5.4. It fell on the rudder (15.3 to
  14.6), whose shipped ribs were as deep as a wing's where the Le Bourget rudder is nearly flat, and on Baracca's
  side (5.8 to 5.4), which lost the source's painted weave.
- **Not good:** the sheet has 167 texels to the metre on the wings, so a tape is four texels wide and no stitch is
  drawn; the camouflage's own blotches are the source's, coarse and blocky; a faint wedge shows at the fin's foot,
  where the fin's cloth meets the stern's.
- No material gained `surface "metal"`: the exhausts and the wires had it, the cowl, the legs and the wheel covers
  are paint. The skin sheet holds no bare metal (its small pieces, 1.2% of its texels, are the painted skid, posts
  and strut sockets). `interior` wears, on 208 of its 211 faces (0.92 m2, the cockpit's lining), a blackened sheet
  worn to grey at one patch: not flagged.
