# Builds the aces maps, and their ground textures and charts, from their sources, a heightmap, a terrain map and a
# map of hand-placed entities, through quetoo's map tools. Run it in this directory:
#
#   make            writes the maps and their charts into $(GAME)/maps, and their ground textures into $(GAME)/textures
#   make bsp        compiles the maps with quemap into the user directory, where the game finds them first
#   make xcf        makes cappy's images again from cappy.xcf, with terrainfu xcf, which needs GIMP 3, newer or not
#   make pack       packs cappy's images into cappy.xcf again, with terrainfu pack, which needs GIMP 3
#   make heightmap  makes cappy-heightmap.png again with terrainfu heights
#   make terrain    makes cappy-terrain.png again with terrainfu map, from the heightmap
#   make roads      lays the roads and villages that balance the two sides onto cappy-terrain.png, with terrainfu roads
#
# cappy.xcf is the map's one source, painted in GIMP: its layers are the woods, the roads, the city, the rivers, the
# front and the heightmap, as verdun.xcf's are. The images the rules read are its exports, cached: `make` makes them
# again from it, with GIMP, only when it is newer than they are, and they are committed beside it, so that the map
# builds without GIMP. Commit them with it. A checkout can leave cappy.xcf the newer by a moment: without GIMP, `touch
# cappy-*.png` keeps the committed images. Its city is empty. `make heightmap`, `terrain` and `roads` make the images
# anew instead, which `make pack` packs into cappy.xcf again; it was first packed from them.
#
# The tools are in the quetoo repository beside this one. They need Python 3, Pillow and numpy; `make
# install-tools` in quetoo/src/tools makes a virtual environment with them, which is used if it is there.

TOOLS ?= ../../../../quetoo/src/tools
PYTHON ?= $(if $(wildcard $(TOOLS)/.venv/bin/python3),$(TOOLS)/.venv/bin/python3,python3)
GAME ?= ../../../target/aces
QUEMAP ?= quemap

# a ground texture is a material: four layers of its size, uncompressed, about 340 MB at 4096
GROUND_PIXELS ?= 4096

# the chart is an image of the whole terrain, 16224 m across
CHART_PIXELS ?= 4096

# terrainfu is a package in the tools directory, which PYTHONPATH puts first so that it finds mapfile there too
TERRAINFU = PYTHONPATH=$(TOOLS) $(PYTHON) -m terrainfu
SCENERYFU = $(PYTHON) $(TOOLS)/sceneryfu.py
STANDINFU = $(PYTHON) $(TOOLS)/standinfu.py
DEPENDS = Makefile $(TOOLS)/mapfile.py $(TOOLS)/terrainfu/brushes.py $(TOOLS)/terrainfu/water.py $(TOOLS)/sceneryfu.py \
	$(TOOLS)/standinfu.py
GROUND_DEPENDS = Makefile $(TOOLS)/terrainfu/ground.py $(TOOLS)/terrainfu/front.py $(TOOLS)/terrainfu/sites.py

# each map is a pipeline, which must stop at its first failure
SHELL = /bin/bash

MAPS = cappy

.PHONY: all bsp xcf pack heightmap terrain roads
all: $(MAPS:%=$(GAME)/maps/%.map) $(MAPS:%=$(GAME)/maps/%-terrain.png) $(MAPS:%=$(GAME)/maps/%-grass.png) $(MAPS:%=$(GAME)/maps/%-chart.jpg) $(MAPS:%=$(GAME)/textures/aces/%-ground-summer.jpg) \
	$(MAPS:%=$(GAME)/textures/aces/%-ground-summer_norm.jpg) $(MAPS:%=$(GAME)/textures/aces/%-ground-summer_spec.jpg)

bsp: all
	for map in $(MAPS); do $(QUEMAP) -g aces -p $(abspath $(GAME)/..) -bsp maps/$$map.map || exit 1; done

