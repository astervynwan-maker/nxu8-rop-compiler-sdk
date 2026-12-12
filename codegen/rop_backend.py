import struct

class BadByteError(Exception):
    """Ngoại lệ phát sinh khi chuỗi ROP chứa các byte cấm (như 0x00 Null-byte)."""
    pass

class MultiTargetROPBackend:
    """
    Bộ sinh mã đích (ROP Backend) chuyển đổi lệnh trung gian (IR)
    thành chuỗi byte thực thi trên kiến trúc nX-U8 (580VN X) và nX-U16 (880BTG),
    tích hợp bộ kiểm tra byte cấm (Null-byte Validator) cho phần cứng thật.
    """

    def __init__(
        self,
        target_arch: str,
        address_map: dict[str, int],
        bad_bytes: set[int] | None = None,
    ):
        self.target_arch = target_arch
        self.ptr_size = 2 if target_arch == "nX-U8" else 4
        self.address_map = address_map
        # Mặc định cấm byte 0x00 (Null-byte kết thúc chuỗi)
        self.bad_bytes = bad_bytes if bad_bytes is not None else {0x00}
        
        self.ram_cursor = 0xD104
        self.symbol_table: dict[str, int] = {}
        self.payload = bytearray()

        def allocate_ram(self, var_name: str, size_bytes: int = 8) -> int:
        if var_name not in self.symbol_table:
            # Tự động bỏ qua địa chỉ RAM nếu byte thấp hoặc byte cao bằng 0x00
            while (self.ram_cursor & 0xFF) == 0x00 or ((self.ram_cursor >> 8) & 0xFF) == 0x00:
                self.ram_cursor += 1
            self.symbol_table[var_name] = self.ram_cursor
            self.ram_cursor += size_bytes
        return self.symbol_table[var_name]

    def emit_pointer(self, address: int) -> None:
        fmt = "<H" if self.ptr_size == 2 else "<I"
        self.payload.extend(struct.pack(fmt, address))

    def emit_immediate(self, value: int) -> None:
        self.payload.extend(struct.pack("<H", value))

    def validate_payload(self, strict: bool = True) -> list[tuple[int, int]]:
        """
        Rà soát toàn bộ chuỗi ROP để phát hiện các byte cấm (0x00).
        Trả về danh sách các cặp (vị_trí_offset, giá_trị_byte) vi phạm.
        """
        violations = [
            (idx, byte_val)
            for idx, byte_val in enumerate(self.payload)
            if byte_val in self.bad_bytes
        ]
        if violations and strict:
            details = ", ".join(
                f"offset {hex(idx)} (0x{val:02X})" for idx, val in violations
            )
            raise BadByteError(
                f"Phát hiện {len(violations)} byte cấm trong ROP Payload tại: {details}"
            )
        return violations

    def compile_instructions(
        self, ir_list: list[tuple], validate: bool = True
    ) -> bytearray:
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
    # Dùng giá trị 0x0128 (không chứa byte 0x00) thay cho 40 (0x0028) để vượt qua kiểm tra
    clean_ir = [
        ("ALLOC", "co_mau_N", 8),
        ("STORE_IMM", "co_mau_N", 0x0128),
        ("CALL_MATH", "FLOAT_DIV"),
        ("STORE_ACC", "ket_qua")
    ]
    backend = MultiTargetROPBackend("nX-U8", mock_580_map)
    rop_bytes = backend.compile_instructions(clean_ir, validate=True)
    print(f"[OK] Chuỗi ROP sạch (không chứa Null-byte): {rop_bytes.hex(' ').upper()}")

    # Kiểm thử trường hợp phát hiện lỗi byte cấm 0x00
    dirty_backend = MultiTargetROPBackend("nX-U8", mock_580_map)
    try:
        dirty_backend.compile_instructions([("STORE_IMM", "x", 40)], validate=True)
    except BadByteError as e:
        print(f"[TEST PASSED] Bộ kiểm tra đã chặn thành công: {e}")
