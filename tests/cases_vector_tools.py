"""Golden fixture cases for gdpc.vector_tools."""

from __future__ import annotations

from typing import Any

import numpy as np

from gdpc import vector_tools as vt
from gdpc.vector_tools import Box, Rect

from fixtures import Case, recordCases, toJson


CONSTANT_NAMES_UNORDERED = [
    "CARDINALS_2D", "INTERCARDINALS_2D", "CARDINALS_AND_DIAGONALS_2D", "DIAGONALS_2D",
    "CARDINALS_3D", "INTERCARDINALS_3D", "CARDINALS_AND_DIAGONALS_3D", "DIRECTIONS_3D",
    "EDGE_DIAGONALS_3D", "DIRECTIONS_AND_EDGE_DIAGONALS_3D", "CORNER_DIAGONALS_3D",
    "DIRECTIONS_AND_ALL_DIAGONALS_3D", "DIAGONALS_3D",
]
CONSTANT_NAMES_ORDERED = [
    "ZERO_2D", "X_2D", "Y_2D", "XY_2D", "EAST_2D", "WEST_2D", "SOUTH_2D", "NORTH_2D",
    "NORTHWEST_2D", "NORTHEAST_2D", "SOUTHEAST_2D", "SOUTHWEST_2D",
    "ORDERED_CARDINALS_2D", "ORDERED_INTERCARDINALS_2D", "ORDERED_CARDINALS_AND_DIAGONALS_2D",
    "ZERO_3D", "X_3D", "Y_3D", "Z_3D", "XY_3D", "XZ_3D", "YZ_3D", "XYZ_3D",
    "UP_3D", "DOWN_3D", "EAST_3D", "WEST_3D", "SOUTH_3D", "NORTH_3D",
    "NORTHEAST_3D", "NORTHWEST_3D", "SOUTHWEST_3D", "SOUTHEAST_3D",
    "ORDERED_CARDINALS_3D", "ORDERED_INTERCARDINALS_3D", "ORDERED_CARDINALS_AND_DIAGONALS_3D",
    "ORDERED_DIRECTIONS_3D", "ORDERED_EDGE_DIAGONALS_3D", "ORDERED_DIRECTIONS_AND_EDGE_DIAGONALS_3D",
    "ORDERED_CORNER_DIAGONALS_3D", "ORDERED_DIRECTIONS_AND_ALL_DIAGONALS_3D", "ORDERED_DIAGONALS",
]


def constants() -> dict[str, Any]:
    out: dict[str, Any] = {}
    for name in CONSTANT_NAMES_UNORDERED:
        out[name] = sorted(toJson(getattr(vt, name)))
    for name in CONSTANT_NAMES_ORDERED:
        out[name] = toJson(getattr(vt, name))
    return out


VECS2 = [(0, 0), (3, -5), (-7, 2), (-16, -17), (15, 31)]
VECS3 = [(0, 0, 0), (3, -5, 9), (-7, 2, -1), (-16, -17, -33), (15, 31, 64)]
RECTS = [((0, 0), (4, 3)), ((-5, 2), (1, 1)), ((2, -3), (5, 6)), ((0, 0), (0, 0)), ((1, 1), (-3, 2))]
BOXES = [((0, 0, 0), (4, 3, 2)), ((-5, 2, 1), (1, 1, 1)), ((2, -3, 4), (3, 4, 5)), ((0, 0, 0), (0, 0, 0)), ((1, 1, 1), (-3, 2, 2)), ((0, 0, 0), (2, 1, 3))]
FLIPS2 = [(False, False), (True, False), (False, True), (True, True)]
FLIPS3 = [(a, b, c) for a in (False, True) for b in (False, True) for c in (False, True)]


