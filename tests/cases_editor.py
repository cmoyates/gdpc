"""Golden fixture scenarios for gdpc.editor.

Each scenario runs a script of operations on an Editor connected to a fake GDMC HTTP server that
answers with simple rules (see `respond`). The fixture holds every operation's result and the full
transcript of requests and responses, in order. The Rust tests replay the responses and compare the
requests and results.

Palette sampling is made deterministic by replacing `random.choice` with a counter-based picker
(`n % len`), which the Rust tests reproduce with `Editor::set_palette_picker`.

Scenarios avoid one upstream bug that gdrc does not reproduce: with a non-identity transform,
`getBlock` mutates cached/buffered blocks in place (see test_editor.py).
"""

from __future__ import annotations

import gc
import random
import threading
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from typing import Any
from urllib.parse import parse_qs, urlparse

from gdpc import editor as editor_module
from gdpc.block import Block
from gdpc.editor import Editor
from gdpc.transform import Transform
from gdpc.vector_tools import Box, Rect

from cases_block import _blockJson
from cases_interface import RECORDED_HEADERS, _encodeBody
from cases_world_slice import chunkBytes
from fixtures import toJson


# ==================================================================================================
# Fake GDMC HTTP server
# ==================================================================================================


BUILD_AREA = {"xFrom": -8, "yFrom": -16, "zFrom": 4, "xTo": 23, "yTo": 40, "zTo": 35}


def _worldBlock(x: int, y: int, z: int) -> dict[str, Any]:
    kind = (3 * x + 5 * y + 7 * z) % 5
    entry: dict[str, Any] = {"x": x, "y": y, "z": z}
    if kind == 0:
        entry["id"] = "minecraft:stone"
    elif kind == 1:
        entry.update(id="minecraft:oak_log", state={"axis": "x"})
    elif kind == 2:
        entry.update(id="minecraft:oak_stairs", state={"facing": "north", "half": "top"})
    elif kind == 3:
        entry.update(id="minecraft:chest", state={"facing": "east"}, data="{Items:[]}")
    else:
        entry["id"] = "minecraft:air"
    return entry


def respond(method: str, path: str, body: bytes) -> dict[str, Any]:
    """The fake server's rules."""
    url = urlparse(path)
    query = {k: v[0] for k, v in parse_qs(url.query, keep_blank_values=True).items()}
    num = lambda key: int(query[key]) # noqa: E731
    import json
    if method == "GET" and url.path == "/blocks":
        return {"status": 200, "body": json.dumps([_worldBlock(num("x"), num("y"), num("z"))])}
    if method == "GET" and url.path == "/biomes":
        biome = ["minecraft:plains", "minecraft:forest"][(num("x") + num("z")) % 2]
        return {"status": 200, "body": json.dumps([{"x": num("x"), "y": num("y"), "z": num("z"), "id": biome}])}
    if method == "PUT" and url.path == "/blocks":
        entries = body.decode("utf-8").split('{"x":')[1:]
        results = [{"status": 0, "message": "Barrier not allowed"} if "minecraft:barrier" in e else {"status": 1} for e in entries]
        return {"status": 200, "body": json.dumps(results)}
    if method == "POST" and url.path == "/command":
        lines = body.decode("utf-8").split("\n")
        results = [{"status": 0, "message": f"Unknown command: {line}"} if "fail" in line else {"status": 1, "message": "ok"} for line in lines]
        return {"status": 200, "body": json.dumps(results)}
    if method == "GET" and url.path == "/buildarea":
        return {"status": 200, "body": json.dumps(BUILD_AREA)}
    if method == "GET" and url.path == "/version":
        return {"status": 200, "body": "1.21.4"}
    if method == "GET" and url.path == "/chunks":
        rect = Rect((num("x"), num("z")), (num("dx"), num("dz")))
        data = chunkBytes(random.Random(num("x") * 31 + num("z")), rect, -1, 3)
        return {"status": 200, "bodyHex": data.hex()}
    return {"status": 404, "body": "not found"}


