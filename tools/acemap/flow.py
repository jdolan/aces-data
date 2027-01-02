"""The commands of a map's build, in order, from the map's settings.

A step is a list of stages: the stages of one step are a pipeline, each reading the map text that the one before it wrote. A stage is a program of
quetoo's tools ("terrainfu", with its first argument the subcommand, or "sceneryfu", "terracefu", "bridgefu", "skinfu", "standinfu") and its arguments.
This is today's Makefile, MAP_RULES and RING_RULES, as one function, so that a map's build is read in one place: nothing is run here.

A settings file (<map>.json) holds what a map's lines in the Makefile held, under their names in lower case, and `$(GAME)` and `$(IMAGES_DIR)` in them
mean what they meant there. What a map does not say is the Makefile's default.
"""
import os
import shlex
from collections import namedtuple

SEASONS = ("spring", "summer", "autumn", "winter")

# the shared settings of the Makefile
GROUND_PIXELS = 8192
CHART_PIXELS = 4096
HEIGHT_BAND = "-5 2"
HEIGHT_DETAIL = "60"
RING_SIZE = 64000
RING_Z = "-500 1500"
RING_PIXELS = 8192
TILE = 512  # the texels that a tile of the ground is painted in, the halo not counted (terrainfu tiled)
RING_EASE = 350
RING_SOFTEN = 0.8
TREELINE_MARGIN = 800

Stage = namedtuple("Stage", "program args layer", defaults=(None,))  # layer: what the stage adds to the map, for the layers of its .map
Step = namedtuple("Step", "name stages output layers", defaults=(None, False))  # output: the file that the last stage writes; layers: put it in layers there
# the layer of what each stage of the map's pipeline adds: its brushes to worldspawn, and its entities
LAYER_OF = {("terrainfu", "brushes"): "terrain", ("terrainfu", "ring"): "ring", ("bridgefu", None): "bridges", ("skinfu", None): "rails"}
BUILDERS = ("sceneryfu", "blockfu", "londonfu", "terracefu", "standinfu")

# what a map's settings may say: any other is refused, not built differently
KNOWN = set("ground_pixels chart_pixels name size half z xcf front ground band detail settled aerodromes roads bridges rails rails_grade rail_brushes skin terrain water "
            "water_streams keys ruins buildings blocks houses terraces town survey ring ring_water ring_sea ring_survey ring_heights ring_rivers ring_woods "
            "ring_world ring_z layers quay".split())


class Dirs(namedtuple("Dirs", "game images maps src charts textures")):
    """Where a map's files are: the game's target folder, the images made on the way, the generated .map, the folder of the map's .xcf, and the
    folders that the run writes the charts and the textures to (the game's own, as make does, or a folder of the run's)."""

    def __new__(cls, game, images, maps, src="", charts=None, textures=None):
        return super().__new__(cls, game, images, maps, src, charts or game + "/charts", textures or game + "/textures")

    def path(self, text):
        return text.replace("$(GAME)", self.game).replace("$(IMAGES_DIR)", self.images).replace("$(SRC)/", self.src + "/" if self.src else "")


def flags(value, dirs, what="a setting"):
    """The command line that a section's named values make: `{"cell": 184, "road_width": [6, 8]}` is `--cell 184 --road-width 6 8`; a name is a flag with
    its dashes as underscores, a value a scalar, a list of one flag's values, `true` for a flag alone, or a list of such lists for a flag repeated."""
    if value is None:
        return []
    if not isinstance(value, dict):
        raise ValueError("%s is to be named values, as {\"cell\": 184}, and not a command line" % what)
    line = []
    for key, v in value.items():
        flag = "--" + key.replace("_", "-")
        if v is True:
            line.append(flag)
        elif isinstance(v, list) and v and all(isinstance(o, list) for o in v):
            for occurrence in v:
                line += [flag] + [text(x, dirs) for x in occurrence]
        elif isinstance(v, list):
            line += [flag] + [text(x, dirs) for x in v]
        elif v is False or v is None:
            continue
        else:
            line += [flag, text(v, dirs)]
    return line


DETAIL_STAGE = """\t{
\t\ttexture aces/detail_ground
\t\tdetail %(name)s/detail %(size)s
\t\tcolor 0.62 0.6 0.51
\t\tblend src_alpha one_minus_src_alpha
\t\tfade 150 400
\t}
"""


