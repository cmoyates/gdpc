"""Golden fixture cases for gdpc.block."""

from __future__ import annotations

import io
from typing import Any

from nbt import nbt

from gdpc.block import Block

from fixtures import Case, recordCases


BLOCKS: list[tuple[str | None, dict[str, str], str | None]] = [
    ("minecraft:stone", {}, None),
    ("minecraft:oak_log", {"axis": "x"}, None),
    ("minecraft:oak_stairs", {"facing": "north", "half": "bottom", "shape": "straight"}, None),
    ("minecraft:oak_door", {"facing": "east", "half": "lower", "hinge": "left"}, None),
    ("minecraft:oak_sign", {"rotation": "3"}, '{Text1:\'{"text":"hi"}\'}'),
    ("minecraft:piston", {"facing": "up", "extended": "false"}, None),
    ("minecraft:chest", {"facing": "south"}, "{Items:[]}"),
    ("minecraft:quartz_pillar", {"axis": "y"}, None),
    ("minecraft:observer", {"facing": "west", "axis": "z", "rotation": "15", "half": "top"}, None),
    ("", {"facing": "north"}, None),
    (None, {}, "{x:1}"),
    ("minecraft:air", {}, ""),
]
FLIPS = [(a, b, c) for a in (False, True) for b in (False, True) for c in (False, True)]


def _blockJson(b: Block) -> dict[str, Any]:
    return {"id": b.id, "states": list(b.states.items()), "data": b.data}


def _args(id: str | None, states: dict[str, str], data: str | None) -> dict[str, Any]:
    return {"id": id, "states": list(states.items()), "data": data}


def blockStateTagFiles() -> list[tuple[nbt.TAG_Compound, nbt.TAG_Compound | None]]:
    def compound(name: str, tags: list[nbt.TAG]) -> nbt.TAG_Compound:
        c = nbt.TAG_Compound(name=name)
        c.tags.extend(tags)
        return c
    out: list[tuple[nbt.TAG_Compound, nbt.TAG_Compound | None]] = []
    out.append((compound("", [nbt.TAG_String(name="Name", value="minecraft:stone")]), None))
    out.append((compound("", [
        nbt.TAG_String(name="Name", value="minecraft:oak_stairs"),
        compound("Properties", [
            nbt.TAG_String(name="half", value="bottom"),
            nbt.TAG_String(name="facing", value="west"),
            nbt.TAG_String(name="waterlogged", value="false"),
        ]),
    ]), None))
    items = nbt.TAG_List(name="Items", type=nbt.TAG_Compound)
    item = compound("", [nbt.TAG_Byte(name="Slot", value=0), nbt.TAG_String(name="id", value="minecraft:apple"), nbt.TAG_Byte(name="Count", value=3)])
    items.tags.append(item)
    out.append((
        compound("", [nbt.TAG_String(name="Name", value="minecraft:chest"), compound("Properties", [nbt.TAG_String(name="facing", value="north")])]),
        compound("", [
            nbt.TAG_Int(name="x", value=10), items, nbt.TAG_Int(name="y", value=64),
            nbt.TAG_String(name="id", value="minecraft:chest"), nbt.TAG_Int(name="z", value=-3),
            nbt.TAG_Byte(name="keepPacked", value=0), nbt.TAG_String(name="CustomName", value='{"text":"Box"}'),
        ]),
    ))
    out.append((compound("", [nbt.TAG_String(name="Name", value="minecraft:barrel")]), compound("", [nbt.TAG_Int(name="x", value=0)])))
    return out


def _toHex(tag: nbt.TAG_Compound) -> str:
    f = nbt.NBTFile()
    f.name = tag.name or ""
    f.tags.extend(tag.tags)
    bio = io.BytesIO()
    f.write_file(buffer=bio)
    return bio.getvalue().hex()


def cases() -> list[Case]:
    out: list[Case] = []
    for id, states, data in BLOCKS:
        args = _args(id, states, data)
        out.append(Case("Block.str", lambda id, states, data: str(Block(id, dict(states), data)), args))
        out.append(Case("Block.stateString", lambda id, states, data: Block(id, dict(states), data).stateString(), args))
        for rotation in (0, 1, 2, 3, -1, 5):
            for flip in FLIPS:
                out.append(Case(
                    "Block.transformed",
                    lambda id, states, data, rotation, flip: _blockJson(Block(id, dict(states), data).transformed(rotation, flip)),
                    {**args, "rotation": rotation, "flip": flip},
                ))
    for stateTag, entityTag in blockStateTagFiles():
        out.append(Case(
            "Block.fromBlockStateTag",
            lambda stateTag, entityTag: _blockJson(Block.fromBlockStateTag(stateTag, entityTag)),
            {"stateTag": stateTag, "entityTag": entityTag},
            jsonArgs={"stateTag": _toHex(stateTag), "entityTag": None if entityTag is None else _toHex(entityTag)},
        ))
    return out


def fixtureData() -> dict[str, Any]:
    return {"cases": recordCases(cases())}
