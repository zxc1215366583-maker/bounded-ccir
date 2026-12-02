# Bounded-CCIR

**Bounded-CCIR** provides the core typed intermediate representation (`ProgramIR`), interface normalization, and deterministic reference interpreter for bounded cyclic control programs.

## Overview

Real-time cyclic control environments require deterministic, bounded-memory, and statically verifiable execution logic. This repository currently includes the foundational IR data model, interface validation layer, and reference execution engine.

### Core Modules

```text
src/it2ot/
  __init__.py     # Public API exports
  model.py        # ProgramIR, Conversion, and target helpers
  interfaces.py   # Interface schema and type normalization
  runtime.py      # Deterministic ProgramIR reference interpreter
tests/
  test_interfaces.py
  test_runtime.py
```

## Quick Start

### Prerequisites

- Python 3.9+

### Installation

```bash
python -m pip install -r requirements.txt
python -m pip install -e .
```

### Usage Example

```python
from it2ot import ProgramIR, execute, target

ir = ProgramIR(
    task_id="bounded_accumulate",
    mode="function",
    inputs={"a": "i32", "b": "i32"},
    outputs={"result": "i32"},
    state={},
    statements=[
        {
            "op": "assign",
            "target": target("output", "result"),
            "value": {
                "op": "bin",
                "kind": "+",
                "left": {"op": "input", "name": "a"},
                "right": {"op": "input", "name": "b"},
            },
        }
    ],
)

state, outputs = execute(ir, {"a": 3, "b": 4})
print(outputs)  # {'result': 7}
```

## Running Tests

```bash
python -m pytest -q
```

## License

This project is licensed under the MIT License (see `LICENSE`).