def with_detail_stage(material, name, size):
    """The text of a map's ground material with the detail stage that the painter's detail map is for, added at its end if it has none (one that names `<name>/detail`, whatever
    its texture and colour, is the map's own and is left). `size` is the map's size, which the detail map covers."""
    import re
    if re.search(r"^\s*detail\s+%s/detail\b" % re.escape(name), material, re.M):
        return material
    end = material.rstrip().rfind("}")
    if end < 0:
        raise ValueError("the ground material has no closing brace")
    return material[:end] + DETAIL_STAGE % {"name": name, "size": size} + "}\n"


def paints_detail_map(settings, tools):
    """Whether the painter writes this map's detail map: only a ground painted in tiles does, and a preset with something not yet made to run on a window (terrainfu's
    `unwindowed`, London's) is painted whole, in one process, which writes none."""
    import sys
    sys.path.insert(0, tools)
    try:
        from terrainfu import ground as g
    finally:
        sys.path.remove(tools)
    preset = g.season_preset(g.PRESETS[(settings.get("ground") or {}).get("preset", "picardy")], "summer")
    return not g.unwindowed(preset) and not any(k in preset for k in getattr(g, "NO_DETAIL_MAP", ()))


def missing_detail_map(material, name, textures):
    """The detail map that a ground material names, `detail <name>/detail`, when the texture folder has none: a stage that draws nothing, or a stale one."""
    import re
    if re.search(r"^\s*detail\s+%s/detail\b" % re.escape(name), material, re.M) and not os.path.exists(os.path.join(textures, name, "detail.png")):
        return os.path.join(textures, name, "detail.png")
    return None


def text(value, dirs):
    """A value as it is on the command line: numbers as they are written, and a path's places filled in."""
    return dirs.path(value) if isinstance(value, str) else str(value)


def numbers(value, default=""):
    """A list of numbers (z, band) as the command line's words; a string of them, as the constants here are, is split."""
    value = default if value in (None, "") else value
    return value.split() if isinstance(value, str) else [str(x) for x in value]


def wants_tiles(wanted):
    """Whether the grounds are painted in tiles, the one step "grounds": unless `wanted`, the steps asked for, names a picture's own, "ground-summer" or "ring-winter" (`ring-heights`
    and `ring-world` are other steps, and no reason to paint whole)."""
    return not wanted or not any(n.partition("-")[0] in ("ground", "ring") and n.partition("-")[2] in SEASONS for n in wanted)


