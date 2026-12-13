import struct

class BadByteError(ValueError):
    """Ngoại lệ báo lỗi khi chuỗi ROP chứa byte cấm (như 0x00 Null-byte)."""
    pass

class MultiTargetROPBackend:
    def __init__(self, arch: str = "nX-U8", gadget_map: dict | None = None):
        self.arch = arch
        self.gadget_map = gadget_map or {}

    def emit_pointer(self, addr: int) -> bytes:
        import struct
        raw = struct.pack("<I", addr)[:3]
        if 0x00 in raw:
            raise BadByteError(f"Địa chỉ 0x{addr:05X} chứa ký tự null 0x00!")
        return raw
