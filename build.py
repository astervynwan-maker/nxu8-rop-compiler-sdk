import os
from core.signature_scanner import DynamicSignatureScanner
from apps.grouped_stats import ClassInterval, GroupedStatisticsEngine
from codegen.rop_backend import MultiTargetROPBackend
from codegen.keystroke_serializer import CasioKeystrokeSerializer

def run_sdk_pipeline():
    print("=== KHỞI ĐỘNG HỆ THỐNG BIÊN DỊCH ROP & THỐNG KÊ GHÉP NHÓM ===")
    
    # 1. Tạo ROM giả lập để mô phỏng quá trình quét chữ ký tự động
    mock_rom = "temp_casio_580.bin"
    with open(mock_rom, "wb") as f:
        f.write(b"\x00" * 64 + bytes.fromhex("0AF012341F") + b"\xFF" * 64)

    try:
        # Bước 1: Quét chữ ký tìm địa chỉ Gadget
        scanner = DynamicSignatureScanner(mock_rom)
        scanned = scanner.scan_all({"POP_ER0_RT": "0A F0 ?? ?? 1F"})
        print(f"[1/4] Quét chữ ký ROM thành công: {scanned}")

        # Bước 2: Chạy giải thuật Thống kê ghép nhóm
        data = [ClassInterval(10, 20, 5), ClassInterval(20, 30, 12), ClassInterval(30, 40, 15)]
        stats = GroupedStatisticsEngine(data)
        print(f"[2/4] Tính toán thống kê: N={stats.n}, Mean={stats.mean():.2f}, Q2={stats.quartile(2):.2f}")

        # Bước 3: Biên dịch IR sang chuỗi ROP cho chip nX-U8 (580VN X)
        address_map = {"POP_ER0": 0x1234, "POP_ER2": 0x1568, "STORE_ER0_ER2": 0x24A2, "FLOAT_DIV": 0x4350}
        ir_tasks = [("ALLOC", "N", 8), ("STORE_IMM", "N", stats.n), ("CALL_MATH", "FLOAT_DIV")]
        backend = MultiTargetROPBackend("nX-U8", address_map)
        rop_payload = backend.compile_instructions(ir_tasks)
        print(f"[3/4] Sinh Payload ROP ({len(rop_payload)} bytes): {rop_payload.hex(' ').upper()}")

        # Bước 4: Xuất chuỗi tổ hợp phím bấm cho máy thật
        keys = CasioKeystrokeSerializer.serialize(rop_payload)
        print(f"[4/4] Chuỗi phím bấm đầu ra: {' -> '.join(keys[:6])} ...")

    finally:
        if os.path.exists(mock_rom):
            os.remove(mock_rom)

if __name__ == "__main__":
    run_sdk_pipeline()
