from dataclasses import dataclass
from enum import Enum
from typing import Any

class Opcode(Enum):
    """Hardware-agnostic Intermediate Representation (IR) instruction set."""
    ALLOC = "ALLOC"           # Allocate RAM space for scalar or array
    LOAD = "LOAD"             # Load scalar variable into virtual accumulator
    STORE = "STORE"           # Store virtual accumulator into scalar variable
    LOAD_ARR = "LOAD_ARR"     # Load element arr[index]
    STORE_ARR = "STORE_ARR"   # Store value into arr[index]

    FADD = "FADD"             # Floating-point addition
    FSUB = "FSUB"             # Floating-point subtraction
    FMUL = "FMUL"             # Floating-point multiplication
    FDIV = "FDIV"             # Floating-point division

    LABEL = "LABEL"           # Jump target marker
    JMP = "JMP"               # Unconditional jump
    JMP_IF_GE = "JMP_IF_GE"   # Jump if operand1 >= operand2
    JMP_IF_LT = "JMP_IF_LT"   # Jump if operand1 < operand2

    INPUT_NUM = "INPUT_NUM"   # Read numeric input from keypad
    PRINT_FLT = "PRINT_FLT"   # Render floating-point result to LCD VRAM
    CLEAR_LCD = "CLEAR_LCD"   # Clear display buffer

@dataclass
class IRInstruction:
    opcode: Opcode
    operands: tuple[Any, ...] = ()

    def __repr__(self) -> str:
        ops = ", ".join(map(str, self.operands))
        return f"{self.opcode.value:<10} {ops}".strip()

class IRProgram:
    """Container for a sequence of IR instructions."""
    def __init__(self):
        self.instructions: list[IRInstruction] = []

    def emit(self, opcode: Opcode, *operands: Any) -> None:
        self.instructions.append(IRInstruction(opcode, operands))

    def dump(self) -> str:
        return "\n".join(str(instr) for instr in self.instructions)

if __name__ == "__main__":
    prog = IRProgram()
    prog.emit(Opcode.ALLOC, "a_i", 8)
    prog.emit(Opcode.ALLOC, "b_i", 8)
    prog.emit(Opcode.ALLOC, "c_i", 8)
    prog.emit(Opcode.FADD, "c_i", "a_i", "b_i")
    prog.emit(Opcode.FDIV, "c_i", "c_i", 2.0)
    prog.emit(Opcode.PRINT_FLT, "c_i")
    print(prog.dump())
