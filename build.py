import os
from frontend.formula_compiler import MathFormulaCompiler
from core.ir_spec import Opcode
from core.signature_scanner import DynamicSignatureScanner
from apps.grouped_stats import ClassInterval, GroupedStatisticsEngine
from codegen.rop_backend import MultiTargetROPBackend
from codegen.keystroke_serializer import CasioKeystrokeSerializer
from codegen.rom_patcher import CasioROMPatcher

def compile_ir_to_rop(ir_program, backend: MultiTargetROPBackend) -> bytearray:
    """Ánh xạ chính xác từng phép toán IR sang hàm toán học tương ứng của ROM."""
    math_api_map = {
        Opcode.FADD: "FLOAT_ADD",
        Opcode.FSUB: "FLOAT_SUB",
        Opcode.FMUL: "FLOAT_MUL",
        Opcode.FDIV: "FLOAT_DIV",
    }
    rop_tasks = []
    for instr in ir_program.instructions:
        if instr.opcode == Opcode.ALLOC:
            rop_tasks.append(("ALLOC", instr.operands[0], instr.operands[1]))
        elif instr.opcode in math_api_map:
            rop_tasks.append(("CALL_MATH", math_api_map[instr.opcode]))
        elif instr.opcode == Opcode.STORE:
            rop_tasks.append(("STORE_ACC", instr.operands[0]))
    return backend.compile_instructions(rop_tasks)

def run_complete_sdk():
    print("=================================================================")
    print("   CASIO nX-U8/U16 COMPILER & FIRMWARE EXTENSION SDK (v1.1)      ")
    print("=================================================================")

    # 1. FRONTEND: Dịch công thức tính Tứ phân vị ghép nhóm sang mã trung gian IR
    frontend = MathFormulaCompiler()
    ir_prog = frontend.compile_expression("Q1", "L + ((target - cf_prev) / freq) * width")
    print(f"[1/6] Frontend AST -> Sinh {len(ir_prog.instructions)} lệnh IR chuẩn.")

    # 2. SCANNER: Quét chữ ký tìm địa chỉ Gadget trên ROM giả lập
    mock_rom_path = "temp_casio_580.bin"
    raw_rom = bytearray(b"\x00" * 128 + bytes.fromhex("0AF012341F") + b"\xFF" * 384)
    with open(mock_rom_path, "wb") as f:
        f.write(raw_rom)

    try:
        scanner = DynamicSignatureScanner(mock_rom_path)
        scanned = scanner.scan_all({"POP_ER0_RT": "0A F0 ?? ?? 1F"})
        print(f"[2/6] Signature Scanner -> Tìm thấy Gadget tại: {scanned}")

        # 3. APPS: Tính toán thực tế trên mẫu số liệu ghép nhóm
        intervals = [
            ClassInterval(10, 20, 5),
            ClassInterval(20, 30, 12),
            ClassInterval(30, 40, 15),
            ClassInterval(40, 50, 8),
        ]
        stats = GroupedStatisticsEngine(intervals)
        print(f"[3/6] Grouped Stats -> N={stats.n}, Mean={stats.mean():.2f}, Median={stats.quartile(2):.2f}, Mode={stats.mode():.2f}")

        # 4. BACKEND: Biên dịch trực tiếp chuỗi IR từ bước 1 thành Payload ROP
        addr_map = {
            "POP_ER0": 0x1234,
            "POP_ER2": 0x1568,
            "STORE_ER0_ER2": 0x24A2,
            "FLOAT_ADD": 0x4210,
            "FLOAT_SUB": 0x4260,
            "FLOAT_MUL": 0x4312,
            "FLOAT_DIV": 0x4350,
        }
        backend = MultiTargetROPBackend("nX-U8", addr_map)
        rop_payload = compile_ir_to_rop(ir_prog, backend)
        print(f"[4/6] ROP Backend -> Biên dịch IR thành công ({len(rop_payload)} bytes): {rop_payload.hex(' ').upper()}")

        # 5. SERIALIZER: Xuất chuỗi tổ hợp phím bấm cho máy tính vật lý
        keys = CasioKeystrokeSerializer.serialize(rop_payload)
        print(f"[5/6] Keystroke Output -> {' -> '.join(keys[:6])} ... (Tổng {len(keys)} phím)")

        # 6. ROM PATCHER: Vá trực tiếp hàm thống kê vào bản sao ROM cho trình giả lập
        patcher = CasioROMPatcher(raw_rom)
        cave_offset = patcher.inject_routine(bytes.fromhex("0AF012341F"), hook_offset=0x0020)
        print(f"[6/6] ROM Patcher -> Đã vá tính năng vào vùng trống {hex(cave_offset)} thành công!")

    finally:
        if os.path.exists(mock_rom_path):
            os.remove(mock_rom_path)

if __name__ == "__main__":
    run_complete_sdk()