class FakeGdmcServer:
    """Serves `respond` and records the transcript."""

    def __init__(self) -> None:
        self.transcript: list[dict[str, Any]] = []
        self.lock = threading.Lock()
        # Set while running an operation whose shape gdrc yields in a different order: the Rust
        # tests compare these requests' block lists as multisets.
        self.unordered = False
        server = self

        class Handler(BaseHTTPRequestHandler):
            def handle_any(self) -> None:
                length = int(self.headers.get("Content-Length") or 0)
                body = self.rfile.read(length) if length else b""
                response = respond(self.command, self.path, body)
                with server.lock:
                    entry: dict[str, Any] = {
                        "request": {
                            "method": self.command,
                            "path": self.path,
                            "headers": {name: self.headers.get(name) for name in RECORDED_HEADERS},
                            **_encodeBody(body),
                        },
                        "response": response,
                    }
                    if server.unordered:
                        entry["unordered"] = True
                    server.transcript.append(entry)
                payload = bytes.fromhex(response["bodyHex"]) if "bodyHex" in response else response["body"].encode("utf-8")
                self.send_response(response["status"])
                self.send_header("Content-Length", str(len(payload)))
                self.end_headers()
                self.wfile.write(payload)

            do_GET = do_PUT = do_POST = do_PATCH = do_DELETE = handle_any

            def log_message(self, *_: Any) -> None:
                pass

        self.httpd = ThreadingHTTPServer(("127.0.0.1", 0), Handler)
        self.host = f"http://127.0.0.1:{self.httpd.server_address[1]}"
        threading.Thread(target=self.httpd.serve_forever, daemon=True).start()

    def close(self) -> None:
        self.httpd.shutdown()
        self.httpd.server_close()


# ==================================================================================================
# Operation scripts
# ==================================================================================================


class _CounterPicker:
    """Deterministic stand-in for `random.choice`: picks index n % len on the n-th call."""

    def __init__(self) -> None:
        self.calls = 0

    def choice(self, sequence: Any) -> Any:
        item = sequence[self.calls % len(sequence)]
        self.calls += 1
        return item


def _transform(spec: dict[str, Any]) -> Transform:
    return Transform(spec.get("translation", (0, 0, 0)), spec.get("rotation", 0), spec.get("flip", (False, False, False)))


def _block(spec: dict[str, Any]) -> Block | list[Block]:
    if "palette" in spec:
        return [_block(b) for b in spec["palette"]] # type: ignore[misc]
    return Block(spec.get("id"), dict(spec.get("states", [])), spec.get("data"))


def _box(spec: dict[str, Any]) -> Box:
    return Box(spec["offset"], spec["size"])


def _sliceJson(ws: Any) -> dict[str, Any]:
    return {"rect": toJson(ws.rect), "yBegin": ws.yBegin, "yEnd": ws.yEnd, "heightmaps": list(ws.heightmaps.keys())}


