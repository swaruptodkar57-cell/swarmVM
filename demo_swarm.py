"""Manual integration demo for SwarmVM Phase 3 multi-agent orchestration."""

from agents.base_agent import Agent
from agents.swarm import Swarm
from vm.opcodes import Op


def main() -> None:
    swarm = Swarm()
    swarm.register(Agent("planner", {}, transpiler=None))
    swarm.register(Agent("executor", {}, transpiler=None))

    planner_program = [
        (Op.PUSH_MEM, "a"),
        (Op.PUSH_MEM, "b"),
        (Op.ADD,),
        (Op.DUP,),
        (Op.STORE, "plan_result"),
        (Op.HALT,),
    ]

    initial_memory = {"a": 25, "b": 17}
    planner_result = swarm.dispatch(
        "planner",
        "add a and b, store plan_result",
        initial_memory=initial_memory,
        program=planner_program,
    )
    planner_log = swarm.get_log("planner")[0]

    print("=== Planner ===")
    print(f"result: {planner_result}")
    print(
        f"log: agent={planner_log.agent_name}, cycles={planner_log.cycles}, "
        f"max_stack_depth={planner_log.max_stack_depth}, "
        f"duration_ms={planner_log.duration_ms:.3f}"
    )

    executor_program = [
        (Op.PUSH_MEM, "plan_result"),
        (Op.PUSH, 2),
        (Op.MUL,),
        (Op.HALT,),
    ]

    shared_memory = swarm.get_agent("planner").memory.snapshot()
    executor_result = swarm.dispatch(
        "executor",
        "double plan_result",
        initial_memory=shared_memory,
        program=executor_program,
    )

    print("\n=== Executor ===")
    print(f"result: {executor_result}")

    print("\n=== Swarm Summary ===")
    print(swarm.summary())

    expected = 84
    actual = executor_result.get("result")
    print(f"\nExpected final result: {expected}")
    print(f"Actual final result:   {actual}")
    if actual == expected:
        print("\nPhase 3 complete. Multi-agent orchestration working.")
    else:
        raise SystemExit(f"Demo failed: expected {expected}, got {actual}")


if __name__ == "__main__":
    main()
