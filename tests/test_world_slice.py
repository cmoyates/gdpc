"""Characterization tests for gdpc.world_slice on synthetic chunk data (golden fixtures + quirks)."""

import random

import pytest
from pyglm.glm import ivec3

import cases_world_slice
from cases_world_slice import chunkBytes, loadSlice
from fixtures import assertFixtureUpToDate
from gdpc.vector_tools import Rect


def test_fixtures_up_to_date():
    assertFixtureUpToDate("world_slice", cases_world_slice.fixtureData())


def _slice(rect, kinds=None):
    chunkRect = Rect(rect.offset >> 4, (rect.last >> 4) - (rect.offset >> 4) + 1)
    data = chunkBytes(random.Random(0), chunkRect, -1, 2, kinds=kinds)
    return loadSlice(rect, data, None)[0]


def test_positions_outside_rect_but_inside_loaded_chunks_return_blocks():
    # Quirk: lookups only check the chunk, not the rect.
    ws = _slice(Rect((4, 4), (2, 2)), kinds=["single", "single"])
    assert ws.getBlock(ivec3(-4, 0, -4)).id != "minecraft:void_air"
    assert ws.getBlock(ivec3(-5, 0, 0)).id == "minecraft:void_air"


def test_positions_outside_world_height_return_void_air():
    ws = _slice(Rect((0, 0), (16, 16)), kinds=["single", "single"])
    assert ws.getBlock(ivec3(0, ws.yEnd, 0)).id == "minecraft:void_air"
    assert ws.getBiome(ivec3(0, ws.yBegin - 1, 0)) == ""


def test_skipped_sections_have_no_blocks():
    ws = _slice(Rect((0, 0), (16, 16)), kinds=["empty", "missing"])
    assert ws.getBlockStateTag(ivec3(0, ws.yBegin, 0)) is None
    assert ws.getBiomeCountsInChunk(ivec3(0, ws.yBegin, 0)) is None


def test_rect_must_be_a_rect():
    with pytest.raises(TypeError):
        loadSlice((0, 0, 4, 4), b"", None)
