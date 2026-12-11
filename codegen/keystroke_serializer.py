class CasioKeystrokeSerializer:
    """
    Chuyển đổi chuỗi byte nhị phân (ROP Payload) thành danh sách tổ hợp phím bấm
    tương ứng với bảng mã ký tự (Character Map) của Casio fx-580VN X / fx-880BTG.
    """

    # Bảng ánh xạ mẫu từ mã byte sang phím bấm trên bàn phím vật lý Casio
    BYTE_TO_KEY = {
        0x00: "[0]",
        0x12: "[sin]",
        0x34: "[cos]",
        0x15: "[tan]",
        0x68: "[log]",
        0x24: "[ln]",
        0xA2: "[ALPHA]+[A]",
        0xD1: "[ALPHA]+[B]",
        0x28: "[ALPHA]+[C]",
        0x43: "[SHIFT]+[7]",
        0x50: "[SHIFT]+[8]",
    }

    @classmethod
    def serialize(cls, payload: bytearray) -> list[str]:
        """Dịch từng byte trong chuỗi ROP thành hướng dẫn bấm phím trực quan."""
        keystrokes = []
        for byte_val in payload:
            if byte_val in cls.BYTE_TO_KEY:
                keystrokes.append(cls.BYTE_TO_KEY[byte_val])
            else:
                # Ký hiệu các byte cần tra cứu thêm trong bảng mã mở rộng (Font/Char Table)
                keystrokes.append(f"[HEX:0x{byte_val:02X}]")
        return keystrokes

if __name__ == "__main__":
    sample_payload = bytearray.fromhex("34 12 28 00 68 15 00 D1 A2 24 50 43")
    keys = CasioKeystrokeSerializer.serialize(sample_payload)
    print("Hướng dẫn chuỗi phím bấm nạp Payload ROP trên máy thật:")
    print(" -> ".join(keys))
