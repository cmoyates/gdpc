"""Golden fixture cases for gdpc.nbt_tools and the NBT binary format (python `nbt` package).

Each case is an NBT file built with the `nbt` package, stored as hex of its uncompressed bytes,
with gdpc's SNBT rendering of the root compound.
"""

from __future__ import annotations

import io
from typing import Any

from nbt import nbt

from gdpc.nbt_tools import nbtToSnbt


def _tag(cls: type, name: str | None, value: Any) -> nbt.TAG:
    tag = cls(name=name, value=value) if name is not None else cls(value=value)
    return tag


def _compound(name: str, tags: list[nbt.TAG]) -> nbt.TAG_Compound:
    c = nbt.TAG_Compound(name=name)
    c.tags.extend(tags)
    return c


def _list(name: str | None, tagType: type, values: list[nbt.TAG]) -> nbt.TAG_List:
    l = nbt.TAG_List(name=name, type=tagType)
    l.tags.extend(values)
    return l


class _EndType:
    """Stand-in for TAG_End as a list element type (the nbt package has only the TAG_END id)."""

    id = nbt.TAG_END


def _byteArray(name: str, values: list[int]) -> nbt.TAG_Byte_Array:
    t = nbt.TAG_Byte_Array(name=name)
    t.value = bytearray(values)
    return t


def _intArray(name: str, values: list[int]) -> nbt.TAG_Int_Array:
    t = nbt.TAG_Int_Array(name=name)
    t.value = values
    return t


def _longArray(name: str, values: list[int]) -> nbt.TAG_Long_Array:
    t = nbt.TAG_Long_Array(name=name)
    t.value = values
    return t


STRINGS = [
    "plain", "", "it's", 'say "hi"', "both ' and \"", "back\\slash", "tab\there", "new\nline\r",
    "café", "日本", "emoji \U0001F600", "nul\x00", "del\x7f", "esc\x1b", "nbsp ",
    "line sep",
]

FLOATS = [0.0, -0.0, 1.0, -2.5, 0.1, 1e-5, 1.5e-7, 123456789.0, 3.4028234663852886e38, 1e16, 1e15, 0.0001, 1.0e-4]
DOUBLES = [0.0, 1.0, 0.1, -0.3, 1e-5, 0.0001, 1e16, 9999999999999998.0, 1e300, 5e-324, 2.0 ** 0.5, 123.456]


def files() -> list[tuple[str, nbt.NBTFile]]:
    out: list[tuple[str, nbt.NBTFile]] = []

    f = nbt.NBTFile()
    f.name = "root"
    f.tags.extend([
        _tag(nbt.TAG_Byte, "byte", -5),
        _tag(nbt.TAG_Byte, "byteMax", 127),
        _tag(nbt.TAG_Short, "short", -32768),
        _tag(nbt.TAG_Int, "int", 2147483647),
        _tag(nbt.TAG_Long, "long", -9223372036854775808),
        _tag(nbt.TAG_Float, "float", 0.1),
        _tag(nbt.TAG_Double, "double", -0.3),
        _tag(nbt.TAG_String, "string", "minecraft:stone"),
        _byteArray("bytes", [0, 1, 127, 128, 255]),
        _intArray("ints", [-1, 0, 2147483647]),
        _longArray("longs", [-1, 0, 9223372036854775807]),
        _list("emptyList", _EndType, []),
        _list("intList", nbt.TAG_Int, [nbt.TAG_Int(value=3), nbt.TAG_Int(value=-4)]),
        _list("listOfLists", nbt.TAG_List, [_list(None, nbt.TAG_String, [nbt.TAG_String(value="a")]), _list(None, nbt.TAG_Byte, [])]),
        _list("compoundList", nbt.TAG_Compound, [_compound("", [_tag(nbt.TAG_Short, "s", 1)]), _compound("", [])]),
        _compound("nested", [_compound("deeper", [_tag(nbt.TAG_String, "k", "v")]), _tag(nbt.TAG_Int, "z", 9)]),
        _compound("emptyCompound", []),
    ])
    out.append(("allTypes", f))

    f = nbt.NBTFile()
    f.name = ""
    f.tags.extend([_tag(nbt.TAG_String, f"s{i}", s) for i, s in enumerate(STRINGS)])
    out.append(("strings", f))

    f = nbt.NBTFile()
    f.name = "floats"
    f.tags.extend([_tag(nbt.TAG_Float, f"f{i}", v) for i, v in enumerate(FLOATS)])
    f.tags.extend([_tag(nbt.TAG_Double, f"d{i}", v) for i, v in enumerate(DOUBLES)])
    out.append(("floats", f))

    f = nbt.NBTFile()
    f.name = "order"
    f.tags.extend([_tag(nbt.TAG_Int, name, i) for i, name in enumerate(["zeta", "alpha", "mid", "Alpha", "_"])])
    out.append(("keyOrder", f))
    return out


def render(f: nbt.NBTFile) -> bytes:
    bio = io.BytesIO()
    f.write_file(buffer=bio)
    return bio.getvalue()


def fixtureData() -> dict[str, Any]:
    cases = []
    for name, f in files():
        data = render(f)
        parsed = nbt.NBTFile(buffer=io.BytesIO(data))
        cases.append({
            "name": name,
            "hex": data.hex(),
            "rootName": parsed.name,
            "snbt": nbtToSnbt(parsed),
        })
    return {"files": cases}
