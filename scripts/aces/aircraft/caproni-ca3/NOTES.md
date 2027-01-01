# caproni-ca3: where its polishing stands, 25 December 2026

**State:** branch `polish-caproni-ca3` at 6e80bd6a, merged to main; worktree `~/Coding/polish-caproni-ca3`. The default is the
Dayton machine's finish (honey linen with plain ribs, varnished plywood nacelle lettered "Ca.3 11504", mahogany propellers,
bound struts), the livery `vigna` is Vigna di Valle's ivory, and two gunners stand at guns that turn with them.

**Rebuild:** from a clean checkout, `scripts/aces/aircraft/caproni-ca3/polish.sh` (python: quetoo/src/tools/.venv, `-I -B`).
It expects the OBJs as the conversion left them (commit 08c40344's, all wearing `aircraft/caproni-ca3/texture`): restore
those first (`git show 08c40344:<obj> > <obj>` for each OBJ, and delete `*-gun.obj`, `*-post.obj`), or it only repaints.
Order inside it: finishes.py (faces to materials, cockpit, boom smoothing, all textures and the livery), swatches.py
(engine, panel), acgunmetal.py caproni-ca3 gun, guns.py (gunners' guns, mountings, step), finishes.py --tidy.
After guns.py changes anything: `acarcs.py --write caproni-ca3`, then check_g_aces WITHOUT CK_FORK=no.
Do NOT run `acsurfaces.py build` / `acdetail.py build` on the polished files: they paint the old skin's blotches back and
expect `texture`, which is gone. Do NOT rerun `smooth()` on smoothed files (it runs only as faces leave the old sheet):
it never settles. `gun.jpg` must stay: acgunmetal.py reads it. aircraft.json's seats, mounts' tip/pivot/muzzle/hitBoxes are
by hand, from guns.py's printed figures.

**Left to do, worst first:**
1. A full rebuild from `convert.sh` has never been run (the recipe's header says what it needs, unproved): it may want
   `rewooded=True` or DROPS before acsurfaces passes.
2. Gunners seen at rest only. Swing both to the ends of their arcs (in game; the viewer can't) and look at the nose stand
   and the rear post on its ring (seat is 4 cm off the ring's centre).
3. The nose gunner's step (guns.py `step()`) was never seen in a picture; he also stands close behind the co-pilot.
6. Nacelle and boom corners are projected, not unrolled; boom noses' outline is coarse (normals smoothed only).
7. Engines darkish under the wing (swatches.py colours); radiators the shared flat black.
8. `vigna` and default both keep wheel covers; Dayton's wheels are bare spokes (needs geometry or a cut-out).
9. Instrument board: left as the model's pedestal between the pilots, on purpose (no wall exists ahead of them).

**Tried, and no good:** the serif serial from the shipped fonts: Stardos is a stencil, so its bridges are closed by
a max/min filter (paint.hull `k`), which works; a font of the Mac's (Times) cannot hang a recipe; darkening paint against glare (main then lowered the light: restored); shared rubber on tyres
(its relief read as lumps: own flat `tyre`); `lay_rods` on cockpit rims (parquet: `lay_flat`); the tripod turning on the
nose's rim (feet hang over the cockpit: now a narrow floor stand); smoothing on every pass; CK_FORK=no for check_g_aces
(four false failures); one chart for both nacelle sides (lettering mirrored: starboard has its own).

**Decisions that must survive:** Jay chose Dayton's finish as the default, 24 Dec; Vigna's is livery `vigna`. Red under the
PORT lower wing outboard, green starboard (both museums; the source model had them reversed, and the photo helper's note
says the reverse too: the photographs show port red). Rudders green at the hinge. engine/panel `.mat` values are Jay's
saved ones (2.5/1.0/3.0, 2.5/2.0/1.5): keep. Orchestrator: guns.py stays outside acweapon.py; the pedestal stays.

**Outside the repository:** the rebuild reads the source model, `~/Coding/aces-sources/dl-Caproni-Ca3/x/Caproni-Ca3/Models`
(the recipe's SOURCE; finishes.py `parts_at()` reads its parts' names through `acsurfaces.source_objects`, to tell wheels,
tanks and struts apart): without that folder polish.sh cannot split a fresh conversion. In the repository but not mine:
the font `target/aces/ui/fonts/StardosStencil-Bold.ttf`, and `scripts/aces/aircraft/handley-page-o400/{wartime,finishes}.py`
(imported). Reference only: photographs and sources.md in `~/Coding/aces-sources/photos/caproni-ca3/`; pictures in
`~/Coding/aces-sources/pictures/caproni-ca3-*/`. Nothing of worth is left in a scratch folder.

**29 December: baked afresh and thinned**, by rebuild.sh, which runs polish.sh first. The shipped occlusion was older
than the model: 6,500 greys changed. Then `tools/aircraftfu/convert/acthin.py caproni-ca3`: 159,144 triangles to 149,255 in all its parts,
in 188 seconds. Triangles are only taken out, those that each part hides itself; no corner is moved. The airframe had
55,037 and has 52,131, the wings 80,581 and 73,624, with the two tractors on them. Looked at in 1,245 pictures before and
after: 36 pixels of 861 million differ, none in a patch, no sky through the skin; from 58 places of the seat and the
bomb sight, no sky in 5,508 pictures. The first try left slivers of sky under the engines' pipes from the seat, so the
wings and the tail are looked at from the pilot's eye too. Not seen in the game.

**30 December: thinned anew, with a look from beside.** Before anything goes, `acthin.py` now also looks from 0.5 to 4 m
off at what it did not see from far off, as a wing, a hull or a neighbour can hide from afar what shows from close by.
It gives back 865 triangles: 159,144 to 150,120, where the thinning before left 149,255. Thinned from the OBJs of
247425d4. Looked at old against new from 5,441 places round all that went, 0.5 to 4 m off: 25 pixels of 4,621 million
differ in all the 6,686 pictures, 1 in patches, 1 pixel of sky through the skin; from the seat, no pixels of sky in
5,508 pictures. The figures above are the thinning before this one. Not seen in the game.

**1 January 2027: relief and gloss**, by `relief.py`, which runs last in rebuild.sh, in bands as the Gotha's, 4.6 GB
at the most, 40 seconds. Ribs on the wings and tail where paint.py draws them (0.38 m and 0.30 m), at the fighters'
measure: at the Gotha's 1.4 the pale linen read as slats from above and behind. The cloth takes no shade for its
tapes and hollows, as paint.py has the ribs' lines, darker through the dope. Open hinges on the four ailerons and the
elevator; rudders taut in a hem; booms with a frame each 0.55 m, faint; the nacelle flat between its four joints,
which now cross its underside too, varnished in the default and a satin paint in `vigna`. No tacks on the nacelle
(Dayton has them: two texels each, too steep under varnish). `hull` and `wings` go from roughness 1.5 to 1, both
liveries; specularity 3.25 stays. The normal maps are PNGs now, one for both liveries: `vigna` keeps a specular map of
its own for the hull alone, and `wings-vigna_norm`, `wings-vigna_spec` and `hull-vigna_norm` are gone (paint.py
writes them again on a rebuild, and relief.py takes them away). Not done: the engines' sheet, a few flat swatches
with no relief (79.6% bare metal by area, not flagged); the radiators, which wear the shared flat black; the rudders'
clouding in the paint, which reads as blotches on the white.

**1 January 2027: the engines' bare metal has a material of its own** (`metal.py`, last in rebuild.sh; half a second).
`engine-metal` takes the faces painted from the sheet's four metal swatches (cast crankcase, steel, copper pipes,
aluminium covers): 65,987 of the three engines' 75,934 faces (86.9 %), 11.0 of 14.6 m2 (75.7 %). The enamelled
cylinders, the black iron and the rubber stay `engine`. No corner, UV or normal moves: only the `usemtl` a face stands
under. `engine-metal.mat` is engine.mat's lines and `surface "metal"`, and names the same three pictures. In the
metal swatches the specularmap now holds the fleet's values for each metal (acmetal.py: aluminium 192, cast 150,
steel 164, copper 231/151/110 of 255, gloss 160 to 190); the other swatches are untouched. A face lies wholly in one
swatch, so the sorting is by what each face is painted as. Two welded pieces of each engine join metal to black iron
at shared corners (a 354-face fitting of crankcase, steel and iron, 0.05 m2; on the pusher the crankcase with 64
faces of iron): each face went by its own swatch. The `-lod` models keep `engine`. Pictures:
`~/Coding/aces-sources/pictures/split-metal/caproni-ca3/`.
A rebuild at this date does not give back what is committed, with or without metal.py: swatches.py and finishes.py
write the specular maps by the formula from before 31 December, tank.mat loses its flag, the `-lod` models are thinned
and the texture coordinates are numbered anew (the faces themselves come out the same). metal.py's part is the same
after a rebuild.
