# Builds the aces maps from their GIMP files, through quetoo's map tools. Run it in this directory:
#
#   make            writes each map into $(MAPS_DIR), its chart and masks into $(GAME)/charts/<map>, and its ground
#                   in each season into $(GAME)/textures/<map>
#   make <map>      does so for one map: cappy, verdun, argonne or vosges
#   make bsp        makes them all, then compiles each and packs it into $(GAME)/map-<map>.pk3, as make does in the
#                   repository's root
#
# <map>.xcf is a map's one source, and what is painted there is what the map is: no rule changes the land or the masks
# after. Its layers are the woods, the roads, the city, the rivers, the front and the heightmap. The images the tools
# read are exported from it into $(IMAGES_DIR), and are not committed, so a build needs GIMP 3. What a painting cannot
# say, such as a map's size and its heights, is in its settings below.
#
# The tools are in the quetoo repository beside this one. They need Python 3, Pillow and numpy; `make
# install-tools` in quetoo/src/tools makes a virtual environment with them, which is used if it is there.

TOOLS ?= ../../../../quetoo/src/tools
PYTHON ?= $(if $(wildcard $(TOOLS)/.venv/bin/python3),$(TOOLS)/.venv/bin/python3,python3)
GAME ?= ../../../target/aces

# the exported images and the generated .map are built outside $(GAME). The .map ships in the map's pk3, for a terrain's
# brushes make a large one, over the 100 MB a file in this repository may be, which compresses to a tenth of it or less.
# A map's other files are kept by kind, in a directory of its name: charts/<map>/ and textures/<map>/
IMAGES_DIR ?= ../../../build/aces/images
MAPS_DIR ?= ../../../build/aces/maps

# a ground texture is a material: four layers of its size, uncompressed, about 340 MB at 4096
GROUND_PIXELS ?= 4096

# the chart is an image of the whole terrain
CHART_PIXELS ?= 4096

MAPS = cappy verdun argonne vosges
SEASONS = spring summer autumn winter

# terrainfu is a package in the tools directory, which PYTHONPATH puts first so that it finds mapfile there too
TERRAINFU = PYTHONPATH=$(TOOLS) $(PYTHON) -m terrainfu
SCENERYFU = $(PYTHON) $(TOOLS)/sceneryfu.py
STANDINFU = $(PYTHON) $(TOOLS)/standinfu.py
MAP_DEPENDS = Makefile $(TOOLS)/mapfile.py $(TOOLS)/terrainfu/brushes.py $(TOOLS)/terrainfu/water.py \
	$(TOOLS)/sceneryfu.py $(TOOLS)/standinfu.py
GROUND_DEPENDS = Makefile $(TOOLS)/terrainfu/ground.py $(TOOLS)/terrainfu/front.py
CHART_DEPENDS = Makefile $(TOOLS)/terrainfu/chart.py $(TOOLS)/terrainfu/front.py

BUILDINGS = $(GAME)/models/mapobjects/buildings/buildings.json
STANDIN_ATLAS = $(GAME)/textures/aces/buildings-standin.png

# each map is a pipeline, which must stop at its first failure
SHELL = /bin/bash

.PHONY: all bsp $(MAPS)
.DELETE_ON_ERROR:
all: $(MAPS)

bsp: all
	$(MAKE) -C ../../.. maps

# Each map's settings:
#
#   _NAME       the name the game shows
#   _SIZE       the terrain's extent, square, in units of a metre, centred on the origin
#   _HALF       half of it, for chart_bounds, which tells the client game where the chart lies
#   _Z          the heights, in metres, of the heightmap's black and white
#   _XCF        what the export needs besides: --heightmap-pixels, where the heightmap is not of the default size
#   _FRONT      what the front's mask needs besides: its --pixels, where it is not of the default size
#   _GROUND     how the ground is painted: --cell, the span of the relief that its normal map leaves to the brushes
#   _TERRAIN    how the land is cut into brushes. Each cell is a quadtree, whose leaves halve until the ground is within
#               --tolerance of the heightmap, down to --finest, and to --shore along the water's painted edge
#   _BUILDINGS  how its villages are built, besides what every map's are
#
# Buildings line the roads. A barn or a shed stands behind a quarter of the houses, and sheds are drawn half as often as
# sceneryfu would draw them, so that they are one building in twenty, not one in seven. None stands on the fields of
# the map's sortie, which has every aerodrome, or within 100 m of them. The land fades into the sky from
# 4096 m until it is lost at 8192 m (fog_horizon), and toward the walls (fog_edge).

