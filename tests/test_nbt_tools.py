"""Characterization tests for gdpc.nbt_tools (golden fixtures + named quirks)."""

import io

from nbt import nbt

import cases_nbt_tools
from fixtures import assertFixtureUpToDate
from gdpc.nbt_tools import nbtToSnbt


def test_fixtures_up_to_date():
    assertFixtureUpToDate("nbt_tools", cases_nbt_tools.fixtureData())


def test_byte_array_values_are_unsigned():
    t = nbt.TAG_Byte_Array(name="b")
    t.value = bytearray([255, 128])
    assert nbtToSnbt(t) == "[B;255b,128b]"


def test_strings_use_python_repr():
    assert nbtToSnbt(nbt.TAG_String(value="it's")) == '"it\'s"'
    assert nbtToSnbt(nbt.TAG_String(value="plain")) == "'plain'"


def test_floats_use_python_float_repr_of_the_f32_value():
    # A TAG_Float built in memory keeps the Python float; after a binary round trip it holds
    # the f32 value, printed with Python's float repr.
    assert nbtToSnbt(nbt.TAG_Float(value=0.1)) == "0.1f"
    f = nbt.NBTFile()
    f.tags.append(nbt.TAG_Float(name="f", value=0.1))
    bio = io.BytesIO()
    f.write_file(buffer=bio)
    parsed = nbt.NBTFile(buffer=io.BytesIO(bio.getvalue()))
    assert nbtToSnbt(parsed["f"]) == "0.10000000149011612f"
    assert nbtToSnbt(nbt.TAG_Double(value=1e16)) == "1e+16d"


def test_compound_keys_are_unquoted():
    c = nbt.TAG_Compound()
    c.tags.append(nbt.TAG_Int(name="has space", value=1))
    assert nbtToSnbt(c) == "{has space:1}"
