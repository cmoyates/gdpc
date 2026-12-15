"""Characterization tests for gdpc.lookup (golden fixtures + named quirks)."""

import warnings

import pytest

import cases_lookup
from fixtures import assertFixtureUpToDate

with warnings.catch_warnings():
    warnings.simplefilter("ignore", DeprecationWarning)
    from gdpc import lookup


def test_fixtures_up_to_date():
    assertFixtureUpToDate("lookup", cases_lookup.fixtureData())


def test_variate_none_variation_without_extension_becomes_none_string():
    assert "minecraft:None" in lookup.variate(["oak", None])


def test_sets_are_used_as_variate_input():
    assert lookup.variate(lookup.SAND_TYPES, "sand", namespace=None) == {"red_sand", "sand"}


def test_variate_none_with_none_extension_raises():
    with pytest.raises(TypeError):
        lookup.variate([None], [None])
