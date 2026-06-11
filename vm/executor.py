"""SwarmVM instruction executor."""

from collections.abc import Callable

from vm.memory import AgentMemory
from vm.opcodes import Op
from vm.stack import Stack


class VMError(Exception):
    """Raised when the VM encounters a runtime error."""


class Executor:
    """Executes SwarmVM programs."""

    def __init__(
        self,
        program: list[tuple],
        memory: AgentMemory,
        tools: dict[str, Callable[[object], object]],
    ) -> None:
        self.program = program
        self.memory = memory
        self.tools = tools
        self.stack = Stack()
        self.pc = 0
        self.cycles = 0
        self.max_stack_depth = 0

    def run(self) -> dict:
        """Execute the program until HALT, YIELD_TO, or error."""
        while self.pc < len(self.program):
            instruction = self.program[self.pc]
            op = instruction[0]
            args = instruction[1:]
            self.cycles += 1
            self.max_stack_depth = max(self.max_stack_depth, len(self.stack))

            if op == Op.PUSH:
                self.stack.push(args[0])
            elif op == Op.POP:
                self.stack.pop()
            elif op == Op.DUP:
                self.stack.push(self.stack.peek())
            elif op == Op.SWAP:
                b = self.stack.pop()
                a = self.stack.pop()
                self.stack.push(b)
                self.stack.push(a)
            elif op == Op.ADD:
                b = self.stack.pop()
                a = self.stack.pop()
                self.stack.push(a + b)
            elif op == Op.SUB:
                b = self.stack.pop()
                a = self.stack.pop()
                self.stack.push(a - b)
            elif op == Op.MUL:
                b = self.stack.pop()
                a = self.stack.pop()
                self.stack.push(a * b)
            elif op == Op.DIV:
                b = self.stack.pop()
                a = self.stack.pop()
                if b == 0:
                    raise VMError("Division by zero")
                self.stack.push(a / b)
            elif op == Op.MOD:
                b = self.stack.pop()
                a = self.stack.pop()
                self.stack.push(a % b)
            elif op == Op.EQ:
                b = self.stack.pop()
                a = self.stack.pop()
                self.stack.push(1 if a == b else 0)
            elif op == Op.LT:
                b = self.stack.pop()
                a = self.stack.pop()
                self.stack.push(1 if a < b else 0)
            elif op == Op.GT:
                b = self.stack.pop()
                a = self.stack.pop()
                self.stack.push(1 if a > b else 0)
            elif op == Op.AND:
                b = self.stack.pop()
                a = self.stack.pop()
                self.stack.push(1 if bool(a) and bool(b) else 0)
            elif op == Op.OR:
                b = self.stack.pop()
                a = self.stack.pop()
                self.stack.push(1 if bool(a) or bool(b) else 0)
            elif op == Op.NOT:
                a = self.stack.pop()
                self.stack.push(1 if not bool(a) else 0)
            elif op == Op.JMP:
                self.pc = args[0]
                continue
            elif op == Op.JZ:
                value = self.stack.pop()
                if value == 0:
                    self.pc = args[0]
                    continue
            elif op == Op.JNZ:
                value = self.stack.pop()
                if value != 0:
                    self.pc = args[0]
                    continue
            elif op == Op.PUSH_MEM:
                self.stack.push(self.memory.read(args[0]))
            elif op == Op.STORE:
                value = self.stack.pop()
                self.memory.write(args[0], value)
            elif op == Op.CALL_TOOL:
                tool_input = self.stack.pop()
                tool_name = args[0]
                if tool_name not in self.tools:
                    raise VMError(f"Tool not found: {tool_name}")
                result = self.tools[tool_name](tool_input)
                self.stack.push(result)
            elif op == Op.YIELD_TO:
                return {
                    "status": "yield",
                    "target_agent": args[0],
                    "stack": self.stack.snapshot(),
                    "cycles": self.cycles,
                    "max_stack_depth": self.max_stack_depth,
                }
            elif op == Op.FETCH_MEM:
                self.stack.push(self.memory.read(args[0]))
            elif op == Op.HALT:
                return {
                    "status": "halt",
                    "result": self.stack.peek(),
                    "cycles": self.cycles,
                    "max_stack_depth": self.max_stack_depth,
                }
            elif op == Op.FAIL:
                reason = args[0] if args else "no reason"
                raise VMError(f"Agent explicitly failed: {reason}")

            self.pc += 1

        raise VMError("Program ended without HALT")
