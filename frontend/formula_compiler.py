import ast
from core.ir_spec import IRProgram, Opcode

class MathFormulaCompiler(ast.NodeVisitor):
    """
    Tầng Frontend của trình biên dịch: Phân tích biểu thức toán học bậc cao
    thành cây cú pháp trừu tượng (AST) và hạ bậc xuống tập lệnh trung gian (IR).
    """

    def __init__(self):
        self.program = IRProgram()
        self.temp_counter = 0

    def _new_temp(self) -> str:
        self.temp_counter += 1
        var_name = f"tmp_{self.temp_counter}"
        self.program.emit(Opcode.ALLOC, var_name, 8)
        return var_name

    def visit_BinOp(self, node: ast.BinOp) -> str:
        left_var = self.visit(node.left)
        right_var = self.visit(node.right)
        result_var = self._new_temp()

        op_map = {
            ast.Add: Opcode.FADD,
            ast.Sub: Opcode.FSUB,
            ast.Mult: Opcode.FMUL,
            ast.Div: Opcode.FDIV,
        }
        op_type = type(node.op)
        if op_type not in op_map:
            raise ValueError(f"Phép toán chưa hỗ trợ: {op_type.__name__}")

        self.program.emit(op_map[op_type], result_var, left_var, right_var)
        return result_var

    def visit_Name(self, node: ast.Name) -> str:
        return node.id

    def visit_Constant(self, node: ast.Constant) -> str:
        return str(float(node.value))

    def compile_expression(self, target_var: str, expr_str: str) -> IRProgram:
        """Biên dịch một câu lệnh gán công thức, ví dụ: 'c_i = (a_i + b_i) / 2'"""
        tree = ast.parse(expr_str, mode="eval")
        final_val = self.visit(tree.body)
        self.program.emit(Opcode.ALLOC, target_var, 8)
        self.program.emit(Opcode.STORE, target_var, final_val)
        return self.program

if __name__ == "__main__":
    compiler = MathFormulaCompiler()
    # Thử biên dịch công thức tính trung vị / tứ phân vị ghép nhóm: L + ((target - cf_prev) / freq) * width
    ir_prog = compiler.compile_expression("Q1", "L + ((target - cf_prev) / freq) * width")
    print("=== MÃ TRUNG GIAN (IR) SINH TỰ ĐỘNG TỪ CÔNG THỨC ===")
    print(ir_prog.dump())