def rectCases() -> list[Case]:
    cases: list[Case] = []
    def rectProp(prop: str) -> None:
        for offset, size in RECTS:
            cases.append(Case(f"Rect.{prop}", lambda offset, size: getattr(Rect(offset, size), prop), {"offset": offset, "size": size}))
    for prop in ("begin", "end", "last", "middle", "center", "area", "corners", "outline"):
        rectProp(prop)
    for offset, size in RECTS:
        args = {"offset": offset, "size": size}
        cases.append(Case("Rect.points", lambda offset, size: list(Rect(offset, size)), args))
        cases.append(Case("Rect.repr", lambda offset, size: repr(Rect(offset, size)), args))
        for vec in [(0, 0), (1, 1), (3, 2), (4, 3), (-5, 2), (-4, 2), (6, -9), (2, 2)]:
            vargs = {**args, "vec": vec}
            cases.append(Case("Rect.contains", lambda offset, size, vec: Rect(offset, size).contains(vec), vargs))
            cases.append(Case("Rect.squaredDistanceToVec", lambda offset, size, vec: Rect(offset, size).squaredDistanceToVec(vec), vargs))
            cases.append(Case("Rect.distanceToVec", lambda offset, size, vec: Rect(offset, size).distanceToVec(vec), vargs))
            cases.append(Case("Rect.translated", lambda offset, size, vec: Rect(offset, size).translated(vec), vargs))
            cases.append(Case("Rect.centeredSubRectOffset", lambda offset, size, vec: Rect(offset, size).centeredSubRectOffset(vec), vargs))
            cases.append(Case("Rect.centeredSubRect", lambda offset, size, vec: Rect(offset, size).centeredSubRect(vec), vargs))
            cases.append(Case("Rect.setEnd", lambda offset, size, vec: _set(Rect(offset, size), "end", vec), vargs))
            cases.append(Case("Rect.setLast", lambda offset, size, vec: _set(Rect(offset, size), "last", vec), vargs))
        for other in RECTS:
            oargs = {**args, "otherOffset": other[0], "otherSize": other[1]}
            cases.append(Case("Rect.collides", lambda offset, size, otherOffset, otherSize: Rect(offset, size).collides(Rect(otherOffset, otherSize)), oargs))
        for d in (-2, -1, 0, 1, 2):
            dargs = {**args, "amount": d}
            cases.append(Case("Rect.dilated", lambda offset, size, amount: Rect(offset, size).dilated(amount), dargs))
            cases.append(Case("Rect.eroded", lambda offset, size, amount: Rect(offset, size).eroded(amount), dargs))
        for oy, sy in ((0, 0), (-3, 5)):
            cases.append(Case("Rect.toBox", lambda offset, size, offsetY, sizeY: Rect(offset, size).toBox(offsetY, sizeY), {**args, "offsetY": oy, "sizeY": sy}))
    for a in VECS2:
        for b in VECS2:
            cases.append(Case("Rect.between", vt.Rect.between, {"cornerA": a, "cornerB": b}))
    for points in ([(0, 0)], [(3, -5), (-7, 2), (1, 1)], VECS2):
        cases.append(Case("Rect.bounding", vt.Rect.bounding, {"points": points}))
    return cases


