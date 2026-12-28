import ast
import operator
import json
import random
import time

from intent_execution import (
    GuidoPQMachine, AtomicRegister
)

OPS = {
    ast.Add: operator.add,
    ast.Sub: operator.sub,
    ast.Mult: operator.mul
}

def compile_expression(expression):
    if len(expression) > 200:
        raise ValueError("Expression too long")

    tree = ast.parse(expression, mode="eval")
    instructions = []
    constants = {}
    next_address = 0

    def allocate():
        nonlocal next_address
        if next_address >= 32:
            raise ValueError("Register budget exceeded")
        address = next_address
        next_address += 1
        return address

    def compile_node(node):
        if isinstance(node, ast.Constant):
            if type(node.value) is not int:
                raise ValueError("Integer required")
            if abs(node.value) > 10**9:
                raise ValueError("Integer too large")

            address = allocate()
            constants[address] = node.value
            return address, node.value

        if isinstance(node, ast.UnaryOp):
            if isinstance(node.op, ast.USub):
                return compile_node(
                    ast.BinOp(
                        left=ast.Constant(value=0),
                        op=ast.Sub(),
                        right=node.operand
                    )
                )

        if isinstance(node, ast.BinOp):
            operation = type(node.op)

            if operation not in OPS:
                raise ValueError("Unsupported operation")

            left, a = compile_node(node.left)
            right, b = compile_node(node.right)
            output = allocate()

            if operation is ast.Add:
                instructions.extend([
                    ("A", left),
                    ("A", right)
                ])

            elif operation is ast.Sub:
                instructions.extend([
                    ("A", left),
                    ("S", right)
                ])

            elif operation is ast.Mult:
                instructions.extend([
                    ("H", left),
                    ("V", right)
                ])

            instructions.append(("T", output))

            expected = OPS[operation](a, b)

            if abs(expected) > 10**18:
                raise ValueError("Result limit exceeded")

            return output, expected

        raise ValueError("Unsupported syntax")

    address, expected = compile_node(tree.body)

    instructions.extend([
        ("A", address),
        ("Z", 0)
    ])

    vm = GuidoPQMachine(
        memory_size=max(64, 32 + len(instructions))
    )

    vm.load_initial_orders(instructions)

    for address, value in constants.items():
        cell = AtomicRegister(
            address, "DATA", value, "BLUE"
        )
        vm.seal(cell)
        vm.memory[address] = cell

    result = vm.run(max_steps=len(instructions)+1)
    actual = result["final_accumulator"]

    if actual != expected:
        raise RuntimeError("Verification failure")

    return {
        "answer": actual,
        "status": "compound_computed_verified",
        "instructions": instructions,
        "registers_used": next_address,
        "seal": result["post_quantum_seal"]
    }

def self_test():
    rng = random.Random(321)
    started = time.perf_counter()

    for i in range(1000):
        a, b, c, d = [
            rng.randint(-100, 100)
            for _ in range(4)
        ]

        expression = f"({a}+{b})*({c}-{d})"
        expected = (a+b)*(c-d)

        result = compile_expression(expression)
        assert result["answer"] == expected

        if (i+1) % 100 == 0:
            print("VERIFIED:", i+1, "/ 1000")

    print("PASS: 1000 compound programs")
    print("SECONDS:", time.perf_counter()-started)

if __name__ == "__main__":
    self_test()
