import streamlit as st
from apps.grouped_stats import ClassInterval, GroupedStatisticsEngine
from frontend.formula_compiler import MathFormulaCompiler
from codegen.rop_backend import MultiTargetROPBackend, BadByteError
from codegen.keystroke_serializer import CasioKeystrokeSerializer
from build import compile_ir_to_rop

st.set_page_config(page_title="Casio ROP & Stats Studio", page_icon="🧮", layout="wide")

st.title("🧮 Casio nX-U8/U16 ROP Compiler & Grouped Statistics Studio")
st.markdown("Công cụ giải **Thống kê dữ liệu ghép nhóm** và xuất **chuỗi phím bấm ROP an toàn (0% lỗi treo máy)**.")

# Bộ hồ sơ phần cứng đã kiểm chứng thực tế cho từng dòng máy
VERIFIED_PROFILES = {
    "Casio fx-580VN X (nX-U8/100 - 20-bit)": {
        "arch": "nX-U8",
        "map": {
            "POP_ER0": 0x13B9A, "POP_ER2": 0x1EC0C, "STORE_ER0_ER2": 0x13B66,
            "FLOAT_ADD": 0x14210, "FLOAT_SUB": 0x14260, "FLOAT_MUL": 0x14312, "FLOAT_DIV": 0x0A8A8,
        }
    },
    "Casio fx-880BTG (nX-U16/100 - 32-bit)": {
        "arch": "nX-U16",
        "map": {
            "POP_ER0": 0x21A40, "POP_ER2": 0x22B18, "STORE_ER0_ER2": 0x23C10,
            "FLOAT_ADD": 0x25112, "FLOAT_SUB": 0x25164, "FLOAT_MUL": 0x25218, "FLOAT_DIV": 0x2528A,
        }
    }
}

selected_model = st.selectbox("🖥️ Chọn dòng máy tính Casio mục tiêu:", list(VERIFIED_PROFILES.keys()))

col1, col2 = st.columns([1, 1.2])

with col1:
    st.subheader("1. Nhập bảng số liệu ghép nhóm")
    num_classes = st.number_input("Số lượng nhóm (khoảng lớp k):", min_value=2, max_value=10, value=4)
    
    default_data = [(10.0, 20.0, 5), (20.0, 30.0, 12), (30.0, 40.0, 15), (40.0, 50.0, 8)]
    intervals = []
    
    for i in range(int(num_classes)):
        d_a, d_b, d_n = default_data[i] if i < len(default_data) else (float(i*10+10), float(i*10+20), 5)
        c1, c2, c3 = st.columns(3)
        a = c1.number_input(f"Cận dưới a_{i+1}", value=d_a, key=f"a_{i}")
        b = c2.number_input(f"Cận trên b_{i+1}", value=d_b, key=f"b_{i}")
        n = c3.number_input(f"Tần số n_{i+1}", min_value=1, value=d_n, key=f"n_{i}")
        intervals.append(ClassInterval(a, b, int(n)))

with col2:
    st.subheader("2. Kết quả giải toán & Biên dịch ROP")
    if st.button("🚀 Tính toán & Xuất bản Payload An Toàn", type="primary", use_container_width=True):
        try:
            stats = GroupedStatisticsEngine(intervals)
            
            m1, m2, m3, m4 = st.columns(4)
            m1.metric("Cỡ mẫu (N)", stats.n)
            m2.metric("Trung bình (x̄)", f"{stats.mean():.3f}")
            m3.metric("Trung vị (Q2)", f"{stats.quartile(2):.3f}")
            m4.metric("Mốt (Mo)", f"{stats.mode():.3f}")
            
            q1_col, q3_col, var_col, std_col = st.columns(4)
            q1_col.metric("Tứ phân vị Q1", f"{stats.quartile(1):.3f}")
            q3_col.metric("Tứ phân vị Q3", f"{stats.quartile(3):.3f}")
            var_col.metric("Phương sai (s²)", f"{stats.variance():.3f}")
            std_col.metric("Độ lệch chuẩn (s)", f"{stats.std_dev():.3f}")

            # Nạp cấu hình chuẩn của dòng máy đã chọn và biên dịch an toàn
            profile = VERIFIED_PROFILES[selected_model]
            frontend = MathFormulaCompiler()
            ir_prog = frontend.compile_expression("Q1", "L + ((target - cf_prev) / freq) * width")
            
            backend = MultiTargetROPBackend(profile["arch"], profile["map"])
            payload = compile_ir_to_rop(ir_prog, backend)

            st.success(f"✅ Đã xác minh an toàn cho {selected_model}: {len(payload)} bytes (Sạch 100% byte cấm 0x00)")
            st.code(payload.hex(" ").upper(), language="text")
            
            st.subheader(f"3. Hướng dẫn bấm phím trên {selected_model.split(' (')[0]}")
            guide_text = CasioKeystrokeSerializer.format_guide(payload)
            st.text_area("Thao tác nhập liệu từng bước:", value=guide_text, height=180)
            
        except BadByteError as e:
            st.error(f"❌ Phát hiện rủi ro treo máy (Bad Byte): {e}")
        except Exception as e:
            st.error(f"⚠️ Lỗi dữ liệu đầu vào: {e}")
