"""Script 337: Guido symbolic arm templates for offline building simulation.

No hardware adapters, networking, motor commands, or physical motion.
The arms manipulate virtual component identifiers, not real objects.
"""
from dataclasses import dataclass, field
from copy import deepcopy
from compound_execution import compile_expression

TEMPLATES = {
    "left": ("grasp", "place", "handoff"),
    "right": ("grasp", "place", "handoff"),
}
COMPONENTS = ("base", "panel", "cap")

@dataclass
class Bench:
    arms: dict = field(default_factory=lambda: {"left": None, "right": None})
    tray: set = field(default_factory=lambda: set(COMPONENTS))
    assembly: list = field(default_factory=list)
    trace: list = field(default_factory=list)

    def verify(self):
        held = [v for v in self.arms.values() if v is not None]
        objects = list(self.tray) + held + self.assembly
        if sorted(objects) != sorted(COMPONENTS):
            raise ValueError("Component conservation failure")
        if self.assembly != list(COMPONENTS[:len(self.assembly)]):
            raise ValueError("Assembly order invalid")
        count = compile_expression(
            f"{len(self.tray)}+{len(held)}+{len(self.assembly)}"
        )
        if count["answer"] != len(COMPONENTS):
            raise ValueError("Guido inventory check failed")
        return count["seal"]

    def step(self, arm, action, value):
        if arm not in TEMPLATES or action not in TEMPLATES[arm]:
            raise ValueError("Unknown template")
        candidate = deepcopy(self)
        if action == "grasp":
            if candidate.arms[arm] is not None or value not in candidate.tray:
                raise ValueError("Grasp precondition failed")
            candidate.tray.remove(value)
            candidate.arms[arm] = value
        elif action == "handoff":
            if value not in TEMPLATES or value == arm:
                raise ValueError("Invalid receiving arm")
            if candidate.arms[arm] is None or candidate.arms[value] is not None:
                raise ValueError("Handoff precondition failed")
            candidate.arms[value] = candidate.arms[arm]
            candidate.arms[arm] = None
        elif action == "place":
            if value != "assembly" or candidate.arms[arm] is None:
                raise ValueError("Placement precondition failed")
            candidate.assembly.append(candidate.arms[arm])
            candidate.arms[arm] = None
        seal = candidate.verify()
        candidate.trace.append({"arm":arm, "action":action, "value":value,
                                "guido_inventory_seal":seal})
        self.arms, self.tray = candidate.arms, candidate.tray
        self.assembly, self.trace = candidate.assembly, candidate.trace

def build_demo():
    bench = Bench()
    for arm, action, value in [
        ("left", "grasp", "base"),
        ("left", "place", "assembly"),
        ("right", "grasp", "panel"),
        ("right", "handoff", "left"),
        ("left", "place", "assembly"),
        ("right", "grasp", "cap"),
        ("right", "place", "assembly"),
    ]:
        bench.step(arm, action, value)
        print("[GREEN]",arm,action,value,"[PINK] inventory verified")
    assert bench.assembly == list(COMPONENTS)
    assert bench.tray == set()
    assert all(v is None for v in bench.arms.values())
    return bench

def self_test():
    bench = Bench()
    for command in [
        ("left","place","assembly"),
        ("left","grasp","unknown"),
        ("left","handoff","right"),
        ("unknown","grasp","base"),
    ]:
        before = deepcopy(bench)
        try:
            bench.step(*command)
        except ValueError:
            assert bench == before
        else:
            raise AssertionError("Invalid command accepted")
    bench.step("left","grasp","panel")
    before = deepcopy(bench)
    for command in [
        ("left","grasp","base"),
        ("right","grasp","panel"),
        ("left","place","assembly"),
    ]:
        try:
            bench.step(*command)
        except ValueError:
            assert bench == before
        else:
            raise AssertionError("Invalid command accepted")
    bench = build_demo()
    assert len(bench.trace) == 7
    print("[BLACK] virtual assembly:",bench.assembly)
    print("PASS: 7 successful transitions, 7 rejected transitions")
    print("SIMULATION ONLY: physical motion disabled")

if __name__ == "__main__":
    self_test()
