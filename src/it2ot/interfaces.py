"""Public interface spelling normalization, shared by every evaluated method.

Bounds remain explicit metadata, not a proof that an implementation enforces them.
"""
from __future__ import annotations

import copy
import re

from .model import UnsupportedConstruct


ALIASES = {"BOOL": "bool", "INT": "i16", "DINT": "i32", "LINT": "i64", "UINT": "u16", "UDINT": "u32"}


def normalize_type(text: str) -> tuple[str, tuple[int, int] | None]:
    text = text.strip()
    if text in ALIASES:
        return ALIASES[text], None
    if text in ALIASES.values():
        return text, None
    array = re.fullmatch(r"ARRAY\[0\.\.(\d+)\]\s+OF\s+(\w+)", text)
    if array:
        base, _ = normalize_type(array[2])
        return f"array<{base},{int(array[1]) + 1}>", None
    array = re.fullmatch(r"array<(\w+),\s*(\d+)>", text)
    if array and int(array[2]) > 0:
        base, _ = normalize_type(array[1])
        return f"array<{base},{int(array[2])}>", None
    bounded = re.fullmatch(r"(\w+)\[(-?\d+)\.\.(-?\d+)\]", text)
    if bounded:
        base, _ = normalize_type(bounded[1])
        lo, hi = int(bounded[2]), int(bounded[3])
        limits = {"i16": (-32768, 32767), "i32": (-2147483648, 2147483647), "i64": (-9223372036854775808, 9223372036854775807), "u16": (0, 65535), "u32": (0, 4294967295)}
        if base not in limits or not limits[base][0] <= lo <= hi <= limits[base][1]:
            raise UnsupportedConstruct(f"invalid bounded interface type: {text}")
        return base, (lo, hi)
    raise UnsupportedConstruct(f"unsupported interface type: {text}")


def normalize_interface(interface: dict) -> dict:
    result = copy.deepcopy(interface)
    for section in ("inputs", "outputs"):
        for name, text in result[section].items():
            canonical, bounds = normalize_type(text)
            result[section][name] = canonical
            if bounds is not None:
                result.setdefault("bounds", {}).setdefault(section, {})[name] = list(bounds)
    for spec in result.get("state", {}).values():
        spec["type"], bounds = normalize_type(spec["type"])
        if bounds is not None:
            spec["bounds"] = list(bounds)
    return result
