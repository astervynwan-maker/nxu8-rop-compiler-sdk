import struct

class MultiTargetROPBackend:
    """
    Bộ sinh mã đích (ROP Backend) chuyển đổi lệnh trung gian (IR)
    thành chuỗi byte thực thi trên kiến trúc nX-U8 (580VN X) và nX-U16 (880BTG).
    """

    def __init__(self, target_arch: str, address_map: dict[str, int]):
        # Xác định kích thước con trỏ địa chỉ: 2 byte cho 580VN X (16-bit), 4 byte cho 880BTG (24/32-bit)
        self.target_arch = target_arch
        self.ptr_size = 2 if target_arch == "nX-U8" else 4
        self.address_map = address_map
        
        # Khởi tạo vùng nhớ RAM trống (bắt đầu từ 0xD100) để cấp phát biến động
        self.ram_cursor = 0xD100
        self.symbol_table: dict[str, int] = {}
        self.payload = bytearray()

    def allocate_ram(self, var_name: str, size_bytes: int = 8) -> int:
        """Cấp phát địa chỉ RAM tự động cho biến và lưu vào bảng ký hiệu (Symbol Table)."""
        if var_name not in self.symbol_table:
            self.symbol_table[var_name] = self.ram_cursor
            self.ram_cursor += size_bytes
        return self.symbol_table[var_name]

    def emit_pointer(self, address: int) -> None:
        """Đóng gói địa chỉ gadget/hàm thành chuỗi byte chuẩn Little-Endian của chip OKI."""
        fmt = "<H" if self.ptr_size == 2 else "<I"
        self.payload.extend(struct.pack(fmt, address))

    def emit_immediate(self, value: int) -> None:
        """Đẩy hằng số trực tiếp (Immediate Value) vào ngăn xếp (Stack)."""
        self.payload.extend(struct.pack("<H", value))

    def compile_instructions(self, ir_list: list[tuple]) -> bytearray:
        """Dịch danh sách lệnh IR sang chuỗi payload ROP hoàn chỉnh."""
        for instr in ir_list:
            opcode = instr[0]

            if opcode == "ALLOC":
                # Cấp phát vùng nhớ cho biến: ('ALLOC', 'ten_bien', so_byte)
                self.allocate_ram(instr[1], instr[2])

            elif opcode == "STORE_IMM":
                # Ghi giá trị hằng vào biến: ('STORE_IMM', 'ten_bien', gia_tri)
                var_addr = self.allocate_ram(instr[1])
                val = instr[2]
                # Chuỗi gadget: Nạp giá trị vào thanh ghi ER0 -> Nạp địa chỉ vào ER2 -> Ghi [ER2] = ER0
                self.emit_pointer(self.address_map["POP_ER0"])
                self.emit_immediate(val)
                self.emit_pointer(self.address_map["POP_ER2"])
                self.emit_immediate(var_addr)
                self.emit_pointer(self.address_map["STORE_ER0_ER2"])

            elif opcode == "CALL_MATH":
                # Gọi trực tiếp hàm tính toán dấu phẩy động 15 chữ số có sẵn trong ROM Casio
                func_name = instr[1]
                self.emit_pointer(self.address_map[func_name])

        return self.payload

if __name__ == "__main__":
    # Giả lập bảng địa chỉ sau khi quét chữ ký tự động trên ROM Casio fx-580VN X
    mock_580_map = {
        "POP_ER0": 0x1234,
        "POP_ER2": 0x1568,
        "STORE_ER0_ER2": 0x24A2,
        "FLOAT_DIV": 0x4350
    }
    sample_ir = [
        ("ALLOC", "co_mau_N", 8),
        ("STORE_IMM", "co_mau_N", 40),
        ("CALL_MATH", "FLOAT_DIV")
    ]
    backend = MultiTargetROPBackend("nX-U8", mock_580_map)
    rop_bytes = backend.compile_instructions(sample_ir)
    print(f"Kiến trúc mục tiêu: {backend.target_arch}")
    print(f"Bảng địa chỉ RAM: { {k: hex(v) for k, v in backend.symbol_table.items()} }")
    print(f"Chuỗi ROP Hex ({len(rop_bytes)} bytes): {rop_bytes.hex(' ').upper()}")
