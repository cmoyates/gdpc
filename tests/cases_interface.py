"""Golden fixture cases for gdpc.interface.

Each case calls one interface function against a local HTTP server that returns a canned
response, and records the request gdpc sent (method, path with query string, Accept headers and
body) together with gdpc's result or exception. The Rust tests replay the same responses with
mockito and compare the requests and results.
"""

from __future__ import annotations

import gzip
import socket
import threading
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from typing import Any

from gdpc import interface
from gdpc.block import Block

from cases_block import _blockJson
from fixtures import toJson


RECORDED_HEADERS = ("Accept", "Accept-Encoding")


def _encodeBody(body: bytes) -> dict[str, str]:
    try:
        return {"body": body.decode("utf-8")}
    except UnicodeDecodeError:
        return {"bodyHex": body.hex()}


def _decodeBody(spec: dict[str, Any]) -> bytes:
    if "bodyHex" in spec:
        return bytes.fromhex(spec["bodyHex"])
    return spec.get("body", "").encode("utf-8")


class _Server:
    """A local HTTP server that records one request and replies with a canned response."""

    def __init__(self) -> None:
        self.response: dict[str, Any] = {}
        self.requests: list[dict[str, Any]] = []
        server = self

        class Handler(BaseHTTPRequestHandler):
            def handle_any(self) -> None:
                length = int(self.headers.get("Content-Length") or 0)
                body = self.rfile.read(length) if length else b""
                server.requests.append({
                    "method": self.command,
                    "path": self.path,
                    "headers": {name: self.headers.get(name) for name in RECORDED_HEADERS},
                    **_encodeBody(body),
                })
                payload = _decodeBody(server.response)
                self.send_response(server.response.get("status", 200))
                for name, value in server.response.get("headers", {}).items():
                    self.send_header(name, value)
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


def _closedPortHost() -> str:
    with socket.socket() as s:
        s.bind(("127.0.0.1", 0))
        port = s.getsockname()[1]
    return f"http://127.0.0.1:{port}"


def _json(body: str, status: int = 200) -> dict[str, Any]:
    return {"status": status, "body": body}


# ==================================================================================================
# Argument conversion (JSON args -> gdpc call)
# ==================================================================================================


def _block(spec: dict[str, Any]) -> Block:
    return Block(spec["id"], dict(spec.get("states", [])), spec.get("data"))


def _call(function: str, args: dict[str, Any], host: str) -> Any:
    kwargs = dict(args)
    if function == "placeBlocks":
        kwargs["blocks"] = [(tuple(pos), _block(b)) for pos, b in args["blocks"]]
    if function == "placeStructure":
        kwargs["structureData"] = bytes.fromhex(args["structureData"])
    result = getattr(interface, function)(**kwargs, host=host)
    if function == "getBlocks":
        return [[toJson(pos), _blockJson(block)] for pos, block in result]
    if isinstance(result, bytes):
        return {"hex": result.hex()}
    return toJson(result)


SAMPLE_STRUCTURE = gzip.compress(b"\x0a\x00\x00\x03\x00\x01x\x00\x00\x00\x05\x00", mtime=0)


