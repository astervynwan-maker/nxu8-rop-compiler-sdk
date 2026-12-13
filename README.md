# nX-U8 / nX-U16 ROP Compiler & Firmware Extension SDK

🌐 **Live Web Sandbox:** `https://streamlit.app`

A multi-target compiler toolchain, binary firmware patcher, and interactive web sandbox designed for closed-source embedded systems based on **OKI/LAPIS nX-U8/100** and **nX-U16/100** microcontrollers (**Casio fx-580VN X** and **fx-880BTG**).

## System Architecture

The SDK implements a decoupled 4-tier compiler pipeline inspired by LLVM, combining **AST Formula Compilation**, **Dynamic Signature Scanning**, **Self-Healing Firmware Patching**, and an **Interactive Web Sandbox**:

```text
[ High-Level Math Formula ] ──► [ AST Frontend ] ──► [ Hardware-Agnostic IR ]
                                                                │
[ Target Firmware (.bin) ]  ──► [ Dynamic Scanner ] ────────────┤
                                                                ▼
                                           [ Multi-Target ROP & Patch Backend ]
                                              ├──► 20-bit/32-bit ROP Payload (0x00-Free)
                                              ├──► Physical Keystroke Serializer
                                              └──► Trampoline ROM Patcher + Auto-Checksum
```

## Core Modules

1. **AST Formula Compiler (`frontend/formula_compiler.py`)**: Parses mathematical expressions into Abstract Syntax Trees and lowers them into hardware-agnostic IR instructions.
2. **Dynamic Signature Scanner (`core/signature_scanner.py`)**: Scans firmware binaries using wildcard byte-pattern matching (`??`) to locate ROP gadgets and internal floating-point routines across firmware versions.
3. **Grouped Statistics Engine (`apps/grouped_stats.py`)**: Computes mean, mode, median, quartiles (Q₁, Q₂, Q₃), variance, and standard deviation in O(k) time complexity.
4. **Multi-Target ROP & Firmware Patcher (`codegen/`)**:
   - `rop_backend.py`: Packs 20-bit/32-bit segmented pointers (`Segment:Offset`) with strict `0x00` null-byte validation.
   - `keystroke_serializer.py`: Translates binary payloads into step-by-step physical ClassWiz keystrokes.
   - `rom_patcher.py`: Injects trampoline routines into ROM code caves and recalculates 16-bit integrity checksums.
5. **Interactive Web Sandbox (`web_app.py`)**: A web-based simulation environment featuring an LCD display emulator, CPU execution trace, and closed-loop firmware verification.

## Quick Start

```bash
git clone https://github.com
cd nxu8-rop-compiler-sdk
python build.py
python cli_app.py
```

## Project Milestones

- [x] **Phase 1:** 3-tier compiler architecture & Dynamic Binary Signature Scanner.
- [x] **Phase 2:** 16-opcode Intermediate Representation (IR) & AST Formula Frontend.
- [x] **Phase 3:** O(k) Grouped Statistics engine & 20-bit/32-bit Null-Byte-Free ROP Backend.
- [x] **Phase 4:** Trampoline Firmware Patcher with Checksum Self-Healing & Live Web Sandbox (`casio-rop-studio.streamlit.app`).


## 🧩 Kiến Trúc Multi-Mode Micro-OS (48 Bytes RAM)

Phiên bản nâng cấp tích hợp **Động cơ giải toán từng bước siêu nén (`CasioStepMicroEngine`)**, cho phép chạy đa dạng các chuyên đề toán phổ thông trên cùng một vùng đệm cố định **48 Bytes RAM** của máy tính Casio fx-580VN X (nX-U8) và fx-880BTG (nX-U16):

* **Cấu trúc khung dữ liệu 12-Byte (Micro-Frame):** `[2B Token ID] + [8B Float mã hóa XOR-0x55 chống Bad-Byte] + [2B Control Flag]`
* **Các chế độ tích hợp sẵn (`Phím [MODE]`):**
  * **MODE 1:** Thống kê ghép nhóm — Nội suy tứ phân vị ($Q_1, Q_2, Q_3$) từng bước.
  * **MODE 2:** Giải phương trình bậc hai ($ax^2 + bx + c = 0$) — Phân tích $\Delta, \sqrt{\Delta}, x_1, x_2$ (hỗ trợ cả nghiệm kép và nghiệm phức).
  * **MODE 3:** Giải hệ phương trình bậc nhất 2 ẩn — Tính định thức Cramer ($D, D_x, x, y$) từng bước.
  * **MODE 5:** Tích phân xác định từng bước bằng **AST** — Tìm nguyên hàm $F(x)$, tính $F(a), F(b)$ và áp dụng công thức Newton-Leibniz $I = F(b) - F(a)$ trên 48 Bytes RAM.
  * **MODE 4:** Đạo hàm đa thức từng bước bằng **Cây cú pháp trừu tượng (AST)** — Hiển thị quy tắc hạ bậc, rút gọn biểu thức và tính $f'(x_0)$ trên 48 Bytes RAM.