def build(name, s, dirs, exists=os.path.exists, roughness=None, pixels=GROUND_PIXELS, ring_pixels=RING_PIXELS, tiled=True):
    """The steps of building map `name` from settings `s`, as a list of Step.

    `tiled`: the grounds, the map's four seasons and the ring's, are one step, "grounds", painted in tiles by one process (terrainfu's `tiled`); without it each is a
    step of its own, "ground-<season>" and "ring-<season>", painted whole by `terrainfu ground`, to try one picture.

    `exists` says whether a file is there, as the Makefile's `$(wildcard)` does, and `roughness` is the value of the ground material's `roughness`
    (what the Makefile reads from ground.mat with awk), or None. `pixels` is the size of the map's own ground, as the Makefile's GROUND_PIXELS is.
    """
    unknown = set(s) - KNOWN
    if unknown:
        raise ValueError("%s.json: acemap has no setting %s (it has %s)" % (name, ", ".join("\"%s\"" % k for k in sorted(unknown)), ", ".join(sorted(KNOWN))))

    game, images, maps = dirs.game, dirs.images, dirs.maps
    size = s["size"]
    z = numbers(s["z"])
    half = s["half"]
    img = lambda suffix, ext="png": "%s/%s-%s.%s" % (images, name, suffix, ext)
    chart = lambda f: "%s/%s/%s" % (dirs.charts, name, f)
    scenario = lambda f: "%s/scenarios/%s/%s" % (game, name, f)
    texture = lambda f: "%s/%s/%s" % (dirs.textures, name, f)
    mapfile = "%s/%s.map" % (maps, name)
    buildings = "%s/models/mapobjects/buildings/buildings.json" % game
    ring = bool(s.get("ring"))
    ring_z = numbers(s.get("ring_z"), RING_Z)
    terrain = img("houses") if s.get("aerodromes") else img("terrain")
    city = img("town") if s.get("town") else img("city")

    bridges_file = img("bridges", "json") if s.get("bridges") == "layer" else os.path.join(dirs.src, "%s-bridges.json" % name)
    rails_file = scenario("_rails.ent")
    rails = ["--rails", rails_file] if s.get("rails") and exists(rails_file) else []
    grade = ["--rail-footprint", img("grade")] if s.get("rails_grade") else []
    roads_file = scenario("_roads.ent")
    road_widths = flags(s.get("roads"), dirs, "roads") + (["--main-roads", img("houses")] if s.get("roads") and s.get("aerodromes") else [])

    steps = []

    xcf = ["xcf", os.path.join(dirs.src, "%s.xcf" % name), images, "--size", str(size)] + flags(s.get("xcf"), dirs, "xcf") + rails
    if s.get("rails_grade") is True:  # "layer": the painting's layer heightmap-rails holds the grading already
        xcf += ["--grade-rails", "--z-range"] + z
    images_stages = [Stage("terrainfu", xcf)]
    if s.get("bridges") == "layer":
        # the decks are the strokes of the painting's layer `bridges`, with the width of the road or rails that each joins
        images_stages.append(Stage("terrainfu", ["bridges", img("terrain"), img("bridges", "json"), "--strokes", img("bridges"), "--size", str(size)]
                                   + road_widths + (["--rails-mask", img("rails")] if s.get("rails") else [])))
    steps.append(Step("images", images_stages))

    if s.get("town"):
        steps.append(Step("town", [Stage("terrainfu", ["town", img("city"), img("town"), "--size", str(size), str(size)] + flags(s["town"], dirs, "town"))]))
    if s.get("ruins"):
        steps.append(Step("ruins", [Stage("acemap", ["ruins", buildings, "%s/ruins.json" % images])]))

    if ring:
        steps.append(Step("ring-heights", [Stage("terrainfu", [
            "ring-heights", img("ring"), "--heightmap", img("heightmap"), "--size", str(size), "--z-range"] + z + [
            "--ring-size", str(RING_SIZE), "--ring-z-range"] + ring_z + ["--pixels", str(RING_PIXELS)] + flags(s.get("ring_heights"), dirs, "ring_heights"))]))

    # the .map: a pipeline of the stages that a map has
    pipe = [Stage("terrainfu", [
        "brushes", img("heightmap"), "--size", str(size), str(size), "--z-range"] + z + flags(s.get("terrain"), dirs, "terrain")
        + (grade + flags(s.get("rail_brushes"), dirs, "rail_brushes") if s.get("rails_grade") else []) + [
        "--texture", "%s/ground" % name, "--texture-span", str(pixels), str(pixels),
        "--water", terrain, "--water-texture", s.get("water") or "aces/water"] + (["--water-streams"] if s.get("water_streams") else [])
        + (["--water-depth-map", img("water-depth")] if (s.get("terrain") or {}).get("water_depth") else []) + (["--quay", img("quay")] if s.get("quay") else []) + [
        "--key", "_tb_textures", "textures/%s;textures/aces;textures/common;textures/quake2" % name,
        "--key", "_tb_def", "external:../scripts/Aces.fgd", "--key", "message", s["name"], "--key", "games", "aces", "--key", "sky", "miramar",
        "--key", "ambient", "0.05", "--key", "fog_edge", "900", "--key", "fog_horizon", "4096 8192", "--key", "trace_epsilon", "0.01",
        "--key", "voxels", "0", "--key", "chart_bounds", "-%d -%d %d %d" % (half, half, half, half)] + flags(s.get("keys"), dirs, "keys"))]
    fields = scenario("sortie-template.ent")
    if s.get("ruins"):
        pipe.append(Stage("sceneryfu", [
            "--buildings", "%s/ruins.json" % images, "--terrain", terrain, "--fields", fields, "--max-slope", "15", "--margin", "50", "--seed", "7"]
            + flags(s["ruins"], dirs, "ruins") + rails))
    if s.get("blocks"):
        pipe.append(Stage("blockfu", ["--terrain", terrain, "--city", img("city")] + flags(s["blocks"], dirs, "blocks") + rails))
    else:
        pipe.append(Stage("sceneryfu", [
            "--buildings", buildings, "--terrain", terrain, "--city", img("city"), "--fields", fields,
            "--max-slope", "15", "--margin", "50", "--yard-density", "0.25", "--weight", "shed", "0.5", "1", "--seed", "6"]
            + flags(s.get("buildings"), dirs, "buildings") + rails + (["--rail-footprint", img("grade")] if s.get("rails_grade") else [])))
    if s.get("houses"):
        pipe.append(Stage("londonfu", ["--terrain", terrain, "--city", img("city"), "--list", chart("terraces.dat")]
                          + flags(s["houses"], dirs, "houses") + rails))
    if s.get("terraces"):
        pipe.append(Stage("terracefu", [
            "--buildings", buildings, "--terrain", terrain, "--city", city, "--fields", scenario("sortie-template.ent"),
            "--trees", chart("trees.png")] + flags(s["terraces"], dirs, "terraces")))
    pipe.append(Stage("standinfu", ["--buildings", buildings, "--atlas", img("standin")]))
    if s.get("bridges"):
        pipe.append(Stage("bridgefu", ["--bridges", bridges_file]))
    if s.get("skin"):
        pipe.append(Stage("skinfu", ["--lines", rails_file] + (["--roads", roads_file] if exists(roads_file) else []) + [
            "--models", "%s/models/mapobjects/rails/%s" % (game, name)]))
    if ring:
        pipe.append(Stage("terrainfu", [
            "ring", "--heightmap", img("heightmap"), "--size", str(size), "--z-range"] + z + flags(s.get("ring"), dirs, "ring")
            + flags(s.get("ring_rivers"), dirs, "ring_rivers") + flags(s.get("ring_sea"), dirs, "ring_sea") + (["--ring-water", s.get("water") or "aces/water"] if s.get("ring_water") else []) + [
            "--ring", img("ring"), "--ring-size", str(RING_SIZE), "--ring-z-range"] + ring_z + ["--terrain", img("terrain"),
            "--texture", "%s/ring" % name, "--texture-span", str(RING_PIXELS), str(RING_PIXELS), "--key", "fog_edge", "0",
            "--key", "fog_horizon", "8192 30000", "--key", "shadow_bounds", "-%d -%d %d %d" % (half, half, half, half), "-o", mapfile]))
    else:
        pipe[-1] = pipe[-1]._replace(args=pipe[-1].args + ["-o", mapfile])
    pipe = [st._replace(layer="buildings" if st.program in BUILDERS else LAYER_OF[(st.program, st.args[0] if st.program == "terrainfu" else None)]) for st in pipe]
    steps.append(Step("map", pipe, mapfile, bool(s.get("layers"))))

    # the charts
    steps.append(Step("terrain-chart", [Stage("terrainfu", [
        "front", img("front-again"), "--size", str(size)] + flags(s.get("front"), dirs, "front") + [
        "--mask", img("front"), "--terrain", img("terrain"), "--clear-woods", chart("terrain.png")])]))
    steps.append(Step("grass", [Stage("terrainfu", [
        "mask", chart("terrain.png"), chart("grass.png"), "--front", img("front")]
        + (["--city", city] if s.get("terraces") or s.get("blocks") else []) + (rails + ["--size", str(size)] if rails else []))]))
    steps.append(Step("chart", [Stage("terrainfu", [
        "chart", img("heightmap"), chart("chart.jpg"), "--size", str(size), str(size), "--z-range"] + z + [
        "--terrain", img("terrain"), "--front", img("front"), "--map", mapfile, "--buildings", buildings,
        "--pixels", str(s.get("chart_pixels") or CHART_PIXELS)] + rails + (["--bridges", bridges_file] if s.get("bridges") else []))]))
    if not s.get("blocks"):
        steps.append(Step("teams", [Stage("terrainfu", [
            "teams", img("front"), chart("teams.dat"), "--size", str(size), "--scenario", scenario("sortie-template.ent"),
            "--chart", chart("chart.jpg"), "--picture", img("teams", "jpg")])]))

    if ring:
        steps.append(Step("ring-world", [Stage("terrainfu", [
            "ring-world", img("world-heightmap"), img("world-terrain"), "--heightmap", img("heightmap"), "--terrain", img("terrain"),
            "--ring", img("ring"), "--size", str(size), "--z-range"] + z + ["--ring-size", str(RING_SIZE), "--ring-z-range"] + ring_z
            + flags(s.get("ring_rivers"), dirs, "ring_rivers") + flags(s.get("ring_sea"), dirs, "ring_sea") + flags(s.get("ring_world"), dirs, "ring_world") + ["--front", img("front"), "--front-out", img("world-front")])]))
        steps.append(Step("treeline", [Stage("terrainfu", [
            "treeline", img("world-terrain"), chart("vegetation.png"), "--world-size", str(RING_SIZE), "--size", str(size),
            "--terrain", chart("terrain.png"), "--margin", str(TREELINE_MARGIN), "--front", img("world-front")] + rails)]))

    # the map's ground, a season at a time
    pictures = []
    for season in SEASONS:
        out = texture("ground-%s.jpg" % season)
        args = ["ground", img("heightmap"), out, "--size", str(size), str(size), "--z-range"] + z + flags(s.get("ground"), dirs, "ground") + [
            "--season", season, "--terrain", img("terrain"), "--front", img("front"), "--city", img("city"), "--pixels", str(pixels),
            "--specularmap", out[:-4] + "_spec.jpg"] + (["--quay", img("quay")] if s.get("quay") else [])
        if season == "summer":
            args += ["--normalmap", texture("ground_norm.jpg"), "--height-image", texture("ground_height.jpg"),
                     "--height-detail", str(s.get("detail") or HEIGHT_DETAIL), "--height-range"] + numbers(s.get("band"), HEIGHT_BAND) + [
                     "--roughness", str(roughness if roughness is not None else 1),
                     # the detail stage's map and the models' lines, which the painter makes from what it has planned, once for the four seasons
                     "--detail-image", texture("detail.png"), "--borders-dat", chart("borders.dat")]
        if s.get("terraces"):
            args += ["--gardens"] + ([img("town")] if s.get("town") else [])
        if s.get("survey"):
            args += ["--survey"] + [dirs.path(s["survey"])] + ["--houses", chart("terraces.dat")]
        if s.get("settled"):
            args += ["--map", mapfile, "--buildings", buildings, "--keep-off", scenario("_aerodromes.ent"), scenario("_guns.ent")]
        args += road_widths + rails
        if s.get("bridges"):
            # no road lies on the ground under a viaduct
            args += ["--bridges", bridges_file]
        if ring:
            args += ["--edge-ring-size", str(RING_SIZE), "--edge-ring-pixels", str(ring_pixels), "--edge-ease", str(RING_EASE),
                     "--edge-soften", str(RING_SOFTEN), "--treeline", chart("vegetation.png"), "--treeline-margin", str(TREELINE_MARGIN)]
        pictures.append(Step("ground-" + season, [Stage("terrainfu", args)]))

    # the ring's ground, painted again over the whole world
    if ring:
        for season in SEASONS:
            out = texture("ring-%s.jpg" % season)
            args = ["ground", img("world-heightmap"), out, "--size", str(RING_SIZE), str(RING_SIZE), "--z-range"] + ring_z + flags(
                s.get("ground"), dirs, "ground") + ["--season", season, "--terrain", img("world-terrain"), "--front", img("world-front"), "--front-coarse",
                "--fields-size", str(size), str(size), "--pixels", str(ring_pixels)] + flags(s.get("roads"), dirs, "roads") + [
                "--specularmap", out[:-4] + "_spec.jpg", "--edge-map", texture("ground-%s.jpg" % season), "--edge-ease", str(RING_EASE),
                "--treeline", chart("vegetation.png"), "--treeline-margin", str(TREELINE_MARGIN)]
            pictures.append(Step("ring-" + season, [Stage("terrainfu", args)]))
    if tiled:
        # one process paints them all, in tiles, the four seasons of a picture together: the stage's arguments are each picture's command, `--` between them
        joined = []
        for picture in pictures:
            joined += ["--"] + picture.stages[0].args[1:]
        steps.append(Step("grounds", [Stage("tiles", ["--tile", str(TILE)] + joined)]))
    else:
        steps += pictures
    return steps
