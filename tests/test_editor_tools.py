"""Characterization tests for gdpc.editor_tools on the editor's fake GDMC server (golden fixtures + quirks)."""

import cases_editor_tools
from cases_editor import runScenario
from cases_editor_tools import EditorToolsRunner
from fixtures import assertFixtureUpToDate


def test_fixtures_up_to_date():
    assertFixtureUpToDate("editor_tools", cases_editor_tools.fixtureData())


def _lines(scenario):
    return [f"{t['request']['method']} {t['request']['path']} {t['request'].get('body') or ''}".strip() for t in scenario["transcript"]]


def test_center_build_area_floors_negative_radius():
    scenario = runScenario({}, [("centerBuildAreaOnPlayer", {"size": [0, 1, 2]})], EditorToolsRunner)
    assert _lines(scenario)[0] == "POST /command execute at @p run setbuildarea ~1 ~0 ~0 ~-1 ~0 ~0"


def test_flood_search_ignores_depth():
    args = {"origin": [1, 0, 0], "boundingBox": {"offset": [0, 0, 0], "size": [3, 3, 3]}, "search_block_ids": ["minecraft:chest", "minecraft:oak_stairs", "minecraft:stone"]}
    shallow = runScenario({}, [("flood_search_3D", {**args, "depth": 0})], EditorToolsRunner)
    deep = runScenario({}, [("flood_search_3D", args)], EditorToolsRunner)
    assert shallow["ops"][0]["result"] == deep["ops"][0]["result"]
    assert len(shallow["ops"][0]["result"]) > 1


def test_place_container_block_without_replace_only_places_over_same_block():
    # Quirk: replace=False places only where the same block ID already is.
    ops = [
        ("placeContainerBlock", {"position": [0, 0, 0], "replace": False}),
        ("placeContainerBlock", {"position": [1, 0, 0], "replace": False}),
    ]
    scenario = runScenario({}, ops, EditorToolsRunner)
    assert [line.split(" ")[0] for line in _lines(scenario)] == ["GET", "GET", "PUT"]


def test_invalid_container_item_raises_after_placing():
    ops = [("placeContainerBlock", {"position": [0, 0, 0], "items": [[[0, 0], "minecraft:apple"], [[9, 0], "minecraft:apple"]]})]
    scenario = runScenario({}, ops, EditorToolsRunner)
    assert scenario["ops"][0]["error"] == "ValueError"
    assert [line.split(" ")[0] for line in _lines(scenario)] == ["PUT", "POST"]