def boxCases() -> list[Case]:
    cases: list[Case] = []
    for offset, size in BOXES:
        args = {"offset": offset, "size": size}
        for prop in ("begin", "end", "last", "middle", "center", "volume", "corners", "shell", "wireframe"):
            cases.append(Case(f"Box.{prop}", lambda offset, size, prop=prop: getattr(Box(offset, size), prop), args))
        cases.append(Case("Box.points", lambda offset, size: list(Box(offset, size)), args))
        cases.append(Case("Box.repr", lambda offset, size: repr(Box(offset, size)), args))
        cases.append(Case("Box.toRect", lambda offset, size: Box(offset, size).toRect(), args))
        for vec in [(0, 0, 0), (1, 1, 1), (3, 2, 1), (4, 3, 2), (-5, 2, 1), (-4, 2, 1), (6, -9, 3), (2, 2, 2)]:
            vargs = {**args, "vec": vec}
            cases.append(Case("Box.contains", lambda offset, size, vec: Box(offset, size).contains(vec), vargs))
            cases.append(Case("Box.squaredDistanceToVec", lambda offset, size, vec: Box(offset, size).squaredDistanceToVec(vec), vargs))
            cases.append(Case("Box.distanceToVec", lambda offset, size, vec: Box(offset, size).distanceToVec(vec), vargs))
            cases.append(Case("Box.translated", lambda offset, size, vec: Box(offset, size).translated(vec), vargs))
            cases.append(Case("Box.centeredSubBoxOffset", lambda offset, size, vec: Box(offset, size).centeredSubBoxOffset(vec), vargs))
            cases.append(Case("Box.centeredSubBox", lambda offset, size, vec: Box(offset, size).centeredSubBox(vec), vargs))
            cases.append(Case("Box.setEnd", lambda offset, size, vec: _set(Box(offset, size), "end", vec), vargs))
            cases.append(Case("Box.setLast", lambda offset, size, vec: _set(Box(offset, size), "last", vec), vargs))
        for other in BOXES:
            oargs = {**args, "otherOffset": other[0], "otherSize": other[1]}
            cases.append(Case("Box.collides", lambda offset, size, otherOffset, otherSize: Box(offset, size).collides(Box(otherOffset, otherSize)), oargs))
        for d in (-2, -1, 0, 1, 2):
            dargs = {**args, "amount": d}
            cases.append(Case("Box.dilated", lambda offset, size, amount: Box(offset, size).dilated(amount), dargs))
            cases.append(Case("Box.eroded", lambda offset, size, amount: Box(offset, size).eroded(amount), dargs))
    for a in VECS3:
        for b in VECS3[:3]:
            cases.append(Case("Box.between", vt.Box.between, {"cornerA": a, "cornerB": b}))
    for points in ([(0, 0, 0)], [(3, -5, 9), (-7, 2, -1), (1, 1, 1)], VECS3):
        cases.append(Case("Box.bounding", vt.Box.bounding, {"points": points}))
    return cases


def _set(obj: Any, prop: str, value: Any) -> Any:
    setattr(obj, prop, value)
    return obj


def sliceCases() -> list[Case]:
    cases: list[Case] = []
    array2 = np.arange(6 * 5).reshape(6, 5)
    array3 = np.arange(4 * 3 * 5).reshape(4, 3, 5)
    for offset, size in [((0, 0), (6, 5)), ((1, 2), (2, 2)), ((-2, 1), (1, 3)), ((4, 3), (5, 5)), ((-8, 0), (3, 2)), ((3, 3), (-1, 1))]:
        cases.append(Case("rectSlice", lambda offset, size: vt.rectSlice(array2, Rect(offset, size)), {"offset": offset, "size": size}))
    for offset, size in [((0, 0, 0), (4, 3, 5)), ((1, 0, 2), (2, 2, 2)), ((-2, 1, 0), (1, 3, 2)), ((3, 2, 4), (5, 5, 5))]:
        cases.append(Case("boxSlice", lambda offset, size: vt.boxSlice(array3, Box(offset, size)), {"offset": offset, "size": size}))
    return cases


