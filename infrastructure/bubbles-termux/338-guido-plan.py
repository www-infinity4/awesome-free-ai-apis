"""Script 338: transactional symbolic template composition.

Only virtual tokens on an offline bench. No hardware interfaces.
"""
from copy import deepcopy
from itertools import product
import json
from guido_arms import Bench, COMPONENTS, TEMPLATES

def compile_plan(bench, goal, preferences):
    """Compose existing templates into a plan for a virtual assembly."""
    bench.verify()
    if not isinstance(goal, (tuple, list)):
        raise ValueError("Goal must be a sequence")
    if tuple(goal) != COMPONENTS[:len(goal)] or len(goal) < len(bench.assembly):
        raise ValueError("Unsupported goal")
    if len(preferences) != len(goal) or any(a not in TEMPLATES for a in preferences):
        raise ValueError("Invalid template preferences")
    trial = deepcopy(bench)
    commands = []

    def emit(*cmd):
        trial.step(*cmd)
        commands.append(cmd)

    for index in range(len(trial.assembly), len(goal)):
        token = goal[index]
        arm = preferences[index]
        holder = next((a for a, held in trial.arms.items() if held == token), None)
        if holder is not None:
            if holder != arm and trial.arms[arm] is None:
                emit(holder, "handoff", arm)
            else:
                arm = holder
        else:
            if trial.arms[arm] is not None:
                free = next((a for a, held in trial.arms.items() if held is None), None)
                if free is None:
                    raise ValueError("No available template")
                arm = free
            emit(arm, "grasp", token)
        emit(arm, "place", "assembly")
    return commands

def execute_plan(bench, commands, goal):
    """Publish a symbolic state only after the entire plan passes."""
    if tuple(goal) != COMPONENTS[:len(goal)] or len(goal) < len(bench.assembly):
        raise ValueError("Invalid goal")
    trial = deepcopy(bench)
    trial.verify()
    if len(commands) > 12:
        raise ValueError("Plan budget exceeded")
    for command in commands:
        if not isinstance(command, (tuple, list)) or len(command) != 3:
            raise ValueError("Invalid template call")
        trial.step(*command)
    if trial.assembly != list(goal):
        raise ValueError("Incomplete goal")
    trial.verify()
    bench.arms, bench.tray = trial.arms, trial.tray
    bench.assembly, bench.trace = trial.assembly, trial.trace
    return {"status":"symbolic_plan_verified","assembly":bench.assembly[:],
            "commands":len(commands),"physical_motion":False}

def self_test():
    successes = 0
    for size in range(1, len(COMPONENTS)+1):
        goal = COMPONENTS[:size]
        for prefs in product(TEMPLATES, repeat=size):
            bench = Bench()
            before = deepcopy(bench)
            commands = compile_plan(bench, goal, prefs)
            assert bench == before
            result = execute_plan(bench, commands, goal)
            assert result["assembly"] == list(goal)
            successes += 1
    bench = Bench()
    bench.step("right","grasp","base")
    commands = compile_plan(bench, COMPONENTS, ("left","right","left"))
    assert commands[0] == ("right","handoff","left")
    result = execute_plan(bench, commands, COMPONENTS)
    assert result["assembly"] == list(COMPONENTS)
    successes += 1
    bench = Bench()
    before = deepcopy(bench)
    for commands, goal in [
        ([("left","grasp","base"),("left","place","assembly"),
          ("right","place","assembly")], COMPONENTS),
        ([("left","grasp","base")], COMPONENTS),
        ([("left","grasp","unknown")], COMPONENTS),
    ]:
        try:
            execute_plan(bench, commands, goal)
        except ValueError:
            assert bench == before
        else:
            raise AssertionError("Invalid plan accepted")
    print("[PINK] PASS:",successes,"generated virtual plans")
    print("[PINK] PASS: 3 whole-plan rollback tests")
    bench = Bench()
    commands = compile_plan(bench, COMPONENTS, ("left","right","left"))
    for command in commands:
        print("[BLUE] template:",*command)
    print("[BLACK]",json.dumps(execute_plan(bench,commands,COMPONENTS)))
    print("SIMULATION ONLY")

if __name__ == "__main__":
    self_test()
