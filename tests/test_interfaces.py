from __future__ import annotations

import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
from it2ot.interfaces import normalize_interface, normalize_type
from it2ot.model import UnsupportedConstruct


def test_public_bounds_are_preserved_without_mutating_input():
    original = {"mode": "function", "inputs": {"n": "UINT[0..8]", "values": "ARRAY[0..7] OF DINT"}, "outputs": {"result": "DINT"}}
    normalized = normalize_interface(original)
    assert normalized["inputs"] == {"n": "u16", "values": "array<i32,8>"}
    assert normalized["bounds"]["inputs"]["n"] == [0, 8]
    assert original["inputs"]["n"] == "UINT[0..8]"


@pytest.mark.parametrize("name", ["UINT[-1..8]", "DINT[8..0]", "array<i32,0>", "ARRAY[1..8] OF DINT", "STRING"])
def test_unsupported_or_invalid_types_are_not_silently_coerced(name):
    with pytest.raises(UnsupportedConstruct):
        normalize_type(name)
