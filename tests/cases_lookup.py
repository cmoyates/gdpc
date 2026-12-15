"""Golden fixture data for gdpc.lookup (deprecated upstream, but ported for completeness).

`canonicalConstants()` is the single source for both the fixture and the generated Rust module
(`generate_lookup_rs.py`), with a deterministic order:
- sets are sorted (None first);
- dicts keep insertion order, except the two built by iterating over sets
  (BLOCK_TO_COLOR, CONTAINER_BLOCK_TO_INVENTORY_SIZE), whose insertion order depends on string
  hashing; those are sorted by key.
"""

from __future__ import annotations

import warnings
from typing import Any

from pyglm.glm import ivec2

with warnings.catch_warnings():
    warnings.simplefilter("ignore", DeprecationWarning)
    from gdpc import lookup

from fixtures import Case, recordCases


SKIPPED = {"hexval", "bid", "size", "ids"}  # Leftover module-level loop variables.
SORTED_DICTS = {"BLOCK_TO_COLOR", "CONTAINER_BLOCK_TO_INVENTORY_SIZE"}


def _sortedSet(values: Any) -> list[Any]:
    return sorted(values, key=lambda v: (v is not None, v or ""))


def _value(value: Any) -> Any:
    if isinstance(value, (set, frozenset)):
        return _sortedSet(value)
    if isinstance(value, tuple):
        return list(value)
    if isinstance(value, ivec2):
        return [value.x, value.y]
    return value


def constantKind(value: Any) -> str:
    """A short description of the constant's shape, used to pick the Rust type."""
    if isinstance(value, bool):
        raise TypeError("unexpected bool constant")
    if isinstance(value, int):
        return "int"
    if isinstance(value, (set, frozenset)):
        return "option_set" if None in value else "set"
    if isinstance(value, dict):
        key = {type(k).__name__ for k in value}
        val = {"set" if isinstance(v, (set, frozenset, tuple)) else type(v).__name__ for v in value.values()}
        if len(key) != 1 or len(val) != 1:
            raise TypeError(f"mixed dict types {key} -> {val}")
        return f"dict_{key.pop()}_{val.pop()}"
    raise TypeError(f"unexpected constant type {type(value).__name__}")


def canonicalConstants() -> dict[str, tuple[str, Any]]:
    out: dict[str, tuple[str, Any]] = {}
    for name, value in vars(lookup).items():
        if not name.isupper() or name in SKIPPED:
            continue
        kind = constantKind(value)
        if isinstance(value, dict):
            items = list(value.items())
            if name in SORTED_DICTS:
                items.sort(key=lambda kv: kv[0])
            out[name] = (kind, [[_value(k), _value(v)] for k, v in items])
        else:
            out[name] = (kind, _value(value))
    return out


def _variate(variations: list[Any], extensions: Any = None, isPrefix: bool = False, separator: str = "_", namespace: Any = "minecraft") -> list[str]:
    return sorted(lookup.variate(variations, extensions, isPrefix, separator, namespace))


def cases() -> list[Case]:
    out: list[Case] = []
    def add(**args: Any) -> None:
        out.append(Case("variate", _variate, args))
    add(variations=["oak", "birch"])
    add(variations=["oak", "birch"], extensions="log")
    add(variations=["oak", "birch"], extensions=["log", "wood"])
    add(variations=["oak", "birch"], extensions=["log", None])
    add(variations=["red", None], extensions="sand")
    add(variations=["red", None], extensions="sand", isPrefix=True)
    add(variations=["oak"], extensions=["planks"], isPrefix=True, separator="-")
    add(variations=["oak"], extensions="log", namespace=None)
    add(variations=["oak"], extensions="log", namespace="mod")
    add(variations=["oak", None])  # Quirk: None without an extension becomes "None".
    add(variations=[None], extensions=[None])  # Quirk: TypeError (join of (None,)).
    add(variations=[], extensions=["a"])
    add(variations=["a"], extensions=[])
    return out


def fixtureData() -> dict[str, Any]:
    return {
        "constants": {name: {"kind": kind, "value": value} for name, (kind, value) in canonicalConstants().items()},
        "cases": recordCases(cases()),
    }
