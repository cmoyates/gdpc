"""Characterization tests for gdpc.interface against a local HTTP server (golden fixtures + quirks)."""

import cases_interface
from cases_interface import _Server
from fixtures import assertFixtureUpToDate
from gdpc import interface
from gdpc.block import Block


def test_fixtures_up_to_date():
    assertFixtureUpToDate("interface", cases_interface.fixtureData())


def _request(function, response, **kwargs):
    server = _Server()
    try:
        server.response = response
        getattr(interface, function)(**kwargs, host=server.host)
        return server.requests[0]
    finally:
        server.close()


def test_bool_query_parameters_use_python_spelling():
    request = _request("getEntities", {"body": "[]"}, includeData=False)
    assert request["path"] == "/entities?includeData=False"


def test_return_compressed_false_still_accepts_gzip():
    # Quirk: requests' default Accept-Encoding is sent when returnCompressed is not True.
    request = _request("getStructure", {"body": ""}, position=(0, 0, 0), size=(1, 1, 1), returnCompressed=False)
    assert request["headers"]["Accept-Encoding"] == "gzip, deflate"


def test_place_blocks_data_is_python_repr():
    # Quirk: block data is written with repr(), so the body is not strict JSON.
    request = _request("placeBlocks", {"body": "[]"}, blocks=[((0, 0, 0), Block("minecraft:chest", data="{Items:[]}"))])
    assert request["body"] == "[{\"x\":0,\"y\":0,\"z\":0,\"id\":\"minecraft:chest\",\"data\":'{Items:[]}'}]"


def test_mirror_on_both_axes_becomes_rotation():
    request = _request("placeStructure", {"body": "{}"}, structureData=b"", position=(0, 0, 0), mirror=(1, 1), rotate=1)
    assert "rotate=3" in request["path"] and "mirror" not in request["path"]
