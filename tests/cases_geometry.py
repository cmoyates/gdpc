"""Golden fixture scenarios for gdpc.geometry, run on the editor's fake GDMC server.

Every operation calls one geometry function with a buffering editor and then flushes, so each
call's blocks arrive in one request (plus any replace lookups before it). Shapes that gdrc yields
in a different order than gdpc's sets (cylinders, lines wider than 1) are marked ``unordered`` and
use single blocks, so the Rust tests can compare their blocks as multisets.
"""

from __future__ import annotations

from typing import Any

from gdpc import geometry
from gdpc.vector_tools import Rect

import cases_editor as ce
from cases_editor import CHEST, DIRT, GLASS, NOTHING, STAIRS, STONE


def _convert(args: dict[str, Any]) -> dict[str, Any]:
    kwargs: dict[str, Any] = {}
    for key, value in args.items():
        if key == "unordered":
            continue
        if key in ("block", "block1", "block2"):
            kwargs[key] = None if value is None else ce._block(value)
        elif key == "box":
            kwargs[key] = ce._box(value)
        elif key == "rect":
            kwargs[key] = Rect(value["offset"], value["size"])
        elif key == "points":
            kwargs[key] = [tuple(p) for p in value]
        elif isinstance(value, list) and key != "replace":
            kwargs[key] = tuple(value)
        else:
            kwargs[key] = value
    return kwargs


class GeometryRunner(ce._Runner):
    def runExtra(self, op: str, args: dict[str, Any]) -> Any:
        return self.runModuleFunction(getattr(geometry, op), _convert(args), bool(args.get("unordered")))


PALETTE = {"palette": [STONE, DIRT, STAIRS]}


