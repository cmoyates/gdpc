"""Golden fixture cases for gdpc.minecraft_tools."""

from __future__ import annotations

import random
import warnings
from typing import Any

from gdpc import minecraft_tools as mt
from gdpc.block import Block

from cases_block import _blockJson
from fixtures import Case, recordCases


WORDS = (
    "the quick brown fox jumps over lazy dog Minecraft village tower castle wall gate bridge "
    "river mountain forest a I ill mmmm WWWWW lllll iiiii supercalifragilisticexpialidocious "
    "§lbold§r §cred§r café naïve 日本 ½ \"quoted\" it's back\\slash"
).split()


def _randomText(rng: random.Random, words: int) -> str:
    out = []
    for _ in range(words):
        out.append(rng.choice(WORDS))
        roll = rng.random()
        if roll < 0.05:
            out.append("\n")
        elif roll < 0.07:
            out.append("\f")
        else:
            out.append(" ")
    return "".join(out)


BOOK_TEXTS = [
    "",
    "Hello",
    "Hello world",
    "Line one\nLine two\n\nLine four",
    "Page one\fPage two\f\fPage four",
    "\\cCentered title\nnormal text",
    "\\rRight aligned\nnormal",
    "\\c\n\\r",
    "\\\\sRaw page text   kept   as is\fnext page",
    "x" * 300,
    "W" * 40 + " " + "i" * 200,
    "supercalifragilisticexpialidocious " * 10,
    "short " * 120,
    "\n" * 20 + "after many newlines",
    "   leading and   multiple   spaces   ",
    "tabs\tand\vother\rwhitespace",
    "日本語のテキスト " * 30,
    "emoji 😀 and \x7f del",
    " ".join(["word"] * 2000),
]


def cases() -> list[Case]:
    out: list[Case] = []

    def add(name: str, fn: Any, **args: Any) -> None:
        out.append(Case(name, fn, args))

    signArgs = [
        {},
        {"frontLine1": "Hello", "frontLine2": "World"},
        {"frontLine1": "it's", "frontLine2": 'say "hi"', "frontLine3": "both ' \"", "frontLine4": "back\\slash"},
        {"frontLine1": "café 日本 😀", "backLine4": "\n\t\x00"},
        {"frontColor": "red", "frontIsGlowing": True},
        {"backLine1": "Back", "backColor": "it's blue", "backIsGlowing": True, "isWaxed": True},
        {"frontLine1": "a", "frontLine2": "b", "frontLine3": "c", "frontLine4": "d", "frontColor": "green", "frontIsGlowing": True,
         "backLine1": "e", "backLine2": "f", "backLine3": "g", "backLine4": "h", "backColor": "black", "backIsGlowing": False, "isWaxed": True},
    ]
    for args in signArgs:
        add("signData", mt.signData, **args)

    for bookData in [None, "", "{x: 1}"]:
        for page in [0, 3]:
            add("lecternData", mt.lecternData, bookData=bookData, page=page)

    for text in BOOK_TEXTS:
        add("bookData", mt.bookData, text=text)
    rng = random.Random(4242)
    for words in [50, 200, 1000]:
        add("bookData", mt.bookData, text=_randomText(rng, words))
    add("bookData", mt.bookData, text="Hi", title="it's", author='"Me"', description="dé", desccolor="red", descIsItalic=False)
    add("bookData", mt.bookData, text="Hi", title="", author="", description="", desccolor="", descIsItalic=True)

    def signBlock(**args: Any) -> Any:
        return _blockJson(mt.signBlock(**args))
    add("signBlock", signBlock)
    add("signBlock", signBlock, wood="spruce", wall=True, facing="east", frontLine1="Shop")
    add("signBlock", signBlock, wood="dark_oak", wall=False, rotation="7", backLine2="x", isWaxed=True)
    add("signBlock", signBlock, wood="birch", wall=False, rotation=12, frontColor="red")

    def lecternBlock(**args: Any) -> Any:
        return _blockJson(mt.lecternBlock(**args))
    add("lecternBlock", lecternBlock)
    add("lecternBlock", lecternBlock, facing="west", bookData=mt.bookData("Story time"), page=2)
    add("lecternBlock", lecternBlock, facing="south", bookData="")

    for position, size in [((0, 0), (9, 3)), ((8, 2), (9, 3)), ((4, 1), (9, 3)), ((0, 0), (1, 1)),
                           ((9, 0), (9, 3)), ((0, 3), (9, 3)), ((-1, 0), (9, 3)), ((0, 0), (0, 3)), ((2, 1), (5, 1))]:
        add("positionToInventoryIndex", mt.positionToInventoryIndex, position=position, inventorySize=size)

    def getObtrusiveness(id: str | None) -> int:
        with warnings.catch_warnings():
            warnings.simplefilter("ignore", DeprecationWarning)
            return mt.getObtrusiveness(Block(id))
    for blockId in [None, "", "minecraft:air", "minecraft:glass", "minecraft:water", "minecraft:oak_leaves",
                    "minecraft:torch", "minecraft:grass", "minecraft:oak_fence", "minecraft:stone", "minecraft:dirt",
                    "minecraft:not_a_block", "stone", "minecraft:red_carpet", "minecraft:light"]:
        add("getObtrusiveness", getObtrusiveness, id=blockId)
    return out


def fixtureData() -> dict[str, Any]:
    return {"cases": recordCases(cases())}
