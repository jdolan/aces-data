# sopwith-camel: where its polishing stands, 25 December 2026

**State.** Branch `polish-sopwith-camel`, worktree `~/Coding/polish-sopwith-camel`. On main: `2cbb5a46` (spruce struts,
frame and cockpit wood; mahogany airscrew; green covers, rubber tyres; Vickers on gunsteel; ribs at 30 degrees; no ghost
letters under liveries). Held for Jay: `b13dfe2d`, one commit on top: linen repainted from grey-green to PC10 olive brown,
no repair patches. It reads too pale (khaki tan) on the sunlit wing tops. Aircraft finishes the colour on `camel-halfway`.
Pictures: `~/Coding/aces-sources/pictures/sopwith-camel-{08c40344 (before),ea574907,2cbb5a46,b13dfe2d}/`.

**Rebuild.** One command: `scripts/aces/aircraft/sopwith-camel/rebuild.sh` (about 6 to 15 minutes; uses heavy.sh). In order
it runs nose.py, finishes.py, `acsurfaces.py build surfaces/sopwith-camel.py`, pc10.py (b13dfe2d only),
`acdetail.py build detail/sopwith-camel.py`, windscreen.py, engine.py, metals.py, finishes.py, and puts every `.mat` back
as it was (a build rewrites all 61 to recipe defaults). Never run the two builds bare, or restore the `.mat` from git after.
Not `aclivery.py`: the Camel is layered, acdetail paints its liveries. Rebuilt skins differ from the committed ones by
under a quarter of a level (JPEG), not exactly equal.
**pc10.py cannot darken a sheet that is already brown**: it repaints green texels only. To change BROWN, first take the
green clean sheets back: `git checkout 2cbb5a46 -- src/aces/aircraft/sopwith-camel/camel_{plan,side}.jpg`, then set BROWN
in pc10.py and the same colour as PC10 in finishes.py, liveries/sopwith-camel.py and the axle's SPLIT colour in
surfaces/sopwith-camel.py, then rebuild.sh. I would try (72, 62, 42), a fifth darker; it was never built to the end.

**Left to do, worst first.**
1. PC10's tone (above). Photographs: dark olive brown, #48402c to #5a4a3a in sun.
2. Undersides wear the upper colour; photographs show cream. Top and bottom share texels: needs the lower faces' UVs
   moved to texels of their own (a SPLIT in the surfaces recipe), then paint.
3. Side panel behind the cowl is painted; photographs show varnished red-brown ply with brass pins, back past the cockpit.
4. Thin dark cross and a block on the upper centre section (picture 07, about 1900-2300 x 720-1150): upright edge faces of
   the wings or elevators sampling those texels. Cure: give those faces texels outside the source's islands, or teach
   acdetail to skip upright faces; ask for the shared change.
5. See-through disc and box standing off the side panel (05 at 1870,1210); maroon sliver at the elevator hinge (06).
6. Top decking and cowl smeared: 11% of the area stretched, 243 texels/m on 2048 sheets.
7. Default wears one museum machine's F6314 and B; a plain default and that as a livery would be better (touches ai.lst).
8. Propeller hub 2 mm off its axis (acaxes.py); instruments and board untouched; 11 rods (thread, wood1_8c8c8c) grain across.

**Tried, and no good.** edges() on wings and elevators too: acsurfaces stops, "the source model's UVs are not the OBJ's"
(IoU 0.63). PATCHES = 0 and reclassing `/axle-assmbly/` as ribbed do not remove the cross (the reclass is still in the
recipe, harmless). Mahogany gain (2.5, 2.1, 1.9) at full ply contrast: orange stripes on the boss. Keeping `wood1` in the
detail recipe after finishes.py empties it: KeyError.

**Decisions that must survive.** Jay approved the aluminium nose, the softened streaks and the windscreen: keep the saved
`.mat` values (aluminium roughness 0.54, steelwork 0.38/4.37/2.07, clerget 1.49/2.43/2.75, camel_nose in the detail
recipe). Barker's black roundel on red is right. Liveries barker, brown, aero148 stay whole; UNDER in the liveries recipe
keeps the default's letters from ghosting. Struts are honey-orange spruce and the airscrew red-brown: photographs agree.

**Outside the repository.** `~/Coding/aces-sources/` holds the source model the surfaces recipe reads (its FILES; textures
`Liveries/camel_plan.png`, `Liveries/camel_side.png`, `Textures/*.rgb`). `~/Coding/aces-sources/tools/pictures/heavy.sh`
(optional). Photographs: `~/Coding/aces-sources/photos/sopwith-camel/` with sources.md (19 pictures, six machines).
finishes.py imports `scripts/aces/aircraft/aeg-g4/metals.py` (in the repository) and wears `woods/spruce`,
`materials/rubber`, `materials/gunsteel`. Python: `~/Coding/quetoo/src/tools/.venv/bin/python3 -I -B`.
