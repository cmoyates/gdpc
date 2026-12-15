"""Characterization tests for gdpc.vector_tools.

Most behavior is recorded as golden fixtures (cases_vector_tools.py). The tests here name the
quirks explicitly, so they are visible and the Rust port can mirror them by name.
"""

import pytest
from pyglm.glm import ivec2, ivec3

import cases_vector_tools
from fixtures import assertFixtureUpToDate
from gdpc import vector_tools as vt
from gdpc.vector_tools import Box, Rect


def test_fixtures_up_to_date():
    assertFixtureUpToDate("vector_tools", cases_vector_tools.fixtureData())


def test_middle_floors_but_centered_sub_rect_offset_truncates():
    # Quirk: `.middle` uses floor division (//), centeredSubRectOffset uses truncating (/).
    r = Rect((0, 0), (-3, -3))
    assert r.middle == ivec2(-2, -2)
    assert r.centeredSubRectOffset((0, 0)) == ivec2(-1, -1)


def test_get_dimensionality_sums_flat_indices():
    # Bug kept: dimensionality is len - sum(flat indices), not len - count(flat indices).
    assert vt.getDimensionality((0, 0, 0), (5, 0, 5)) == (2, [1])
    assert vt.getDimensionality((0, 0, 0), (0, 5, 5)) == (3, [0])
    assert vt.getDimensionality((0, 0, 0), (0, 0, 5)) == (2, [0, 1])


def test_line_between_equal_points_is_empty():
    assert list(vt.line2D((2, 2), (2, 2))) == []
    assert list(vt.line3D((1, 1, 1), (1, 1, 1))) == []


def test_line_rounds_half_to_even():
    # numpy.rint: 0.5 -> 0, 1.5 -> 2.
    assert [tuple(p) for p in vt.line2D((0, 0), (4, 1))] == [(0, 0), (1, 0), (2, 0), (3, 1), (4, 1)]


def test_true_mod_follows_python_modulo():
    assert vt.trueMod2D((-7, 7), 3) == ivec2(2, 1)
    assert vt.trueMod2D((-7, 7), -3) == ivec2(-1, -2)


def test_box_wireframe_flat_box_has_duplicates():
    # Quirk: for size.y == 1, the top face equals the bottom face and is yielded twice.
    points = list(Box((0, 0, 0), (2, 1, 2)).wireframe)
    assert len(points) == 8
    assert len(set(map(tuple, points))) == 4


def test_ellipsoid_yields_duplicate_octant_points():
    points = list(vt.ellipsoid((0, 0, 0), (1, 1, 1)))
    assert points == [ivec3(0, 0, 0)] * 8


def test_invalid_arguments_raise_value_error():
    with pytest.raises(ValueError):
        vt.dropDimension((1, 2, 3), 3)
    with pytest.raises(ValueError):
        vt.rotate2D((1, 2), 4)
    with pytest.raises(ValueError):
        vt.rotate2Ddeg((1, 2), 45)