# cappy: rolling chalk farmland on the Somme, 16 km across, from 0 to 800 m, inside a box of sky 6 km
# high, where a unit is a metre. It is named for the village whose field Richthofen's JG I flew from
# in 1918.
#
# The terrain fills the box inside its walls, which stop short of +/- 8192 by more than quemap pads the
# root volume with, so that it still halves evenly into blocks. Each of its 88 cells across, 184 m, is a quadtree,
# as Verdun's are: its leaves halve until the ground is within 4 m of the heightmap, down to 23 m, and to 12 m within
# 6 m of a river's painted edge, where the shore is drawn (terrainfu brushes --tolerance). Each leaf is two brushes of
# eight sides, five faces and three axial bevels.
#
# There is no near fog: the land fades into the sky behind it with its distance from the eye from 4096 m,
# fog_horizon, until it is lost in it at 8192 m. So an aircraft or an aerodrome within 4 km stays clear, and the
# land beyond melts away. The trees dissolve where cg_vegetationDistance stops drawing them, 1024 m away by default,
# and the buildings' models where cg_buildingDistance does, at 512 m, beyond which each building's stand-in, which
# the BSP draws at any distance, shows it. From the
# middle of the map the nearest wall, 8112 m off, is lost in the haze at any height, so the square of
# the land does not show; and the two sides' ranks, 13 km apart, begin lost to each other, and come out
# of the haze as they close, clear within 4 km of each other. Toward the walls the land also fades into
# the sky over its last 900 m, fog_edge, rather than end, which hides the wall 1.6 km behind the ranks,
# where the haze has not begun. The fade gathers along the line of sight, so the edge melts away from
# anywhere; and the band stops short of the aerodromes, the nearer of whose ends is 900 m from a wall,
# so that they stay clear. Where the two meet, the stronger shows.
#
# The rivers run down the floors of the heightmap's ravines, from the foot of each head to the edge, and
# the south ravine's into the hollow 174 m deep where it meets the west one. The long ravine's two halves
# drain to opposite edges, and their rivers rise 146 m apart, either side of the divide between them: one
# body of water could not fall both ways from it. The south ravine's rises just below the road across its
# head. They are carved into the terrain where the terrain map's blue is, and filled with water.
# terrainfu brushes plans each one relative to the ground it runs on, its water a little below its banks,
# falling down its course and never rising; the heightmap stays the land's shape. It splits the cells that
# the water touches, and a cell more about them, into four by four, 46 m across, and moves the vertices
# nearest each river onto its middle, so that it runs along their edges. The ground at the vertices in the
# river, and the water at those on its banks, are set so that the shore falls on the river's edge as the
# ground texture paints it: a median 0.8 m from it, and within 3 m of it nine times in ten. Where a narrow
# river runs between two rows of vertices, or two meet, the water still reaches a vertex beside it. The
# water is one surface through a height at each vertex, sloping with the river and tilting a little toward
# its banks, so aces/water is Quake 2's water2 without its reflection: each sloped triangle of it is a
# plane of its own, far more than the 64 that MAX_BSP_REFLECTIONS holds.
#
# The ground is one texture over the whole terrain, painted from the heightmap and the terrain map:
# fields, woods, roads and rivers, with its normal map and specular map beside it. Its material lays the
# grain of grass over it, every 15 m.
#
# No man's land runs north to south through the middle, between the teams' places and over 5 km from each:
# cratered, trench-cut ground, 300 to 600 m across between the trenches. It is painted in cappy.xcf, its layer front,
# brown where the ground is shelled, and its mask, cappy-front.png, fades out beyond that as the shelling thins.
# scripts/aces/cappy_front.sh paints the mask into everything it touches: the shipped
# terrain map, with the front's woods cleared so that no tree is planted there; the grass mask; the ground
# texture in each season; and the chart. The rules here for summer's ground and for the chart take the mask
# too, so that a make paints the front as the script does.
#
# cappy-entities.map holds a misc_vegetation for each of twenty tree models, of six species, which the
# client game scatters as the level loads, from the terrain map beside the map: 180,000 trees at a
# cg_vegetationDensity of 1, the menu's Trees: Low, and as many again at each step up, to 540,000 at its
# default, High. They stand in the terrain map's thirty woods, a few hundred metres across, and about a
# third of them alone in the fields. So many trees, and their shadows, hide the ground texture's 4 m
# texels from low down, as no finer ground texture did. They keep clear of the spawn points, and of the
# buildings. The spawn points face a wood 600 m away, so that the size of the trees, and their shadows,
# can be judged at once.
#
# Grass grows in the fields, in tufts a pilot judges height by in a landing. cappy-entities.map holds one
# misc_grass, which the client game builds around the camera as it moves, from cappy-grass.png, a mask
# of the fields that terrainfu mask makes from the terrain map, and tinted by the ground texture beneath each
# clump (colormap). Its models are grassfu's, from Nobiax's Grass
# Pack #01, in target/aces/models/mapobjects/grass.
#
# Buildings line the roads: houses, and a church or a mill, in the terrain map's eight villages, and farms
# and barns thinly between them. A barn or a shed stands behind a quarter of the villages' houses, across
# a yard, and the brick sheds are drawn half as often as sceneryfu would draw them, so that sheds are one
# building in twenty, not one in seven, and the plank barn one in eight. Each stands in its stand-in, a brush of its
# shape fitted inside its mesh and coloured as its walls and roof are, which aircraft strike and the BSP draws at any
# distance, so that the villages stand on beyond the distance the client game draws the models to: standinfu, the
# pipeline's last pass, stands them in place of sceneryfu's hulls of clip, but for the mill, which keeps one. Their
# colours are the atlas buildings-standin.png, which it writes. None stands within 60 m of a gun site. The pass runs
# once the buildings' manifest is there.
#
# The two sides are as well found as each other: each has four villages, and some 34 km of road (35 west of the
# front, 33 east of it), where the terrain map gave the east four villages and 31 km and the west two and 11 km.
# The west's were laid after, by `make roads`: a road along the Entente's rear from Chuignes south, by a new
# village (Proyart) and down the south ravine's floor beside its river to Suzanne; one west from Proyart past
# Bertangles and off the map; and one east from it, by another village (Morcourt), up toward the line. A spur runs
# south from Dompierre toward the Central Powers' middle balloon. The front is where it was, through the middle,
# 7.0 km from Bertangles and 6.8 km from Cappy.
#
# Every battery and anti-aircraft gun the scenarios stand on cappy stands at a gun site beside a road:
# cappy-sites.txt, twenty of them, ten to a team, which scripts/aces/gun_sites.py finds, and at which
# scripts/aces/cappy_guns.py stands every scenario's guns, each scenario its own of them, its own targets and its
# own names. A pilot finds the guns by the roads, and by what the ground shows of them, which terrainfu paints in
# every season: a clearing of trampled earth about the pieces, the track worn to it from the road, the spoil of
# their pits and the blast before their muzzles. Its grass is trodden out (terrainfu mask --sites), and its trees
# cleared from the shipped terrain map (terrainfu front --sites, in cappy_front.sh). The sites are the same in
# every scenario, so a scenario that stands no gun at one leaves it empty, as abandoned positions were.
#
# Four hangars stand at the back of each aerodrome, which the roads' pass never draws: sceneryfu finds the
# back of a field behind its ground spawn points, and arcs them there, 180 m about a point on the field's
# middle line, over 140 degrees, their doors toward that point. The arc is as far forward as keeps them 8 m
# apart and 15 m from the spawn points and from the strip the aircraft taxi out along, so the two in the middle
# stand across the back of the field, and the two at the ends beside it, on the levelled ground to within
# 0.8 m. A fifth would stand at the arc's middle, up the slope behind the field's back. For this the pass
# merges cappy-entities.map itself, to find the aerodromes, rather than the last pass in the pipeline.
#
# A windsock stands at each aerodrome, a misc_windsock, which the client game draws and the wind at it turns
# and fills. The last pass stands it, after the hangars: sceneryfu finds each field's take-off run from its
# ground spawn points, and stands the windsock 12 m beyond the field's edge on the left of it, 200 m down the
# field from them, where a pilot waiting to take off sees it ahead of the left wing, 130 m from the nearest
# hangar, on the levelled ground at the field's level: Bertangles' on its north edge, Cappy's on its south.
#
# cappy-entities.map holds the entities placed by hand: the spawn points, the sun, and the trees'
# misc_vegetations. Each side's team spawns in the air at its own end, 13 km apart, in two ranks of four
# at 1400 m, above the highest ground: the Entente's, team 1, in the west, facing east, and the Central
# Powers', team 2, in the east, facing west. Each also starts eight on the ground, lined up 35 m apart at
# the far end of its aerodrome, a func_aerodrome_team1 or _team2 over its levelled field, facing down its 737 m: the
# Entente at Bertangles, the Central Powers at Cappy. Trees and buildings keep 600 m from each field, but
# for the hangars at its back.
CAPPY_SIZE = 16224 16224
CAPPY_Z = 0 800
CAPPY_CELL = 184
CAPPY_TERRAIN = --size $(CAPPY_SIZE) --cell $(CAPPY_CELL) --tolerance 4 --finest 23 --shore 12 --shore-width 6 \
	--z-range $(CAPPY_Z) --base -64 --sky-box 6000 \
	--texture aces/cappy-ground --texture-span $(GROUND_PIXELS) $(GROUND_PIXELS) \
	--water cappy-terrain.png --water-texture aces/water