# cappy: rolling chalk farmland on the Somme, invented, 16 km across, named for the village whose field Richthofen's
# JG I flew from in 1918. The box's walls stop short of +/- 8192 by more than quemap pads the root volume with, so that
# it still halves evenly into blocks.
#
# The rivers run down the floors of its ravines. terrainfu brushes lays a river's water a little below its banks and
# never lets it rise downstream, so across a closed hollow it would lie as low as the hollow's floor all the way over
# the rim, in a gorge. So the hollows on the rivers are painted as lakes, filled to their rims (the layer water-lakes),
# but for any under 2 m deep or that would drown a road. The east river ends in its lake, which is kept below the road.
#
# The front runs north to south through the middle, 300 to 600 m across between the trenches, and 3.5 km or more from
# the heightmap's eight flats, four behind each side's lines, on which the scenarios lay their aerodromes. Each side has
# four villages and some 34 km of road. A track worn to a gun position meets its road as a lane does, which
# --village-spur keeps sceneryfu from taking for a village
cappy_NAME = Cappy
cappy_SIZE = 16224
cappy_HALF = 8112
cappy_Z = 0 800
cappy_XCF = --heightmap-pixels 1024
cappy_GROUND = --cell 184
cappy_TERRAIN = --cell 184 --tolerance 4 --finest 23 --shore 6 --shore-width 6 --base -64 --sky-box 6000
cappy_BUILDINGS = --village-spur 300

# verdun: the hills about a walled town on the Meuse, invented, 12 km across. Its painted city is filled with buildings,
# and its land is coarser than cappy's, to leave the brushes for them
verdun_NAME = Verdun
verdun_SIZE = 12000
verdun_HALF = 6000
verdun_Z = 0 400
verdun_GROUND = --cell 120
verdun_TERRAIN = --cell 188 --tolerance 6 --finest 23 --shore 23 --shore-width 6 --base -64 --sky-box 6000 \
	--water-margin 2 --water-river-depth 5
verdun_BUILDINGS = --city-density 0.1

# argonne: the real forest and the valleys about it, 18 km across, painted from the surveys that
# target/aces/docs/maps-argonne.txt credits. Its villages are the real ones, at their churches, and its towns' cores are
# the painted city
argonne_NAME = Argonne
argonne_SIZE = 18000
argonne_HALF = 9000
argonne_Z = 100 400
argonne_XCF = --heightmap-pixels 4096
argonne_FRONT = --pixels 4096
argonne_GROUND = --cell 120
argonne_TERRAIN = --cell 188 --tolerance 6 --finest 23 --shore 23 --shore-width 6 --base 36 --sky-box 6000 \
	--water-margin 2 --water-river-depth 5
argonne_BUILDINGS = --city-density 0.1 --village-radius 180 \
	--village -6264 -7302 --village -8925 -563 --village 2925 8513 --village 7449 854 --village 6845 7986 \
	--village -298 3096 --village 8350 -6480 --village -4815 -6294 --village 5778 -6827 --village 1255 3437 \
	--village -1924 5290 --village -675 6609 --village -1910 6892 --village 2339 422 --village -4215 -7516 \
	--village -5893 -3837 --village 3229 -6254 --village 166 -431 --village 7069 -8382 --village 2077 5439 \
	--village 1451 -4276 --village -3759 7744

# vosges: the real mountains and the plain of Alsace beneath them, 18 km across, from the surveys that
# target/aces/docs/maps-vosges.txt credits, as argonne is. Its summits need a higher box of sky
vosges_NAME = Vosges
vosges_SIZE = 18000
vosges_HALF = 9000
vosges_Z = 200 1450
vosges_XCF = --heightmap-pixels 4096
vosges_FRONT = --pixels 4096
vosges_GROUND = --cell 120
vosges_TERRAIN = --cell 188 --tolerance 6 --finest 23 --shore 23 --shore-width 6 --base 136 --sky-box 7000 \
	--water-margin 2 --water-river-depth 5
