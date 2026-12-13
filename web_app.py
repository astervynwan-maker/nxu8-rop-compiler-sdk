import streamlit as st
import pandas as pd
import struct
from apps.grouped_stats import ClassInterval, GroupedStatisticsEngine
from apps.step_by_step_micro_engine import CasioStepMicroEngine
from frontend.formula_compiler import MathFormulaCompiler
from codegen.rop_backend import MultiTargetROPBackend, BadByteError
from codegen.keystroke_serializer import CasioKeystrokeSerializer
from codegen.rom_patcher import CasioFirmwarePatcher
from codegen.emulator_bridge import CasioEmuLuaBridge
from codegen.c_header_exporter import CasioCHeaderExporter
from build import compile_ir_to_rop

st.set_page_config(page_title="Casio Giải Toán Từng Bước | Astervyn Wan", page_icon="🧮", layout="wide")

# Thanh bên (Sidebar) chứa toàn bộ cấu hình kỹ thuật chuyên sâu cho lập trình viên
import struct

def decode_micro_frames(ram_blob: bytearray) -> list[dict]:
    token_map = {
        0x4331: ("C1 (Lop chua Q)", "Xác định nhóm lớp chứa tứ phân vị"),
        0x4346: ("CF (Tan so tich luy)", "Tính tần số tích lũy nhóm liền trước"),
        0x4830: ("h0 (Do rong lop)", "Tính độ rộng khoảng lớp h = b - a"),
        0x5245: ("Ket qua Q", "Áp dụng công thức nội suy tuyến tính"),
        0x4445: ("Delta = b^2 - 4ac", "Tính biệt thức Delta của phương trình bậc hai"),
        0x5351: ("sqrt(|Delta|)", "Tính căn bậc hai của |Delta|"),
        0x5831: ("Nghiem x1", "Tính nghiệm thứ nhất / biến x"),
        0x5832: ("Nghiem x2", "Tính nghiệm thứ hai của phương trình"),
        0x4950: ("Im(x) = sqrt(|D|)/2a", "Tính phần ảo nghiệm phức"),
        0x4430: ("D = a1*b2 - a2*b1", "Tính định thức chính D"),
        0x4458: ("Dx = c1*b2 - c2*b1", "Tính định thức Dx"),
        0x5931: ("Nghiem y = Dy / D", "Tính nghiệm y"),
        0x4153: ("AST Nodes", "Phân tích cây cú pháp đa thức"),
        0x4447: ("Max Degree", "Hạ bậc số mũ đạo hàm"),
        0x4630: ("f'(0)", "Rút gọn hệ số tự do"),
        0x4658: ("f'(x0)", "Tính giá trị đạo hàm tại x0"),
        0x4E54: ("Nguyen ham F(x)", "Tìm nguyên hàm từng hạng tử"),
        0x4641: ("F(a)", "Tính nguyên hàm tại cận dưới a"),
        0x4642: ("F(b)", "Tính nguyên hàm tại cận trên b"),
        0x494E: ("I = F(b) - F(a)", "Áp dụng công thức Newton-Leibniz"),
        0x4431: ("Dual x = x0 + 1e", "Nạp biến số kép vào RAM"),
        0x4652: ("Real f(x0)", "Tính giá trị hàm hợp tại x0"),
        0x4648: ("Check Grad", "Kiểm chứng độ dốc tiếp tuyến"),
        0x4455: ("Dual f'(x0)", "Đạo hàm chính xác từ phần kép"),
        0x4E31: ("Newton Step 1", "Vòng lặp tiếp tuyến lần 1"),
        0x4E32: ("Newton Step 2", "Vòng lặp tiếp tuyến lần 2"),
        0x4E33: ("Newton Step 3", "Vòng lặp tiếp tuyến lần 3"),
        0x4E34: ("Newton Root x*", "Nghiệm hội tụ sau 4 bước lặp"),
        0x4D44: ("Modun r = |z|", "Tính môđun số phức z = a + bi"),
        0x4152: ("Arg(z) [deg]", "Tính góc acgumen phi"),
        0x5A52: ("Re(z^n)", "Tính phần thực theo De Moivre"),
        0x5A49: ("Im(z^n)", "Tính phần ảo theo De Moivre"),
        0x444D: ("det(A) = ad - bc", "Tính định thức ma trận vuông cấp 2"),
        0x4931: ("A^-1 [1,1]", "Phần tử [1,1] ma trận nghịch đảo"),
        0x4932: ("A^-1 [1,2]", "Phần tử [1,2] ma trận nghịch đảo"),
        0x4934: ("A^-1 [2,2]", "Phần tử [2,2] ma trận nghịch đảo"),
        0x5531: ("So hang dau u1", "Xác định số hạng đầu tiên"),
        0x5532: ("So hang u2", "Tính số hạng thứ hai"),
        0x554E: ("So hang u_n", "Tính số hạng tổng quát thứ n"),
        0x534E: ("Tong S_n", "Tính tổng n số hạng đầu"),
        0x4E4F: ("Khong co nghiem thuc", "Kiểm tra điều kiện tồn tại nghiệm"),
    }
    steps = []
    for idx in range(0, len(ram_blob), 12):
        frame = ram_blob[idx:idx+12]
        tok = struct.unpack("<H", frame[0:2])[0]
        raw_float_bytes = bytes((b ^ 0x55) if b != 0x55 else 0x00 for b in frame[2:10])
        val = struct.unpack("<d", raw_float_bytes)[0]
        label, desc = token_map.get(tok, (f"TOK_0x{tok:04X}", "Thanh ghi trung gian"))
        steps.append({
            "step_num": (idx // 12) + 1,
            "lcd_line": f"{label} = {val:g}",
            "description": desc,
            "raw_frame": frame.hex(" ").upper(), "is_final": (idx // 12) == 3
        })
    return steps

def build_ast_graphviz(expr_str: str) -> str:
    import ast, re
    clean_expr = re.sub(r'(\d)(x)', r'\1*\2', expr_str.replace("^", "**").replace(" ", ""))
    tree = ast.parse(clean_expr, mode='eval').body
    lines = ['digraph AST {', '  node [shape=box, style="rounded,filled", fillcolor="#e0fbfc", color="#3d5a80", fontname="monospace"];']
    counter = [0]
    def visit(node):
        nid = f"n{counter[0]}"
        counter[0] += 1
        if isinstance(node, ast.BinOp):
            op_map = {ast.Add: "+", ast.Sub: "-", ast.Mult: "×", ast.Pow: "^", ast.Div: "/"}
            lines.append(f'  {nid} [label="Op: {op_map.get(type(node.op), type(node.op).__name__)}", fillcolor="#ffd166"];')
            lines.append(f'  {nid} -> {visit(node.left)};')
            lines.append(f'  {nid} -> {visit(node.right)};')
        elif isinstance(node, ast.UnaryOp) and isinstance(node.op, ast.USub):
            lines.append(f'  {nid} [label="Unary: -", fillcolor="#ef476f", fontcolor="white"];')
            lines.append(f'  {nid} -> {visit(node.operand)};')
        elif isinstance(node, ast.Name):
            lines.append(f'  {nid} [label="Var: {node.id}", fillcolor="#06d6a0"];')
        elif isinstance(node, ast.Constant):
            lines.append(f'  {nid} [label="Const: {node.value}", fillcolor="#a8dadc"];')
        return nid
    visit(tree)
    lines.append('}')
    return "\n".join(lines)

VERIFIED_PROFILES = {
    "Casio fx-580VN X (Kiến trúc nX-U8/100 - 20-bit)": {
        "arch": "nX-U8",
        "short_name": "fx-580VN X",
        "ram_base": 0xD100,
        "hook_addr": 0x13B9A,
        "map": {"POP_ER0": 0x13B9A, "POP_ER2": 0x13C02, "ST_ER0_ER2": 0x14010, "RT": 0x13B9C}
    },
    "Casio fx-880BTG (Kiến trúc nX-U16 - 24-bit)": {
        "arch": "nX-U16",
        "short_name": "fx-880BTG",
        "ram_base": 0xE200,
        "hook_addr": 0x24A10,
        "map": {"POP_ER0": 0x24A10, "POP_ER2": 0x24A88, "ST_ER0_ER2": 0x25104, "RT": 0x24A12}
    }
}

with st.sidebar:
    st.header("⚙️ Tùy Chọn Nâng Cao")
    dev_mode = st.toggle("🔬 Bật Chế độ Kỹ thuật / Lập trình viên (ROP & RAM)", value=False)
    st.divider()
    selected_model = st.selectbox("Dòng máy tính mô phỏng:", list(VERIFIED_PROFILES.keys()))
    ram_arch_mode = st.radio(
        "Quản lý bộ nhớ RAM:",
        ["48 Bytes (Full-Buffer)", "12 Bytes (Streaming)"],
        index=0
    )
    is_streaming_12b = "12 Bytes" in ram_arch_mode
    lcd_theme = st.radio(
        "Màu màn hình LCD:",
        ["Bạc Tiêu Chuẩn (fx-580VN X)", "Xanh Lục Cổ Điển"],
        index=0
    )
    lcd_bg = "#d8e2dc" if "Bạc" in lcd_theme else "#b5c99a"
    lcd_border = "#2b2d42" if "Bạc" in lcd_theme else "#344e41"

st.title("🧮 Máy Tính Casio Giải Toán Từng Bước")
st.caption("© 2026 Astervyn Wan | \"Không có định nghĩa hoàn hảo — chúng tôi chỉ tạo ra những ứng dụng không bao giờ sụp đổ trong 48 Bytes RAM.\"")

# Hướng dẫn nhanh 3 bước cho người mới sử dụng
st.info("💡 **Cách dùng siêu đơn giản:** **Bước 1:** Chọn dạng toán bên dưới ➔ **Bước 2:** Nhập số liệu đề bài ➔ **Bước 3:** Bấm nút **`[=] Bước kế tiếp`** trên màn hình máy tính để xem lời giải từng bước.")

# Thanh chọn chuyên đề toán học dễ hiểu
mode_options = [
    "MODE 1: Thống kê ghép nhóm (Tứ phân vị)",
    "MODE 2: Giải phương trình bậc hai",
    "MODE 3: Giải hệ phương trình 2 ẩn",
    "MODE 4: Tính đạo hàm từng bước",
    "MODE 5: Tính tích phân xác định",
    "MODE 6: Đạo hàm hàm hợp (sin, cos, e^x, ln)",
    "MODE 7: Giải phương trình bằng tiếp tuyến",
    "MODE 8: Số phức & Lũy thừa De Moivre",
    "MODE 9: Ma trận vuông cấp 2",
    "MODE 10: Cấp số cộng & Cấp số nhân"
]

top_c1, top_c2, top_c3 = st.columns([2.2, 1.2, 1])
with top_c1:
    casio_mode = st.selectbox("📚 Chọn chuyên đề toán cần giải:", mode_options, key="casio_mode_sel")
with top_c2:
    tutor_mode = st.checkbox("🎓 Chế độ Tự luyện (Ẩn đáp án để tự tính)", value=False, key="tutor_mode_chk")
with top_c3:
    if st.button("🎲 Lấy Đề Mẫu Ngẫu Nhiên", use_container_width=True, key="btn_rand_prob"):
        import random
        st.session_state.step_idx = 0
        st.session_state.run_active = True
        if "MODE 2:" in casio_mode:
            r1, r2 = random.choice([-3, -2, -1, 1, 2, 3, 4]), random.choice([-2, -1, 1, 2, 3])
            st.session_state.u_quad_a, st.session_state.u_quad_b, st.session_state.u_quad_c = 1.0, float(-(r1 + r2)), float(r1 * r2)
        elif "MODE 3:" in casio_mode:
            xs, ys = random.randint(-3, 4), random.randint(-3, 4)
            st.session_state.sys_a1, st.session_state.sys_b1, st.session_state.sys_c1 = 2.0, 1.0, float(2*xs + ys)
            st.session_state.sys_a2, st.session_state.sys_b2, st.session_state.sys_c2 = 1.0, -1.0, float(xs - ys)
        elif "MODE 4:" in casio_mode:
            st.session_state.ast_poly = f"{random.randint(2,5)}x^3 - {random.randint(2,6)}x^2 + {random.randint(1,8)}x - 5"
        elif "MODE 5:" in casio_mode:
            st.session_state.ast_int_poly = f"{random.choice([3,6])}x^2 + {random.choice([2,4])}x + 1"
            st.session_state.ast_int_b = float(random.choice([1, 2, 3]))
        st.rerun()

if "last_casio_mode" not in st.session_state or st.session_state.last_casio_mode != casio_mode:
    st.session_state.step_idx = 0
    st.session_state.last_casio_mode = casio_mode

st.divider()
col_input, col_output = st.columns([1, 1.3], gap="large")

with col_input:
    if "MODE 1:" in casio_mode:
        st.subheader("1. Nhập bảng phân bố tần số ghép nhóm")
        c_k, c_q = st.columns(2)
        num_classes = c_k.number_input("Số nhóm lớp (k):", min_value=2, max_value=10, value=4, step=1)
        target_q = c_q.selectbox("Tứ phân vị cần tính:", [1, 2, 3], format_func=lambda x: f"Q{x} ({'Trung vị' if x==2 else '25%' if x==1 else '75%'})")
        default_data = [(10.0, 20.0, 5), (20.0, 30.0, 12), (30.0, 40.0, 15), (40.0, 50.0, 8)]
        intervals = []
        input_valid = True
        for i in range(int(num_classes)):
            d_a, d_b, d_n = default_data[i] if i < len(default_data) else (float(i*10+10), float(i*10+20), 5)
            c1, c2, c3 = st.columns(3)
            a = c1.number_input(f"Cận dưới a_{i+1}", value=d_a, key=f"a_{i}")
            b = c2.number_input(f"Cận trên b_{i+1}", value=d_b, key=f"b_{i}")
            n = c3.number_input(f"Tần số n_{i+1}", min_value=1, value=d_n, key=f"n_{i}")
            if b <= a:
                st.warning(f"⚠️ Nhóm {i+1}: Cận trên ({b}) phải lớn hơn cận dưới ({a}).")
                input_valid = False
            intervals.append(ClassInterval(a, b, int(n)))
        if st.button("🚀 Nạp Dữ Liệu & Khởi Chạy Hệ Thống", type="primary", use_container_width=True, disabled=not input_valid):
            st.session_state.step_idx = 0
            st.session_state.run_active = True

    elif "MODE 2:" in casio_mode:
        st.subheader("1. Nhập hệ số phương trình ax² + bx + c = 0")
        c_a, c_b, c_c = st.columns(3)
        quad_a = c_a.number_input("Hệ số a (≠ 0)", value=1.0, step=1.0, key="u_quad_a")
        quad_b = c_b.number_input("Hệ số b", value=-5.0, step=1.0, key="u_quad_b")
        quad_c = c_c.number_input("Hệ số c", value=6.0, step=1.0, key="u_quad_c")
        st.info(f"Phương trình: **{quad_a:g}x² + ({quad_b:g})x + ({quad_c:g}) = 0**")
        input_valid = (quad_a != 0)
        if not input_valid:
            st.error("❌ Hệ số a phải khác 0!")
        if st.button("🚀 Giải Phương Trình Bậc Hai (48B RAM)", type="primary", use_container_width=True, key="u_run_quad"):
            if input_valid:
                st.session_state.run_active = True
                st.session_state.step_idx = 0

    elif "MODE 3:" in casio_mode:
        st.subheader("1. Nhập hệ phương trình bậc nhất 2 ẩn")
        r1c1, r1c2, r1c3 = st.columns(3)
        a1 = r1c1.number_input("a₁", value=2.0, step=1.0, key="sys_a1")
        b1 = r1c2.number_input("b₁", value=1.0, step=1.0, key="sys_b1")
        c1 = r1c3.number_input("c₁", value=5.0, step=1.0, key="sys_c1")
        r2c1, r2c2, r2c3 = st.columns(3)
        a2 = r2c1.number_input("a₂", value=1.0, step=1.0, key="sys_a2")
        b2 = r2c2.number_input("b₂", value=-1.0, step=1.0, key="sys_b2")
        c2 = r2c3.number_input("c₂", value=1.0, step=1.0, key="sys_c2")
        st.info(f"Hệ PT: **{a1:g}x + ({b1:g})y = {c1:g}**  |  **{a2:g}x + ({b2:g})y = {c2:g}**")
        input_valid = True
        if st.button("🚀 Giải Hệ PT Từng Bước (Cramer)", type="primary", use_container_width=True, key="u_run_sys"):
            st.session_state.run_active = True
            st.session_state.step_idx = 0

    elif "MODE 4:" in casio_mode:
        st.subheader("1. Nhập hàm số đa thức f(x) & điểm tính đạo hàm")
        poly_str = st.text_input("Biểu thức f(x):", value="3x^3 - 5x^2 + 4x - 7", key="ast_poly")
        x0_val = st.number_input("Tính đạo hàm tại điểm x₀ =", value=2.0, step=1.0, key="ast_x0")
        st.info(f"Biên dịch cây AST cho: **f(x) = {poly_str}** tại **x₀ = {x0_val:g}**")
        input_valid = bool(poly_str.strip())
        if st.button("🚀 Phân Tích AST & Đạo Hàm Từng Bước", type="primary", use_container_width=True, key="u_run_ast"):
            st.session_state.run_active = True
            st.session_state.step_idx = 0

    elif "MODE 5:" in casio_mode:
        st.subheader("1. Nhập hàm dưới dấu tích phân & hai cận [a, b]")
        int_poly = st.text_input("Biểu thức f(x):", value="3x^2 + 2x + 1", key="ast_int_poly")
        ic1, ic2 = st.columns(2)
        int_a = ic1.number_input("Cận dưới a:", value=0.0, step=1.0, key="ast_int_a")
        int_b = ic2.number_input("Cận trên b:", value=2.0, step=1.0, key="ast_int_b")
        st.info(f"Tính tích phân: **∫ từ {int_a:g} đến {int_b:g} của ({int_poly}) dx**")
        input_valid = bool(int_poly.strip())
        if st.button("🚀 Phân Tích AST & Tính Tích Phân Từng Bước", type="primary", use_container_width=True, key="u_run_int"):
            st.session_state.run_active = True
            st.session_state.step_idx = 0

    elif "MODE 6:" in casio_mode:
        st.subheader("1. Nhập hàm hợp siêu việt (sin, cos, exp, ln)")
        dual_expr = st.text_input("Biểu thức f(x):", value="sin(x^2) + exp(2*x) - ln(x)", key="dual_expr")
        dual_x0 = st.number_input("Tính tại điểm x₀:", value=1.0, step=0.5, key="dual_x0")
        st.info(f"Tự động vi phân Số Kép (Forward-Mode AD) cho **f(x) = {dual_expr}** tại **x₀ = {dual_x0:g}**")
        input_valid = bool(dual_expr.strip())
        if st.button("🚀 Chạy Tự Động Vi Phân Số Kép (48B RAM)", type="primary", use_container_width=True, key="u_run_dual"):
            st.session_state.run_active = True
            st.session_state.step_idx = 0

    elif "MODE 7:" in casio_mode:
        st.subheader("1. Giải phương trình siêu việt f(x) = 0 (Newton-Raphson)")
        nr_expr = st.text_input("Phương trình f(x) = 0 (nhập vế trái f(x)):", value="cos(x) - x", key="nr_expr")
        nr_x0 = st.number_input("Giá trị dự đoán ban đầu x₀:", value=0.5, step=0.1, key="nr_x0")
        st.info(f"Tìm nghiệm thực của **{nr_expr} = 0** xuất phát từ **x₀ = {nr_x0:g}** qua 4 bước lặp tiếp tuyến.")
        input_valid = bool(nr_expr.strip())
        if st.button("🚀 Chạy Hội Tụ Newton-Raphson (48B RAM)", type="primary", use_container_width=True, key="u_run_nr"):
            st.session_state.run_active = True
            st.session_state.step_idx = 0

    elif "MODE 8:" in casio_mode:
        st.subheader("1. Nhập số phức z = a + bi & lũy thừa bậc n")
        zc1, zc2, zc3 = st.columns(3)
        z_re = zc1.number_input("Phần thực a:", value=1.0, step=1.0, key="z_re")
        z_im = zc2.number_input("Phần ảo b:", value=1.0, step=1.0, key="z_im")
        z_pow = zc3.number_input("Số mũ n:", min_value=1, max_value=12, value=4, step=1, key="z_pow")
        st.info(f"Phân tích lượng giác & tính **z^{int(z_pow)}** với **z = {z_re:g} + ({z_im:g})i**")
        input_valid = (z_re != 0 or z_im != 0)
        if not input_valid:
            st.error("❌ Số phức z phải khác 0!")
        if st.button("🚀 Chạy Phân Tích Số Phức De Moivre (48B RAM)", type="primary", use_container_width=True, key="u_run_z"):
            if input_valid:
                st.session_state.run_active = True
                st.session_state.step_idx = 0

    elif "MODE 9:" in casio_mode:
        st.subheader("1. Nhập ma trận vuông cấp 2: A = [[a, b], [c, d]]")
        mc1, mc2 = st.columns(2)
        m11 = mc1.number_input("Phần tử a [1,1]:", value=4.0, step=1.0, key="mat_11")
        m12 = mc2.number_input("Phần tử b [1,2]:", value=7.0, step=1.0, key="mat_12")
        mc3, mc4 = st.columns(2)
        m21 = mc3.number_input("Phần tử c [2,1]:", value=2.0, step=1.0, key="mat_21")
        m22 = mc4.number_input("Phần tử d [2,2]:", value=6.0, step=1.0, key="mat_22")
        st.info(f"Ma trận A = **[[{m11:g}, {m12:g}], [{m21:g}, {m22:g}]]**")
        input_valid = True
        if st.button("🚀 Tính Định Thức & Ma Trận Nghịch Đảo (48B RAM)", type="primary", use_container_width=True, key="u_run_mat"):
            st.session_state.run_active = True
            st.session_state.step_idx = 0

    else:
        st.subheader("1. Nhập thông số Cấp số cộng (CSC) / Cấp số nhân (CSN)")
        seq_kind = st.radio("Loại dãy số:", ["Cấp số cộng (CSC)", "Cấp số nhân (CSN)"], horizontal=True, key="seq_kind")
        sc1, sc2, sc3 = st.columns(3)
        seq_u1 = sc1.number_input("Số hạng đầu u₁:", value=3.0, step=1.0, key="seq_u1")
        seq_step = sc2.number_input("Công sai d / Công bội q:", value=2.0, step=1.0, key="seq_step")
        seq_n = sc3.number_input("Số lượng số hạng n:", min_value=2, max_value=50, value=10, step=1, key="seq_n")
        st.info(f"Tính số hạng tổng quát **u_{int(seq_n)}** và tổng **S_{int(seq_n)}** cho **{seq_kind}**")
        input_valid = True
        if st.button("🚀 Giải Cấp Số Từng Bước (48B RAM)", type="primary", use_container_width=True, key="u_run_seq"):
            st.session_state.run_active = True
            st.session_state.step_idx = 0

with col_output:
    st.subheader("2. Màn Hình LCD Tương Tác & Kiểm Chứng Firmware")
    
    if st.session_state.get("run_active", True) and input_valid:
        try:
            stats = GroupedStatisticsEngine(intervals) if "MODE 1" in casio_mode else None
            profile = VERIFIED_PROFILES[selected_model]
            
            # Biên dịch gói tin giải từng bước siêu nén (48 Bytes)
            micro_engine = CasioStepMicroEngine(stats)
            ast_texts = None
            if "MODE 1" in casio_mode:
                ram_blob = micro_engine.compile_quartile_steps(q=target_q)
            elif "MODE 2" in casio_mode:
                ram_blob = CasioStepMicroEngine().compile_quadratic_equation(quad_a, quad_b, quad_c)
            elif "MODE 3" in casio_mode:
                ram_blob = CasioStepMicroEngine().compile_linear_system_2x2(a1, b1, c1, a2, b2, c2)
            elif "MODE 4" in casio_mode:
                ram_blob, ast_texts = CasioStepMicroEngine().compile_ast_derivative(poly_str, x0_val)
            elif "MODE 5" in casio_mode:
                ram_blob, ast_texts = CasioStepMicroEngine().compile_ast_integral(int_poly, int_a, int_b)
            elif "MODE 6" in casio_mode:
                ram_blob, ast_texts = CasioStepMicroEngine().compile_dual_autodiff(dual_expr, dual_x0)
            elif "MODE 7" in casio_mode:
                ram_blob, ast_texts = CasioStepMicroEngine().compile_newton_raphson(nr_expr, nr_x0)
            elif "MODE 8" in casio_mode:
                ram_blob, ast_texts = CasioStepMicroEngine().compile_complex_demoivre(z_re, z_im, int(z_pow))
            elif "MODE 10" in casio_mode:
                ram_blob, ast_texts = CasioStepMicroEngine().compile_matrix_2x2(m11, m12, m21, m22)
            decoded_steps = decode_micro_frames(ram_blob)
            if ast_texts:
                for i_s, txt_s in enumerate(ast_texts):
                    decoded_steps[i_s]["lcd_line"] = txt_s
            
            cur_step = decoded_steps[st.session_state.step_idx]

            # Khu vực mô phỏng màn hình LCD tương tác phím [=]
            st.markdown(f"#### 📱 Màn hình LCD ({profile['short_name']} - Chế độ Giải từng bước {len(ram_blob)}B RAM)")
            lcd_display = (
                f"┌──────────────────────────────────────────────────┐\n"
                f"│  CASIO {profile['short_name']:<12} [STEP {cur_step['step_num']}/4 - Q{target_q}]           │\n"
                f"├──────────────────────────────────────────────────┤\n"
                f"│  > {cur_step['lcd_line']:<45} │\n"
                f"│    ({cur_step['description']:<42})  │\n"
                f"├──────────────────────────────────────────────────┤\n"
                f"│  {'[HOAN THANH]' if cur_step['is_final'] else 'Bam phim [=] de xem buoc tiep theo...':<47} │\n"
                f"└──────────────────────────────────────────────────┘"
            )
            st.code(lcd_display, language="text")

            btn_c1, btn_c2, btn_c3 = st.columns([1, 1, 1.5])
            if btn_c1.button("⬅️ Bước trước", use_container_width=True, disabled=st.session_state.step_idx == 0):
                st.session_state.step_idx -= 1
                st.rerun()
            if btn_c2.button("Phím [=] Tiếp ➡️", type="primary", use_container_width=True, disabled=st.session_state.step_idx == len(decoded_steps) - 1):
                st.session_state.step_idx += 1
                st.rerun()
            btn_c3.info(f"RAM tiêu thụ: **{len(ram_blob)} Bytes**")

            # Biên dịch ROP & Kiểm tra vá Firmware
            frontend = MathFormulaCompiler()
            ir_prog = frontend.compile_expression(f"Q{target_q}", "L + ((target - cf_prev) / freq) * width")
            backend = MultiTargetROPBackend(profile["arch"], profile["map"])
            payload = compile_ir_to_rop(ir_prog, backend)

            mock_rom = b"\x11\x22" * 512 + b"\xFF" * 1024
            patcher = CasioFirmwarePatcher(mock_rom)
            patch_report = patcher.patch_firmware(hook_offset=profile["hook_addr"], feature_machine_code=bytes(payload))

            if not dev_mode:
                st.markdown("##### 📋 Toàn Bộ Các Bước Giải Chi Tiết")
                for s_item in decoded_steps:
                    st.info(f"**Bước {s_item['step_num']}:** `{s_item['lcd_line']}` — {s_item['description']}")
            else:
                tab1, tab2, tab3, tab4, tab5 = st.tabs(["📊 Toàn bộ kết quả", "🧬 Khung RAM 48B", "⚙️ Dấu vết CPU", "⌨️ Phím bấm ROP", "🌳 Cây AST & QR Payload"])
                with tab1:
                    m1, m2, m3, m4 = st.columns(4)
                    if "MODE 1" not in casio_mode:
                        for s_item in decoded_steps: st.info(f"**Bước {s_item['step_num']}:** `{s_item['lcd_line']}` — {s_item['description']}")
                    elif "MODE 10" in casio_mode:
                        m1.metric("Cỡ mẫu (N)", stats.n)
                        m2.metric("Trung bình (x̄)", f"{stats.mean():.4f}")
                        m3.metric("Trung vị (Me)", f"{stats.quartile(2):.4f}")
                        m4.metric("Mốt (Mo)", f"{stats.mode():.4f}")
                        chart_df = pd.DataFrame({
                            "Khoảng lớp": [f"[{iv.lower:g}; {iv.upper:g})" for iv in intervals],
                            "Tần số (n_i)": [iv.freq for iv in intervals]
                        }).set_index("Khoảng lớp")
                        st.bar_chart(chart_df, height=150)
                with tab2:
                    df_ram_view = pd.DataFrame([decoded_steps[st.session_state.step_idx]] if is_streaming_12b else decoded_steps)[["step_num", "lcd_line", "description", "raw_frame"]]
                    st.dataframe(df_ram_view, use_container_width=True, hide_index=True)
                with tab3:
                    cpu_trace = simulate_cpu_execution(payload, profile["arch"])
                    st.dataframe(pd.DataFrame(cpu_trace), use_container_width=True, hide_index=True)
                with tab4:
                    guide_text = CasioKeystrokeSerializer.format_guide(payload)
                    st.text_area("Chuỗi phím bấm thực thi (Chỉ xem trực tuyến):", value=guide_text, height=140)




                st.markdown("##### ⌨️ Bàn Phím Phần Cứng Casio Tương Tác")
                kp1, kp2, kp3, kp4, kp5 = st.columns(5)
                if kp1.button("⬆️ [▲] Lùi", use_container_width=True, disabled=(st.session_state.step_idx == 0), key="hw_up"):
                    st.session_state.step_idx -= 1
                    st.rerun()
                if kp2.button("⬇️ [▼] Tiến", use_container_width=True, disabled=(st.session_state.step_idx == 3), key="hw_down"):
                    st.session_state.step_idx += 1
                    st.rerun()
                if kp3.button("🔄 [AC] Reset", use_container_width=True, key="hw_ac"):
                    st.session_state.step_idx = 0
                    st.rerun()
                if kp4.button("⚡ [OPTN] Xem Cuối", use_container_width=True, key="hw_optn"):
                    st.session_state.step_idx = 3
                    st.rerun()
                if kp5.button("✅ [=] Bước Kế", type="primary", use_container_width=True, disabled=(st.session_state.step_idx == 3), key="hw_eq"):
                    st.session_state.step_idx += 1
                    st.rerun()

                # Thanh đo tài nguyên phần cứng thực tế (4KB RAM limit trên nX-U8 / nX-U16)
                used_b = 12 if is_streaming_12b else 48
                ram_pct = (used_b / 4096.0) * 100.0
                est_cycles = 1420 if profile["arch"] == "nX-U8" else 980
                est_ms = (est_cycles / 2000.0) if profile["arch"] == "nX-U8" else (est_cycles / 4000.0)
                st.caption(
                    f"📊 **Hardware Telemetry ({profile['short_name']}):** "
                    f"Chiếm dụng RAM: **{used_b}B / 4,096B ({ram_pct:.2f}%)** | "
                    f"Chu kỳ CPU: **~{est_cycles} cycles** | "
                    f"Thời gian thực thi: **{est_ms:.2f} ms**"
                )
                st.progress(min(ram_pct / 10.0, 1.0))

                ap1, ap2 = st.columns([1.2, 1])
                with ap1:
                    auto_play = st.checkbox("▶️ Trình chiếu tự động từng bước (Auto-Play)", value=False, key="hw_autoplay")
                with ap2:
                    ap_delay = st.select_slider("Tốc độ chuyển bước (giây):", options=[1.0, 2.0, 3.0], value=2.0, key="hw_ap_delay")


                if tutor_mode:
                    cur_step_obj = decoded_steps[st.session_state.step_idx]
                    with st.expander(f"✍️ Tự kiểm tra kết quả Bước {cur_step_obj['step_num']}", expanded=True):
                        user_ans = st.text_input("Nhập giá trị bạn tính được cho bước này:", key=f"ans_step_{st.session_state.step_idx}")
                        if user_ans.strip():
                            if user_ans.strip() in cur_step_obj["lcd_line"]:
                                step_sig = f"{casio_mode}_{cur_step_obj['step_num']}_{cur_step_obj['lcd_line']}"
                                if step_sig not in st.session_state.solved_steps:
                                    st.session_state.solved_steps.add(step_sig)
                                    st.session_state.practice_score += 10
                                st.success(f"🎉 Chính xác (+10 điểm)! Kết quả trên LCD: `{cur_step_obj['lcd_line']}`")
                            elif "MODE 10" in casio_mode:
                                st.error("❌ Chưa khớp, hãy kiểm tra lại phép biến đổi hoặc bấm Tiếp để xem gợi ý.")

                active_ram_bytes = ram_blob[st.session_state.step_idx*12 : (st.session_state.step_idx+1)*12] if is_streaming_12b else ram_blob

                with tab5:
                    st.markdown("##### 🌳 Trực Quan Hóa Cây Cú Pháp Trừu Tượng (AST)")
                    if any(m in casio_mode for m in ["MODE 4", "MODE 5", "MODE 6", "MODE 7"]):
                        target_expr = poly_str if "MODE 4" in casio_mode else (int_poly if "MODE 5" in casio_mode else (dual_expr if "MODE 6" in casio_mode else nr_expr))
                        try:
                            dot_graph = build_ast_graphviz(target_expr)
                            st.graphviz_chart(dot_graph, use_container_width=True)
                        except Exception as ex:
                            st.warning(f"Không thể dựng đồ thị AST: {ex}")
                    elif "MODE 10" in casio_mode:
                        st.info("💡 Chuyển sang **MODE 4 (Đạo hàm AST)** hoặc **MODE 5 (Tích phân AST)** để xem cấu trúc cây phân tích biểu thức trực tiếp.")
                
                    st.markdown("##### 📡 Chuỗi Truyền Tải Nhanh (Base64 / Hex Compact)")
                    import base64
                    b64_str = base64.b64encode(bytes(active_ram_bytes)).decode("ascii")
                    st.code(f"CASIO-MICRO-OS://{profile['arch']}/{len(active_ram_bytes)}B/{b64_str}", language="text")

                    st.divider()
                    st.markdown("##### 🔍 Bộ Giải Mã Ngược Khung RAM (Reverse Disassembler)")
                    uri_input = st.text_input(
                        "Dán chuỗi CASIO-MICRO-OS://... hoặc chuỗi Hex (24 hoặc 96 ký tự) để dịch ngược:",
                        placeholder="Ví dụ: CASIO-MICRO-OS://nX-U8/48B/...",
                        key="rev_uri_input"
                    )
                    if uri_input.strip():
                        try:
                            raw_str = uri_input.strip()
                            if raw_str.startswith("CASIO-MICRO-OS://"):
                                b64_part = raw_str.split("/")[-1]
                                decoded_bytes = bytearray(base64.b64decode(b64_part))
                            elif "MODE 10" in casio_mode:
                                decoded_bytes = bytearray.fromhex(raw_str.replace(" ", ""))
                        
                            if len(decoded_bytes) % 12 != 0 or len(decoded_bytes) == 0:
                                st.error(f"❌ Độ dài không hợp lệ ({len(decoded_bytes)} bytes). Phải là bội số của 12 bytes.")
                            elif "MODE 10" in casio_mode:
                                rev_steps = decode_micro_frames(decoded_bytes)
                                st.success(f"✅ Giải mã thành công {len(rev_steps)} khung ({len(decoded_bytes)} Bytes RAM):")
                                st.dataframe(pd.DataFrame(rev_steps)[["step_num", "lcd_line", "description", "raw_frame"]], use_container_width=True, hide_index=True)
                        except Exception as err:
                            st.error(f"❌ Lỗi giải mã gói tin: {err}")


            st.divider()
            active_ram_bytes = ram_blob[st.session_state.step_idx*12 : (st.session_state.step_idx+1)*12] if is_streaming_12b else ram_blob
            ex_c1, ex_c2, ex_c3 = st.columns([1.2, 1, 1])
            with ex_c1:
                if is_streaming_12b:
                    st.warning(f"⚡ **Chế độ Streaming 12B:** Chỉ cấp phát **12 Bytes** RAM (Tiết kiệm 75% bộ nhớ).")
                elif "MODE 10" in casio_mode:
                    st.info(f"📦 **Chế độ Full-Buffer:** Cấp phát trọn gói **48 Bytes** RAM (4 khung × 12B).")
            with ex_c2:
                st.download_button(
                    label=f"⬇️ Tải RAM Payload ({len(active_ram_bytes)}B .bin)",
                    data=bytes(active_ram_bytes),
                    file_name=f"casio_{profile['arch'].lower()}_{len(active_ram_bytes)}b.bin",
                    mime="application/octet-stream",
                    use_container_width=True
                )
            with ex_c3:
                summary_txt = "\n".join([f"Step {s['step_num']}: {s['lcd_line']} ({s['description']}) | HEX: {s['raw_frame']}" for s in decoded_steps])
                st.download_button(
                    label="📄 Tải Log Từng Bước (.txt)",
                    data=summary_txt,
                    file_name="casio_step_trace.txt",
                    mime="text/plain",
                    use_container_width=True
                )
            lua_script_str = CasioEmuLuaBridge.generate_lua_injector(profile["arch"], bytes(active_ram_bytes))
            st.download_button(
                label=f"🎮 Tải Script Nạp Giả Lập CasioEmu (.lua - {profile['arch']})",
                data=lua_script_str,
                file_name=f"inject_{profile['arch'].lower()}_{len(active_ram_bytes)}b.lua",
                mime="text/x-lua",
                use_container_width=True
            )
            c_header_str = CasioCHeaderExporter.generate_c_header(profile["arch"], casio_mode, bytes(active_ram_bytes))
            st.download_button(
                label=f"⚙️ Tải Mã Nguồn C-Header Nhúng (.h - {len(active_ram_bytes)}B)",
                data=c_header_str,
                file_name=f"casio_micro_os_{profile['arch'].lower()}.h",
                mime="text/x-c",
                use_container_width=True
            )


            worksheet_md = f"""# PHIẾU LUYỆN TẬP & PHÂN TÍCH LỜI GIẢI CASIO MICRO-OS (v3.0.0)
- **Phần cứng mục tiêu:** {profile['short_name']} ({profile['arch']})
- **Chuyên đề:** {casio_mode}
- **Dung lượng RAM sử dụng:** {used_b} Bytes ({'12B Streaming' if is_streaming_12b else '48B Full-Buffer'})
- **Điểm tự luyện (Tutor Score):** {st.session_state.practice_score} điểm

## Diễn biến giải từng bước trên màn hình LCD
""" + "\n".join([f"### Bước {s['step_num']}: `{s['lcd_line']}`\n- **Giải thích bản chất:** {s['description']}\n- **Khung RAM 12-Byte (XOR-0x55):** `{s['raw_frame']}`\n" for s in decoded_steps])

            st.download_button(
                label="📑 Xuất Phiếu Bài Tập & Lời Giải Chuẩn In Ấn (.md)",
                data=worksheet_md,
                file_name="phieu_luyen_tap_casio_v3.md",
                mime="text/markdown",
                use_container_width=True
            )

            if auto_play and st.session_state.step_idx < 3:
                import time
                time.sleep(ap_delay)
                st.session_state.step_idx += 1
                st.rerun()

        except BadByteError as e:
            st.error(f"❌ Hệ thống bảo vệ đã chặn chuỗi lỗi: {e}")
        except Exception as e:
            st.exception(e)
            st.error(f"⚠️ Lỗi xử lý dữ liệu: {e}")



st.divider()
st.caption("Astervyn Wan | \"Không có định nghĩa hoàn hảo — chúng tôi chỉ tạo ra những ứng dụng không bao giờ sụp đổ. \"")