from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any, Callable


class UnsupportedConstruct(ValueError):
    """Raised when a source construct is outside the declared converter subset."""


@dataclass
class ProgramIR:
    task_id: str
    mode: str
    inputs: dict[str, str]
    outputs: dict[str, str]
    state: dict[str, dict[str, Any]]
    statements: list[dict[str, Any]]
    locals: dict[str, str] = field(default_factory=dict)
    source_language: str = "python"
    scan_period_ms: int | None = None


@dataclass
class Conversion:
    method: str
    task_id: str
    source_language: str
    rejected: bool
    rejection_code: str | None = None
    ir: ProgramIR | None = None
    ccir_xml: str | None = None
    st: str | None = None
    plcopen_xml: str | None = None


def target(kind: str, name: str) -> dict[str, str]:
    return {"kind": kind, "name": name}

