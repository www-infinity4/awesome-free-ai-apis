import ast
import json
import operator
import time
from guido_pq_bootstrap import GuidoPQMachine

OPS = {
    ast.Add: operator.add,
    ast.Sub: operator.sub,
    ast.Mult: operator.mul
}

def evaluate(node):
    if isinstance(node, ast.Constant):
        if type(node.value) is int:
            if abs(node.value) <= 1000000:
                return node.value

    if isinstance(node, ast.UnaryOp):
        if isinstance(node.op, ast.USub):
            return -evaluate(node.operand)

    if isinstance(node, ast.BinOp):
        operation = OPS.get(type(node.op))
        if operation:
            return operation(
                evaluate(node.left),
                evaluate(node.right)
            )

    raise ValueError("Unsupported expression")

def compile_program(node):
    if isinstance(node, ast.BinOp):
        left = evaluate(node.left)
        right = evaluate(node.right)

        if isinstance(node.op, ast.Add):
            return [("A", left), ("A", right)]

        if isinstance(node.op, ast.Sub):
            return [("A", left), ("S", right)]

        if isinstance(node.op, ast.Mult):
            return [("H", left), ("V", right)]

    return [("A", evaluate(node))]

def build(expression):
    if len(expression) > 200:
        raise ValueError("Expression too long")

    tree = ast.parse(expression, mode="eval").body
    expected = evaluate(tree)
    program = compile_program(tree)
    program.append(("Z", 0))

    vm = GuidoPQMachine()

    # Separate instruction addresses from numeric operands.
    vm.pointer = 32
    for i, (op, value) in enumerate(program):
        if op != "Z":
            if 32 <= value < 32 + len(program):
                raise ValueError(
                    "Operand overlaps instruction memory"
                )

    print("[RED] Objective:", expression)
    print("[GREEN] Generated:", program)

    vm.load_initial_orders(program)
    result = vm.run()

    for event in result["execution_trace"]:
        print(
            "[YELLOW]",
            event["op"],
            event["operand"],
            "ACC =", event["acc"]
        )

    actual = result["final_accumulator"]

    if actual != expected:
        raise RuntimeError("Verification failed")

    print("[PINK] Independent verification: PASS")
    print("[PURPLE] Result:", actual)

    receipt = {
        "expression": expression,
        "program": program,
        "result": actual,
        "verified": True,
        "seal": result["post_quantum_seal"],
        "created": time.time()
    }

    with open("guido_builds.jsonl", "a") as file:
        file.write(json.dumps(receipt) + "\n")

    print("[BLACK] Build receipt saved")

print("=== GUIDO PROGRAM BUILDER ONLINE ===")

for expression in ["12 * 4", "48 + 7", "55 - 10"]:
    build(expression)

while True:
    try:
        expression = input("\nGUIDO > ").strip()

        if expression in ("/exit", "/quit"):
            break

        if expression:
            build(expression)

    except (EOFError, KeyboardInterrupt):
        break
    except Exception as error:
        print("[ORANGE]", error)