def shapeCases() -> list[Case]:
    cases: list[Case] = []
    for begin, end in [((0, 0), (3, 2)), ((3, 2), (0, 0)), ((-2, 1), (1, -2)), ((1, 1), (1, 4)), ((2, 2), None)]:
        cases.append(Case("loop2D", vt.loop2D, {"begin": begin, "end": end}))
    for begin, end in [((0, 0, 0), (2, 2, 2)), ((2, 1, 2), (0, 0, 0)), ((-1, 1, 0), (1, -1, 2)), ((2, 1, 3), None)]:
        cases.append(Case("loop3D", vt.loop3D, {"begin": begin, "end": end}))
    for a, b in [((0, 0), (2, 1)), ((2, 1), (-1, -1))]:
        cases.append(Case("cuboid2D", vt.cuboid2D, {"corner1": a, "corner2": b}))
    for a, b in [((0, 0, 0), (1, 1, 2)), ((1, 0, 1), (-1, 1, -1))]:
        cases.append(Case("cuboid3D", vt.cuboid3D, {"corner1": a, "corner2": b}))

    square = list(Rect((0, 0), (5, 5)).outline)
    shifted = [(x - 9, y + 4) for x, y in square]
    for points, seed, rect in [
        (square, (2, 2), None),
        (square, (0, 0), None),
        (shifted, (-7, 6), None),
        (square, (2, 2), ((-1, -1), (7, 7))),
        (square, (-1, -1), ((-1, -1), (7, 7))),
    ]:
        for include in (True, False):
            boundingRect = None if rect is None else Rect(*rect)
            cases.append(Case("filled2D", vt.filled2D, {"points": points, "seedPoint": seed, "boundingRect": boundingRect, "includeInputPoints": include}))
    cube = list(Box((0, 0, 0), (4, 4, 4)).shell)
    for points, seed, box in [(cube, (1, 1, 1), None), (cube, (0, 0, 0), None), (cube, (-1, 2, 2), ((-1, -1, -1), (6, 6, 6)))]:
        for include in (True, False):
            boundingBox = None if box is None else Box(*box)
            cases.append(Case("filled3D", vt.filled3D, {"points": points, "seedPoint": seed, "boundingBox": boundingBox, "includeInputPoints": include}))

    lines2 = [((0, 0), (5, 2)), ((0, 0), (0, 0)), ((3, -2), (-4, 5)), ((0, 0), (4, 1)), ((0, 0), (1, 4)), ((-3, -3), (5, -1)), ((0, 0), (6, 3)), ((2, 7), (2, -3))]
    for begin, end in lines2:
        for width in (1, 2, 3):
            cases.append(Case("line2D", vt.line2D, {"begin": begin, "end": end, "width": width}))
    lines3 = [((0, 0, 0), (5, 2, 3)), ((1, 1, 1), (1, 1, 1)), ((3, -2, 0), (-4, 5, 2)), ((0, 0, 0), (4, 1, 2)), ((0, 0, 0), (2, 6, 3))]
    for begin, end in lines3:
        for width in (1, 2, 3):
            cases.append(Case("line3D", vt.line3D, {"begin": begin, "end": end, "width": width}))
    for closed in (False, True):
        cases.append(Case("lineSequence2D", vt.lineSequence2D, {"points": [(0, 0), (4, 1), (2, 5), (-1, 3)], "closed": closed}))
        cases.append(Case("lineSequence2D", vt.lineSequence2D, {"points": [(0, 0)], "closed": closed}))
        cases.append(Case("lineSequence3D", vt.lineSequence3D, {"points": [(0, 0, 0), (4, 1, 2), (2, 5, -1)], "closed": closed}))

    for diameter in range(9):
        for filled in (False, True):
            cases.append(Case("circle", vt.circle, {"center": (3, -2), "diameter": diameter, "filled": filled}, order="unordered"))
    for a, b in [((0, 0), (6, 4)), ((5, 5), (-2, 1)), ((0, 0), (0, 0)), ((0, 0), (7, 7))]:
        for filled in (False, True):
            cases.append(Case("fittingCircle", vt.fittingCircle, {"corner1": a, "corner2": b, "filled": filled}, order="unordered"))
    for diameters in [(0, 3), (5, 5), (7, 3), (3, 7), (6, 4), (4, 9), (10, 6), (1, 4), (2, 2)]:
        for filled in (False, True):
            cases.append(Case("ellipse", vt.ellipse, {"center": (-1, 2), "diameters": diameters, "filled": filled}, order="unordered"))
    for a, b in [((0, 0), (8, 4)), ((3, 3), (-2, 0))]:
        for filled in (False, True):
            cases.append(Case("fittingEllipse", vt.fittingEllipse, {"corner1": a, "corner2": b, "filled": filled}, order="unordered"))

    for diameters, length, axis in [((5, 5), 4, 1), ((4, 6), 3, 0), ((3, 7), 2, 2), ((5, 5), 1, 1), ((0, 5), 3, 1), ((6, 6), -2, 1)]:
        for tube, hollow in ((False, False), (True, False), (False, True)):
            cases.append(Case("cylinder", vt.cylinder, {"baseCenter": (1, -2, 3), "diameters": diameters, "length": length, "axis": axis, "tube": tube, "hollow": hollow}, order="unordered"))
    for a, b, axis in [((0, 0, 0), (4, 3, 4), 1), ((0, 0, 0), (0, 0, 0), 1), ((0, 0, 0), (0, 0, 5), 1), ((0, 2, 0), (4, 2, 5), 1), ((0, 0, 0), (4, 0, 5), 0), ((2, 0, 0), (2, 4, 5), 0), ((0, 0, 0), (5, 4, 3), 2)]:
        for tube, hollow in ((False, False), (True, False), (False, True)):
            cases.append(Case("fittingCylinder", vt.fittingCylinder, {"corner1": a, "corner2": b, "axis": axis, "tube": tube, "hollow": hollow}, order="unordered"))

    for diameters in [(1, 1, 1), (2, 2, 2), (3, 5, 4), (6, 3, 7), (5, 5, 5)]:
        for hollow in (False, True):
            cases.append(Case("ellipsoid", vt.ellipsoid, {"center": (1, -3, 2), "diameters": diameters, "hollow": hollow}))
    for a, b in [((0, 0, 0), (4, 6, 2)), ((3, 3, 3), (-1, 0, 1))]:
        for hollow in (False, True):
            cases.append(Case("fittingEllipsoid", vt.fittingEllipsoid, {"corner1": a, "corner2": b, "hollow": hollow}))
    for diameter in (1, 4, 7):
        for hollow in (False, True):
            cases.append(Case("sphere", vt.sphere, {"center": (0, 64, 0), "diameter": diameter, "hollow": hollow}))
    for a, b in [((0, 0, 0), (6, 8, 7)), ((2, 2, 2), (-2, 5, 0))]:
        for hollow in (False, True):
            cases.append(Case("fittingSphere", vt.fittingSphere, {"corner1": a, "corner2": b, "hollow": hollow}))

    for point in [(0, 0), (2, 2), (5, 0)]:
        for diagonal in (False, True):
            for stride in (1, 2):
                cases.append(Case("neighbors2D", lambda point, diagonal, stride: vt.neighbors2D(point, Rect((0, 0), (5, 4)), diagonal, stride), {"point": point, "diagonal": diagonal, "stride": stride}, order="unordered"))
    for point in [(0, 0, 0), (2, 2, 2), (4, 0, 1)]:
        for diagonal in (False, True):
            for stride in (1, 2):
                cases.append(Case("neighbors3D", lambda point, diagonal, stride: vt.neighbors3D(point, Box((0, 0, 0), (5, 4, 3)), diagonal, stride), {"point": point, "diagonal": diagonal, "stride": stride}, order="unordered"))
    return cases


