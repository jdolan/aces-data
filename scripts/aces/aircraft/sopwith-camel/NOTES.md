# sopwith-camel: where its polishing stands, 25 December 2026

**State.** Branch `polish-sopwith-camel`, worktree `~/Coding/polish-sopwith-camel`. On main: `2cbb5a46` (spruce struts,
frame and cockpit wood; mahogany airscrew; green covers, rubber tyres; Vickers on gunsteel; ribs at 30 degrees; no ghost
letters under liveries). Then, from `camel-halfway`, the linen repainted to PC10 at
(79.5, 80, 64.5), halfway between the source's grey-green and the photographs' olive brown, and no repair patches.
**Jay chose it over both, 25 Dec: keep it.** The full brown, `b13dfe2d`, is dropped.
The last pass (25 Dec): cream undersides with rib tapes and the roundels under the lower wing alone, on a sheet of their
own (`underside`); the wings' edge faces on the covers' olive linen, which took the dark cross off the centre section; the
forward fuselage in varnished ply with brass pins; no mud from the wheels (`WHEELS = []`). Then the
belly, a stark white that the weathering made blotchy, in the undersides' cream (belly.py), its oil and
grime softened by a detail region over its island (`placed=0.3, grime=0.25`).
**26 Dec: the forward fuselage is the linen's PC10 again, on every livery (Jay).** Hendon's F6314, which the default
wears, has its plywood painted over. ply.py, which painted the varnish, is belly.py and paints the belly alone.
Pictures: `~/Coding/aces-sources/pictures/sopwith-camel-{08c40344 (before),ea574907,2cbb5a46,b13dfe2d,<last pass>}/`.

**Rebuild.** One command: `scripts/aces/aircraft/sopwith-camel/rebuild.sh` (about 6 to 15 minutes; uses heavy.sh). In order
it runs nose.py, finishes.py, `acsurfaces.py build surfaces/sopwith-camel.py`, pc10.py, belly.py,
`acdetail.py build detail/sopwith-camel.py`, windscreen.py, engine.py, metals.py, finishes.py, and puts
every `.mat` back as it was (a build rewrites all of them to recipe defaults). Never run the two builds bare, or restore
the `.mat` from git after. Not `aclivery.py`: the Camel is layered, acdetail paints its liveries. Rebuilt skins differ
from the committed ones by under a quarter of a level (JPEG), not exactly equal.
acsurfaces remakes both clean sheets from the upscale on every build, so pc10.py and belly.py always paint fresh
ones. To change the linen's colour, set BROWN in pc10.py and the same colour as PC10 in finishes.py,
liveries/sopwith-camel.py and the axle's SPLIT colour in surfaces/sopwith-camel.py, then rebuild.sh.
**The fuselage's OBJ has 63 blocks of faces; the engine loads no model of over 64** (MAX_MESH_FACES, "faces exceeds the
maximum"). Each script's move appends a block; finishes.py's `gather()` puts each material back in one, and must run
after every other script that moves faces.
The plan sheet's recipe says `rewooded`: finishes.py takes the undersides and edges off it, so the OBJs use it for less
than the source does, and acsurfaces's check would otherwise stop.

**Left to do, worst first.**
5. See-through disc and box standing off the side panel (05 at 1250,820); maroon sliver at the elevator hinge (06).
6. Top decking and cowl smeared: 11% of the area stretched, 243 texels/m on 2048 sheets.
7. Default wears one museum machine's F6314 and B; a plain default and that as a livery would be better (touches ai.lst).
8. Propeller hub 2 mm off its axis (acaxes.py); instruments and board untouched; 11 rods (thread, wood1_8c8c8c) grain across.
9. The wings' leading edges show a thin strip a shade lighter than the weathered tops: the edge faces wear the covers'
   plain olive (`disc`), which acdetail does not weather.
10. The forward fuselage and the hump's top behind the cowl are varnished ply on D1851 and B6291; here they are
    PC10, as F6314 has them. A livery of a varnished machine would paint the ply for itself: the painter is ply.py
    as it was before 26 December, in git.
11. A thin pale rim along the belly's edges, where its island meets the sides'.

**Tried, and no good.** Giving the edge faces the tops' UVs, on wings and elevators: acsurfaces stops, "the source
model's UVs are not the OBJ's" (IoU 0.63); moving them to another material instead, with `rewooded`, works. PATCHES = 0
and reclassing `/axle-assmbly/` as ribbed do not remove the cross (the reclass is still in the recipe, harmless). Mahogany
gain (2.5, 2.1, 1.9) at full ply contrast: orange stripes on the boss. Keeping `wood1` in the detail recipe after
finishes.py empties it: KeyError. Undersides at the B.E.12's cream (190, 177, 145): khaki in the wing's shade.

**Decisions that must survive.** Jay approved the aluminium nose, the softened streaks and the windscreen: keep the saved
`.mat` values (aluminium roughness 0.54, steelwork 0.38/4.37/2.07, clerget 1.49/2.43/2.75, camel_nose in the detail
recipe). Barker's black roundel on red is right, and so is his black forward fuselage. Liveries barker,
brown, aero148 stay whole; UNDER in the liveries recipe keeps the default's markings from ghosting (`markings_out()`:
the wear is laid from a fuselage with no letters, serial panels or stencils). Struts are honey-orange
spruce and the airscrew red-brown: photographs agree. Roundels under the lower wing only, none under the upper (Hendon's
F6314, NASM's B6291).

**Outside the repository.** `~/Coding/aces-sources/` holds the source model the surfaces recipe reads (its FILES; textures
`Liveries/camel_plan.png`, `Liveries/camel_side.png`, `Textures/*.rgb`). Photographs: `~/Coding/aces-sources/photos/sopwith-camel/` with sources.md (19 pictures, six machines).
finishes.py and belly.py import `scripts/aces/acpainters.py` (in the repository); finishes.py wears
`woods/spruce`, `materials/rubber`, `materials/gunsteel`. Python: `~/Coding/quetoo/src/tools/.venv/bin/python3 -I -B`.
