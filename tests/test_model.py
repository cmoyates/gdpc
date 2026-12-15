"""Characterization tests for gdpc.model (golden fixtures + quirks)."""

import pytest

import cases_model
from cases_editor import runScenario
from cases_model import ModelRunner
from fixtures import assertFixtureUpToDate
from gdpc.block import Block
from gdpc.model import Model


def test_fixtures_up_to_date():
    assertFixtureUpToDate("model", cases_model.fixtureData())


def test_positions_are_not_bounds_checked_per_axis():
    # Quirk: the flat index is computed without checking each axis, and negative indices wrap.
    model = Model((3, 1, 2), [Block(str(i)) for i in range(6)])
    assert model.getBlock((0, 0, 2)).id == "2" # == (1, 0, 0)
    assert model.getBlock((0, 0, -1)).id == "5" # == (2, 0, 1)
    with pytest.raises(IndexError):
        model.getBlock((3, 0, 0))


def test_negative_size_model_is_empty_and_rejects_blocks():
    assert Model((-1, 2, 1)).blocks == []
    with pytest.raises(ValueError, match="number of blocks"):
        Model((-1, 2, 1), [])


def test_substitutions_can_fill_nothing_blocks():
    ops = [("model", {"size": [1, 1, 2], "blocks": [None, {"id": None}], "actions": [["build", {"substitutions": [[None, "minecraft:glass"]]}]]})]
    scenario = runScenario({}, ops, ModelRunner)
    assert [t["request"]["body"] for t in scenario["transcript"]] == ['[{"x":0,"y":0,"z":1,"id":"minecraft:glass"}]']
