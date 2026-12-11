import struct

class MultiTargetROPBackend:
    """
    Bộ sinh mã đích (ROP Backend) chuyển đổi lệnh trung gian (IR)
    thành chuỗi byte thực thi trên kiến trúc nX-U8 (580VN X) và nX-U16 (880BTG).
    """

    def __init__(self, target_arch: str, address_map: dict[str, int]):
        self.target_arch = target_arch
        self.ptr_size = 2 if target_arch == "nX-U8" else 4
        self.address_map = address_map
        
        self.ram_cursor = 0xD100
        self.symbol_table: dict[str, int] = {}
        self.payload = bytearray()

    def allocate_ram(self, var_name: str, size_bytes: int = 8) -> int:
        if var_name not in self.symbol_table:
            self.symbol_table[var_name] = self.ram_cursor
            self.ram_cursor += size_bytes
        return self.symbol_table[var_name]

    def emit_pointer(self, address: int) -> None:
        fmt = "<H" if self.ptr_size == 2 else "<I"
        self.payload.extend(struct.pack(fmt, address))

    def emit_immediate(self, value: int) -> None:
        self.payload.extend(struct.pack("<H", value))

    def compile_instructions(self, ir_list: list[tuple]) -> bytearray:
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

        return self.payload

if __name__ == "__main__":
    mock_580_map = {
        "POP_ER0": 0x1234,
        "POP_ER2": 0x1568,
        "STORE_ER0_ER2": 0x24A2,
        "FLOAT_DIV": 0x4350
    }
    sample_ir = [
        ("ALLOC", "co_mau_N", 8),
        ("STORE_IMM", "co_mau_N", 40),
        ("CALL_MATH", "FLOAT_DIV"),
        ("STORE_ACC", "ket_qua")
    ]
    backend = MultiTargetROPBackend("nX-U8", mock_580_map)
    rop_bytes = backend.compile_instructions(sample_ir)
    print(f"Chuỗi ROP Hex ({len(rop_bytes)} bytes): {rop_bytes.hex(' ').upper()}")