def functionCases() -> list[Case]:
    cases: list[Case] = []
    for vec in VECS3:
        for dim in range(4):
            cases.append(Case("dropDimension", vt.dropDimension, {"vec": vec, "dimension": dim}))
    for vec in VECS2:
        for dim in range(3):
            cases.append(Case("addDimension", vt.addDimension, {"vec": vec, "dimension": dim, "value": 7}))
        cases.append(Case("addY", vt.addY, {"vec": vec, "y": -4}))
        cases.append(Case("perpendicular", vt.perpendicular, {"vec": vec}))
        cases.append(Case("toAxisVector2D", vt.toAxisVector2D, {"vec": vec}))
        cases.append(Case("directionToRotation", vt.directionToRotation, {"direction": vec}))
        cases.append(Case("length", vt.length, {"vec": vec}))
        cases.append(Case("length2", vt.length2, {"vec": vec}))
        cases.append(Case("l1Norm", vt.l1Norm, {"vec": vec}))
        cases.append(Case("rotateSize2D", vt.rotateSize2D, {"size": vec, "rotation": 1}))
        cases.append(Case("scaleToFlip2D", vt.scaleToFlip2D, {"scale": vec}))
        for modulus in (16, 3, -3):
            cases.append(Case("trueMod2D", vt.trueMod2D, {"vec": vec, "modulus": modulus}))
        for rotation in range(5):
            cases.append(Case("rotate2D", vt.rotate2D, {"vec": vec, "rotation": rotation}))
        for degrees in (-450, -270, -180, -90, 0, 90, 180, 270, 360, 450, 45):
            cases.append(Case("rotate2Ddeg", vt.rotate2Ddeg, {"vec": vec, "degrees": degrees}))
        for other in VECS2:
            cases.append(Case("distance", vt.distance, {"vecA": vec, "vecB": other}))
            cases.append(Case("distance2", vt.distance2, {"vecA": vec, "vecB": other}))
            cases.append(Case("l1Distance", vt.l1Distance, {"vecA": vec, "vecB": other}))
            cases.append(Case("orderedCorners2D", vt.orderedCorners2D, {"corner1": vec, "corner2": other}))
            cases.append(Case("getDimensionality", vt.getDimensionality, {"corner1": vec, "corner2": other}))
    for vec in [(1, 1), (-1, 1), (2, -2), (0, 5), (0, -5), (5, 0), (-5, 0)]:
        cases.append(Case("toAxisVector2D", vt.toAxisVector2D, {"vec": vec}))
        cases.append(Case("directionToRotation", vt.directionToRotation, {"direction": vec}))
    for vec in VECS3:
        cases.append(Case("dropY", vt.dropY, {"vec": vec}))
        cases.append(Case("setY", vt.setY, {"vec": vec, "y": 11}))
        cases.append(Case("length", vt.length, {"vec": vec}))
        cases.append(Case("length2", vt.length2, {"vec": vec}))
        cases.append(Case("l1Norm", vt.l1Norm, {"vec": vec}))
        cases.append(Case("rotateSize3D", vt.rotateSize3D, {"size": vec, "rotation": 3}))
        cases.append(Case("scaleToFlip3D", vt.scaleToFlip3D, {"scale": vec}))
        for modulus in (16, 3, -3):
            cases.append(Case("trueMod3D", vt.trueMod3D, {"vec": vec, "modulus": modulus}))
        for rotation in range(4):
            cases.append(Case("rotate3D", vt.rotate3D, {"vec": vec, "rotation": rotation}))
        for degrees in (-90, 0, 180, 270, 45):
            cases.append(Case("rotate3Ddeg", vt.rotate3Ddeg, {"vec": vec, "degrees": degrees}))
        for other in VECS3:
            cases.append(Case("distance", vt.distance, {"vecA": vec, "vecB": other}))
            cases.append(Case("distance2", vt.distance2, {"vecA": vec, "vecB": other}))
            cases.append(Case("l1Distance", vt.l1Distance, {"vecA": vec, "vecB": other}))
            cases.append(Case("orderedCorners3D", vt.orderedCorners3D, {"corner1": vec, "corner2": other}))
            cases.append(Case("getDimensionality", vt.getDimensionality, {"corner1": vec, "corner2": other}))
    for a, b in [((0, 0, 0), (0, 5, 5)), ((0, 0, 0), (5, 0, 5)), ((0, 0, 0), (5, 5, 0)), ((0, 0, 0), (0, 0, 5)), ((1, 2, 3), (1, 2, 3))]:
        cases.append(Case("getDimensionality", vt.getDimensionality, {"corner1": a, "corner2": b}))
    for size in [(1, 2), (5, -3)]:
        for rotation in range(4):
            cases.append(Case("rotateSize2D", vt.rotateSize2D, {"size": size, "rotation": rotation}))
    for flip in FLIPS2:
        cases.append(Case("flipToScale2D", vt.flipToScale2D, {"flip": flip}))
        for rotation in range(4):
            cases.append(Case("flipRotation2D", vt.flipRotation2D, {"rotation": rotation, "flip": flip}))
    for flip in FLIPS3:
        cases.append(Case("flipToScale3D", vt.flipToScale3D, {"flip": flip}))
        for rotation in range(4):
            cases.append(Case("flipRotation3D", vt.flipRotation3D, {"rotation": rotation, "flip": flip}))
    return cases


def allCases() -> list[Case]:
    return functionCases() + rectCases() + boxCases() + sliceCases() + shapeCases()


def fixtureData() -> dict[str, Any]:
    return {"constants": constants(), "cases": recordCases(allCases())}
