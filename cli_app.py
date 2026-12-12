from apps.grouped_stats import ClassInterval, GroupedStatisticsEngine
from frontend.formula_compiler import MathFormulaCompiler
from codegen.rop_backend import MultiTargetROPBackend
from codegen.keystroke_serializer import CasioKeystrokeSerializer
from build import compile_ir_to_rop

def run_interactive_app():
    print("=================================================================")
    print("   ỨNG DỤNG GIẢI THỐNG KÊ GHÉP NHÓM & SINH PAYLOAD CASIO 580/880   ")
    print("=================================================================")
    
    # 1. Cho phép người dùng nhập bảng số liệu ghép nhóm (hoặc dùng mẫu có sẵn)
    choice = input("Bạn muốn nhập bảng số liệu mới (1) hay chạy dữ liệu mẫu đề thi (2)?: ").strip()
    intervals = []
    
    if choice == "1":
        k = int(input("Nhập số lượng nhóm (khoảng lớp) k: "))
        for i in range(k):
            print(f"\n--- Nhóm {i+1} [a_{i+1}; b_{i+1}) ---")
            a = float(input("  Cận dưới (a): "))
            b = float(input("  Cận trên (b): "))
            n = int(input("  Tần số (n): "))
            intervals.append(ClassInterval(a, b, n))
    else:
        print("\n[*] Đang nạp bảng số liệu mẫu: [10;20):5, [20;30):12, [30;40):15, [40;50):8")
        intervals = [
            ClassInterval(10, 20, 5),
            ClassInterval(20, 30, 12),
            ClassInterval(30, 40, 15),
            ClassInterval(40, 50, 8),
        ]

    # 2. Tính toán toàn bộ các tham số đặc trưng thống kê ghép nhóm
    stats = GroupedStatisticsEngine(intervals)
    print("\n================ KẾT QUẢ GIẢI TOÁN THỐNG KÊ ================")
    print(f"• Cỡ mẫu (N)          : {stats.n}")
    print(f"• Số trung bình (x̄)   : {stats.mean():.4f}")
    print(f"• Mốt (Mo)            : {stats.mode():.4f}")
    print(f"• Tứ phân vị Q1       : {stats.quartile(1):.4f}")
    print(f"• Trung vị (Me = Q2)  : {stats.quartile(2):.4f}")
    print(f"• Tứ phân vị Q3       : {stats.quartile(3):.4f}")
    print(f"• Phương sai (s²)     : {stats.variance():.4f}")
    print(f"• Độ lệch chuẩn (s)   : {stats.std_dev():.4f}")

    # 3. Biên dịch công thức sang chuỗi ROP 20-bit thật của Casio fx-580VN X
    frontend = MathFormulaCompiler()
    ir_prog = frontend.compile_expression("Q1", "L + ((target - cf_prev) / freq) * width")
    
    real_580_map = {
        "POP_ER0": 0x13B9A,
        "POP_ER2": 0x1EC0C,
        "STORE_ER0_ER2": 0x13B66,
        "FLOAT_ADD": 0x14210,
        "FLOAT_SUB": 0x14260,
        "FLOAT_MUL": 0x14312,
        "FLOAT_DIV": 0x0A8A8,
    }
    backend = MultiTargetROPBackend("nX-U8", real_580_map)
    payload = compile_ir_to_rop(ir_prog, backend)

    # 4. Xuất hướng dẫn bấm phím vật lý từng bước
    print("\n========= HƯỚNG DẪN BẤM PHÍM TRÊN CASIO FX-580VN X =========")
    print(f"Tổng kích thước chuỗi thực thi: {len(payload)} bytes (Đã lọc sạch byte 0x00)")
    print(CasioKeystrokeSerializer.format_guide(payload))
    print("============================================================")

if __name__ == "__main__":
    run_interactive_app()
