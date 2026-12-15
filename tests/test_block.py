"""Characterization tests for gdpc.block (golden fixtures + named quirks)."""

from gdpc.block import Block

import cases_block
from fixtures import assertFixtureUpToDate


def test_fixtures_up_to_date():
    assertFixtureUpToDate("block", cases_block.fixtureData())


def test_nothing_block_renders_empty():
    assert str(Block(None, {"facing": "north"}, "{x:1}")) == ""
    assert str(Block("", {"facing": "north"})) == ""


def test_str_appends_data_without_separator():
    assert str(Block("minecraft:chest", {"facing": "south"}, "{Items:[]}")) == "minecraft:chest[facing=south]{Items:[]}"


def test_transform_flips_before_rotating():
    b = Block("minecraft:oak_stairs", {"facing": "east"}).transformed(1, (True, False, False))
    assert b.states["facing"] == "north"  # east -flip x-> west -rotate 1-> north


def test_half_is_flipped_only_for_bottom_and_top():
    assert Block("x", {"half": "lower"}).transformed(0, (False, True, False)).states["half"] == "lower"
    assert Block("x", {"half": "top"}).transformed(0, (False, True, False)).states["half"] == "bottom"