vosges_BUILDINGS = --city-density 0.1 --village-radius 180 \
	--village 7860 -1523 --village 8630 -475 --village 7998 -7294 --village 7756 8118 --village 8166 7598 \
	--village 4026 -513 --village 3612 -562 --village 4521 -427 --village -1688 14 --village -1798 -1074 \
	--village -5689 5130 --village -6852 5943 --village -7085 6884 --village -4984 7540 --village -7964 -6206 \
	--village -5551 -6485 --village -7211 -2049 --village -4962 -4313 --village -8798 7929 --village 6974 4083 \
	--village -1655 6580 --village 4705 7507 --village 6862 5262 --village 6198 6707 --village 5077 7869 \
	--village 1920 737 --village 3862 716 --village 3777 2394 --village -2428 -7052 --village 3334 -6781 \
	--village -680 -5782 --village 289 -4427 --village 1659 -5864 --village -3531 1839 --village -4061 3273 \
	--village -2741 -3607 --village -4300 -2757 --village -2044 -2263 --village -97 -715 --village -5127 -8806 \
	--village 6512 -7565 --village 2515 -2528

# The rules for one map, $(1).
#
# One export makes its four images: the heightmap stands for them all, and is the oldest.
#
# The buildings' stand-ins come last in the .map, after the passes that find the ground, which would take one for
# ground: a brush of each building's shape and colours, which aircraft strike and the BSP draws at any distance. Every
# map's are coloured from the one atlas. _tb_def points TrenchBroom at aces' own entity definitions, from the map's own
# directory.
#
# The client game plants the trees by charts/<map>/terrain.png, the painted terrain map with the woods that the front
# has shelled cleared, and grows the grass by grass.png: the fields, which are what that leaves once its roads,
# villages, woods and rivers are taken, and no man's land. It draws the map from chart.jpg, a trench map of the painted
# land, its front and the buildings that the generated .map stands, and draws the names and marks over it, live.
#
# The game tells whose ground an aircraft has come down on by teams.dat: 512 squares a side over the terrain, a byte to
# each and nothing else, 0 in no man's land, 1 on team 1's ground and 2 on team 2's. The front, as it is painted, cuts
# the map in two, and the aerodromes of its sortie, which has them all, say whose each part is.
# $(IMAGES_DIR)/<map>-teams.jpg shows it over the chart, team 1's ground blue and team 2's red.
#
# A ground's normal map is a JPEG, which holds no height: parallax on the ground, which a PNG would give, looked wrong
# over terrain this coarse
define MAP_RULES

$(1): $(MAPS_DIR)/$(1).map $(GAME)/charts/$(1)/terrain.png $(GAME)/charts/$(1)/grass.png $(GAME)/charts/$(1)/chart.jpg \
	$(GAME)/charts/$(1)/teams.dat \
	$(SEASONS:%=$(GAME)/textures/$(1)/ground-%.jpg)

$(IMAGES_DIR)/$(1)-heightmap.png: $(1).xcf $(TOOLS)/terrainfu/xcf.py
	@mkdir -p $$(@D)
	$$(TERRAINFU) xcf $$< $$(@D) --size $$($(1)_SIZE) $$($(1)_XCF)
	@touch $$@
	@touch $(IMAGES_DIR)/$(1)-terrain.png $(IMAGES_DIR)/$(1)-city.png $(IMAGES_DIR)/$(1)-front.png

$(IMAGES_DIR)/$(1)-terrain.png $(IMAGES_DIR)/$(1)-city.png $(IMAGES_DIR)/$(1)-front.png: $(IMAGES_DIR)/$(1)-heightmap.png ;

$(MAPS_DIR)/$(1).map: $(IMAGES_DIR)/$(1)-heightmap.png $(IMAGES_DIR)/$(1)-terrain.png $(IMAGES_DIR)/$(1)-city.png \
		$(BUILDINGS) $(GAME)/scenarios/$(1)/sortie.ent $(MAP_DEPENDS)
	@mkdir -p $$(@D)
	set -o pipefail; \
	$$(TERRAINFU) brushes $$< --size $$($(1)_SIZE) $$($(1)_SIZE) --z-range $$($(1)_Z) $$($(1)_TERRAIN) \
	--texture $(1)/ground --texture-span $$(GROUND_PIXELS) $$(GROUND_PIXELS) \
	--water $(IMAGES_DIR)/$(1)-terrain.png --water-texture aces/water \
	--key _tb_textures "textures/$(1);textures/aces;textures/common;textures/quake2" \
	--key _tb_def "external:../scripts/Aces.fgd" --key message "$$($(1)_NAME)" --key games aces --key sky miramar \
	--key ambient 0.05 --key fog_edge 900 --key fog_horizon "4096 8192" --key trace_epsilon 0.01 --key voxels 0 \
	--key chart_bounds "-$$($(1)_HALF) -$$($(1)_HALF) $$($(1)_HALF) $$($(1)_HALF)" \
	| $$(SCENERYFU) --buildings $(BUILDINGS) --terrain $(IMAGES_DIR)/$(1)-terrain.png --city $(IMAGES_DIR)/$(1)-city.png \
	--fields $(GAME)/scenarios/$(1)/sortie.ent \
	--max-slope 15 --margin 50 --yard-density 0.25 --weight shed 0.5 1 --seed 6 $$($(1)_BUILDINGS) \
	| $$(STANDINFU) --buildings $(BUILDINGS) --atlas $(IMAGES_DIR)/$(1)-standin.png -o $$@
	@cmp -s $(IMAGES_DIR)/$(1)-standin.png $(STANDIN_ATLAS) || cp $(IMAGES_DIR)/$(1)-standin.png $(STANDIN_ATLAS)

