"""The .map in TrenchBroom's layers: terrain, ring, buildings, bridges and track, so that one can be hidden or selected when the map is opened.

A layer is a `func_group` entity with `_tb_type` `_tb_layer`, a `_tb_name` and a `_tb_id`; the brushes of the layer are its own, and every other entity in it
carries `_tb_layer` with that id. quemap reads them (`ParseLayers` and `LayerForEntity` in src/quemap/map.c) and merges a `func_group`'s brushes into the
world, after worldspawn's own, in the order of the file. So worldspawn is left with none, the layers that hold brushes come in the order that the brushes were
in, and the compiled world is made of the same brushes in the same order: what differs in the BSP is its entity text.

Which layer a thing is in is its kind, for now (4.3 gives each stage its own layer, when the stages work on the map in memory):
  worldspawn's brushes lie in this order, the terrain's, then the buildings' stand-ins (`aces/buildings-standin`, and the hulls among them), then the ring's, which
  are the rest from the last of the buildings' on (or from the first brush of the ring's texture, when there are no buildings');
  a `misc_model` of mapobjects/rails is track, any other `misc_model` is a building, a `func_wall` of the `aces/bridge-` textures is a bridge,
  and the rest (an `info_null`) is the terrain's.
"""
import re

LAYERS = (("terrain", 0), ("ring", 1), ("buildings", 2), ("bridges", 3), ("track", 4))  # name, sort index: the order TrenchBroom lists them in
ID = {name: str(i + 1) for i, (name, _) in enumerate(LAYERS)}
FILE_ORDER = ("terrain", "buildings", "ring")  # the order of worldspawn's brushes, which the layers' file order keeps
BUILDINGS = ("aces/buildings-standin", "common/hull")


def split(lines):
    """The map's entities, each `[header, keys, brushes]`: the `// entity` comment, the lines of key-values, and the brushes as lists of lines."""
    entities = []
    i = 0
    n = len(lines)
    preamble = []
    while i < n:
        header = None
        while i < n and lines[i].startswith("//"):
            if not entities and not lines[i].startswith("// entity"):
                preamble.append(lines[i])  # // Game: and // Format:, before worldspawn
            header = lines[i]
            i += 1
        if i >= n or lines[i].strip() != "{":
            if i < n and not lines[i].strip():
                i += 1
                continue
            raise ValueError("a .map entity is to open with {, at line %d" % (i + 1))
        i += 1
        keys, brushes = [], []
        while lines[i].strip() != "}":
            if lines[i].startswith("//"):
                i += 1
            elif lines[i].strip() == "{":
                start = i
                while lines[i].strip() != "}":
                    i += 1
                i += 1
                brushes.append(lines[start:i])
            else:
                keys.append(lines[i])
                i += 1
        i += 1
        entities.append([header, keys, brushes])
    return entities, preamble


def value(keys, name):
    prefix = '"%s" "' % name
    for line in keys:
        if line.startswith(prefix):
            return line[len(prefix):].rstrip()[:-1]
    return None


def textures(brush):
    return {line.rsplit(")", 1)[1].split()[0] for line in brush if line.startswith("(")}


def brush_layers(brushes, name):
    """The layer of each of worldspawn's brushes, by the order in which the stages laid them."""
    kinds = [textures(b) for b in brushes]
    stand = [i for i, t in enumerate(kinds) if t & set(BUILDINGS) and "aces/buildings-standin" in t]
    ring = [i for i, t in enumerate(kinds) if any(x.endswith("/ring") for x in t)]
    first_building = stand[0] if stand else None
    last_building = stand[-1] if stand else None
    first_ring = (last_building + 1) if stand else (ring[0] if ring else len(brushes))
    out = []
    for i in range(len(brushes)):
        if first_building is not None and first_building <= i <= last_building:
            out.append("buildings")
        elif i >= first_ring:
            out.append("ring")
        else:
            out.append("terrain")
    return out


def entity_layer(keys, brushes):
    classname = value(keys, "classname")
    model = value(keys, "model") or ""
    if classname == "misc_model":
        return "track" if "/rails/" in model else "buildings"
    if classname == "func_wall" and any(x.startswith("aces/bridge-") for b in brushes for x in textures(b)):
        return "bridges"
    return "terrain"


def put(text_lines, entities, out):
    n = 0
    for header, keys, brushes in entities:
        out.append("// entity %d\n{\n" % n)
        out.extend(keys)
        for number, brush in enumerate(brushes):
            out.append("// brush %d\n" % number)
            out.extend(brush)
        out.append("}\n")
        n += 1


def apply(text, name):
    """The map `text` of `name`, in layers. A map that holds layers already is left as it is."""
    lines = text.splitlines(keepends=True)
    entities, preamble = split(lines)
    if not entities or value(entities[0][1], "classname") != "worldspawn":
        raise ValueError("a .map is to open with worldspawn")
    if any(value(k, "_tb_type") for _, k, _ in entities):
        return text
    world = entities[0]
    which = brush_layers(world[2], name)
    held = {layer: [] for layer in FILE_ORDER}
    for brush, layer in zip(world[2], which):
        held[layer].append(brush)
    rest = []
    used = set(layer for layer in FILE_ORDER if held[layer])
    for header, keys, brushes in entities[1:]:
        layer = entity_layer(keys, brushes)
        used.add(layer)
        keys = keys[:1] + ['"_tb_layer" "%s"\n' % ID[layer]] + keys[1:] if keys and keys[0].startswith('"classname"') else ['"_tb_layer" "%s"\n' % ID[layer]] + keys
        rest.append([header, keys, brushes])
    out_entities = [[None, world[1], []]]
    for layer in FILE_ORDER:
        if held[layer]:
            out_entities.append([None, group(layer), held[layer]])
    # a layer with only entities in it is still defined, and where its definition lies moves no brush
    for layer, _ in LAYERS:
        if layer in used and not held.get(layer):
            out_entities.append([None, group(layer), []])
    out_entities += rest
    out = list(preamble)
    put(lines, out_entities, out)
    return "".join(out)


def group(layer):
    sort = dict(LAYERS)[layer]
    return ['"classname" "func_group"\n', '"_tb_type" "_tb_layer"\n', '"_tb_name" "%s"\n' % layer, '"_tb_id" "%s"\n' % ID[layer],
            '"_tb_layer_sort_index" "%d"\n' % sort]


def apply_file(path, name):
    with open(path) as f:
        text = f.read()
    result = apply(text, name)
    if result != text:
        with open(path, "w") as f:
            f.write(result)
