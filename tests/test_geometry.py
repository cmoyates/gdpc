"""Characterization tests for gdpc.geometry on the editor's fake GDMC server (golden fixtures + quirks)."""

import cases_geometry
from cases_editor import STONE, runScenario
from cases_geometry import GeometryRunner
from fixtures import assertFixtureUpToDate


def test_fixtures_up_to_date():
    assertFixtureUpToDate("geometry", cases_geometry.fixtureData())


def _bodies(scenario):
    return [t["request"].get("body") for t in scenario["transcript"]]


def test_place_box_with_negative_size_places_mirrored_box():
    # Quirk: placeBox only skips zero sizes; Box.between(begin, end - 1) reorders the corners.
    scenario = runScenario({}, [("placeBox", {"box": {"offset": [0, 0, 0], "size": [-2, 1, 1]}, "block": STONE})], GeometryRunner)
    assert _bodies(scenario) == ['[{"x":-3,"y":0,"z":0,"id":"minecraft:stone"},{"x":-2,"y":0,"z":0,"id":"minecraft:stone"},{"x":-1,"y":0,"z":0,"id":"minecraft:stone"},{"x":0,"y":0,"z":0,"id":"minecraft:stone"}]']


def test_checkered_box_with_negative_size_places_nothing():
    scenario = runScenario({}, [("placeCheckeredBox", {"box": {"offset": [0, 0, 0], "size": [-2, 2, 2]}, "block1": STONE})], GeometryRunner)
    assert scenario["transcript"] == []


def test_striped_box_with_invalid_axis_raises():
    scenario = runScenario({}, [("placeStripedBox", {"box": {"offset": [0, 0, 0], "size": [1, 1, 1]}, "block1": STONE, "axis": 3})], GeometryRunner)
    assert scenario["ops"][0]["error"] == "IndexError"