def _cases() -> list[tuple[str, dict[str, Any], dict[str, Any] | None]]:
    """(function, args, response); a response of None means nothing listens on the host."""
    blocksBody = (
        '[{"x":1,"y":2,"z":3,"id":"minecraft:stone"},'
        '{"x":-4,"y":64,"z":9,"id":"minecraft:chest","state":{"facing":"north","type":"single","waterlogged":"false"},"data":"{Items:[]}"},'
        '{"x":0,"y":0,"z":0,"id":"minecraft:oak_sign","state":{},"data":"{}"}]'
    )
    stone = {"id": "minecraft:stone"}
    chest = {"id": "minecraft:chest", "states": [["facing", "north"], ["type", "single"]], "data": "{Items:[{Slot:0b,id:\"minecraft:apple\",Count:1b}]}"}
    sign = {"id": "minecraft:oak_sign", "states": [["rotation", "4"]], "data": "{front_text:{messages:['\"it\\'s\"','\"\"','\"\"','\"\"']}}"}
    unicode = {"id": "minecraft:player_head", "states": [["custom", "café ☃"]]}
    placeBody = '[{"status":1},{"status":0},{"status":0,"message":"Could not place block"}]'
    entities = [{"id": "minecraft:cat", "x": 1, "y": "~2", "z": -3, "data": "{CustomName:'\"Tom\"'}"}, {"id": "minecraft:pig", "x": "~", "y": 0, "z": "~ é"}]
    out: list[tuple[str, dict[str, Any], dict[str, Any] | None]] = [
        ("getBlocks", {"position": [1, 2, 3]}, _json(blocksBody)),
        ("getBlocks", {"position": [-5, 0, 7], "size": [2, -3, 4], "dimension": "the_nether", "includeState": False, "includeData": False}, _json("[]")),
        ("getBlocks", {"position": [0, 0, 0]}, _json("Internal error", 500)),
        ("getBlocks", {"position": [0, 0, 0]}, _json("not json")),
        ("getBlocks", {"position": [0, 0, 0]}, _json('{"message": "Bad request"}', 400)),
        ("getBlocks", {"position": [0, 0, 0]}, _json('[{"x":1,"y":2,"id":"minecraft:stone"}]')),
        ("getBlocks", {"position": [0, 0, 0]}, None),
        ("getBiomes", {"position": [3, 4, 5]}, _json('[{"x":3,"y":4,"z":5,"id":"minecraft:plains"},{"x":3,"y":400,"z":5,"id":""}]')),
        ("getBiomes", {"position": [3, 4, 5], "size": [1, 1, 1], "dimension": "the_end"}, _json("[]")),
        ("placeBlocks", {"blocks": [[[1, 2, 3], stone], [[4, -5, 6], chest], [[7, 8, 9], sign]]}, _json(placeBody)),
        ("placeBlocks", {"blocks": [[[0, 0, 0], unicode]], "dimension": "overworld", "doBlockUpdates": False, "spawnDrops": True}, _json('[{"status":1}]')),
        ("placeBlocks", {"blocks": [[[0, 0, 0], stone]], "customFlags": "0100011", "doBlockUpdates": False}, _json('[{"status":1}]')),
        ("placeBlocks", {"blocks": []}, _json("[]")),
        ("placeBlocks", {"blocks": [[[0, 0, 0], stone]]}, _json("oops", 500)),
        ("runCommand", {"command": "time set 1000\nsay héllo wörld\nbogus"}, _json('[{"status":1,"message":"Set the time to 1000"},{"status":1},{"status":0,"message":"Unknown command"}]')),
        ("runCommand", {"command": "say hi", "dimension": "the_nether"}, _json('[{"status":0}]')),
        ("getBuildArea", {}, _json('{"xFrom":-10,"yFrom":0,"zFrom":5,"xTo":20,"yTo":255,"zTo":-5}')),
        ("getBuildArea", {}, _json("-1")),
        ("getBuildArea", {}, _json('{"message":"No build area set"}', 404)),
        ("getBuildArea", {}, _json('{"xFrom":0}')),
        ("getChunks", {"position": [1, -2]}, {"status": 200, "body": "{Chunk data}"}),
        ("getChunks", {"position": [1, -2], "size": [3, 4], "dimension": "the_end", "asBytes": True}, {"status": 200, "bodyHex": "0a0000ff00"}),
        ("getChunks", {"position": [0, 0]}, {"status": 404, "body": "Chunk not found"}),
        ("placeStructure", {"structureData": SAMPLE_STRUCTURE.hex(), "position": [1, 2, 3]}, _json('[{"status":1}]')),
        ("placeStructure", {"structureData": "00ff", "position": [0, 0, 0], "mirror": [1, 1], "rotate": 3, "pivot": [1, 2, 3], "includeEntities": True, "dimension": "the_nether"}, _json('{"status":1}')),
        ("placeStructure", {"structureData": "00", "position": [0, 0, 0], "mirror": [1, 0], "rotate": 5, "includeEntities": False, "customFlags": "0000010"}, _json("{}")),
        ("placeStructure", {"structureData": "00", "position": [0, 0, 0], "mirror": [0, 1], "rotate": -1, "doBlockUpdates": False, "spawnDrops": True}, _json("{}")),
        ("placeStructure", {"structureData": "00", "position": [0, 0, 0], "mirror": [0, 0], "rotate": 0}, _json("{}")),
        ("getStructure", {"position": [1, 2, 3], "size": [4, 5, 6]}, {"status": 200, "bodyHex": SAMPLE_STRUCTURE.hex()}),
        ("getStructure", {"position": [1, 2, 3], "size": [4, 5, 6], "dimension": "the_end", "includeEntities": True, "returnCompressed": False}, {"status": 200, "headers": {"Content-Encoding": "gzip"}, "bodyHex": SAMPLE_STRUCTURE.hex()}),
        ("getStructure", {"position": [0, 0, 0], "size": [1, 1, 1], "includeEntities": False, "returnCompressed": None}, {"status": 200, "bodyHex": "0a0000"}),
        ("getHeightmap", {}, _json("[[1,2,3],[4,5,6]]")),
        ("getHeightmap", {"position": [1, 2, 3], "size": [2, 1, 2], "heightmapType": "OCEAN_FLOOR", "dimension": "the_nether"}, _json("[[64,65],[-3,0]]")),
        ("getHeightmap", {"blocks": ["minecraft:air", "minecraft:oak_leaves"], "yMin": -10, "yMax": 100}, _json("[[7]]")),
        ("getHeightmap", {"blocks": ["#minecraft:logs"], "yMax": 100, "heightmapType": "WORLD_SURFACE"}, _json("[]")),
        ("getHeightmap", {"blocks": [], "yMin": 5}, _json("[[1],[2]]")),
        ("placeEntities", {"entities": entities, "position": [10, 64, -10]}, _json('[{"status":1},{"status":0,"message":"Invalid entity"}]')),
        ("placeEntities", {"entities": [], "position": [0, 0, 0], "dimension": "the_end"}, _json("[]")),
        ("updateEntities", {"entities": [{"uuid": "475fb218-68f1-4464-8ac5-e559afd8e00d", "data": "{Health:1f}"}], "dimension": "overworld"}, _json('[{"status":1}]')),
        ("removeEntities", {"entities": ["475fb218-68f1-4464-8ac5-e559afd8e00d", "e9e95c51-a1f1-4fee-a4a1-a37b4a1c3d8e"]}, _json('[{"status":1},{"status":0}]')),
        ("getEntities", {}, _json('[{"uuid":"475fb218","data":"{Health:20f}"}]')),
        ("getEntities", {"selector": "@e[type=minecraft:cat,distance=..5]", "includeData": False, "dimension": "the_end"}, _json("[]")),
        ("getPlayers", {}, _json('[{"name":"Steve","uuid":"abc"}]')),
        ("getPlayers", {"selector": "@a[name=Alex Smith]", "includeData": False}, _json("[]")),
        ("getVersion", {}, {"status": 200, "body": "1.21.4"}),
        ("getVersion", {}, {"status": 500, "body": "boom"}),
    ]
    return out


def fixtureData() -> dict[str, Any]:
    server = _Server()
    records: dict[str, list[dict[str, Any]]] = {}
    try:
        for function, args, response in _cases():
            server.requests.clear()
            host = _closedPortHost() if response is None else server.host
            server.response = response or {}
            record: dict[str, Any] = {"args": args, "response": response}
            try:
                record["result"] = _call(function, args, host)
            except Exception as e: # noqa: BLE001
                record["error"] = type(e).__name__
            record["requests"] = list(server.requests)
            records.setdefault(function, []).append(record)
    finally:
        server.close()
    return {"cases": records}


