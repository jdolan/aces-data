# caudron-g3 and caudron-g4: where its polishing stands, 25 December 2026

**State:** polish-caudron, last pass on top of d4c9c591. Both are cream linen biplanes
with spruce struts, steel wires, spoked wheels, sharp cockades, 4096 skins; the G.3 has a pale aluminium cowl, the G.4 cream ones.

**Rebuild,** from the worktree's root (the OBJs on main already hold the polish; a from-scratch build starts from the
converted ones):
    git checkout 8da7e535^ -- target/aces/models/aircraft/caudron-g3/*.obj target/aces/models/aircraft/caudron-g4/*.obj
    scripts/aces/aircraft/caudron-g3/rebuild.sh caudron-g3
    scripts/aces/aircraft/caudron-g3/rebuild.sh caudron-g4
    python -I -B scripts/aces/aircraft/caudron-g3/checkuv.py caudron-g3   ("wrong 0, past the end 0"; caudron-g4: "wrong 32", see below)
rebuild.sh runs struts, finishes, bulkhead, acsurfaces build, acdetail classes, cream, markings, acdetail build, and
cover last; for the G.4 also acweapon and finishes again before cover (the observer's Lewis and its post, which
acweapon writes afresh) and acocclusion after it. Run so, both come out as they are committed, file for file.
Do NOT run bulkhead.py or the wheel part of finishes.py on OBJs that already have them expecting a change: each acts
only on faces still on the skin, so a changed constant (SPOKES, NOSE, the board) needs the checkout above first.
cream.py and markings.py must run once, between the two builds; twice tints twice. The skins' size follows
src/aces/aircraft/<name>/texture.jpg (4096): shrink that and everything comes out 2048.

**The nacelle's join** (27 Dec). The G.3's nose wore a saw's teeth of pale linen: finishes.py chose the faces ahead of
NOSE by their middles, which took one triangle of each quad of the ring at x 2.12 to 2.35, and the plain linen was
cream.py's cream beside a skin that acdetail had weathered darker. Now a face is ahead of NOSE (2.05) whose rearmost
corner is, so the join runs along the ring's rear edge, and cover.py cuts the plain linen from the built skin beside
it: a tile of half a metre with the skin's weave, normal map, specular map and finish, levelled to the skin's middle
colour there. A plain colour alone still read as another cloth. The G.4's crew nacelle has a station of its own, 3.05,
behind the ring at 3.11 where its nose cap begins: the cap's skin was pale and crumpled at the foot of the front
hoop, in faces that were not stretched enough to be taken one by one. Its engine nacelles reach as far forward, but
they are other parts of the source (`trous`, `caches2`), in the wings' OBJs, and are not taken: those OBJs come out
of the rebuild as they were. Behind the station the G.4's plain linen is still the stretched faces alone, scattered
along the nacelle, in one tile for them all. Seen in offline renders
only, not in the game.

**The engine** (27 Dec). Jay's ceiling is 250,000 triangles an aircraft, and the rotary, one model in the G.3's hub
and both of the G.4's, was 181,800 of the G.3's 246,220 and twice that of the G.4's 436,578. `acthin.py` takes what
nobody sees of it (158,800 left) and `acdecimate.py` collapses the rest within 2 mm, which Jay picked from pictures
of 0.5, 1 and 2 mm: 81,500 each, the G.3 145,944. At 2 mm the cooling fins waver only with one cylinder filling the
screen. rebuild.sh ends with both. To pick another strength, bring the hubs back from 0c9ad1e8, change `WITHIN` in
acdecimate.py and run the two again. Seen in offline renders only.

**The boss** (27 Dec). Jay saw through both Caudrons' hubs: finishes.py had dropped the wood of the source's block
about the hub, so each plate was a sheet seen from outside alone, the blades ended in open shanks 95 mm from the
shaft, and nothing lay between. `boss.py` puts a closed wooden drum there, in the hub's OBJ: 214 mm across, which
takes the shanks' ends and stands 5 mm proud of the 204 mm plates, each end 1 mm inside its plate's plane, in the
blades' laminate. rebuild.sh runs it after the bake and before the two engine steps; the three hubs were made again
so (bring them back from 0c9ad1e8 first, as above): 81,731 the G.3's, 81,866 and 81,864 the G.4's.

**The G.4's airframe** (27 Dec) is thinned too, every OBJ by `acthin.py` alone: 72,972 triangles to 65,123, the G.4
228,853. Against a bright sky from six sides it covers what it covered, but for a pixel here and there on a wire.
rebuild.sh thins the G.4 whole. The G.3, at 146,151, keeps its airframe as it was converted. checkuv.py then counts
32 faces wrong on the G.4, the tail's steel fittings whose corners acthin joined: plain steel, 19 mm off at most.

**Left to do** (last pass, 25 Dec, fixed: the spokes are dull dark steel with a rim band, the rudders' stucco is gone, the nose's
normals are smoothed with the cowl's):
1. A little faceting remains at the top of the G.3's nose by the windscreen (view 05): the `fuselage` triangles there stay
   on the skin; widen NOSE (finishes.py) or run smooth() over them too.
2. From far off the spokes now read as a grey web; judge them in the game before touching SPOKES/SPOKE.
3. The blind second look, a second rebuild to prove the first, and a look in the game were never done.
4. G.4: only one machine photographed (C1720); the pilot's legs lie in the gunner's cockpit (the pose; hidden in game).

**Tried, and no good:** repaint.py for the nacelle's brown bands (they are acdetail's rotary oil: oil=0.5 cured it);
relief on the cowl sheet (flecks: it must be flat); aircraft/common/steel on small parts (speckles like granite: gunsteel);
ribbed relief at a quarter (the rudders' red still read as stucco: now a tenth); moving only the stretched nose faces to plain linen (patchwork: move the ring, NOSE); filling the painted-out script
from the nearest texel any way (smears across the stripes: fill along the stripe); acgunmetal.py on the G.4's Lewis
(it wore another aircraft's material: BORROWED in finishes.py); seeding only the shipped texture.jpg for 4096.

**Decisions that must survive:** Jay: honey laminated propellers straight through a small dark steel plate, no eye-shaped
block (his photograph of C1720). The hub is not seen through: a round boss fills it (Jay, 27 Dec). Photographs: bare spoked wheels (all four machines); no "Avions Caudron" script;
G.3 cowl metal (Hendon 3066), G.4 cowls cream (C1720), kept by the Orchestrator; linen cream by cream.py's
(1.04, 1.0, 0.84); fins and rudders ribs at 0.33 (Hendon); RIB_LIMIT 30; PATCHES 0; GRIME 0.5, oil 0.5; G.3 eye 0.86 0 0.86.

**Outside the repository:** ~/Coding/aces-sources/caudron-g3/dl/x/Caudron-G3/Models and
~/Coding/aces-sources/caudron-g4/dl/x/Caudron-G4/Models (the source models, SOURCE in the recipes);
~/Coding/aces-sources/caudron-g3-up/texture.png and caudron-g4-up/texture.png (the 4096 skins, made by
tools/aircraftfu/convert/upscale.py --size 4096 SOURCE/texture.png OUT remacri-4x); photographs in ~/Coding/aces-sources/photos/caudron-g3 and caudron-g4 (read only by people).

# Handover: caudron

**29 December: the G.3 is baked afresh and thinned**, by rebuild.sh. 6,466 of its 39,464 greys changed. Then
`tools/aircraftfu/convert/acthin.py caudron-g3`: 146,151 triangles to 141,753 in all its parts, in 40 seconds; its rotary was thinned and
collapsed on 27 December and is left as it was. Triangles are only taken out, those that each part hides itself; no
corner is moved. Looked at in 765 pictures before and after: 14 pixels of 529 million differ, 2 of them sky through the
skin; from 49 places of the seat, no sky in 4,050 pictures. Not seen in the game.

**30 December: thinned anew, with a look from beside.** Before anything goes, `acthin.py` now also looks from 0.5 to 4 m
off at what it did not see from far off, as a wing, a hull or a neighbour can hide from afar what shows from close by.
It gives back 254 triangles: 146,151 to 142,007, where the thinning before left 141,753. Thinned from the OBJs of
247425d4. Looked at old against new from 4,380 places round all that went, 0.5 to 4 m off: 14 pixels of 3,556 million
differ in all the 5,145 pictures, 9 in patches, 2 pixels of sky through the skin; from the seat, no pixels of sky in
4,050 pictures. The figures above are the thinning before this one. Not seen in the game.

- **30 December: what the Caudron G.4's thinning should not have lost is back.** `acthin.py` now also looks from 0.5 to
  4 m off, as a wing or a hull can hide from afar what shows from close by. 821 triangles that it sees are back, each
  whole, by `aces-sources/tools/thin/putback.py`: 228,853 to 229,674. Nothing else is changed, and the cracks that were
  closed stay closed. Against the models before any thinning, 15 pixels of new sky through the skin in 6,679 pictures;
  from the seat, 2 pixels of sky, none in patches. The figures above are from before this. Not seen in the game.

**1 January 2027: the relief, both aircraft** (`relief.py`, last in rebuild.sh before accommon; its head says what it
draws and why). What it settles:

- The ribs are where the model's trailing edge has its points, not each 0.3 m: the stations are measured on the model
  and written in `AIRCRAFT`. The old ridges met none of the scallops.
- Both warp, wings and tail (Hendon's 3066, Le Bourget's C1720): no hinge is drawn where the model's ailerons and
  elevator begin. The rudders' hinges are real and open.
- Underneath, the ribs are battens below the cloth, whole behind the rear spar (0.45 of the chord), and the two spars
  cross them; the colour is a little darker on them, by one number, so the linen's hue stays.
- Fins and rudders keep their ribs 0.33 m apart, at a third of the wings' measure: the G.4's read as corrugated.
- The G.3's `cowl` is bare aluminium and flagged `surface "metal"`; the G.4's is cream paint, unflagged, satin.
- `bulkhead.mat` is rewood.alias's, as bulkhead.py would write it today: the shared pine with its specular map. The
  G.3's own `bulkhead_spec.png` is left where it is; nothing of these two names it now.
- The skins are worked in bands of rows (4.1 GB at the most, 22 seconds an aircraft).
- `texture.mat` is `roughness 1`, specularity 3.25 as it was. cover.mat is as it was; its specular map takes the
  skin's dope (gloss 20 to 28).

Not tried: relief on the `cowl` sheets (the note above stands: their texels are a tile, it must be flat), so the G.3's
nose panels have no door and no fasteners, and the G.4's cowls no rivets.
