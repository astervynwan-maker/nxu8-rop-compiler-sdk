import streamlit as st
import pandas as pd
from apps.grouped_stats import ClassInterval, GroupedStatisticsEngine
from frontend.formula_compiler import MathFormulaCompiler
from codegen.rop_backend import MultiTargetROPBackend, BadByteError
from codegen.keystroke_serializer import CasioKeystrokeSerializer
from build import compile_ir_to_rop

st.set_page_config(
    page_title="Casio ROP & Stats Studio",
    page_icon="🧮",
    layout="wide"
)

# Hồ sơ cấu hình phần cứng đã kiểm duyệt an toàn (Không chứa byte cấm 0x00)
VERIFIED_PROFILES = {
    "Casio fx-580VN X (Kiến trúc nX-U8/100 - 20-bit)": {
        "arch": "nX-U8",
        "short_name": "fx-580VN X",
        "map": {
            "POP_ER0": 0x13B9A,
            "POP_ER2": 0x1EC0C,
            "STORE_ER0_ER2": 0x13B66,
            "FLOAT_ADD": 0x14210,
            "FLOAT_SUB": 0x14260,
            "FLOAT_MUL": 0x14312,
            "FLOAT_DIV": 0x0A8A8,
        }
    },
    "Casio fx-880BTG (Kiến trúc nX-U16/100 - 32-bit)": {
        "arch": "nX-U16",
        "short_name": "fx-880BTG",
        "map": {
            "POP_ER0": 0x21A40,
            "POP_ER2": 0x22B18,
            "STORE_ER0_ER2": 0x23C10,
            "FLOAT_ADD": 0x25112,
            "FLOAT_SUB": 0x25164,
            "FLOAT_MUL": 0x25218,
            "FLOAT_DIV": 0x2528A,
        }
    }
}

st.title("🧮 Casio ROP Compiler & Grouped Statistics Studio")
st.markdown("Nền tảng giải **Thống kê dữ liệu ghép nhóm** và tự động biên dịch **chuỗi phím bấm ROP an toàn** cho máy tính cầm tay Casio.")
st.divider()

# Thanh cấu hình thiết bị mục tiêu
selected_model = st.selectbox(
    "🖥️ Chọn dòng máy tính Casio cần xuất bản Payload:",
    list(VERIFIED_PROFILES.keys())
)

col_input, col_output = st.columns([1, 1.3], gap="large")

with col_input:
    st.subheader("1. Nhập bảng phân bố tần số ghép nhóm")
    num_classes = st.number_input("Số lượng nhóm (khoảng lớp k):", min_value=2, max_value=12, value=4)
    
    default_data = [
        (10.0, 20.0, 5),
        (20.0, 30.0, 12),
        (30.0, 40.0, 15),
        (40.0, 50.0, 8)
    ]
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

with col_output:
    st.subheader("2. Kết quả phân tích & Trình biên dịch ROP")
    
    if st.button("🚀 Tính toán & Xuất bản Payload Hoàn Chỉnh", type="primary", use_container_width=True, disabled=not input_valid):
        try:
            # 1. Tính toán các tham số thống kê
            stats = GroupedStatisticsEngine(intervals)
            
            m1, m2, m3, m4 = st.columns(4)
            m1.metric("Cỡ mẫu (N)", stats.n)
            m2.metric("Trung bình (x̄)", f"{stats.mean():.4f}")
            m3.metric("Trung vị (Me)", f"{stats.quartile(2):.4f}")
            m4.metric("Mốt (Mo)", f"{stats.mode():.4f}")
            
            q1_c, q3_c, var_c, std_c = st.columns(4)
            q1_c.metric("Tứ phân vị Q1", f"{stats.quartile(1):.4f}")
            q3_c.metric("Tứ phân vị Q3", f"{stats.quartile(3):.4f}")
            var_c.metric("Phương sai (s²)", f"{stats.variance():.4f}")
            std_c.metric("Độ lệch chuẩn (s)", f"{stats.std_dev():.4f}")

            # 2. Vẽ biểu đồ phân phối tần số trực quan
            chart_df = pd.DataFrame({
                "Khoảng lớp": [f"[{iv.lower:g}; {iv.upper:g})" for iv in intervals],
                "Tần số (n_i)": [iv.freq for iv in intervals]
            }).set_index("Khoảng lớp")
            st.bar_chart(chart_df, height=200)

            # 3. Biên dịch mã nguồn sang chuỗi ROP 20-bit/32-bit an toàn
            profile = VERIFIED_PROFILES[selected_model]
            frontend = MathFormulaCompiler()
            ir_prog = frontend.compile_expression("Q1", "L + ((target - cf_prev) / freq) * width")
            
            backend = MultiTargetROPBackend(profile["arch"], profile["map"])
            payload = compile_ir_to_rop(ir_prog, backend)
            guide_text = CasioKeystrokeSerializer.format_guide(payload)

            st.success(f"✅ Đã biên dịch thành công cho **{profile['short_name']}**: {len(payload)} bytes (Sạch 100% byte cấm 0x00)")
            
            with st.expander("🔍 Xem mã máy nhị phân ROP (Hex Payload)"):
                st.code(payload.hex(" ").upper(), language="text")
            
            st.subheader(f"3. Hướng dẫn bấm phím trên {profile['short_name']}")
            st.text_area("Thao tác nhập liệu từng bước:", value=guide_text, height=180)
            
            # 4. Tạo tệp báo cáo tải về cho người dùng
            report_content = (
                f"=== BÁO CÁO GIẢI THỐNG KÊ GHÉP NHÓM & PAYLOAD {profile['short_name'].upper()} ===\n"
                f"Cỡ mẫu N = {stats.n} | Trung bình = {stats.mean():.4f} | Mốt = {stats.mode():.4f}\n"
                f"Q1 = {stats.quartile(1):.4f} | Q2 (Trung vị) = {stats.quartile(2):.4f} | Q3 = {stats.quartile(3):.4f}\n"
                f"Phương sai = {stats.variance():.4f} | Độ lệch chuẩn = {stats.std_dev():.4f}\n\n"
                f"--- CHUỖI PHÍM BẤM NẠP PAYLOAD ROP ({len(payload)} BYTES) ---\n"
                f"{guide_text}\n"
            )
            st.download_button(
                label=f"📥 Tải về Hướng dẫn bấm phím ({profile['short_name']}.txt)",
                data=report_content,
                file_name=f"casio_{profile['arch'].lower()}_stats_guide.txt",
                mime="text/plain",
                use_container_width=True
            )

        except BadByteError as e:
            st.error(f"❌ Hệ thống bảo vệ đã chặn chuỗi lỗi: {e}")
        except Exception as e:
            st.error(f"⚠️ Lỗi xử lý dữ liệu: {e}")

st.divider()
st.caption("Phát triển dựa trên kiến trúc trình biên dịch đa mục tiêu nX-U8/U16 SDK | Mã nguồn mở giấy phép MIT.")
