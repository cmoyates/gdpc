"""Golden fixture scenarios for gdpc.editor_tools, run on the editor's fake GDMC server.

``flood_search_3D`` visits neighbors in set order, which gdrc does not reproduce, so its
operations are marked ``unordered``: the Rust tests compare their requests as multisets. Its
result (a set) is recorded sorted.
"""

from __future__ import annotations

import warnings
from typing import Any

from gdpc import editor_tools

import cases_editor as ce
from cases_editor import CHEST


def _convert(args: dict[str, Any]) -> dict[str, Any]:
    kwargs: dict[str, Any] = {}
    for key, value in args.items():
        if key == "unordered":
            continue
        if key == "block":
            kwargs[key] = None if value is None else ce._block(value)
        elif key == "boundingBox":
            kwargs[key] = ce._box(value)
        elif key == "items":
            kwargs[key] = [tuple(tuple(part) if isinstance(part, list) else part for part in item) for item in value]
        elif isinstance(value, list):
            kwargs[key] = tuple(value)
        else:
            kwargs[key] = value
    return kwargs


def _resultJson(value: Any) -> Any:
    if isinstance(value, set):
        return sorted([list(map(int, p)) for p in value])
    if hasattr(value, "offset") and hasattr(value, "size"):
        return {"offset": list(map(int, value.offset)), "size": list(map(int, value.size))}
    return value


class EditorToolsRunner(ce._Runner):
    def runExtra(self, op: str, args: dict[str, Any]) -> Any:
        with warnings.catch_warnings():
            warnings.simplefilter("ignore", DeprecationWarning)
            result = self.runModuleFunction(getattr(editor_tools, op), _convert(args), bool(args.get("unordered")))
        return _resultJson(result)


EMPTY = {"id": None}


def _ops() -> list[tuple[str, dict[str, Any]]]:
    return [
        ("centerBuildAreaOnPlayer", {"size": [10, 10, 10]}),
        ("centerBuildAreaOnPlayer", {"size": [11, 5, 3]}),
        ("centerBuildAreaOnPlayer", {"size": [0, 1, 2]}),
        ("flood_search_3D", {"origin": [0, 0, 0], "boundingBox": {"offset": [-1, 0, -1], "size": [4, 2, 4]}, "search_block_ids": ["minecraft:stone", "minecraft:air", "minecraft:oak_log", "minecraft:oak_stairs"], "unordered": True}),
        ("flood_search_3D", {"origin": [1, 0, 0], "boundingBox": {"offset": [0, 0, 0], "size": [3, 3, 3]}, "search_block_ids": ["minecraft:chest", "minecraft:oak_stairs", "minecraft:stone"], "diagonal": True, "depth": 1, "unordered": True}),
        ("flood_search_3D", {"origin": [1, 0, 0], "boundingBox": {"offset": [0, 0, 0], "size": [2, 2, 2]}, "search_block_ids": ["minecraft:glass"], "unordered": True}),
        ("placeSign", {"position": [1, 2, 3]}),
        ("placeSign", {"position": [1, 2, 3], "wood": "spruce", "rotation": "5", "frontLine1": "Hello", "frontLine3": "it's \"me\"", "frontColor": "red", "frontIsGlowing": True, "backLine2": "back", "backColor": "blue", "isWaxed": True}),
        ("placeSign", {"position": [0, 0, 0], "wall": True, "facing": "east", "rotation": "9", "backIsGlowing": True}),
        ("placeSign", {"position": [0, 0, 0], "wood": "dark_oak", "facing": "west", "rotation": 7}),
        ("placeLectern", {"position": [4, 5, 6]}),
        ("placeLectern", {"position": [4, 5, 6], "facing": "east", "bookData": "{title: \"T\", pages: ['\"a\"']}", "page": 2}),
        ("placeContainerBlock", {"position": [0, 1, 0]}),
        ("placeContainerBlock", {"position": [0, 1, 0], "block": CHEST, "items": [[[0, 0], "minecraft:apple"], [[8, 2], "minecraft:stone", 64]]}),
        ("placeContainerBlock", {"position": [2, 0, 0], "block": {"id": "minecraft:hopper", "states": [["facing", "down"]]}, "items": [[[4, 0], "minecraft:iron_ingot", 3]]}),
        ("placeContainerBlock", {"position": [1, 0, 0], "block": {"id": "minecraft:chest"}, "replace": False}),
        ("placeContainerBlock", {"position": [0, 0, 0], "block": {"id": "minecraft:chest"}, "replace": False}),
        ("placeContainerBlock", {"position": [0, 0, 0], "block": EMPTY}),
        ("placeContainerBlock", {"position": [0, 0, 0], "block": {"id": "minecraft:stone"}}),
        ("placeContainerBlock", {"position": [0, 0, 0], "block": {"id": "chest"}}),
        ("placeContainerBlock", {"position": [3, 0, 0], "block": {"id": "minecraft:furnace"}, "items": [[[2, 0], "minecraft:coal"], [[3, 0], "minecraft:coal"]]}),
        ("setContainerItem", {"position": [1, 0, 0], "itemPosition": [3, 1], "item": "minecraft:diamond"}),
        ("setContainerItem", {"position": [1, 0, 0], "itemPosition": [0, 0], "item": "minecraft:diamond", "amount": 5}),
        ("setContainerItem", {"position": [0, 0, 0], "itemPosition": [0, 0], "item": "minecraft:diamond"}),
        ("setContainerItem", {"position": [1, 0, 0], "itemPosition": [9, 0], "item": "minecraft:diamond"}),
        ("getOptimalFacingDirection", {"pos": [0, 0, 0]}),
        ("getOptimalFacingDirection", {"pos": [2, 3, 1]}),
        ("getOptimalFacingDirection", {"pos": [5, 1, 7]}),
    ]


def scenarios() -> list[tuple[str, dict[str, Any], list[tuple[str, dict[str, Any]]]]]:
    return [
        ("identity", {}, _ops()),
        ("transformed", {"transform": {"translation": [10, 0, -5], "rotation": 1, "flip": [True, False, False]}}, _ops()),
        ("buffered", {"buffering": True, "transform": {"rotation": 3}}, _ops()),
    ]


def fixtureData() -> dict[str, Any]:
    return {"scenarios": {name: ce.runScenario(settings, ops, EditorToolsRunner) for name, settings, ops in scenarios()}}
