"""Characterization tests for gdpc.editor against a fake GDMC HTTP server (golden fixtures + quirks)."""

from typing import Any

import cases_editor
from cases_editor import STAIRS, STONE, runScenario
from fixtures import assertFixtureUpToDate


def test_fixtures_up_to_date():
    assertFixtureUpToDate("editor", cases_editor.fixtureData())


def _requests(scenario: dict[str, Any]) -> list[str]:
    return [f"{t['request']['method']} {t['request']['path']} {t['request'].get('body') or ''}".strip() for t in scenario["transcript"]]


def test_get_block_rotates_cached_block_on_every_call():
    # Upstream bug, not reproduced by gdrc: getBlockGlobal returns a shallow copy of the cached
    # block and getBlock rotates its states in place, so the cached block turns a bit further on
    # every call.
    ops = [("getBlock", {"position": [0, 0, 0]})] * 4
    scenario = runScenario({"caching": True, "transform": {"translation": [4, 0, 0], "rotation": 1}}, ops)
    facings = [dict(op["result"]["states"])["facing"] for op in scenario["ops"]]
    assert facings == ["west", "south", "east", "north"]
    assert len(scenario["transcript"]) == 1


def test_get_block_rotates_buffered_block_on_every_call():
    # Same upstream bug through the buffer: what is eventually sent depends on how often it was read.
    ops = [("placeBlock", {"position": [0, 0, 0], "block": STAIRS})] + [("getBlock", {"position": [0, 0, 0]})] * 2
    scenario = runScenario({"buffering": True, "transform": {"rotation": 1}}, ops)
    assert [dict(op["result"]["states"])["facing"] for op in scenario["ops"][1:]] == ["north", "west"]
    assert '"facing":"west"' in _requests(scenario)[0]


def test_cache_lookups_do_not_refresh_recency():
    # OrderedDict.get bypasses OrderedByLookupDict.__getitem__, so the cache evicts by write order.
    ops = [("getBlockGlobal", {"position": [x, 0, 0]}) for x in (0, 1, 0, 2, 0, 1)]
    scenario = runScenario({"caching": True, "cacheLimit": 2}, ops)
    assert [r.split("&")[0] for r in _requests(scenario)] == ["GET /blocks?x=0", "GET /blocks?x=1", "GET /blocks?x=2", "GET /blocks?x=0", "GET /blocks?x=1"]


def test_buffered_flushes_always_send_initial_do_block_updates():
    ops = [
        ("set", {"property": "doBlockUpdates", "value": False}),
        ("placeBlock", {"position": [0, 0, 0], "block": STONE}),
        ("flushBuffer", {}),
    ]
    scenario = runScenario({"buffering": True}, ops)
    assert _requests(scenario)[0].startswith("PUT /blocks?doBlockUpdates=True&spawnDrops=False ")


def test_set_build_area_sends_exclusive_end():
    scenario = runScenario({}, [("setBuildArea", {"box": {"offset": [0, 0, 0], "size": [4, 5, 6]}})])
    assert _requests(scenario)[0] == "POST /command setbuildarea 0 0 0 4 5 6"


def test_placing_above_cached_world_slice_raises_after_placing():
    ops = [
        ("loadWorldSlice", {"rect": {"offset": [0, 0], "size": [4, 4]}, "cache": True}),
        ("placeBlocksGlobal", {"positions": [[0, 32, 0], [1, 0, 0]], "block": STONE}),
        ("get", {"property": "buffering"}),
        ("getBlockGlobal", {"position": [0, 32, 0]}),
    ]
    scenario = runScenario({"caching": True}, ops)
    assert scenario["ops"][1]["error"] == "IndexError"
    # Buffering is left on, the block was buffered and cached; nothing was sent until the final flush.
    assert scenario["ops"][2]["result"] is True
    assert scenario["ops"][3]["result"]["id"] == "minecraft:stone"
    assert _requests(scenario)[1:] == ['PUT /blocks?doBlockUpdates=True&spawnDrops=False [{"x":0,"y":32,"z":0,"id":"minecraft:stone"}]']


def test_placing_below_cached_world_slice_marks_top_layer():
    ops = [
        ("loadWorldSlice", {"rect": {"offset": [0, 0], "size": [4, 4]}, "cache": True}),
        ("placeBlockGlobal", {"position": [1, -17, 2], "block": STONE}),
        ("worldSliceDecay", {}),
    ]
    scenario = runScenario({}, ops)
    assert scenario["ops"][2]["result"]["set"] == [[1, 47, 2]]


def test_push_transform_mutates_the_previous_transform_object():
    # Upstream aliasing, not reproducible in gdrc: pushTransform applies `@=` to the live transform
    # object, then restores a deep copy, so a reference taken before ends up changed.
    from gdpc.editor import Editor
    from gdpc.transform import Transform

    editor = Editor(Transform(rotation=1), retries=0, host="http://127.0.0.1:9")
    before = editor.transform
    with editor.pushTransform(Transform(rotation=2)):
        pass
    assert before.rotation == 3
    assert editor.transform.rotation == 1
    assert before is not editor.transform
