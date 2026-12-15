"""Golden fixture cases for gdpc.block_state_tools."""

from __future__ import annotations

from typing import Any

from gdpc import block_state_tools as bst

from fixtures import Case, recordCases


AXES = ["x", "y", "z", "w", ""]
FACINGS = ["up", "down", "north", "east", "south", "west", "sideways", ""]
ROTATIONS = [*(str(i) for i in range(16)), "16", "-1", "+3", " 7 ", "abc", ""]
QUARTER_TURNS = [-5, -1, 0, 1, 2, 3, 4, 7]
FLIPS = [(a, b, c) for a in (False, True) for b in (False, True) for c in (False, True)]
HALVES = ["bottom", "top", "lower", "upper", ""]
VECS = [(1, 0, 0), (0, 1, 0), (0, 0, 1), (-1, 0, 0), (0, -1, 0), (0, 0, -1), (5, 0, 0), (0, -7, 0), (0, 0, 0), (1, 1, 0), (1, 0, -1), (2, 3, 4)]


def cases() -> list[Case]:
    out: list[Case] = []
    for facing in FACINGS:
        out.append(Case("facingToRotation", bst.facingToRotation, {"facing": facing}))
        out.append(Case("facingToVector", bst.facingToVector, {"facing": facing}))
        out.append(Case("invertFacing", bst.invertFacing, {"facing": facing}))
        for rotation in QUARTER_TURNS:
            out.append(Case("rotateFacing", bst.rotateFacing, {"facing": facing, "rotation": rotation}))
        for flip in FLIPS:
            out.append(Case("flipFacing", bst.flipFacing, {"facing": facing, "flip": flip}))
            for rotation in QUARTER_TURNS:
                out.append(Case("transformFacing", bst.transformFacing, {"facing": facing, "rotation": rotation, "flip": flip}))
    for rotation in ROTATIONS:
        out.append(Case("rotationToFacing", bst.rotationToFacing, {"rotation": rotation}))
        out.append(Case("rotationToVector", bst.rotationToVector, {"rotation": rotation}))
        for turns in QUARTER_TURNS:
            out.append(Case("rotateRotation", bst.rotateRotation, {"blockStateRotation": rotation, "rotation": turns}))
        for flip in FLIPS:
            out.append(Case("flipRotation", bst.flipRotation, {"rotation": rotation, "flip": flip}))
            for turns in (0, 1, 3, -2):
                out.append(Case("transformRotation", bst.transformRotation, {"blockStateRotation": rotation, "rotation": turns, "flip": flip}))
    for axis in AXES:
        out.append(Case("axisToVector", bst.axisToVector, {"axis": axis}))
        for rotation in QUARTER_TURNS:
            out.append(Case("rotateAxis", bst.rotateAxis, {"axis": axis, "rotation": rotation}))
            out.append(Case("transformAxis", bst.transformAxis, {"axis": axis, "rotation": rotation}))
    for vec in VECS:
        out.append(Case("vectorToAxis", bst.vectorToAxis, {"vec": vec}))
        out.append(Case("vectorToFacing", bst.vectorToFacing, {"vec": vec}))
    for half in HALVES:
        out.append(Case("invertHalf", bst.invertHalf, {"half": half}))
        for flip in FLIPS:
            out.append(Case("flipHalf", bst.flipHalf, {"half": half, "flip": flip}))
            out.append(Case("transformHalf", bst.transformHalf, {"half": half, "flip": flip}))
    return out


def fixtureData() -> dict[str, Any]:
    return {
        "constants": {
            "AXIS_VALUES": list(bst.AXIS_VALUES),
            "FACING_VALUES": list(bst.FACING_VALUES),
            "ROTATION_VALUES": list(bst.ROTATION_VALUES),
        },
        "cases": recordCases(cases()),
    }
