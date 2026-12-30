# Builds the aces maps: <map>.xcf and <map>.json to the map's .map, its pictures and charts (acesmap), its .bsp and its pk3. Run it in this directory:
#
#   make              each map that is not current
#   make <map>        that one, if it is not current
#   make rebuild-<map> that one, whatever it was built from (after a change to a tool, for one)
#
# A map is current when what it reads has the checksums that <map>.lock holds, a line for each file, of what the map's pk3 was last built from: its painting and
# settings, what they name beside them, the scenario parts it lies along and keeps clear of, the buildings' manifest and the ground's material
# (tools/acesmap/inputs.py lists them). It is the files' contents, never their dates, which git does not keep: a fresh clone, or a `touch`, builds
# nothing, and a change to one map's painting or settings builds that map alone. A change to a tool does not build any map; `make rebuild-<map>` does.
# A map's lock is written when its pk3 is built, and is committed with it. `make` says what differs before it builds: "vosges: vosges.json changed".
#
# One map at a time, whatever -j says: a map's pictures take up to 29 GB. The .bsp and the pk3 are made by the repository's root Makefile (the stack
# limit that a terrain of a hundred thousand brushes needs, quemap's "Empty map", and the check that the pk3 holds the map and nothing else).
#
# What is no part of a build, the roads, railways, aerodromes and bridges that a map's authoring lays, is in Makefile.authoring.

TOOLS ?= ../../../../quetoo/src/tools
PYTHON ?= $(if $(wildcard $(TOOLS)/.venv/bin/python3),$(TOOLS)/.venv/bin/python3,python3)
GAME ?= ../../../target/aces
MAPS_DIR ?= ../../../build/aces/maps
ACESMAP = $(PYTHON) ../../../tools/acesmap/acesmap.py --tools $(TOOLS)
INPUTS = $(PYTHON) ../../../tools/acesmap/inputs.py

MAPS = cappy verdun argonne vosges flanders st-mihiel london grappa

.NOTPARALLEL:
.PHONY: all $(MAPS) $(MAPS:%=build-%) $(MAPS:%=rebuild-%)

all: $(MAPS)

define MAP_RULES
CHANGED_$(1) := $$(shell $(INPUTS) $(1) --check)
$(1): $$(if $$(CHANGED_$(1)),build-$(1))
rebuild-$(1): build-$(1)

build-$(1):
	@echo "$$(or $$(CHANGED_$(1)),$(1): rebuilt on request)"
	@mkdir -p $(MAPS_DIR)
	$$(ACESMAP) $(1).xcf -o $(MAPS_DIR)/$(1).map
	$$(MAKE) -C ../../.. target/aces/map-$(1).pk3
	@$(INPUTS) $(1) > $(1).lock
endef

$(foreach map,$(MAPS),$(eval $(call MAP_RULES,$(map))))