# the terrain is centered on the origin, from -8112 to 8112, which is what terrainfu brushes' grid lines come to for a
# size of 16224; the chart covers exactly that, and chart_bounds tells the client game where it lies: min x, min y, max x, max y
CAPPY_CHART_BOUNDS = -8112 -8112 8112 8112
# _tb_def points TrenchBroom at aces' own entity definitions, ../scripts/Aces.fgd beside the maps, rather than at
# the Quetoo game config's Quetoo.fgd; TrenchBroom resolves a relative path from the map's own directory
CAPPY_KEYS = --key _tb_textures "textures/aces;textures/common;textures/quake2" --key _tb_def "external:../scripts/Aces.fgd" \
	--key message "Cappy" \
	--key games aces --key sky miramar --key ambient 0.05 --key fog_edge 900 --key fog_horizon "4096 8192" \
	--key trace_epsilon 0.01 --key voxels 0 --key chart_bounds "$(CAPPY_CHART_BOUNDS)"
# Running water and frogs along the rivers, which sceneryfu stands as misc_sounds, at the terrain map's blue, from the
# water's surface; a comma stands for a space in a value. The water is heard from about 450 m, and fades with the pilot's
# height above the ground to nothing at 100 m. The frogs are heard from the banks at dusk and through the night, in
# spring and summer, from squares of their own, shifted half a square from the water's.
CAPPY_RIVER_SOUNDS = --terrain cappy-terrain.png \
	--river-sound "sound=ambient/water_2 volume=0.9 radius=450 ceiling=100 snow=0.6 spacing=300 lift=1" \
	--river-sound "sound=ambient/frogs_1 volume=0.7 radius=300 ceiling=60 sun=-90,8 fade=8 seasons=spring,summer:.7,autumn:.1 rain=0.7 snow=0 spacing=450 shift=0.5 lift=1"
