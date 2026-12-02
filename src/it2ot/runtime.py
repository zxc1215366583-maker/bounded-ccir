from __future__ import annotations

import math
from typing import Any

from .model import ProgramIR


def trunc_div(left: int, right: int) -> int:
    # Avoid a lossy intermediate floating-point conversion.
    quotient = abs(left) // abs(right)
    return -quotient if (left < 0) != (right < 0) else quotient


def _value(node: dict[str, Any], env: dict[str, Any]) -> Any:
    op = node["op"]
    if op == "const": return node["value"]
    if op == "var": return env["vars"].get(node["name"], env["inputs"].get(node["name"]))
    if op in {"input", "state", "output"}: return env[op + "s" if op != "state" else "state"][node["name"]]
    if op == "index": return _value(node["value"], env)[int(_value(node["index"], env))]
    if op == "slice":
        value = _value(node["value"], env)
        lower = _value(node["lower"], env) if node["lower"] else None
        upper = _value(node["upper"], env) if node["upper"] else None
        return value[lower:upper]
    if op == "array_len":
        return int(node["length"])
    if op == "array_contains":
        return _value(node["value"], env) in _value(node["array"], env)[: int(node["length"])]
    if op == "array_index":
        value = _value(node["value"], env)
        for index, item in enumerate(_value(node["array"], env)[: int(node["length"])]):
            if item == value:
                return index
        return -1
    if op == "array_reverse_equal":
        array = _value(node["array"], env)[: int(node["length"])]
        return array == list(reversed(array))
    if op == "isqrt": return math.isqrt(int(_value(node["value"], env)))
    if op == "decimal_digits": return len(str(int(_value(node["value"], env))))
    if op == "cast":
        value = int(_value(node["value"], env))
        type_name = node["type"]
        widths = {"i16": 16, "u16": 16, "i32": 32, "i64": 64, "u32": 32}
        if type_name not in widths:
            return value
        modulus = 1 << widths[type_name]
        value %= modulus
        if type_name.startswith("i") and value >= (modulus // 2):
            value -= modulus
        return value
    if op == "truthy":
        return bool(_value(node["value"], env))
    if op == "bin":
        left, right = _value(node["left"], env), _value(node["right"], env)
        return {
            "+": lambda: left + right,
            "-": lambda: left - right,
            "*": lambda: left * right,
            "/": lambda: trunc_div(left, right),
            "MOD": lambda: left - trunc_div(left, right) * right,
            "PY_FLOORDIV": lambda: left // right,
            "PY_MOD": lambda: left % right,
            "BITAND": lambda: left & right,
            "BITOR": lambda: left | right,
            "BITXOR": lambda: left ^ right,
            "BITRSHIFT": lambda: left >> right,
            "BITLSHIFT": lambda: left << right,
        }[node["kind"]]()
    if op == "bool":
        values = [_value(item, env) for item in node["values"]]
        return all(values) if node["kind"] == "AND" else any(values)
    if op == "unary":
        value = _value(node["value"], env)
        return (not value) if node["kind"] == "NOT" else -value if node["kind"] == "-" else ~value if node["kind"] == "BITNOT" else value
    if op == "compare":
        left, right = _value(node["left"], env), _value(node["right"], env)
        return {"=": left == right, "<>": left != right, "<": left < right, "<=": left <= right, ">": left > right, ">=": left >= right}[node["kind"]]
    if op == "select": return _value(node["then"], env) if _value(node["condition"], env) else _value(node["else"], env)
    if op == "call":
        args = [_value(item, env) for item in node["args"]]
        if node["name"] == "ABS" and len(args) == 1:
            return abs(args[0])
        if node["name"] == "MIN" and len(args) >= 2:
            return min(args)
        if node["name"] == "MAX" and len(args) >= 2:
            return max(args)
        raise ValueError(f"unsupported call in IR runtime: {node['name']}({len(args)} args)")
    if op == "range":
        start = int(_value(node["start"], env))
        stop = int(_value(node["stop"], env))
        step = int(node.get("step", 1))
        if step == 0:
            raise ValueError("range step cannot be zero")
        return range(start, stop, step)
    if op == "sum":
        total = 0
        for item in _value(node["iterable"], env):
            env["vars"][node["iterator"]] = item
            if all(_value(condition, env) for condition in node["filters"]):
                total += _value(node["item"], env)
        return total
    raise ValueError(f"unknown IR expression {op}")


def _assign(destination: dict[str, str], value: Any, env: dict[str, Any]) -> None:
    kind, name = destination["kind"], destination["name"]
    if kind == "var": env["vars"][name] = value
    elif kind == "index":
        array = env["vars"].setdefault(name, [])
        index = int(_value(destination["index"], env))
        if index < 0 or index >= len(array):
            raise IndexError(f"array index out of range: {name}[{index}]")
        array[index] = value
    elif kind == "state": env["state"][name] = value
    elif kind == "output": env["outputs"][name] = value
    else: raise ValueError(f"unknown target {kind}")


def _statements(nodes: list[dict[str, Any]], env: dict[str, Any]) -> str | None:
    for node in nodes:
        if node["op"] in {"array_contains", "array_index"}:
            array = _value(node["array"], env)[: int(node["length"])]
            needle = _value(node["value"], env)
            value = needle in array if node["op"] == "array_contains" else next((index for index, item in enumerate(array) if item == needle), -1)
            _assign(node["target"], value, env)
        elif node["op"] == "array_reverse_equal":
            array = _value(node["array"], env)[: int(node["length"])]
            _assign(node["target"], array == list(reversed(array)), env)
        elif node["op"] == "assign":
            _assign(node["target"], _value(node["value"], env), env)
        elif node["op"] == "if":
            signal = _statements(node["then"] if _value(node["condition"], env) else node["else"], env)
            if signal is not None: return signal
        elif node["op"] == "for_each":
            for item in _value(node["iterable"], env):
                env["vars"][node["iterator"]] = item
                signal = _statements(node["body"], env)
                if signal == "return": return signal
                if signal == "break": break
                if signal == "continue": continue
        elif node["op"] == "for_range":
            start, stop = int(_value(node["start"], env)), int(_value(node["stop"], env))
            if node.get("inclusive"): stop += 1
            for item in range(start, stop):
                env["vars"][node["iterator"]] = item
                signal = _statements(node["body"], env)
                if signal == "return": return signal
                if signal == "break": break
                if signal == "continue": continue
        elif node["op"] == "while":
            guard = 0
            while _value(node["condition"], env):
                guard += 1
                if guard > 1_000_000:
                    raise RuntimeError("while-loop execution guard exceeded")
                signal = _statements(node["body"], env)
                if signal == "return": return signal
                if signal == "break": break
                if signal == "continue": continue
        elif node["op"] == "return":
            _assign(node["target"], _value(node["value"], env), env)
            return "return"
        elif node["op"] == "exit":
            return "return"
        elif node["op"] == "loop_break":
            return "break"
        elif node["op"] == "loop_continue":
            return "continue"
        else:
            raise ValueError(f"unknown IR statement {node['op']}")
    return None


def initial_state(program: ProgramIR) -> dict[str, Any]:
    return {name: spec["initial"] for name, spec in program.state.items()}


def execute(program: ProgramIR, inputs: dict[str, Any], state: dict[str, Any] | None = None, dt_ms: int = 0) -> tuple[dict[str, Any], dict[str, Any]]:
    current = dict(initial_state(program) if state is None else state)
    merged_inputs = dict(inputs)
    merged_inputs["dt_ms"] = dt_ms
    locals_ = {"dt_ms": dt_ms}
    for name, type_name in program.locals.items():
        if isinstance(type_name, str) and type_name.startswith("array<"):
            length = int(type_name.rsplit(",", 1)[1][:-1])
            locals_[name] = [0] * length
    env = {"inputs": merged_inputs, "state": current, "outputs": {}, "vars": locals_}
    _statements(program.statements, env)
    return current, env["outputs"]
