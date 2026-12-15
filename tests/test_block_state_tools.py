"""Characterization tests for gdpc.block_state_tools (golden fixtures + named quirks)."""

import pytest

import cases_block_state_tools
from fixtures import assertFixtureUpToDate
from gdpc import block_state_tools as bst


def test_fixtures_up_to_date():
    assertFixtureUpToDate("block_state_tools", cases_block_state_tools.fixtureData())


def test_unknown_strings_pass_through_transforms():
    assert bst.rotateFacing("sideways", 1) == "sideways"
    assert bst.rotateAxis("w", 1) == "w"
    assert bst.invertHalf("lower") == "lower"


def test_lookups_raise_on_unknown_strings():
    with pytest.raises(KeyError):
        bst.facingToVector("sideways")
    with pytest.raises(ValueError):
        bst.vectorToFacing((1, 1, 0))


def test_rotation_state_parsing_is_lenient_like_int():
    # int() accepts signs and surrounding whitespace; results wrap modulo 16.
    assert bst.rotateRotation(" 7 ", 0) == "7"
    assert bst.rotateRotation("-1", 0) == "15"
    assert bst.rotateRotation("16", 1) == "4"
    with pytest.raises(ValueError):
        bst.rotateRotation("abc", 0)


def test_vector_to_facing_uses_signs_only():
    assert bst.vectorToFacing((0, -7, 0)) == "down"
    assert bst.vectorToAxis((5, 0, 0)) == "x"