BUILDINGS = $(wildcard $(GAME)/models/mapobjects/buildings/buildings.json)
CAPPY_BUILDINGS = $(if $(BUILDINGS),| $(SCENERYFU) --include cappy-entities.map --buildings $(BUILDINGS) \
	--terrain cappy-terrain.png --city cappy-city.png --max-slope 15 --margin 50 --keep-out 3600 -300 80 --keep-out -6821.5 3318.5 600 \
	--keep-out 6637.1 1290.5 600 $(CAPPY_SITES_KEEP_OUT) --yard-density 0.25 --weight shed 0.5 1 --aerodrome-buildings 4 \
	--seed 6)
# the buildings keep 60 m from each gun site's middle, clear of its clearing
CAPPY_SITES_KEEP_OUT = $(shell awk '{ sub(/\#.*/, "") } NF == 4 { printf "--keep-out %s %s 60 ", $$1, $$2 }' cappy-sites.txt)
# the buildings' stand-ins, last, after the passes that find the ground, which would take a stand-in for ground; every
# map's are coloured from the one atlas, which this writes
STANDIN_ATLAS = $(if $(BUILDINGS),$(GAME)/textures/aces/buildings-standin.png)
CAPPY_STANDINS = $(if $(BUILDINGS),| $(STANDINFU) --buildings $(BUILDINGS) --atlas $(STANDIN_ATLAS))

