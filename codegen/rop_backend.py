import struct

class BadByteError(Exception):
    pass

class MultiTargetROPBackend:
    def __init__(self, arch: str = "nX-U8", gadget_map: dict | None = None):
        self.arch = arch
        self.gadget_map = gadget_map or {}

    def emit_pointer(self, addr: int) -> bytes:
        raw = struct.pack("<I", addr)[:3]
        if 0x00 in raw:
            raise BadByteError(f"Địa chỉ 0x{addr:05X} chứa ký tự null 0x00!")
        return raw

    def compile_instructions(self, ir_prog) -> tuple[bytearray, list[str]]:
        payload = bytearray()
        trace = []
        pop_er0 = self.gadget_map.get("POP_ER0", 0x13B9A)
        ret_addr = self.gadget_map.get("RT", 0x13B9C)
        for ins in getattr(ir_prog, "instructions", []):
            payload.extend(self.emit_pointer(pop_er0))
            payload.extend(b"\x55\x55\x55")
            trace.append(f"[0x{pop_er0:05X}] POP ER0 <- {ins}")
        payload.extend(self.emit_pointer(ret_addr))
        trace.append(f"[0x{ret_addr:05X}] RT (Kết thúc chuỗi ROP)")
        return payload, trace
