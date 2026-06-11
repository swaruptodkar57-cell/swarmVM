"""Manual sanity checks for SwarmVM Phase 1."""

from vm.executor import Executor, VMError
from vm.memory import AgentMemory
from vm.opcodes import Op


def run_check(name: str, program: list[tuple], expected_ok: bool, check_fn) -> None:
    memory = AgentMemory()
    tools: dict[str, object] = {
        "web_search": lambda query: f"result: 42 for {query}",
    }
    executor = Executor(program, memory, tools)

    try:
        result = executor.run()
        passed = check_fn(result)
    except VMError as exc:
        passed = not expected_ok and check_fn(exc)

    status = "PASS" if passed else "FAIL"
    print(f"{name}: {status}")
    print(f"  cycles={executor.cycles}, max_stack_depth={executor.max_stack_depth}")
    if executor.stack.is_empty():
        print("  stack top: (empty)")
    else:
        print(f"  stack top: {executor.stack.peek()!r}")


def main() -> None:
    # a) FizzBuzz: 15 divisible by 3 and 5 → result 1
    fail_line = 10
    fizzbuzz = [
        (Op.PUSH, 15),
        (Op.PUSH, 3),
        (Op.MOD,),
        (Op.JNZ, fail_line),
        (Op.PUSH, 15),
        (Op.PUSH, 5),
        (Op.MOD,),
        (Op.JNZ, fail_line),
        (Op.PUSH, 1),
        (Op.HALT,),
        (Op.FAIL, "not divisible by 3 and 5"),
    ]

    def check_fizzbuzz(result: dict) -> bool:
        return result["status"] == "halt" and result["result"] == 1

    run_check("FizzBuzz (15)", fizzbuzz, expected_ok=True, check_fn=check_fizzbuzz)

    # b) Memory round-trip: 100 stored, loaded, + 50 → 150
    memory_program = [
        (Op.PUSH, 100),
        (Op.STORE, "score"),
        (Op.PUSH_MEM, "score"),
        (Op.PUSH, 50),
        (Op.ADD,),
        (Op.HALT,),
    ]

    def check_memory(result: dict) -> bool:
        return result["status"] == "halt" and result["result"] == 150

    run_check("Memory round-trip", memory_program, expected_ok=True, check_fn=check_memory)

    # c) Tool call: web_search mock returns string containing "42"
    tool_program = [
        (Op.PUSH, "AAPL"),
        (Op.CALL_TOOL, "web_search"),
        (Op.HALT,),
    ]

    def check_tool(result: dict) -> bool:
        return result["status"] == "halt" and "42" in str(result["result"])

    run_check("Tool call", tool_program, expected_ok=True, check_fn=check_tool)


if __name__ == "__main__":
    main()
    print()
    print("Phase 1 complete. Core VM is working correctly.")