class _Runner:
    def __init__(self, server: FakeGdmcServer, settings: dict[str, Any]) -> None:
        self.server = server
        kwargs = dict(settings)
        if "transform" in kwargs:
            kwargs["transformLike"] = _transform(kwargs.pop("transform"))
        self.editor: Editor | None = Editor(**kwargs, retries=0, host=server.host)

    def runExtra(self, op: str, args: dict[str, Any]) -> Any:
        """Runs an operation of another module; overridden by the other modules' cases."""
        msg = f"unknown op {op}"
        raise ValueError(msg)

    def runModuleFunction(self, function: Any, kwargs: dict[str, Any], unordered: bool) -> Any:
        """Calls ``function(editor, **kwargs)``, then flushes the buffer."""
        self.server.unordered = unordered
        try:
            result = function(self.editor, **kwargs)
            assert self.editor is not None
            self.editor.flushBuffer()
        finally:
            self.server.unordered = False
        return result

    def run(self, op: str, args: dict[str, Any]) -> Any: # noqa: C901, PLR0911, PLR0912
        e = self.editor
        assert e is not None
        replace = args.get("replace")
        if op == "placeBlock":
            return e.placeBlock(tuple(args["position"]), _block(args["block"]), replace)
        if op == "placeBlocks":
            return e.placeBlock([tuple(p) for p in args["positions"]], _block(args["block"]), replace)
        if op == "placeBlockGlobal":
            return e.placeBlockGlobal(tuple(args["position"]), _block(args["block"]), replace)
        if op == "placeBlocksGlobal":
            return e.placeBlockGlobal([tuple(p) for p in args["positions"]], _block(args["block"]), replace)
        if op == "getBlock":
            return _blockJson(e.getBlock(tuple(args["position"])))
        if op == "getBlockGlobal":
            return _blockJson(e.getBlockGlobal(tuple(args["position"])))
        if op == "getBiome":
            return e.getBiome(tuple(args["position"]))
        if op == "getBiomeGlobal":
            return e.getBiomeGlobal(tuple(args["position"]))
        if op in ("runCommand", "runCommandGlobal"):
            position = tuple(args["position"]) if "position" in args else None
            return getattr(e, op)(args["command"], position, args.get("syncWithBuffer", False))
        if op == "getBuildArea":
            return toJson(e.getBuildArea())
        if op == "setBuildArea":
            return toJson(e.setBuildArea(_box(args["box"])))
        if op == "getMinecraftVersion":
            return e.getMinecraftVersion()
        if op == "checkConnection":
            return e.checkConnection()
        if op == "flushBuffer":
            return e.flushBuffer()
        if op == "awaitBufferFlushes":
            return e.awaitBufferFlushes()
        if op == "set":
            value = args["value"]
            if args["property"] == "transform":
                value = _transform(value)
            setattr(e, args["property"], value)
            return None
        if op == "get":
            value = getattr(e, args["property"])
            return {"translation": toJson(value.translation), "rotation": value.rotation, "flip": toJson(value.flip)} if isinstance(value, Transform) else toJson(value)
        if op == "loadWorldSlice":
            rect = Rect(**args["rect"]) if args.get("rect") else None
            return _sliceJson(e.loadWorldSlice(rect, args.get("heightmapTypes"), args.get("cache", False)))
        if op == "updateWorldSlice":
            return _sliceJson(e.updateWorldSlice())
        if op == "worldSliceDecay":
            decay = e.worldSliceDecay
            if decay is None:
                return None
            return {"shape": list(decay.shape), "set": [list(map(int, p)) for p in zip(*decay.nonzero())]}
        if op == "pushTransform":
            with e.pushTransform(_transform(args["transform"])):
                return [self.record(o, a) for o, a in args["ops"]]
        if op == "delete":
            self.editor = None
            gc.collect()
            return None
        return self.runExtra(op, args)

    def record(self, op: str, args: dict[str, Any]) -> dict[str, Any]:
        try:
            return {"op": op, "args": args, "result": self.run(op, args)}
        except Exception as error: # noqa: BLE001
            return {"op": op, "args": args, "error": type(error).__name__}


STONE = {"id": "minecraft:stone"}
DIRT = {"id": "minecraft:dirt"}
GLASS = {"id": "minecraft:glass"}
BARRIER = {"id": "minecraft:barrier"}
STAIRS = {"id": "minecraft:oak_stairs", "states": [["facing", "north"], ["half", "bottom"]]}
CHEST = {"id": "minecraft:chest", "states": [["facing", "east"]], "data": "{Items:[{Slot:0b,id:\"minecraft:apple\",Count:1b}]}"}
NOTHING = {"id": None}
ROTATED = {"translation": [10, 0, -5], "rotation": 1}


