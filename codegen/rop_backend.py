import struct

class BadByteError(ValueError):
    """Ngoại lệ báo lỗi khi chuỗi ROP chứa byte cấm (như 0x00 Null-byte)."""
    pass

class MultiTargetROPBackend:
    """
    Bộ sinh mã đích (ROP Backend) chuyển đổi lệnh trung gian (IR)
    thành chuỗi byte thực thi trên kiến trúc nX-U8 (580VN X) và nX-U16 (880BTG).
    """

    def __init__(self, target_arch: str, address_map: dict[str, int]):
        self.target_arch = target_arch
        self.ptr_size = 2 if target_arch == "nX-U8" else 4
        self.address_map = address_map

        self.ram_cursor = 0xD104
        self.symbol_table: dict[str, int] = {}
        self.payload = bytearray()

    def allocate_ram(self, var_name: str, size_bytes: int = 8) -> int:
        if var_name not in self.symbol_table:
            while (self.ram_cursor & 0xFF) == 0x00 or ((self.ram_cursor >> 8) & 0xFF) == 0x00:
                self.ram_cursor += 1
            self.symbol_table[var_name] = self.ram_cursor
            self.ram_cursor += size_bytes
        return self.symbol_table[var_name]

    def emit_pointer(self, address: int) -> None:
        """Đóng gói địa chỉ vật lý thật của Casio (hỗ trợ cả 16-bit và phân đoạn 20-bit)."""
        if address <= 0xFFFF and self.ptr_size == 2:
            self.payload.extend(struct.pack("<H", address))
        else:
            offset = address & 0xFFFF
            segment = (address >> 16) & 0xFF
            self.payload.extend(struct.pack("<HBB", offset, segment, 0x01))


    def emit_immediate(self, value: int) -> None:
        self.payload.extend(struct.pack("<H", value))

    def validate_payload(self, strict: bool = True) -> list[tuple[int, int]]:
        """Kiểm tra và phát hiện byte cấm 0x00 trong chuỗi payload."""
        bad_bytes = [(idx, b) for idx, b in enumerate(self.payload) if b == 0x00]
        if bad_bytes and strict:
            idx, b = bad_bytes[0]
            raise BadByteError(f"Phát hiện {len(bad_bytes)} byte cấm trong ROP Payload tại: offset {hex(idx)} ({hex(b)})")
        return bad_bytes

    def compile_instructions(self, ir_list: list[tuple], validate: bool = True) -> bytearray:
        self.payload = bytearray()
        for instr in ir_list:
            opcode = instr[0]

            if opcode == "ALLOC":
                self.allocate_ram(instr[1], instr[2])

            elif opcode == "STORE_IMM":
                var_addr = self.allocate_ram(instr[1])
                val = instr[2]
                self.emit_pointer(self.address_map["POP_ER0"])
                self.emit_immediate(val)
                self.emit_pointer(self.address_map["POP_ER2"])
                self.emit_immediate(var_addr)
                self.emit_pointer(self.address_map["STORE_ER0_ER2"])

            elif opcode == "STORE_ACC":
                var_addr = self.allocate_ram(instr[1])
                self.emit_pointer(self.address_map["POP_ER2"])
                self.emit_immediate(var_addr)
                self.emit_pointer(self.address_map["STORE_ER0_ER2"])

            elif opcode == "CALL_MATH":
                func_name = instr[1]
                self.emit_pointer(self.address_map[func_name])

        if validate:
            self.validate_payload(strict=True)
        return self.payload

if __name__ == "__main__":
    mock_580_map = {
        "POP_ER0": 0x1234,
        "POP_ER2": 0x1568,
        "STORE_ER0_ER2": 0x24A2,
        "FLOAT_DIV": 0x4350
    }
    clean_ir = [
        ("ALLOC", "co_mau_N", 8),
        ("STORE_IMM", "co_mau_N", 0x0128),
        ("CALL_MATH", "FLOAT_DIV"),
        ("STORE_ACC", "ket_qua")
    ]
    backend = MultiTargetROPBackend("nX-U8", mock_580_map)
    rop_bytes = backend.compile_instructions(clean_ir, validate=True)
    print(f"Chuỗi ROP sạch byte cấm ({len(rop_bytes)} bytes): {rop_bytes.hex(' ').upper()}")
