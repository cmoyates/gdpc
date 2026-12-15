"""Characterization tests for gdpc.utils.

These pin down current behavior (including quirks) as the reference for the Rust port (gdrc).
"""

import pytest

from gdpc.utils import (
    OrderedByLookupDict,
    clamp,
    eagerAll,
    eagerAny,
    nonZeroSign,
    readFileBytes,
    rotateSequence,
    sign,
    withRetries,
)


def test_sign():
    assert [sign(x) for x in (-5, -1, 0, 1, 7)] == [-1, -1, 0, 1, 1]
    assert [sign(x) for x in (-0.5, 0.0, 2.5)] == [-1, 0, 1]


def test_non_zero_sign():
    assert [nonZeroSign(x) for x in (-5, -1, 0, 1, 7)] == [-1, -1, 1, 1, 1]
    assert [nonZeroSign(x) for x in (-0.5, 0.0, 2.5)] == [-1, 1, 1]


def test_clamp():
    assert clamp(5, 0, 10) == 5
    assert clamp(-3, 0, 10) == 0
    assert clamp(13, 0, 10) == 10
    assert clamp(0.5, 1.0, 2.0) == 1.0


def test_clamp_inverted_range_returns_minimum():
    # Quirk: max(minimum, min(maximum, x)), so minimum wins when minimum > maximum.
    assert clamp(5, 10, 0) == 10
    assert clamp(-5, 10, 0) == 10


def test_eager_all_evaluates_everything():
    seen = []
    def check(v):
        seen.append(v)
        return v > 0
    assert eagerAll(check(v) for v in (1, -1, 2)) is False
    assert seen == [1, -1, 2]
    assert eagerAll([]) is True


def test_eager_any_evaluates_everything():
    seen = []
    def check(v):
        seen.append(v)
        return v > 0
    assert eagerAny(check(v) for v in (1, -1, 2)) is True
    assert seen == [1, -1, 2]
    assert eagerAny([]) is False


def test_with_retries_succeeds_after_failures():
    attempts = []
    retryCalls = []
    def flaky():
        attempts.append(1)
        if len(attempts) < 3:
            raise ValueError(len(attempts))
        return "ok"
    result = withRetries(flaky, ValueError, retries=5, onRetry=lambda e, n: retryCalls.append((e.args[0], n)))
    assert result == "ok"
    assert retryCalls == [(1, 5), (2, 4)]


def test_with_retries_reraises_last_error():
    attempts = []
    retryCalls = []
    def failing():
        attempts.append(1)
        raise ValueError(len(attempts))
    with pytest.raises(ValueError) as info:
        withRetries(failing, ValueError, retries=2, onRetry=lambda e, n: retryCalls.append((e.args[0], n)))
    assert info.value.args[0] == 3
    assert retryCalls == [(1, 2), (2, 1)]


def test_with_retries_zero_retries_calls_once():
    attempts = []
    def failing():
        attempts.append(1)
        raise ValueError
    with pytest.raises(ValueError):
        withRetries(failing, ValueError, retries=0)
    assert len(attempts) == 1


def test_with_retries_other_exception_not_retried():
    attempts = []
    def failing():
        attempts.append(1)
        raise KeyError
    with pytest.raises(KeyError):
        withRetries(failing, ValueError, retries=3, onRetry=lambda _e, _n: None)
    assert len(attempts) == 1


def test_ordered_by_lookup_dict_evicts_least_recently_looked_up():
    d = OrderedByLookupDict(3)
    d["a"] = 1
    d["b"] = 2
    d["c"] = 3
    _ = d["a"]
    d["d"] = 4
    assert list(d.items()) == [("c", 3), ("a", 1), ("d", 4)]


def test_ordered_by_lookup_dict_set_existing_moves_to_end():
    d = OrderedByLookupDict(3)
    d["a"] = 1
    d["b"] = 2
    d["a"] = 10
    assert list(d.items()) == [("b", 2), ("a", 10)]


def test_ordered_by_lookup_dict_zero_max_size_is_unbounded():
    d = OrderedByLookupDict(0)
    for i in range(100):
        d[i] = i
    assert len(d) == 100


def test_ordered_by_lookup_dict_shrinking_max_size_evicts_oldest():
    d = OrderedByLookupDict(0)
    for i in range(5):
        d[i] = i
    d.maxSize = 2
    assert list(d.keys()) == [3, 4]
    assert d.maxSize == 2


def test_ordered_by_lookup_dict_contains_and_get_do_not_reorder():
    # Quirk: only [] lookups reorder; `in` and .get() do not.
    d = OrderedByLookupDict(2)
    d["a"] = 1
    d["b"] = 2
    assert "a" in d
    assert d.get("a") == 1
    d["c"] = 3
    assert list(d.keys()) == ["b", "c"]


def test_read_file_bytes(tmp_path):
    p = tmp_path / "f.bin"
    p.write_bytes(b"\x00\x01abc")
    assert readFileBytes(p) == b"\x00\x01abc"
    assert readFileBytes(str(p)) == b"\x00\x01abc"


@pytest.mark.parametrize(("n", "expected"), [
    (0, [1, 2, 3, 4]),
    (1, [2, 3, 4, 1]),
    (3, [4, 1, 2, 3]),
    (4, [1, 2, 3, 4]),
    (6, [1, 2, 3, 4]),   # Quirk: n > len does not wrap around.
    (-1, [4, 1, 2, 3]),
    (-6, [1, 2, 3, 4]),  # Quirk: n < -len does not wrap around.
])
def test_rotate_sequence(n, expected):
    assert list(rotateSequence([1, 2, 3, 4], n)) == expected


def test_rotate_sequence_default_and_empty():
    assert list(rotateSequence([1, 2, 3])) == [2, 3, 1]
    assert list(rotateSequence([], 2)) == []
