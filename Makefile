# Makefile for the Aces game data, requires awscli.

TARGET = target
BUILD = build

# Every game directory that has maps built: aces.
GAMES = $(patsubst $(BUILD)/%/maps,%,$(wildcard $(BUILD)/*/maps))

default: maps

# A map's .map and its BSP are intermediates, built outside $(TARGET) so that only the
# pk3 ships: src/<game>/maps writes each .map into $(BUILD)/<game>/maps, and this
# compiles it there. A loose maps/*.bsp anywhere on the search path shadows the one
# built here.
#
# Each pk3 holds the map's .bsp, its .mf, and the .map it was compiled from, which
# quemap's manifest lists, and packs because it lies outside the data dir: a
# terrain's brushes make a .map too large to commit loose, over GitHub's 100 MB, and
# the pk3 compresses it to a tenth or less. quemap skips the assets that resolve into
# its data dir, so that dir (e.g. /usr/local/share/quetoo) must resolve to this
# $(TARGET), or every texture, sound and model is packed too: the pk3 is refused if it
# holds anything but those three. quemap names the pk3 map-<name>-<pid>.pk3, so the
# glob assumes that no map in a game is named another map's name in that game plus a
# dash.
#
# A terrain of a hundred thousand brushes and more needs a deeper stack than a shell
# gives. quemap says "Empty map", where a map's flood finds no point entity in the air,
# and still exits 0, so what it says is read. It is kept beside the BSP, in <name>.log.
define GAME_MAPS
$(1)_MAPS = $$(wildcard $(BUILD)/$(1)/maps/*.map)
BSPS += $$(patsubst $(BUILD)/$(1)/maps/%.map,$(BUILD)/$(1)/maps/%.bsp,$$($(1)_MAPS))
PK3S += $$(patsubst $(BUILD)/$(1)/maps/%.map,$(TARGET)/$(1)/map-%.pk3,$$($(1)_MAPS))

$(BUILD)/$(1)/maps/%.bsp: $(BUILD)/$(1)/maps/%.map
	python3 scripts/map-fu/map_fu.py $$<
	ulimit -s 65520; \
	quemap -g $(1) -p $(CURDIR)/$(TARGET) -w $(CURDIR)/$(BUILD)/$(1) -bsp maps/$$*.map > $$(@:.bsp=.log) 2>&1 || \
		{ tail -5 $$(@:.bsp=.log); rm -f $$@; exit 1; }
	@! grep -a -o "Empty map.*\|ERROR.*" $$(@:.bsp=.log) || { rm -f $$@; exit 1; }

$(TARGET)/$(1)/map-%.pk3: $(BUILD)/$(1)/maps/%.bsp
	@rm -f $(BUILD)/$(1)/map-$$*-*.pk3
	quemap -g $(1) -p $(CURDIR)/$(TARGET) -w $(CURDIR)/$(BUILD)/$(1) -zip maps/$$*.bsp
	@test "$$$$(unzip -Z1 $(BUILD)/$(1)/map-$$*-*.pk3 | sort | tr '\n' ' ')" = \
		"maps/$$*.bsp maps/$$*.map maps/$$*.mf " || \
		{ unzip -l $(BUILD)/$(1)/map-$$*-*.pk3 | tail -20; echo "map-$$*: the pk3 must hold only the map: does the data dir's $(1) link to $(CURDIR)/$(TARGET)/$(1)?"; exit 1; }
	mv $(BUILD)/$(1)/map-$$*-*.pk3 $$@
endef

$(foreach game,$(GAMES),$(eval $(call GAME_MAPS,$(game))))

.SECONDARY: $(BSPS)

.PHONY: maps
maps: $(PK3S)

ACES_DATA_S3_BUCKET ?= s3://wickedoldgames-aces-data

# Every game directory, with or without maps. The installer reads each one's
# manifest.mf, so every game directory MUST have one.
GAME_DIRS = $(patsubst $(TARGET)/%/,%,$(wildcard $(TARGET)/*/))

