from __future__ import annotations

from it2ot import ProgramIR, execute, target


def test_execute_scalar_addition() -> None:
    ir = ProgramIR(
        task_id="scalar_add",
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
    assert state == {}
    assert outputs == {"result": 7}
