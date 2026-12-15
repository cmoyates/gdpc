"""Characterization tests for gdpc.minecraft_tools (golden fixtures + named quirks)."""

import pytest

import cases_minecraft_tools
from fixtures import assertFixtureUpToDate
from gdpc import minecraft_tools as mt


def test_fixtures_up_to_date():
    assertFixtureUpToDate("minecraft_tools", cases_minecraft_tools.fixtureData())


def test_book_page_limit_is_never_enforced():
    # Quirk: pages_left is never decremented, so books can exceed 100 pages.
    data = mt.bookData("\f".join(["page"] * 150))
    assert data.count('{"text": "page') == 150


def test_aligned_lines_drop_their_last_character():
    # Quirk: "\\c"/"\\r" lines print toprint[2:-1], which drops the last character.
    assert "Titl" in mt.bookData("\\cTitle") and "Title" not in mt.bookData("\\cTitle")


def test_sign_lines_are_repr_of_json():
    assert mt.signData(frontLine1="it's") == (
        "{front_text: {messages: ['{\"text\": \"it\\'s\"}','{\"text\": \"\"}','{\"text\": \"\"}','{\"text\": \"\"}']},"
        "back_text: {messages: ['{\"text\": \"\"}','{\"text\": \"\"}','{\"text\": \"\"}','{\"text\": \"\"}']}}"
    )


def test_position_outside_inventory_raises():
    with pytest.raises(ValueError):
        mt.positionToInventoryIndex((9, 0), (9, 3))
