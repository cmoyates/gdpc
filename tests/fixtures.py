"""Golden-fixture machinery shared by the characterization tests.

Each module's fixture cases are recorded by running the real gdpc code, then written to JSON in the
Rust port (gdrc) as the reference it must reproduce. `generate_fixtures.py` writes the files; the
`test_fixtures_up_to_date` tests check that they match the current gdpc behavior.
"""

from __future__ import annotations

import json
import math
import os
from pathlib import Path
from typing import Any, Callable

import numpy as np
from pyglm import glm

from gdpc.vector_tools import Box, Rect


GDRC_FIXTURE_DIR = Path(os.environ.get(
    "GDRC_FIXTURE_DIR",
    Path(__file__).resolve().parents[3] / "Rust" / "gdrc" / "tests" / "fixtures",
))


def toJson(value: Any) -> Any:
    """Converts gdpc values to plain JSON values."""
    if isinstance(value, (glm.ivec2, glm.ivec3, glm.bvec2, glm.bvec3, glm.vec2, glm.vec3)):
        return [toJson(v) for v in value]
    if isinstance(value, Rect):
        return {"offset": toJson(value.offset), "size": toJson(value.size)}
    if isinstance(value, Box):
        return {"offset": toJson(value.offset), "size": toJson(value.size)}
    if isinstance(value, np.ndarray):
        return toJson(value.tolist())
    if isinstance(value, (bool, np.bool_)):
        return bool(value)
    if isinstance(value, (int, np.integer)):
        return int(value)
    if isinstance(value, (float, np.floating)):
        if math.isnan(value):
            return "nan"
        if math.isinf(value):
            return "inf" if value > 0 else "-inf"
        return float(value)
    if isinstance(value, str) or value is None:
        return value
    if isinstance(value, dict):
        return {str(k): toJson(v) for k, v in value.items()}
    if isinstance(value, (list, tuple, set, frozenset)) or hasattr(value, "__iter__"):
        return [toJson(v) for v in value]
    msg = f"Cannot convert {type(value)} to JSON"
    raise TypeError(msg)


class Case:
    """One recorded call: ``function(**args)``, stored under ``name``.

    ``order`` is "ordered" when the output order is part of the behavior, or "unordered" when
    gdpc produces it from a set (then the result is stored sorted, and Rust compares sorted).
    """

    def __init__(self, name: str, function: Callable[..., Any], args: dict[str, Any], order: str = "ordered", jsonArgs: dict[str, Any] | None = None) -> None:
        self.name = name
        self.function = function
        self.args = args
        self.order = order
        self.jsonArgs = jsonArgs

    def record(self) -> dict[str, Any]:
        try:
            result = toJson(self.function(**self.args))
        except Exception as e: # noqa: BLE001
            return {"args": toJson(self.jsonArgs or self.args), "error": type(e).__name__}
        if self.order == "unordered":
            result = sorted(result)
        return {"args": toJson(self.jsonArgs or self.args), "result": result, "order": self.order}


def recordCases(cases: list[Case]) -> dict[str, list[dict[str, Any]]]:
    out: dict[str, list[dict[str, Any]]] = {}
    for case in cases:
        out.setdefault(case.name, []).append(case.record())
    return out


def dumps(data: Any) -> str:
    return json.dumps(data, indent=1, sort_keys=True) + "\n"


def fixturePath(module: str) -> Path:
    return GDRC_FIXTURE_DIR / f"{module}.json"


def writeFixture(module: str, data: Any) -> None:
    GDRC_FIXTURE_DIR.mkdir(parents=True, exist_ok=True)
    fixturePath(module).write_text(dumps(data), encoding="utf-8")


def assertFixtureUpToDate(module: str, data: Any) -> None:
    path = fixturePath(module)
    assert path.exists(), f"{path} missing: run tests/generate_fixtures.py"
    assert path.read_text(encoding="utf-8") == dumps(data), f"{path} is stale: run tests/generate_fixtures.py"