# Each propeller's hub and rotary, and each wheel and tyre, is round about the axis that it turns about, within a
# millimetre: scripts/aces/acaxes.py.
.PHONY: axes
axes:
	python3 scripts/aces/acaxes.py

# Each flexible gun's arcs and masks are what tools/aircraftfu/convert/acarcs.py finds for its aircraft's model: fails where a
# reconversion has moved a tail, a wing or a mount.
.PHONY: arcs
arcs:
	python3 tools/aircraftfu/convert/acarcs.py --check

# Each map's own manifest, maps/<name>.mf in its pk3, lists only files that aces ships: a client asks its server at
# each load for every file it lists that the client lacks, and a texture renamed or removed after the map was zipped is
# in no installation: scripts/aces/checkmapmanifests.py. Publishing runs it first.
.PHONY: map-manifests
map-manifests:
	python3 scripts/aces/checkmapmanifests.py

.PHONY: manifest
manifest:
	@for game in $(GAME_DIRS); do \
		mf=$(TARGET)/$$game/manifest.mf; \
		echo "Writing $$mf..."; \
		python3 manifest.py $(TARGET)/$$game > $$mf || exit 1; \
		echo "Wrote $$(wc -l < $$mf | tr -d ' ') entries to $$mf."; \
	done

s3: manifest
	aws s3 sync --delete $(TARGET) $(ACES_DATA_S3_BUCKET)

# Cold-install archives, published as GitHub Releases assets. Engine installs
# with no local manifest fetch these rather than pulling thousands of files from
# S3, which keeps first-run downloads on GitHub's free egress. Inter-release
# deltas still come from S3, so the `s3` target stays. GitHub holds each file of a
# release to 2 GiB, so what is the maps' own is an archive by itself. The engine
# looks for both by name: PRODUCT_DATA_ARCHIVES, in quetoo's configure.ac.
#
# Built at the repo root, not under $(TARGET), so `s3` above does not sync a
# large archive into the bucket.
#
# Do not add -9. It silently overrides -n, deflating the JPG/PNG/OGG that are
# most of the payload for under 1% gain and a far slower build.
ZIP = zip -q -n .jpg:.png:.ogg:.pk3 -@

.PHONY: zip
zip: manifest
	rm -f aces-data.zip aces-data-maps.zip
	(echo manifest.mf; python3 packages.py list common aircraft) | sed 's|^|aces/|' | (cd $(TARGET) && $(ZIP) ../aces-data.zip)
	python3 packages.py list maps | sed 's|^|aces/|' | (cd $(TARGET) && $(ZIP) ../aces-data-maps.zip)
	@ls -l aces-data.zip aces-data-maps.zip

# The .deb and .rpm packages, for a release of VERSION: see packages.py.
.PHONY: packages
packages:
	python3 packages.py linux $(VERSION)

# Compact git history to reclaim disk space. Purges history of all files that
# no longer exist in the working tree (deleted binaries, old assets, etc.).
# Current files are untouched. Text-based formats keep full history.
# After running, all other clones must be re-cloned or hard-reset to origin/main.
compact:
	@command -v git-filter-repo >/dev/null 2>&1 || { echo "Error: git-filter-repo is required (brew install git-filter-repo)"; exit 1; }
	@test -z "$$(git status --porcelain)" || { echo "Error: working tree must be clean"; exit 1; }
	@echo "=== Before ==="
	@du -sh .git
	@git log --all --pretty=format: --name-only --diff-filter=A | sort -u | sed '/^$$/d' > .git/paths-in-history.txt
	@git ls-files | sort -u > .git/paths-current.txt
	@comm -23 .git/paths-in-history.txt .git/paths-current.txt > .git/paths-to-prune.txt
	@rm -f .git/paths-in-history.txt .git/paths-current.txt
	@echo "Pruning $$(wc -l < .git/paths-to-prune.txt | tr -d ' ') deleted paths from history..."
	git filter-repo \
		--paths-from-file .git/paths-to-prune.txt \
		--invert-paths --force
	git remote add origin git@github.com:jdolan/aces-data.git
	@echo "=== After ==="
	@du -sh .git
	@echo
	@echo "Review the result, then run: git push --force --set-upstream origin main"