$(GAME)/charts/$(1)/terrain.png: $(IMAGES_DIR)/$(1)-terrain.png $(IMAGES_DIR)/$(1)-front.png $(TOOLS)/terrainfu/front.py
	@mkdir -p $$(@D)
	$$(TERRAINFU) front $(IMAGES_DIR)/$(1)-front-again.png --size $$($(1)_SIZE) $$($(1)_FRONT) \
	--mask $(IMAGES_DIR)/$(1)-front.png --terrain $$< --clear-woods $$@
	@rm -f $(IMAGES_DIR)/$(1)-front-again.png

$(GAME)/charts/$(1)/grass.png: $(GAME)/charts/$(1)/terrain.png $(IMAGES_DIR)/$(1)-front.png $(TOOLS)/terrainfu/mask.py
	$$(TERRAINFU) mask $$< $$@ --front $(IMAGES_DIR)/$(1)-front.png

$(GAME)/charts/$(1)/chart.jpg: $(IMAGES_DIR)/$(1)-heightmap.png $(IMAGES_DIR)/$(1)-terrain.png $(IMAGES_DIR)/$(1)-front.png \
		$(MAPS_DIR)/$(1).map $(BUILDINGS) $(CHART_DEPENDS)
	@mkdir -p $$(@D)
	$$(TERRAINFU) chart $$< $$@ --size $$($(1)_SIZE) $$($(1)_SIZE) --z-range $$($(1)_Z) \
	--terrain $(IMAGES_DIR)/$(1)-terrain.png --front $(IMAGES_DIR)/$(1)-front.png --map $(MAPS_DIR)/$(1).map \
	--buildings $(BUILDINGS) --pixels $$(CHART_PIXELS)

$(GAME)/charts/$(1)/teams.dat: $(IMAGES_DIR)/$(1)-front.png $(GAME)/scenarios/$(1)/sortie.ent $(GAME)/charts/$(1)/chart.jpg \
		$(TOOLS)/terrainfu/teams.py
	$$(TERRAINFU) teams $$< $$@ --size $$($(1)_SIZE) --scenario $(GAME)/scenarios/$(1)/sortie.ent \
	--chart $(GAME)/charts/$(1)/chart.jpg --picture $(IMAGES_DIR)/$(1)-teams.jpg

$(SEASONS:%=$(GAME)/textures/$(1)/ground-%.jpg): $(GAME)/textures/$(1)/ground-%.jpg: $(IMAGES_DIR)/$(1)-heightmap.png \
		$(IMAGES_DIR)/$(1)-terrain.png $(IMAGES_DIR)/$(1)-city.png $(IMAGES_DIR)/$(1)-front.png $(GROUND_DEPENDS)
	@mkdir -p $$(@D)
	$$(TERRAINFU) ground $$< $$@ --size $$($(1)_SIZE) $$($(1)_SIZE) --z-range $$($(1)_Z) $$($(1)_GROUND) --season $$* \
	--terrain $(IMAGES_DIR)/$(1)-terrain.png --front $(IMAGES_DIR)/$(1)-front.png --city $(IMAGES_DIR)/$(1)-city.png \
	--pixels $$(GROUND_PIXELS) --normalmap $$(@:.jpg=_norm.jpg) --specularmap $$(@:.jpg=_spec.jpg)

endef

$(foreach map,$(MAPS),$(eval $(call MAP_RULES,$(map))))
