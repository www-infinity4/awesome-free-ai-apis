"""Guido Code G1: experimental deterministic register VM.
Work ticket: review, test and integrate with omni-index-lab.
Hash chaining is not authentication or a post-quantum signature.
"""
from dataclasses import dataclass
import hashlib
import json

@dataclass
class AtomicRegister:
    address: int
    opcode: str
    operand: int
    state_color: str = "RED"
    state_hash: str = ""

    def seal_state(self, prev_hash):
        payload = f"{self.address}:{self.opcode}:{self.operand}:{self.state_color}:{prev_hash}"
        self.state_hash = hashlib.sha3_512(payload.encode()).hexdigest()
        return self.state_hash

class GuidoPQMachine:
    OPCODES = dict(zip("ASTUEGHVZ", (
        "ADD_ACCUMULATOR", "SUB_ACCUMULATOR", "TRANSFER_AND_CLEAR",
        "STORE_KEEP_ACCUMULATOR", "CONDITIONAL_JUMP_POS",
        "CONDITIONAL_JUMP_NEG", "LOAD_MULTIPLIER", "MULTIPLY_AND_ADD",
        "HALT_AND_SEAL")))

    def __init__(self, memory_size=64):
        self.memory_size = memory_size
        self.memory = {}
        self.accumulator = self.multiplier = 0
        self.pointer = 32
        self.genesis_hash = hashlib.sha3_512(b"GUIDO_PQ_GENESIS").hexdigest()
        self.chain_head = self.genesis_hash
        self.audit_log = []
        self.halted = False

    def seal(self, reg):
        self.chain_head = reg.seal_state(self.chain_head)

    def load_initial_orders(self, program):
        if self.memory or len(program) > self.memory_size - 32:
            raise ValueError("Invalid program size or repeated load")
        for op, addr in program:
            if op not in self.OPCODES or type(addr) is not int:
                raise ValueError("Invalid instruction")
        for offset, (op, addr) in enumerate(program):
            loc = 32 + offset
            reg = AtomicRegister(loc, op, addr, "BLUE")
            self.seal(reg)
            self.memory[loc] = reg

    def step(self):
        if self.halted:
            return False
        reg = self.memory.get(self.pointer)
        if reg is None or reg.opcode not in self.OPCODES:
            raise ValueError("Invalid instruction pointer")
        op, target = reg.opcode, reg.operand
        val = self.memory[target].operand if target in self.memory else target
        reg.state_color = "YELLOW"
        next_pointer = self.pointer + 1
        if op == "A":
            self.accumulator += val
        elif op == "S":
            self.accumulator -= val
        elif op in ("T", "U"):
            if not 0 <= target < 32:
                raise ValueError("Store outside data region")
            cell = AtomicRegister(target, "DATA", self.accumulator, "BLACK")
            self.seal(cell)
            self.memory[target] = cell
            if op == "T":
                self.accumulator = 0
        elif op == "E" and self.accumulator >= 0:
            next_pointer = target
        elif op == "G" and self.accumulator < 0:
            next_pointer = target
        elif op == "H":
            self.multiplier = val
        elif op == "V":
            self.accumulator += val * self.multiplier
        elif op == "Z":
            self.halted = True
            next_pointer = self.pointer
        reg.state_color = "BLACK"
        self.seal(reg)
        self.pointer = next_pointer
        event = dict(ptr=reg.address, op=op, operand=target,
                     acc=self.accumulator, multiplier=self.multiplier,
                     next_pointer=self.pointer, register_hash=self.chain_head,
                     halted=self.halted)
        self.chain_head = hashlib.sha3_512(json.dumps(event, sort_keys=True,
            separators=(",", ":")).encode()).hexdigest()
        self.audit_log.append(dict(event, seal=self.chain_head))
        return not self.halted

    def run(self, max_steps=10000):
        for _ in range(max_steps):
            if not self.step():
                return dict(final_accumulator=self.accumulator,
                            post_quantum_seal=self.chain_head,
                            execution_trace=self.audit_log)
        raise RuntimeError("Instruction budget exhausted")

if __name__ == "__main__":
    orders = [("H",12),("V",4),("A",7),("T",10),("A",10),("Z",0)]
    vm = GuidoPQMachine()
    vm.load_initial_orders(orders)
    result = vm.run()
    assert result["final_accumulator"] == vm.memory[10].operand == 55
    print(json.dumps(result, indent=2))
