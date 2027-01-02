"""The options that a map's settings may name. A section of <map>.json is the options of one of the tools, as named values: `"ground": {"cell": 184}` is
`terrainfu ground --cell 184`. Each tool's own parser says what it accepts, so a name it does not know is refused before anything is built, with
the nearest it does know."""
import argparse
import difflib
import importlib

# the section of a map's settings, and the tools' parsers it is the options of
SECTIONS = {
    "xcf": [("terrainfu", "xcf")],
    "front": [("terrainfu", "front")],
    "ground": [("terrainfu", "ground")],
    "roads": [("terrainfu", "ground")],
    "aerodromes": [("terrainfu", "aerodromes")],
    "terrain": [("terrainfu", "brushes")],
    "keys": [("terrainfu", "brushes")],
    "rail_brushes": [("terrainfu", "brushes")],
    "town": [("terrainfu", "town")],
    "ring": [("terrainfu", "ring")],
    "ring_rivers": [("terrainfu", "ring"), ("terrainfu", "ring-world")],
    "ring_sea": [("terrainfu", "ring"), ("terrainfu", "ring-world")],
    "ring_heights": [("terrainfu", "ring-heights")],
    "ring_world": [("terrainfu", "ring-world")],
    "buildings": [("sceneryfu", None)],
    "ruins": [("sceneryfu", None)],
    "blocks": [("blockfu", None)],
    "houses": [("londonfu", None)],
    "terraces": [("terracefu", None)],
}


class OptionsError(ValueError):
    pass


class _Got(Exception):
    def __init__(self, parser):
        self.parser = parser


def parser_of(program, sub):
    """The argparse parser of `program` (and of its subcommand `sub`), as it builds it, without parsing anything."""
    if program == "terrainfu":
        commands = importlib.import_module("terrainfu").COMMANDS
        module = importlib.import_module("terrainfu." + commands[sub][0])
        parser = argparse.ArgumentParser(prog="terrainfu " + sub)
        module.add_arguments(parser)
        return parser
    module = importlib.import_module(program)
    if hasattr(module, "add_arguments"):
        parser = argparse.ArgumentParser(prog=program)
        module.add_arguments(parser)
        return parser
    # terracefu alone: it builds its parser inside parse_args, so ask it for the parser and stop there; step 5 replaces it
    real = argparse.ArgumentParser.parse_args

    def grab(self, *args, **kwargs):
        raise _Got(self)

    argparse.ArgumentParser.parse_args = grab
    try:
        module.parse_args([])
    except _Got as got:
        return got.parser
    finally:
        argparse.ArgumentParser.parse_args = real
    raise OptionsError("%s builds no parser to ask" % program)


def names_of(program, sub):
    """The options of a tool, as the names that settings give them: `--front-relief` is `front_relief`."""
    parser = parser_of(program, sub)
    return {s[2:].replace("-", "_") for action in parser._actions for s in action.option_strings if s.startswith("--")}


def check(name, settings):
    """Refuses a name in a section that its tools have no option for, and a terrain whose base is above the ground that the skin's models stand on."""
    base = (settings.get("terrain") or {}).get("base")
    if settings.get("skin") and base is not None and base > 0:
        # skinfu stands each of its models at z 0: below the terrain's base that is the void, which is open to the outside, and quemap says the map leaked
        raise OptionsError("%s.json: \"terrain\" base is %s, above 0, where the skin's models stand: they would lie in the void below the terrain and the map would leak; "
                           "use a base of -64 or lower" % (name, base))
    cache = {}
    for section, targets in SECTIONS.items():
        value = settings.get(section)
        if value is None:
            continue
        if not isinstance(value, dict):
            raise OptionsError("%s.json: \"%s\" is to be named values, as {\"cell\": 184}, and not a command line" % (name, section))
        known = set()
        for target in targets:
            if target not in cache:
                cache[target] = names_of(*target)
            known |= cache[target]
        for key in value:
            if key not in known:
                near = difflib.get_close_matches(key, sorted(known), 1)
                raise OptionsError("%s.json: \"%s\" has no option \"%s\" in %s%s" % (
                    name, section, key, " or ".join(" ".join(t for t in target if t) for target in targets),
                    "; did you mean \"%s\"?" % near[0] if near else ""))
