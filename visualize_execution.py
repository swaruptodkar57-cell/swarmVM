"""Step-by-step VM execution visualizer."""

from vm.executor import VMError
from vm.memory import AgentMemory
from vm.opcodes import Op
from vm.stack import Stack


def step_through(
    program: list,
    memory: dict | None = None,
    tools: dict | None = None,
    program_name: str = "",
) -> None:
    mem = AgentMemory()
    if memory:
        mem.load(memory)
    tools = tools or {}

    print(f"\n{'=' * 60}")
    print(f"Program: {program_name}")
    print(f"{'=' * 60}")
    print(f"{'PC':>3} | {'Instruction':<30} | {'Stack After'}")
    print("-" * 60)

    pc = 0
    stack = Stack()
    cycles = 0

    while pc < len(program):
        instruction = program[pc]
        op = instruction[0]
        args = instruction[1:]
        instr_str = f"{op.name}" + (f" {' '.join(str(arg) for arg in args)}" if args else "")

        try:
            if op == Op.PUSH:
                stack.push(args[0])
            elif op == Op.POP:
                stack.pop()
            elif op == Op.DUP:
                stack.push(stack.peek())
            elif op == Op.ADD:
                b, a = stack.pop(), stack.pop()
                stack.push(a + b)
            elif op == Op.SUB:
                b, a = stack.pop(), stack.pop()
                stack.push(a - b)
            elif op == Op.MUL:
                b, a = stack.pop(), stack.pop()
                stack.push(a * b)
            elif op == Op.DIV:
                b, a = stack.pop(), stack.pop()
                stack.push(a / b)
            elif op == Op.MOD:
                b, a = stack.pop(), stack.pop()
                stack.push(a % b)
            elif op == Op.EQ:
                b, a = stack.pop(), stack.pop()
                stack.push(1 if a == b else 0)
            elif op == Op.LT:
                b, a = stack.pop(), stack.pop()
                stack.push(1 if a < b else 0)
            elif op == Op.GT:
                b, a = stack.pop(), stack.pop()
                stack.push(1 if a > b else 0)
            elif op == Op.PUSH_MEM:
                stack.push(mem.read(args[0]))
            elif op == Op.STORE:
                mem.write(args[0], stack.pop())
            elif op == Op.JMP:
                print(f"{pc:>3} | {instr_str:<30} | {list(stack._data)}")
                pc = args[0]
                cycles += 1
                continue
            elif op == Op.JZ:
                value = stack.pop()
                taken = value == 0
                print(
                    f"{pc:>3} | {instr_str:<30} | {list(stack._data)} "
                    f"-> {'taken' if taken else 'not taken'}"
                )
                cycles += 1
                pc = args[0] if taken else pc + 1
                continue
            elif op == Op.JNZ:
                value = stack.pop()
                taken = value != 0
                print(
                    f"{pc:>3} | {instr_str:<30} | {list(stack._data)} "
                    f"-> {'taken' if taken else 'not taken'}"
                )
                cycles += 1
                pc = args[0] if taken else pc + 1
                continue
            elif op == Op.HALT:
                print(f"{pc:>3} | {instr_str:<30} | {list(stack._data)}")
                print(f"\nResult: {stack.peek()} | Cycles: {cycles + 1}")
                return
            elif op == Op.CALL_TOOL:
                tool_input = stack.pop()
                tool_name = args[0]
                result_val = tools.get(tool_name, lambda x: f"<{tool_name}({x})>")(tool_input)
                stack.push(result_val)
            else:
                print(f"{pc:>3} | {instr_str:<30} | unsupported opcode in visualizer")
                return
        except Exception as exc:
            print(f"{pc:>3} | {instr_str:<30} | ERROR: {exc}")
            return

        print(f"{pc:>3} | {instr_str:<30} | {list(stack._data)}")
        pc += 1
        cycles += 1

    raise VMError("Program ended without HALT")


if __name__ == "__main__":
    step_through(
        [(Op.PUSH_MEM, "a"), (Op.PUSH_MEM, "b"), (Op.ADD,), (Op.HALT,)],
        memory={"a": 14, "b": 27},
        program_name="Add memory[a] + memory[b]",
    )

    step_through(
        [
            (Op.PUSH_MEM, "n"),
            (Op.PUSH, 3),
            (Op.MOD,),
            (Op.JNZ, 7),
            (Op.PUSH_MEM, "n"),
            (Op.PUSH, 5),
            (Op.MOD,),
            (Op.JNZ, 10),
            (Op.PUSH, 1),
            (Op.HALT,),
            (Op.PUSH, 0),
            (Op.HALT,),
        ],
        memory={"n": 15},
        program_name="FizzBuzz check (n=15)",
    )
