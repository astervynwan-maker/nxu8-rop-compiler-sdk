class CasioKeystrokeSerializer:
    """
    Chuyển đổi chuỗi byte nhị phân (ROP Payload) thành danh sách tổ hợp phím bấm
    vật lý hoàn chỉnh trên bàn phím Casio fx-580VN X / fx-880BTG.
    """

    CLASSWIZ_KEYMAP = {
        0x01: "[SHIFT]+[1]", 0x02: "[SHIFT]+[2]", 0x03: "[SHIFT]+[3]",
        0x04: "[SHIFT]+[4]", 0x05: "[SHIFT]+[5]", 0x06: "[SHIFT]+[6]",
        0x07: "[SHIFT]+[7]", 0x08: "[SHIFT]+[8]", 0x09: "[SHIFT]+[9]",
        0x0A: "[OPTN]",      0x0B: "[CALC]",      0x0C: "[INTEGRAL]",
        0x10: "[0]",         0x11: "[1]",         0x12: "[2]",
        0x13: "[3]",         0x14: "[4]",         0x15: "[5]",
        0x16: "[6]",         0x17: "[7]",         0x18: "[8]",
        0x19: "[9]",         0x1A: "[.]",         0x1B: "[x10^x]",
        0x20: "[+]",         0x21: "[-]",         0x22: "[x]",
        0x23: "[/]",         0x28: "[ALPHA]+[C]", 0x2B: "[ALPHA]+[F]",
        0x30: "[sin]",       0x31: "[cos]",       0x32: "[tan]",
        0x3B: "[SHIFT]+[sin]", 0x41: "[ALPHA]+[A]", 0x42: "[ALPHA]+[B]",
        0x43: "[ALPHA]+[C]", 0x44: "[ALPHA]+[D]", 0x45: "[ALPHA]+[E]",
        0x46: "[ALPHA]+[F]", 0x4D: "[ALPHA]+[M]", 0x58: "[ALPHA]+[X]",
        0x59: "[ALPHA]+[Y]", 0x66: "[log]",       0x67: "[ln]",
        0x9A: "[SHIFT]+[OPTN]", 0xA8: "[SHIFT]+[CALC]", 0xD1: "[ALPHA]+[x]",
        0xEC: "[SHIFT]+[)]",
    }

    @classmethod
    def get_key_for_byte(cls, byte_val: int) -> str:
        if byte_val == 0x00:
            raise ValueError("Phát hiện byte cấm 0x00 (Null-byte) không thể nhập từ bàn phím.")
        if byte_val in cls.CLASSWIZ_KEYMAP:
            return cls.CLASSWIZ_KEYMAP[byte_val]
        return f"[SHIFT]+[7]+[0x{byte_val:02X}]"

    @classmethod
    def serialize(cls, payload: bytearray) -> list[str]:
        return [cls.get_key_for_byte(b) for b in payload]

    @classmethod
    def format_guide(cls, payload: bytearray, keys_per_line: int = 6) -> str:
        keys = cls.serialize(payload)
        lines = []
        for i in range(0, len(keys), keys_per_line):
            step_num = (i // keys_per_line) + 1
            chunk = " -> ".join(keys[i : i + keys_per_line])
            lines.append(f"  Bước {step_num:02d}: {chunk}")
        return "\n".join(lines)

if __name__ == "__main__":
    real_payload = bytearray.fromhex("9A 3B 01 01 28 01 0C EC 01 01 04 D1 66 3B 01 01 A8 A8")
    print("=== HƯỚNG DẪN BẤM PHÍM NẠP PAYLOAD TRÊN CASIO FX-580VN X ===")
    print(CasioKeystrokeSerializer.format_guide(real_payload))