$(GAME)/maps/cappy.map: cappy-heightmap.png cappy-terrain.png cappy-city.png cappy-entities.map cappy-sites.txt $(BUILDINGS) \
		$(DEPENDS)
	set -o pipefail; \
	$(TERRAINFU) brushes $< $(CAPPY_TERRAIN) $(CAPPY_KEYS) \
	$(CAPPY_BUILDINGS) \
	| $(SCENERYFU) $(if $(BUILDINGS),,--include cappy-entities.map) --aerodrome-windsocks $(CAPPY_RIVER_SOUNDS) \
	$(CAPPY_STANDINS) -o $@

ifneq ($(BUILDINGS),)
all: $(STANDIN_ATLAS)
$(STANDIN_ATLAS): $(GAME)/maps/cappy.map ;
endif

# the client game scatters the trees from the terrain map, which ships beside the map
$(GAME)/maps/%-terrain.png: %-terrain.png
	cp $< $@

# the client game draws the map from this chart: the whole terrain, north up, as a hand-drawn trench map of paper, relief,
# contours, woods, rivers, roads, buildings and a kilometre grid, which terrainfu chart paints from the heightmap, the
# terrain map and the buildings the generated map stands; and the front, by its mask, as the trench maps of the war drew
# it: both teams' trenches and wire, in the same ink, over shelled ground, and the woods it has cleared, shattered. It
# clears them from the source terrain map by the mask, as cappy_front.sh clears the shipped one. The names, marks and
# letters are not in it; the game draws them over it, live, by the map's chart_bounds and info_landmarks. It is
# committed, as the ground texture is
$(GAME)/maps/cappy-chart.jpg: cappy-heightmap.png cappy-terrain.png cappy-front.png $(GAME)/maps/cappy.map \
		$(GAME)/models/mapobjects/buildings/buildings.json Makefile $(TOOLS)/terrainfu/chart.py $(TOOLS)/terrainfu/front.py
	$(TERRAINFU) chart $< $@ --size $(CAPPY_SIZE) --z-range $(CAPPY_Z) --terrain cappy-terrain.png --front cappy-front.png \
	--map $(GAME)/maps/cappy.map --buildings $(GAME)/models/mapobjects/buildings/buildings.json --pixels $(CHART_PIXELS)

# the client game grows the grass where this says, which is the fields: what the terrain map leaves
# once its roads, villages, woods and rivers are taken, which it has no channel of its own for, and no man's land
# and the gun sites, as cappy_front.sh masks them
$(GAME)/maps/cappy-grass.png: cappy-terrain.png cappy-front.png cappy-sites.txt $(TOOLS)/terrainfu/mask.py \
		$(TOOLS)/terrainfu/sites.py
	$(TERRAINFU) mask $< $@ --front cappy-front.png --sites cappy-sites.txt --size $(CAPPY_SIZE)

# summer's ground, with no man's land and the gun sites painted across it as cappy_front.sh paints them, which paints
# the other seasons'
$(GAME)/textures/aces/cappy-ground-summer.jpg: cappy-heightmap.png cappy-terrain.png cappy-city.png cappy-front.png cappy-sites.txt \
		$(GROUND_DEPENDS)
	$(TERRAINFU) ground $< $@ --size $(CAPPY_SIZE) --z-range $(CAPPY_Z) --terrain cappy-terrain.png --front cappy-front.png \
	--sites cappy-sites.txt --city cappy-city.png --pixels $(GROUND_PIXELS) --cell $(CAPPY_CELL) --normalmap $(@:.jpg=_norm.jpg) \
	--specularmap $(@:.jpg=_spec.jpg)