### ⚡ Chế Độ Siêu Nén 12 Bytes Streaming & Xuất Payload Nhị Phân
* **12 Bytes Streaming (1-Frame Sliding Window):** Giảm mức tiêu thụ RAM xuống chỉ còn **12 Bytes duy nhất** bằng cơ chế ghi đè trực tiếp khung dữ liệu khi người dùng nhấn phím `[=]` chuyển bước.
* **Firmware Binary Export:** Hỗ trợ xuất trực tiếp vùng nhớ đệm đã mã hóa `XOR-0x55` ra tệp nhị phân `.bin` để nạp kiểm thử trên trình giả lập **CasioEmu** hoặc phần cứng thực tế.

### 🛠️ Công Cụ Kiểm Chứng & Triển Khai Nhanh (v2.4.0)
* **Live Graphviz AST Visualizer:** Trực quan hóa cấu trúc cây cú pháp đa thức ngay trên giao diện Web cho các chuyên đề Đạo hàm và Tích phân.
* **CasioEmu Lua Bridge:** Xuất trực tiếp kịch bản `.lua` tự động nạp byte vào vùng nhớ RAM của trình giả lập **CasioEmu** (`0xD100` cho fx-580VN X và `0xE200` cho fx-880BTG).
* **Compact URI & Reverse Disassembler:** Mã hóa và dịch ngược gói tin `CASIO-MICRO-OS://` kiểm tra tính toàn vẹn 12-byte micro-frames.

```bash
# Cài đặt và khởi chạy nhanh
pip install -r requirements.txt
streamlit run web_app.py
```

### 🎛️ Bàn Phím Phần Cứng Ảo & Giám Sát Tài Nguyên CPU/RAM (v2.7.0)
* **Virtual Casio Keypad:** Tích hợp tổ hợp phím `[▲]`, `[▼]`, `[AC]`, `[OPTN]`, `[=]` ngay dưới màn hình LCD để thao tác trực tiếp như trên máy tính cầm tay thật.
* **Hardware Telemetry Profiler:** Đo lường chính xác tỷ lệ chiếm dụng trên tổng **4KB RAM** vật lý (`0.29%` ở chế độ 12B Streaming và `1.17%` ở chế độ 48B Full-Buffer) cùng chu kỳ xung nhịp CPU nX-U8 / nX-U16.

### 🎓 Trợ Lý Sinh Đề Ngẫu Nhiên & Chấm Điểm Tự Động (v2.9.0)
* **Smart Problem Generator:** Tự động khởi tạo đề luyện tập có nghiệm chuẩn xác cho tất cả các chuyên đề (Đại số, Giải tích AST, Số Kép, Phương pháp số) và biên dịch thẳng vào vùng đệm 48B/12B RAM.
* **Interactive Tutor Scoreboard:** Theo dõi điểm số tự luyện của học sinh theo từng bước giải trên màn hình giả lập Casio.

---

## 🏆 Phiên Bản Hoàn Thiện v3.0.0 (Classroom Presentation & Worksheet Suite)
* **Auto-Play Classroom Mode:** Tự động trình chiếu từng bước biến đổi trên màn hình LCD Casio theo nhịp thời gian tùy chỉnh (`1s - 3s`), tối ưu cho giảng dạy trên lớp.
* **Printable Worksheet Exporter:** Xuất trọn bộ đề bài, phân tích từng bước sư phạm, mã Hex 12-byte và bảng điểm tự luyện ra tệp Markdown (`.md`) sẵn sàng in ấn.

---

## 🌐 Triển Khai Trực Tuyến (Streamlit Community Cloud - v3.1.0)
Kho lưu trữ đã được cấu hình sẵn `packages.txt` (Graphviz engine) và `.streamlit/config.toml` để xuất bản thành ứng dụng web công khai miễn phí:
1. Truy cập **[share.streamlit.io](https://streamlit.io)** và đăng nhập bằng tài khoản GitHub **`astervynwan-maker`**.
2. Chọn repository **`nxu8-rop-compiler-sdk`**, nhánh **`main`**, tệp chính **`web_app.py`**.
3. Nhấn **Deploy!** để nhận đường dẫn web chia sẻ trực tiếp cho học sinh và giáo viên.