def scenarios() -> list[tuple[str, dict[str, Any], list[tuple[str, dict[str, Any]]]]]:
    return [
        ("direct", {"transform": ROTATED}, [
            ("placeBlock", {"position": [1, 2, 3], "block": STONE}),
            ("placeBlock", {"position": [0, 0, 0], "block": STAIRS}),
            ("placeBlock", {"position": [2, 0, 0], "block": BARRIER}),
            ("placeBlock", {"position": [3, 0, 0], "block": NOTHING}),
            ("placeBlock", {"position": [4, 0, 0], "block": {"palette": [STONE, DIRT, GLASS]}}),
            ("placeBlock", {"position": [4, 1, 0], "block": {"palette": [STONE, DIRT, GLASS]}}),
            ("placeBlock", {"position": [4, 2, 0], "block": {"palette": [STAIRS, NOTHING]}}),
            ("placeBlock", {"position": [4, 3, 0], "block": {"palette": [STAIRS, NOTHING]}}),
            ("placeBlock", {"position": [5, 0, 0], "block": GLASS, "replace": "minecraft:stone"}),
            ("placeBlock", {"position": [5, 0, 1], "block": STONE, "replace": "minecraft:air"}),
            ("placeBlock", {"position": [6, 0, 0], "block": STONE, "replace": ["minecraft:oak_stairs", "minecraft:oak_log"]}),
            ("getBlock", {"position": [7, 8, 9]}),
            ("getBlock", {"position": [7, 8, 10]}),
            ("getBlockGlobal", {"position": [7, 8, 9]}),
            ("getBiome", {"position": [1, 1, 1]}),
            ("getBiomeGlobal", {"position": [1, 1, 1]}),
            ("runCommand", {"command": "say hi", "position": [1, 2, 3]}),
            ("runCommand", {"command": "fail this"}),
            ("runCommandGlobal", {"command": "time set day", "position": [5, 5, 5]}),
            ("runCommand", {"command": "say sync", "syncWithBuffer": True}),
            ("getBuildArea", {}),
            ("setBuildArea", {"box": {"offset": [0, -10, 0], "size": [16, 20, 16]}}),
            ("getMinecraftVersion", {}),
            ("checkConnection", {}),
            ("placeBlocks", {"positions": [[0, 0, 0], [1, 0, 0], [0, 0, 0], [2, 0, 0]], "block": CHEST}),
            ("placeBlocks", {"positions": [[0, 5, 0], [1, 5, 0]], "block": BARRIER}),
            ("placeBlocksGlobal", {"positions": [[0, 5, 0], [1, 5, 0]], "block": STONE, "replace": "minecraft:chest"}),
            ("pushTransform", {"transform": {"translation": [1, 0, 0], "rotation": 2, "flip": [True, False, False]}, "ops": [
                ("placeBlock", {"position": [1, 0, 0], "block": STAIRS}),
                ("get", {"property": "transform"}),
                ("getBlock", {"position": [2, 3, 4]}),
            ]}),
            ("get", {"property": "transform"}),
            ("placeBlock", {"position": [1, 0, 0], "block": STAIRS}),
            ("set", {"property": "transform", "value": {"translation": [0, 0, 0], "rotation": 0, "flip": [False, False, True]}}),
            ("placeBlock", {"position": [0, 0, 1], "block": STAIRS}),
            ("set", {"property": "dimension", "value": "the_nether"}),
            ("placeBlock", {"position": [0, 0, 0], "block": STONE}),
            ("getBlock", {"position": [0, 0, 0]}),
            ("getBiome", {"position": [0, 0, 0]}),
            ("runCommand", {"command": "say nether"}),
        ]),
        ("buffering", {"buffering": True, "bufferLimit": 3}, [
            ("placeBlock", {"position": [0, 0, 0], "block": STONE}),
            ("placeBlock", {"position": [1, 0, 0], "block": DIRT}),
            ("placeBlock", {"position": [2, 0, 0], "block": STAIRS}),
            ("placeBlock", {"position": [3, 0, 0], "block": GLASS}),
            ("placeBlock", {"position": [4, 0, 0], "block": STONE}),
            ("placeBlock", {"position": [3, 0, 0], "block": CHEST}),
            ("getBlock", {"position": [3, 0, 0]}),
            ("getBlock", {"position": [9, 9, 9]}),
            ("runCommand", {"command": "say sync", "syncWithBuffer": True}),
            ("runCommand", {"command": "say now"}),
            ("runCommand", {"command": "fail sync", "syncWithBuffer": True, "position": [1, 1, 1]}),
            ("flushBuffer", {}),
            ("flushBuffer", {}),
            ("placeBlock", {"position": [5, 0, 0], "block": STONE}),
            ("set", {"property": "doBlockUpdates", "value": False}),
            ("placeBlock", {"position": [6, 0, 0], "block": STONE}),
            ("placeBlock", {"position": [7, 0, 0], "block": BARRIER}),
            ("flushBuffer", {}),
            ("placeBlock", {"position": [8, 0, 0], "block": STONE}),
            ("set", {"property": "spawnDrops", "value": True}),
            ("placeBlock", {"position": [9, 0, 0], "block": STONE}),
            ("set", {"property": "spawnDrops", "value": True}),
            ("placeBlock", {"position": [10, 0, 0], "block": STONE}),
            ("placeBlock", {"position": [11, 0, 0], "block": STONE}),
            ("set", {"property": "bufferLimit", "value": 2}),
            ("get", {"property": "bufferLimit"}),
            ("placeBlocks", {"positions": [[0, 1, 0], [1, 1, 0], [2, 1, 0]], "block": DIRT}),
            ("get", {"property": "buffering"}),
            ("placeBlock", {"position": [12, 0, 0], "block": STONE}),
            ("set", {"property": "buffering", "value": False}),
            ("get", {"property": "buffering"}),
            ("placeBlock", {"position": [13, 0, 0], "block": STONE}),
            ("set", {"property": "doBlockUpdates", "value": False}),
            ("placeBlock", {"position": [14, 0, 0], "block": STONE}),
            ("runCommand", {"command": "say unbuffered sync", "syncWithBuffer": True}),
        ]),
        ("caching", {"caching": True, "cacheLimit": 2}, [
            ("getBlockGlobal", {"position": [0, 0, 0]}),
            ("getBlockGlobal", {"position": [0, 0, 0]}),
            ("getBlockGlobal", {"position": [1, 0, 0]}),
            ("getBlockGlobal", {"position": [0, 0, 0]}),
            ("getBlockGlobal", {"position": [2, 0, 0]}),
            ("getBlockGlobal", {"position": [1, 0, 0]}),
            ("getBlockGlobal", {"position": [0, 0, 0]}),
            ("placeBlockGlobal", {"position": [3, 0, 0], "block": GLASS}),
            ("getBlockGlobal", {"position": [3, 0, 0]}),
            ("placeBlockGlobal", {"position": [4, 0, 0], "block": BARRIER}),
            ("getBlockGlobal", {"position": [4, 0, 0]}),
            ("placeBlockGlobal", {"position": [5, 0, 0], "block": DIRT, "replace": "minecraft:stone"}),
            ("set", {"property": "cacheLimit", "value": 1}),
            ("get", {"property": "cacheLimit"}),
            ("getBlockGlobal", {"position": [3, 0, 0]}),
            ("set", {"property": "dimension", "value": None}),
            ("getBlockGlobal", {"position": [5, 0, 0]}),
            ("set", {"property": "dimension", "value": "the_end"}),
            ("getBlockGlobal", {"position": [5, 0, 0]}),
            ("set", {"property": "buffering", "value": True}),
            ("placeBlockGlobal", {"position": [6, 0, 0], "block": STAIRS}),
            ("getBlockGlobal", {"position": [6, 0, 0]}),
            ("getBlock", {"position": [6, 0, 0]}),
            ("set", {"property": "caching", "value": False}),
            ("getBlockGlobal", {"position": [6, 0, 0]}),
            ("flushBuffer", {}),
        ]),
        ("world_slice", {}, [
            ("worldSliceDecay", {}),
            ("loadWorldSlice", {"rect": {"offset": [0, 0], "size": [20, 20]}, "cache": True}),
            ("worldSliceDecay", {}),
            ("getBlockGlobal", {"position": [3, 5, 4]}),
            ("getBlockGlobal", {"position": [19, -16, 19]}),
            ("getBlockGlobal", {"position": [20, 5, 4]}),
            ("getBlockGlobal", {"position": [3, 40, 4]}),
            ("getBiomeGlobal", {"position": [3, 5, 4]}),
            ("getBiomeGlobal", {"position": [-1, 5, 4]}),
            ("placeBlockGlobal", {"position": [3, 5, 4], "block": STONE}),
            ("getBlockGlobal", {"position": [3, 5, 4]}),
            ("getBiomeGlobal", {"position": [3, 5, 4]}),
            ("placeBlockGlobal", {"position": [25, 5, 4], "block": STONE}),
            ("placeBlockGlobal", {"position": [2, -17, 2], "block": STONE}),
            ("placeBlockGlobal", {"position": [2, 32, 2], "block": STONE}),
            ("worldSliceDecay", {}),
            ("getBlockGlobal", {"position": [2, 31, 2]}),
            ("updateWorldSlice", {}),
            ("worldSliceDecay", {}),
            ("getBlockGlobal", {"position": [3, 5, 4]}),
            ("loadWorldSlice", {"heightmapTypes": ["WORLD_SURFACE"]}),
            ("updateWorldSlice", {}),
            ("set", {"property": "dimension", "value": "the_nether"}),
            ("worldSliceDecay", {}),
            ("updateWorldSlice", {}),
        ]),
        ("multithreading", {"buffering": True, "bufferLimit": 2, "multithreading": True, "multithreadingWorkers": 1}, [
            ("placeBlock", {"position": [0, 0, 0], "block": STONE}),
            ("placeBlock", {"position": [1, 0, 0], "block": DIRT}),
            ("placeBlock", {"position": [2, 0, 0], "block": GLASS}),
            ("runCommand", {"command": "say threaded", "syncWithBuffer": True}),
            ("placeBlock", {"position": [3, 0, 0], "block": BARRIER}),
            ("placeBlock", {"position": [4, 0, 0], "block": STONE}),
            ("awaitBufferFlushes", {}),
            ("getBlock", {"position": [9, 9, 9]}),
            ("flushBuffer", {}),
            ("awaitBufferFlushes", {}),
            ("get", {"property": "multithreading"}),
            ("set", {"property": "multithreading", "value": False}),
            ("placeBlock", {"position": [5, 0, 0], "block": STONE}),
            ("placeBlock", {"position": [6, 0, 0], "block": STONE}),
            ("placeBlock", {"position": [7, 0, 0], "block": STONE}),
            ("flushBuffer", {}),
        ]),
        ("drop", {"buffering": True}, [
            ("placeBlock", {"position": [0, 0, 0], "block": STONE}),
            ("placeBlock", {"position": [1, 0, 0], "block": CHEST}),
            ("runCommand", {"command": "say bye", "syncWithBuffer": True}),
            ("delete", {}),
        ]),
    ]


def runScenario(settings: dict[str, Any], ops: list[tuple[str, dict[str, Any]]], runnerClass: type[_Runner] = _Runner) -> dict[str, Any]:
    server = FakeGdmcServer()
    picker = _CounterPicker()
    originalRandom = editor_module.random
    editor_module.random = picker # type: ignore[assignment]
    try:
        runner = runnerClass(server, settings)
        results = [runner.record(op, args) for op, args in ops]
        if runner.editor is not None:
            runner.editor.flushBuffer()
            runner.editor.awaitBufferFlushes()
            runner.editor = None
            gc.collect()
        return {"settings": settings, "ops": results, "transcript": list(server.transcript)}
    finally:
        editor_module.random = originalRandom
        server.close()


def fixtureData() -> dict[str, Any]:
    return {"scenarios": {name: runScenario(settings, ops) for name, settings, ops in scenarios()}}