# terrainfu ground writes a ground's normal map and specular map with it. The normal map is a JPEG, which
# holds no height: parallax on the ground, which a PNG would give, looked wrong over terrain this coarse
$(GAME)/textures/aces/%-ground-summer_norm.jpg $(GAME)/textures/aces/%-ground-summer_spec.jpg: $(GAME)/textures/aces/%-ground-summer.jpg ;

# cappy's images, from cappy.xcf, and into it: its heightmap is painted at twice its size, each pixel a block of four,
# which the export gives back as their mean, and in 16 bits, so it is not smoothed. The images are made together, by
# one export, as a pattern rule's targets are; packing them leaves them the newer, so that they are not exported again
CAPPY_IMAGES = cappy-heightmap.png cappy-terrain.png cappy-city.png cappy-front.png
CAPPY_XCF = $(TERRAINFU) xcf cappy.xcf . --size 16224 --heightmap-pixels 1024
cappy-heightmap%png cappy-terrain%png cappy-city%png cappy-front%png: cappy%xcf
	$(CAPPY_XCF)

xcf:
	$(CAPPY_XCF)

pack:
	$(TERRAINFU) pack cappy.xcf --heightmap cappy-heightmap.png --terrain cappy-terrain.png --city cappy-city.png \
	--front cappy-front.png
	touch $(CAPPY_IMAGES)

# the committed heightmap is the farmland of terrainfu heights, with the two aerodromes' fields levelled: Bertangles,
# the Entente's, in the west, and Cappy, the Central Powers', in the east, where the land was gentlest
# and clear of woods, roads, rivers and buildings. Each is four terrain cells by two, 737 m by 369 m,
# levelled 20 m beyond them so that the cells' corners are all level: the terrain samples the heightmap
# only at its cells' corners, and a cell is flat only where all four are
CAPPY_AERODROMES = --flatten -6821.5 3318.5 777.4 408.7 --flatten 6637.1 1290.5 777.4 408.7
heightmap:
	$(TERRAINFU) heights --preset farmland --size 16224 --pixels 1024 $(CAPPY_AERODROMES) cappy-heightmap.png

# the committed terrain map's roads and woods are the farmland of terrainfu map for the heightmap before its
# aerodromes were levelled, with the wood the spawn points face. Its rivers were drawn again alone, by terrainfu
# map for the heightmap as it is, with the woods filled in where the old ones ran, and the south ravine's
# stopped short of the road across its head, which was laid for the rivers before. This makes the whole map anew
terrain:
	$(TERRAINFU) map cappy-heightmap.png cappy-terrain.png --size $(CAPPY_SIZE) --z-range $(CAPPY_Z) --wood 4079 61 400

# the west's roads and villages, and the spur from Dompierre, laid on the terrain map after it was made, each road
# through the points given by the path of least effort between them, and each village a square of road where
# sceneryfu finds it: Proyart at -4400 1350, where four roads meet, and Morcourt at -2700 2550. Where a road runs
# along one that is there it draws nothing, so that making them again on the map that has them changes little; but
# after `make terrain` make them again, and then the gun sites, with scripts/aces/gun_sites.py. The roads are:
# Chuignes south to Proyart, over the long ravine where its two rivers rise apart; Proyart down the south ravine's
# floor to Suzanne; Proyart east by Morcourt toward the line; Proyart west, past Bertangles, off the map; and
# Dompierre south toward the river
CAPPY_ROADS = --road -4625 5576 -4600 5250 -4400 3750 -4100 2900 -4400 2200 -4400 1350 \
	--road -4400 1350 -4300 -1200 -4000 -3500 -4400 -5500 -4783 -6994 \
	--road -4400 1350 -3700 1500 -3300 2350 -2700 2550 -900 1800 \
	--road -4400 1350 -6500 2550 -8200 2600 \
	--road 3571 2501 3550 2000 3700 600 \
	--village -4400 1350 --village -2700 2550
roads:
	$(TERRAINFU) roads cappy-heightmap.png cappy-terrain.png cappy-terrain.png --size $(CAPPY_SIZE) --z-range $(CAPPY_Z) \
	$(CAPPY_ROADS)
