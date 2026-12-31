"""Checks that the mod can read supporters.json and namestyles.json as they are written."""
import json
import re
import sys

UUID = re.compile(r"[0-9a-fA-F]{8}-([0-9a-fA-F]{4}-){3}[0-9a-fA-F]{12}")
COLOR = re.compile(r"#[0-9a-fA-F]{6}")
EFFECTS = {"solid", "gradient", "rainbow", "fade", "neon", "pop", "gummy", "prism", "blink", "glitch"}
# those that have no usual color
NEED_COLOR = {"solid", "gradient", "fade"}
FORMATS = ("bold", "italic", "underline", "strikethrough")

errors = []


def check(ok, where, message):
    if not ok:
        errors.append(f"{where}: {message}")
    return ok


def entries(file, field):
    """The objects of the list of a file, each one with where it is."""
    try:
        with open(file, encoding="utf-8") as opened:
            data = json.load(opened)
    except (OSError, ValueError) as problem:
        check(False, file, f"cannot be read: {problem}")
        return {}, []
    if not check(isinstance(data, dict) and isinstance(data.get(field), list), file, f'needs a list "{field}"'):
        return {}, []
    listed = [(f"{file} {field}[{index}]", entry) for index, entry in enumerate(data[field])]
    return data, [(where, entry) for where, entry in listed if check(isinstance(entry, dict), where, "is not an object")]


def check_uuid(where, entry, seen):
    uuid = entry.get("uuid")
    if check(isinstance(uuid, str) and UUID.fullmatch(uuid), where, 'needs a "uuid" with dashes'):
        check(uuid.lower() not in seen, where, f"the uuid {uuid} is twice")
        seen.add(uuid.lower())


def check_effect(where, effect):
    if not check(isinstance(effect, dict) and effect.get("type") in EFFECTS, where, f"unknown effect: {effect}"):
        return
    colors = effect.get("colors", [effect["color"]] if "color" in effect else [])
    if check(isinstance(colors, list), where, '"colors" is a list'):
        check(colors or effect["type"] not in NEED_COLOR, where, f'{effect["type"]} needs a color')
        for color in colors:
            check(isinstance(color, str) and COLOR.fullmatch(color), where, f"a color is #RRGGBB, not {color}")
    for number in ("speed", "every", "duration", "letters"):
        check(isinstance(effect.get(number, 0), (int, float)), where, f'"{number}" is a number')
    check(effect.get("every", 1) != 0, where, '"every" has to be more than 0')
    check(effect.get("direction", "left") in ("left", "right"), where, '"direction" is "left" or "right"')


def check_style(where, style, shared):
    if isinstance(style, str):
        check(style in shared, where, f'there is no style "{style}" in "styles"')
        return
    if not check(isinstance(style, dict), where, 'needs a "style"'):
        return
    for name in FORMATS:
        check(isinstance(style.get(name, False), bool), where, f'"{name}" is true or false')
    effects = style.get("effects", [])
    if check(isinstance(effects, list), where, '"effects" is a list'):
        for effect in effects:
            check_effect(where, effect)


def check_supporters():
    seen = set()
    for where, supporter in entries("supporters.json", "supporters")[1]:
        check_uuid(where, supporter, seen)
        check(isinstance(supporter.get("discord"), str), where, 'needs a "discord"')


def check_styles():
    data, players = entries("namestyles.json", "players")
    shared = data.get("styles", {})
    if not check(isinstance(shared, dict), "namestyles.json", '"styles" is an object'):
        shared = {}
    for name, style in shared.items():
        check_style(f"namestyles.json styles.{name}", style, {})
    seen = set()
    for where, player in players:
        check_uuid(where, player, seen)
        check(isinstance(player.get("name"), str) and player["name"], where, 'needs a "name"')
        check(isinstance(player.get("display", ""), str), where, '"display" is a text')
        check_style(where, player.get("style"), shared)


check_supporters()
check_styles()
for error in errors:
    print(f"::error::{error}")
print("All good" if not errors else f"{len(errors)} errors")
sys.exit(1 if errors else 0)
