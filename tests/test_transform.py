"""Characterization tests for gdpc.transform (golden fixtures + named quirks)."""

import pytest
from pyglm.glm import ivec3

import cases_transform
from fixtures import assertFixtureUpToDate
from gdpc.transform import Transform


def test_fixtures_up_to_date():
    assertFixtureUpToDate("transform", cases_transform.fixtureData())


def test_constructor_does_not_normalize_rotation():
    # Quirk: only the setter reduces modulo 4; an out-of-range rotation then fails on apply.
    t = Transform(rotation=5)
    assert t.rotation == 5
    with pytest.raises(ValueError):
        t.apply((1, 0, 0))
    t.rotation = 5
    assert t.rotation == 1


def test_apply_flips_then_rotates_then_translates():
    t = Transform((10, 0, 0), 1, (True, False, False))
    assert t.apply((1, 0, 0)) == ivec3(10, 0, -1)


def test_operators_match_methods():
    a = Transform((1, 2, 3), 1, (False, False, True))
    b = Transform((-4, 0, 2), 3, (True, False, False))
    assert (a @ b) == a.compose(b)
    assert (a * (5, 6, 7)) == a.apply((5, 6, 7))
    assert (~a) == a.inverted()
    c = Transform((1, 2, 3), 1, (False, False, True))
    c @= b
    assert c == a.compose(b)


def test_inverse_round_trips():
    a = Transform((1, 2, 3), 3, (True, True, False))
    assert a.invApply(a.apply((5, -6, 7))) == ivec3(5, -6, 7)
    assert (a @ ~a) == Transform()
