"""Golden fixture cases for gdpc.world_slice, built on synthetic chunk NBT.

No GDMC server is needed: `interface.getChunks` is replaced by a function that returns generated
chunk data (bit-packed block states, biomes and heightmaps, as in Minecraft's chunk format).
"""

from __future__ import annotations

import io
import random
from math import ceil, log2
from typing import Any

from nbt import nbt
from pyglm.glm import ivec2, ivec3

from gdpc import interface, world_slice
from gdpc.nbt_tools import nbtToSnbt
from gdpc.vector_tools import Rect

from cases_block import _blockJson
from fixtures import toJson


HEIGHTMAP_TYPES = ["MOTION_BLOCKING", "MOTION_BLOCKING_NO_LEAVES", "OCEAN_FLOOR", "WORLD_SURFACE"]
BLOCK_IDS = ["minecraft:stone", "minecraft:dirt", "minecraft:grass_block", "minecraft:water", "minecraft:oak_log",
             "minecraft:oak_stairs", "minecraft:chest", "minecraft:air", "minecraft:sand", "minecraft:glass"]
BIOMES = ["minecraft:plains", "minecraft:forest", "minecraft:river", "minecraft:desert", "minecraft:taiga"]


def _pack(values: list[int], bitsPerEntry: int) -> list[int]:
    perLong = 64 // bitsPerEntry
    longs = [0] * ((len(values) + perLong - 1) // perLong)
    for i, value in enumerate(values):
        longs[i // perLong] |= value << ((i % perLong) * bitsPerEntry)
    return [v - (1 << 64) if v >= 1 << 63 else v for v in longs]


def _longArray(name: str, values: list[int]) -> nbt.TAG_Long_Array:
    tag = nbt.TAG_Long_Array(name=name)
    tag.value = values
    return tag


def _list(name: str, tagType: type, items: list[Any]) -> nbt.TAG_List:
    tag = nbt.TAG_List(name=name, type=tagType)
    tag.tags.extend(items)
    return tag


def _paletteEntry(rng: random.Random) -> nbt.TAG_Compound:
    entry = nbt.TAG_Compound()
    entry.tags.append(nbt.TAG_String(name="Name", value=rng.choice(BLOCK_IDS)))
    if rng.random() < 0.5:
        props = nbt.TAG_Compound(name="Properties")
        props.tags.append(nbt.TAG_String(name="facing", value=rng.choice(["north", "east", "south", "west"])))
        if rng.random() < 0.5:
            props.tags.append(nbt.TAG_String(name="half", value=rng.choice(["top", "bottom"])))
        entry.tags.append(props)
    return entry


def _section(rng: random.Random, y: int, kind: str) -> nbt.TAG_Compound:
    section = nbt.TAG_Compound()
    section.tags.append(nbt.TAG_Byte(name="Y", value=y))
    if kind == "missing":
        pass
    elif kind == "empty":
        section.tags.append(nbt.TAG_Compound(name="block_states"))
    else:
        states = nbt.TAG_Compound(name="block_states")
        paletteSize = 1 if kind == "single" else rng.randint(2, 20)
        states.tags.append(_list("palette", nbt.TAG_Compound, [_paletteEntry(rng) for _ in range(paletteSize)]))
        if kind == "full":
            bits = max(4, ceil(log2(paletteSize)))
            states.tags.append(_longArray("data", _pack([rng.randrange(paletteSize) for _ in range(4096)], bits)))
        section.tags.append(states)
    biomes = nbt.TAG_Compound(name="biomes")
    biomeCount = rng.randint(1, 4)
    biomes.tags.append(_list("palette", nbt.TAG_String, [nbt.TAG_String(value=b) for b in rng.sample(BIOMES, biomeCount)]))
    if biomeCount > 1:
        bits = max(1, ceil(log2(biomeCount)))
        biomes.tags.append(_longArray("data", _pack([rng.randrange(biomeCount) for _ in range(64)], bits)))
    section.tags.append(biomes)
    return section


def _chunk(rng: random.Random, chunkPos: ivec2, yPos: int, sectionCount: int, badHeightmap: bool = False, kinds: list[str] | None = None) -> nbt.TAG_Compound:
    chunk = nbt.TAG_Compound()
    chunk.tags.append(nbt.TAG_Int(name="xPos", value=chunkPos.x))
    chunk.tags.append(nbt.TAG_Int(name="zPos", value=chunkPos.y))
    chunk.tags.append(nbt.TAG_Int(name="yPos", value=yPos))
    heightmaps = nbt.TAG_Compound(name="Heightmaps")
    ySize = 16 * sectionCount
    bits = max(1, ceil(log2(ySize)))
    for name in HEIGHTMAP_TYPES:
        packed = _pack([rng.randrange(ySize) for _ in range(256)], bits)
        heightmaps.tags.append(_longArray(name, packed[:-1] if badHeightmap else packed))
    chunk.tags.append(heightmaps)
    choices = ["full", "full", "single", "empty", "missing"]
    sections = [_section(rng, yPos + i, kinds[i] if kinds else rng.choice(choices)) for i in range(sectionCount)]
    chunk.tags.append(_list("sections", nbt.TAG_Compound, sections))
    entities = []
    for _ in range(rng.randint(0, 3)):
        entity = nbt.TAG_Compound()
        entity.tags.append(nbt.TAG_String(name="id", value="minecraft:chest"))
        entity.tags.append(nbt.TAG_Int(name="x", value=chunkPos.x * 16 + rng.randrange(16)))
        entity.tags.append(nbt.TAG_Int(name="y", value=16 * yPos + rng.randrange(ySize)))
        entity.tags.append(nbt.TAG_Int(name="z", value=chunkPos.y * 16 + rng.randrange(16)))
        entity.tags.append(nbt.TAG_Byte(name="keepPacked", value=0))
        entity.tags.append(nbt.TAG_String(name="CustomName", value=f"Chest {rng.randrange(100)}"))
        entities.append(entity)
    if entities or rng.random() < 0.5:
        chunk.tags.append(_list("block_entities", nbt.TAG_Compound, entities))
    return chunk


def chunkBytes(rng: random.Random, chunkRect: Rect, yPos: int, sectionCount: int, badHeightmap: bool = False, kinds: list[str] | None = None) -> bytes:
    """Chunk data as the GDMC HTTP interface returns it: an uncompressed NBT file with a "Chunks"
    list, ordered x-fastest."""
    chunks = []
    for z in range(chunkRect.size.y):
        for x in range(chunkRect.size.x):
            chunks.append(_chunk(rng, chunkRect.offset + ivec2(x, z), yPos, sectionCount, badHeightmap, kinds))
    file = nbt.NBTFile()
    file.name = ""
    file.tags.append(_list("Chunks", nbt.TAG_Compound, chunks))
    buffer = io.BytesIO()
    file.write_file(buffer=buffer)
    return buffer.getvalue()


def loadSlice(rect: Rect, data: bytes, heightmapTypes: list[str] | None, dimension: str | None = None) -> tuple[world_slice.WorldSlice, dict[str, Any]]:
    """Builds a WorldSlice with interface.getChunks replaced, returning it and the request."""
    requested: dict[str, Any] = {}

    def fakeGetChunks(position: Any, size: Any = None, dimension: Any = None, asBytes: bool = False, **_: Any) -> bytes:
        requested.update({"position": toJson(position), "size": toJson(size), "dimension": dimension, "asBytes": asBytes})
        return data

    original = interface.getChunks
    interface.getChunks = fakeGetChunks
    try:
        return world_slice.WorldSlice(rect, dimension=dimension, heightmapTypes=heightmapTypes), requested
    finally:
        interface.getChunks = original


def _scenario(seed: int, rect: Rect, yPos: int, sectionCount: int, heightmapTypes: list[str] | None, dimension: str | None, kinds: list[str] | None = None) -> dict[str, Any]:
    rng = random.Random(seed)
    chunkRect = Rect(rect.offset >> 4, (rect.last >> 4) - (rect.offset >> 4) + 1)
    data = chunkBytes(rng, chunkRect, yPos, sectionCount, kinds=kinds)
    ws, requested = loadSlice(rect, data, heightmapTypes, dimension)
    out: dict[str, Any] = {
        "rect": toJson(rect), "heightmapTypes": heightmapTypes, "dimension": dimension, "chunksHex": data.hex(),
        "requested": requested,
        "repr": repr(ws),
        "chunkRect": toJson(ws.chunkRect), "yBegin": ws.yBegin, "yEnd": ws.yEnd, "ySize": ws.ySize, "box": toJson(ws.box),
        "heightmaps": [[name, toJson(hm)] for name, hm in ws.heightmaps.items()],
    }
    positions = []
    # Every block entity position (local), plus random positions in and around the slice.
    queries = [ivec3(*p) - ivec3(rect.offset.x, 0, rect.offset.y) for p in ws._blockEntities] # noqa: SLF001
    for _ in range(300):
        queries.append(ivec3(rng.randrange(-8, rect.size.x + 8), rng.randrange(ws.yBegin - 3, ws.yEnd + 3), rng.randrange(-8, rect.size.y + 8)))
    for pos in queries:
        tag = ws.getBlockStateTag(pos)
        positions.append({
            "position": toJson(pos),
            "block": _blockJson(ws.getBlock(pos)),
            "biome": ws.getBiome(pos),
            "stateTag": None if tag is None else nbtToSnbt(tag),
            "sectionPosition": toJson(ws.getChunkSectionPosition(pos)),
        })
    out["positions"] = positions
    chunkBiomes = []
    for _ in range(40):
        pos = ivec3(rng.randrange(-8, rect.size.x + 8), rng.randrange(ws.yBegin - 3, ws.yEnd + 3), rng.randrange(-8, rect.size.y + 8))
        counts = ws.getBiomeCountsInChunk(pos)
        chunkBiomes.append({
            "position": toJson(pos),
            "counts": None if counts is None else [[k, v] for k, v in counts.items()],
            "primary": ws.getPrimaryBiomeInChunk(pos),
        })
    out["chunkBiomes"] = chunkBiomes
    globalPositions = []
    for _ in range(40):
        pos = ivec3(rect.offset.x + rng.randrange(-4, rect.size.x + 4), rng.randrange(ws.yBegin, ws.yEnd), rect.offset.y + rng.randrange(-4, rect.size.y + 4))
        globalPositions.append({
            "position": toJson(pos),
            "block": _blockJson(ws.getBlockGlobal(pos)),
            "biome": ws.getBiomeGlobal(pos),
            "sectionPosition": toJson(ws.getChunkSectionPositionGlobal(pos)),
        })
    out["globalPositions"] = globalPositions
    return out


def _errorScenario(seed: int, rect: Rect, data: bytes | None = None) -> dict[str, Any]:
    rng = random.Random(seed)
    chunkRect = Rect(rect.offset >> 4, (rect.last >> 4) - (rect.offset >> 4) + 1)
    if data is None:
        data = chunkBytes(rng, chunkRect, -1, 2, badHeightmap=True)
    try:
        loadSlice(rect, data, None)
    except Exception as e: # noqa: BLE001
        return {"rect": toJson(rect), "chunksHex": data.hex(), "error": type(e).__name__}
    msg = "expected an error"
    raise AssertionError(msg)


def fixtureData() -> dict[str, Any]:
    return {
        "scenarios": [
            _scenario(1, Rect((5, -3), (20, 30)), -1, 3, None, None),
            _scenario(2, Rect((-20, 7), (3, 4)), 0, 2, ["WORLD_SURFACE"], "the_nether"),
            _scenario(3, Rect((16, 16), (16, 16)), 4, 2, ["OCEAN_FLOOR", "MOTION_BLOCKING"], None, kinds=["single", "full"]),
        ],
        "errors": [
            _errorScenario(4, Rect((0, 0), (4, 4))),
            _errorScenario(5, Rect((0, 0), (4, 4)), b"\x0a\x00\x00\x09\x00\x06Chunks\x0a\x00\x00\x00\x00\x00"),
            _errorScenario(6, Rect((0, 0), (4, 4)), b"not nbt"),
        ],
    }
