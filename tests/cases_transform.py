"""Golden fixture cases for gdpc.transform."""

from __future__ import annotations

import random
from typing import Any

from gdpc.transform import (
    Transform,
    flippedBoxTransform,
    rotatedBoxTransform,
    rotatedBoxTransformAndSize,
    toTransform,
)
from gdpc.vector_tools import Box

from fixtures import Case, recordCases


TRANSLATIONS = [(0, 0, 0), (3, -2, 7), (-11, 64, 5)]
FLIPS = [(a, b, c) for a in (False, True) for b in (False, True) for c in (False, True)]
VECS = [(0, 0, 0), (1, 0, 0), (0, 0, 1), (2, 5, -3), (-7, 1, 4)]


def allTransforms() -> list[tuple[tuple[int, int, int], int, tuple[bool, bool, bool]]]:
    return [(t, r, f) for t in TRANSLATIONS for r in range(4) for f in FLIPS]


def _t(args: dict[str, Any], prefix: str = "") -> Transform:
    return Transform(args[prefix + "translation"], args[prefix + "rotation"], args[prefix + "flip"])


def _json(t: Transform) -> dict[str, Any]:
    return {"translation": list(t.translation), "rotation": t.rotation, "flip": [bool(b) for b in t.flip]}


def _push(a: Transform, b: Transform) -> Transform:
    a.push(b)
    return a


def _pop(a: Transform, b: Transform) -> Transform:
    a.pop(b)
    return a


def _invert(a: Transform) -> Transform:
    a.invert()
    return a


def _setRotation(a: Transform, value: int) -> Transform:
    a.rotation = value
    return a


def cases() -> list[Case]:
    out: list[Case] = []
    rng = random.Random(20241215)
    transforms = allTransforms()
    for translation, rotation, flip in transforms:
        args = {"translation": translation, "rotation": rotation, "flip": flip}
        out.append(Case("Transform.repr", lambda **a: repr(_t(a)), args))
        out.append(Case("Transform.inverted", lambda **a: _json(_t(a).inverted()), args))
        out.append(Case("Transform.invert", lambda **a: _json(_invert(_t(a))), args))
        for vec in VECS:
            out.append(Case("Transform.apply", lambda vec, **a: _t(a).apply(vec), {**args, "vec": vec}))
            out.append(Case("Transform.invApply", lambda vec, **a: _t(a).invApply(vec), {**args, "vec": vec}))
    for _ in range(150):
        (t1, r1, f1), (t2, r2, f2) = rng.choice(transforms), rng.choice(transforms)
        args = {"translation": t1, "rotation": r1, "flip": f1, "otherTranslation": t2, "otherRotation": r2, "otherFlip": f2}
        out.append(Case("Transform.compose", lambda **a: _json(_t(a).compose(_t(a, "other_"))), _snake(args)))
        out.append(Case("Transform.invCompose", lambda **a: _json(_t(a).invCompose(_t(a, "other_"))), _snake(args)))
        out.append(Case("Transform.composeInv", lambda **a: _json(_t(a).composeInv(_t(a, "other_"))), _snake(args)))
        out.append(Case("Transform.push", lambda **a: _json(_push(_t(a), _t(a, "other_"))), _snake(args)))
        out.append(Case("Transform.pop", lambda **a: _json(_pop(_t(a), _t(a, "other_"))), _snake(args)))
    for value in (-5, -1, 0, 3, 4, 9):
        out.append(Case("Transform.setRotation", lambda value: _json(_setRotation(Transform(), value)), {"value": value}))
    for rotation in (4, 5, -1):
        out.append(Case("Transform.apply", lambda vec, **a: _t(a).apply(vec), {"translation": (0, 0, 0), "rotation": rotation, "flip": (False, False, False), "vec": (1, 2, 3)}))
    out.append(Case("toTransform", lambda value: _json(toTransform(value)), {"value": (4, 5, 6)}))
    for offset, size in [((0, 0, 0), (4, 3, 2)), ((-3, 5, 2), (1, 7, 6))]:
        for rotation in range(4):
            out.append(Case("rotatedBoxTransform", lambda offset, size, rotation: _json(rotatedBoxTransform(Box(offset, size), rotation)), {"offset": offset, "size": size, "rotation": rotation}))
            out.append(Case("rotatedBoxTransformAndSize", lambda offset, size, rotation: (lambda ts: [_json(ts[0]), list(ts[1])])(rotatedBoxTransformAndSize(Box(offset, size), rotation)), {"offset": offset, "size": size, "rotation": rotation}))
        for flip in FLIPS:
            out.append(Case("flippedBoxTransform", lambda offset, size, flip: _json(flippedBoxTransform(Box(offset, size), flip)), {"offset": offset, "size": size, "flip": flip}))
    return out


def _snake(args: dict[str, Any]) -> dict[str, Any]:
    return {
        "translation": args["translation"], "rotation": args["rotation"], "flip": args["flip"],
        "other_translation": args["otherTranslation"], "other_rotation": args["otherRotation"], "other_flip": args["otherFlip"],
    }


def fixtureData() -> dict[str, Any]:
    return {"cases": recordCases(cases())}
