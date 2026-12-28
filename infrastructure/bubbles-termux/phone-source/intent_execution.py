import re
import sys
import ast
import json
import operator
from pathlib import Path

sys.path.insert(
    0, str(Path.home() / "omni-index-lab/guido")
)

from guido_pq_bootstrap import (
    GuidoPQMachine, AtomicRegister
)

OPERATIONS = {
    "add": operator.add,
    "subtract": operator.sub,
    "multiply": operator.mul
}

def calculate(operation, a, b):
    if max(abs(a), abs(b)) > 10**9:
        raise ValueError("Operand limit exceeded")

    vm = GuidoPQMachine()

    programs = {
        "add": [("A", 0), ("A", 1)],
        "subtract": [("A", 0), ("S", 1)],
        "multiply": [("H", 0), ("V", 1)]
    }

    program = programs[operation] + [("Z", 0)]

    vm.load_initial_orders(program)

    for address, value in enumerate((a, b)):
        cell = AtomicRegister(
            address, "DATA", value, "BLUE"
        )
        vm.seal(cell)
        vm.memory[address] = cell

    result = vm.run()
    expected = OPERATIONS[operation](a, b)

    if result["final_accumulator"] != expected:
        raise RuntimeError("Verification failed")

    return {
        "answer": expected,
        "status": "computed_verified",
        "program": program,
        "seal": result["post_quantum_seal"]
    }

def construct_function(operation):
    symbols = {
        "add": "+",
        "subtract": "-",
        "multiply": "*"
    }

    symbol = symbols[operation]

    source = (
        f"def {operation}(a, b):\n"
        f"    return a {symbol} b\n"
    )

    tree = ast.parse(source)
    namespace = {"__builtins__": {}}

    # Execute only internally generated templates.
    exec(compile(tree, "<builder>", "exec"), namespace)

    cases = [
        (25, 17),
        (0, 0),
        (-5, 3),
        (100, -20),
        (7, 9)
    ]

    for a, b in cases:
        actual = namespace[operation](a, b)
        expected = OPERATIONS[operation](a, b)

        if actual != expected:
            raise RuntimeError("Regression failed")

    return {
        "answer": source,
        "status": "generated_tested",
        "tests_passed": len(cases)
    }

def route(question):

    # RUNTIME_ROUTER_V1
    from runtime_router import route_runtime

    executed = route_runtime(question)

    if executed is not None:
        return executed


    # SYNTHESIS_ROUTER_V1
    from synthesis_router import route_synthesis

    synthesized = route_synthesis(question)

    if synthesized is not None:
        return synthesized


    # COMPOUND_EXECUTION_V1
    expression = question.strip().rstrip("?")

    expression = re.sub(
        r"^(calculate|compute|evaluate|solve)\s+",
        "",
        expression,
        flags=re.I
    )

    if (
        len(expression) <= 200
        and re.fullmatch(
            r"[0-9+*()\-\s]+", expression
        )
        and any(c in expression for c in "+-*")
    ):
        from compound_execution import compile_expression
        return compile_expression(expression)

    q = question.lower().strip()

    if re.search(
        r"\b(add|adds|addition|sum|plus)\b", q
    ):
        operation = "add"

    elif re.search(
        r"\b(subtract|subtracts|difference|minus)\b", q
    ):
        operation = "subtract"

    elif re.search(
        r"\b(multiply|multiplies|product|times)\b", q
    ):
        operation = "multiply"

    else:
        return None

    if (
        "python" in q and "function" in q
        and re.search(
            r"\b(build|construct|write|create|generate)\b", q
        )
    ):
        return construct_function(operation)

    numbers = re.findall(r"-?\d+", q)

    if len(numbers) == 2 and re.search(
        r"\b(calculate|compute|add|subtract|multiply|sum|product)\b",
        q
    ):
        a, b = map(int, numbers)

        if operation == "subtract" and " from " in q:
            a, b = b, a

        return calculate(operation, a, b)

    return None

if __name__ == "__main__":
    tests = [
        ("Calculate the sum of 25 and 17", 42),
        ("Multiply 12 and 4", 48),
        ("Subtract 10 from 55", 45),
        ("Add 32 and 33", 65),
        ("Add -5 and 7", 2),
        ("Multiply -3 and 8", -24)
    ]

    for question, expected in tests:
        result = route(question)
        assert result["answer"] == expected
        print("PASS:", question, "=", expected)

    for operation in OPERATIONS:
        result = construct_function(operation)
        assert result["tests_passed"] == 5
        print("PASS: generated", operation)

    assert route("What is a compiler?") is None

    print("=== EXECUTION ROUTER READY ===")
