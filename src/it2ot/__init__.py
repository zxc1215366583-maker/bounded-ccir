"""Core intermediate representation, interface normalization, and reference runtime."""

from .interfaces import normalize_interface, normalize_type
from .model import Conversion, ProgramIR, UnsupportedConstruct, target
from .runtime import execute, initial_state

__all__ = [
    "Conversion",
    "ProgramIR",
    "UnsupportedConstruct",
    "execute",
    "initial_state",
    "normalize_interface",
    "normalize_type",
    "target",
]