def _calls() -> list[tuple[str, dict[str, Any]]]:
    return [
        ("placeCuboid", {"first": [0, 0, 0], "last": [2, 1, -1], "block": STAIRS}),
        ("placeCuboid", {"first": [3, 3, 3], "last": [1, 2, 3], "block": PALETTE}),
        ("placeCuboid", {"first": [0, 0, 0], "last": [1, 0, 1], "block": GLASS, "replace": "minecraft:stone"}),
        ("placeCuboid", {"first": [0, 1, 0], "last": [1, 1, 1], "block": GLASS, "replace": ["minecraft:air", "minecraft:chest"]}),
        ("placeCuboidHollow", {"first": [0, 0, 0], "last": [2, 2, 2], "block": STONE}),
        ("placeCuboidHollow", {"first": [0, 0, 0], "last": [3, 0, 1], "block": PALETTE}),
        ("placeCuboidWireframe", {"first": [0, 0, 0], "last": [2, 1, 3], "block": STAIRS}),
        ("placeBox", {"box": {"offset": [1, 2, 3], "size": [2, 2, 2]}, "block": CHEST}),
        ("placeBox", {"box": {"offset": [1, 2, 3], "size": [2, 0, 2]}, "block": STONE}),
        ("placeBox", {"box": {"offset": [0, 0, 0], "size": [-2, 1, 1]}, "block": STONE}),
        ("placeBoxHollow", {"box": {"offset": [0, 0, 0], "size": [3, 3, 3]}, "block": DIRT}),
        ("placeBoxHollow", {"box": {"offset": [0, 0, 0], "size": [0, 3, 3]}, "block": DIRT}),
        ("placeBoxWireframe", {"box": {"offset": [-1, 0, -1], "size": [3, 2, 3]}, "block": PALETTE}),
        ("placeRect", {"rect": {"offset": [0, 0], "size": [3, 2]}, "y": 5, "block": STONE}),
        ("placeRect", {"rect": {"offset": [0, 0], "size": [0, 2]}, "y": 5, "block": STONE}),
        ("placeRectOutline", {"rect": {"offset": [2, -2], "size": [3, 3]}, "y": -1, "block": STAIRS}),
        ("placeCheckeredCuboid", {"first": [0, 0, 0], "last": [2, 1, 2], "block1": STONE}),
        ("placeCheckeredCuboid", {"first": [2, 0, 0], "last": [0, 0, 2], "block1": STONE, "block2": DIRT}),
        ("placeCheckeredBox", {"box": {"offset": [5, 5, 5], "size": [2, 2, 2]}, "block1": STAIRS, "block2": GLASS}),
        ("placeCheckeredBox", {"box": {"offset": [0, 0, 0], "size": [-2, 2, 2]}, "block1": STONE}),
        ("placeCheckeredBox", {"box": {"offset": [0, 0, 0], "size": [2, 1, 1]}, "block1": STONE, "block2": NOTHING, "replace": "minecraft:stone"}),
        ("placeStripedCuboid", {"first": [0, 0, 0], "last": [2, 1, 1], "block1": STONE, "block2": None}),
        ("placeStripedCuboid", {"first": [0, 0, 0], "last": [1, 2, 1], "block1": STONE, "block2": DIRT, "axis": 1}),
        ("placeStripedBox", {"box": {"offset": [1, 1, 1], "size": [2, 2, 3]}, "block1": STAIRS, "block2": GLASS, "axis": 2}),
        ("placeStripedBox", {"box": {"offset": [0, 0, 0], "size": [3, 1, 1]}, "block1": PALETTE, "block2": {"palette": [GLASS, CHEST]}}),
        ("placeStripedBox", {"box": {"offset": [0, 0, 0], "size": [1, 1, 1]}, "block1": STONE, "axis": 3}),
        ("placeLine", {"first": [0, 0, 0], "last": [5, 2, -3], "block": PALETTE}),
        ("placeLine", {"first": [0, 0, 0], "last": [0, 0, 0], "block": STAIRS}),
        ("placeLine", {"first": [0, 0, 0], "last": [4, 1, 0], "block": STONE, "width": 2, "unordered": True}),
        ("placeLineSequence", {"points": [[0, 0, 0], [3, 0, 0], [3, 2, 2]], "block": PALETTE}),
        ("placeLineSequence", {"points": [[0, 0, 0], [2, 0, 0], [2, 0, 2]], "block": STAIRS, "closed": True}),
        ("placeLineSequence", {"points": [[1, 1, 1]], "block": STONE, "closed": True}),
        ("placeCylinder", {"baseCenter": [0, 0, 0], "diameters": 5, "length": 2, "block": STONE, "unordered": True}),
        ("placeCylinder", {"baseCenter": [1, 2, 3], "diameters": [4, 3], "length": 3, "block": STAIRS, "axis": 0, "tube": True, "unordered": True}),
        ("placeCylinder", {"baseCenter": [0, 0, 0], "diameters": [5, 5], "length": 3, "block": DIRT, "axis": 2, "hollow": True, "unordered": True}),
        ("placeFittingCylinder", {"corner1": [0, 0, 0], "corner2": [4, 2, 4], "block": STONE, "unordered": True}),
        ("placeFittingCylinder", {"corner1": [4, 0, 0], "corner2": [0, 3, 5], "block": STAIRS, "axis": 0, "hollow": True, "unordered": True}),
        ("placeSphere", {"center": [0, 0, 0], "diameter": 3, "block": PALETTE}),
        ("placeSphere", {"center": [2, 2, 2], "diameter": 4, "block": STAIRS, "hollow": True}),
        ("placeFittingSphere", {"corner1": [0, 0, 0], "corner2": [3, 3, 3], "block": STONE}),
        ("placeEllipsoid", {"center": [0, 0, 0], "diameters": [3, 2, 4], "block": PALETTE}),
        ("placeEllipsoid", {"center": [0, 0, 0], "diameters": [5, 3, 3], "block": DIRT, "hollow": True}),
        ("placeFittingEllipsoid", {"corner1": [0, 0, 0], "corner2": [4, 2, 3], "block": STAIRS}),
        ("placeFittingEllipsoid", {"corner1": [3, 0, 3], "corner2": [0, 3, 0], "block": STONE, "hollow": True}),
    ]


def scenarios() -> list[tuple[str, dict[str, Any], list[tuple[str, dict[str, Any]]]]]:
    return [
        ("identity", {"buffering": True, "bufferLimit": 4096}, _calls()),
        ("transformed", {"buffering": True, "bufferLimit": 4096, "transform": {"translation": [10, 0, -5], "rotation": 1, "flip": [False, False, True]}}, _calls()),
    ]


def fixtureData() -> dict[str, Any]:
    return {"scenarios": {name: ce.runScenario(settings, ops, GeometryRunner) for name, settings, ops in scenarios()}}
