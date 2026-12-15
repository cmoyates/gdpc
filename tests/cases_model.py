"""Golden fixture scenarios for gdpc.model, run on the editor's fake GDMC server.

Each ``model`` operation constructs a Model and runs a script of actions on it (``get``, ``set``,
``blocks``, ``build``), returning each action's result; an exception ends the script and is
recorded as the operation's error.
"""

from __future__ import annotations

from copy import deepcopy
from typing import Any

from gdpc.block import Block
from gdpc.model import Model

import cases_editor as ce
from cases_block import _blockJson
from cases_editor import CHEST, DIRT, STAIRS, STONE


def _optionalBlock(spec: dict[str, Any] | None) -> Block | None:
    return None if spec is None else ce._block(spec) # type: ignore[return-value]


def _optionalBlockJson(block: Block | None) -> Any:
    return None if block is None else _blockJson(block)


class ModelRunner(ce._Runner):
    def runExtra(self, op: str, args: dict[str, Any]) -> Any:
        assert op == "model", op
        blocks = args.get("blocks")
        model = Model(tuple(args["size"]), None if blocks is None else [_optionalBlock(b) for b in blocks])
        results = []
        for action in args["actions"]:
            kind = action[0]
            if kind == "get":
                results.append(_optionalBlockJson(model.getBlock(tuple(action[1]))))
            elif kind == "set":
                model.setBlock(tuple(action[1]), _optionalBlock(action[2]))
                results.append(None)
            elif kind == "blocks":
                results.append([_optionalBlockJson(b) for b in model.blocks])
            elif kind == "size":
                results.append(list(model.size))
            elif kind == "build":
                spec = action[1]
                transform = ce._transform(spec["transform"]) if "transform" in spec else None
                substitutions = {key: value for key, value in spec.get("substitutions", [])}
                assert self.editor is not None
                transformBefore = deepcopy(self.editor.transform)
                self.runModuleFunction(lambda editor: model.build(editor, transform, substitutions, spec.get("replace")), {}, False)
                assert self.editor.transform == transformBefore
                results.append(None)
            else:
                msg = f"unknown model action {kind}"
                raise ValueError(msg)
        return results


SMALL = [STONE, None, STAIRS, {"id": None}, CHEST, DIRT]


def _ops() -> list[tuple[str, dict[str, Any]]]:
    return [
        ("model", {"size": [2, 1, 2], "actions": [["size"], ["blocks"], ["get", [1, 0, 1]], ["build", {}]]}),
        ("model", {"size": [3, 1, 2], "blocks": SMALL, "actions": [
            ["get", [0, 0, 0]], ["get", [1, 0, 1]], ["get", [2, 0, 1]],
            ["get", [0, 0, -1]], ["get", [0, 0, 2]], ["get", [-1, 0, 0]],
            ["set", [0, 0, 1], DIRT], ["set", [0, 0, -1], STONE], ["blocks"],
        ]}),
        ("model", {"size": [2, 1, 1], "actions": [["get", [2, 0, 0]]]}),
        ("model", {"size": [2, 1, 1], "actions": [["get", [-3, 0, 0]]]}),
        ("model", {"size": [2, 1, 1], "actions": [["set", [0, 0, 2], STONE]]}),
        ("model", {"size": [2, 2, 2], "blocks": SMALL, "actions": []}),
        ("model", {"size": [-1, 2, 1], "actions": [["size"], ["blocks"]]}),
        ("model", {"size": [-1, 2, 1], "blocks": [], "actions": [["blocks"]]}),
        ("model", {"size": [3, 1, 2], "blocks": SMALL, "actions": [["build", {}]]}),
        ("model", {"size": [3, 1, 2], "blocks": SMALL, "actions": [["build", {"transform": {"translation": [5, 0, 5], "rotation": 2}}]]}),
        ("model", {"size": [3, 1, 2], "blocks": SMALL, "actions": [["build", {"substitutions": [["minecraft:stone", "minecraft:gold_block"], [None, "minecraft:glass"], ["minecraft:oak_stairs", "minecraft:spruce_stairs"]]}]]}),
        ("model", {"size": [3, 1, 2], "blocks": SMALL, "actions": [["build", {"replace": ["minecraft:air", "minecraft:oak_log"]}]]}),
        ("model", {"size": [1, 2, 1], "blocks": [STAIRS, CHEST], "actions": [["build", {"transform": {"flip": [True, False, False]}, "replace": "minecraft:stone"}]]}),
    ]


def scenarios() -> list[tuple[str, dict[str, Any], list[tuple[str, dict[str, Any]]]]]:
    return [
        ("identity", {}, _ops()),
        ("transformed", {"transform": {"translation": [10, 0, -5], "rotation": 1, "flip": [False, False, True]}}, _ops()),
        ("buffered", {"buffering": True, "caching": True}, _ops()),
    ]


def fixtureData() -> dict[str, Any]:
    return {"scenarios": {name: ce.runScenario(settings, ops, ModelRunner) for name, settings, ops in scenarios()}}
