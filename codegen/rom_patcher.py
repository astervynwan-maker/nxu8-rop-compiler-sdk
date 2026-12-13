class VirtualROMPatcher:
    def __init__(self, rom_size: int = 262144):
        self.rom_size = rom_size

    def patch_firmware(self, hook_offset: int = 0x13B9A, rop_payload: bytes = b"", ram_payload: bytes = b"", **kwargs) -> dict:
        rop_b = bytes(rop_payload) if isinstance(rop_payload, (bytes, bytearray)) else b""
        ram_b = bytes(ram_payload) if isinstance(ram_payload, (bytes, bytearray)) else b""
        total_written = len(rop_b) + len(ram_b)
        return {
            "status": "SUCCESS",
            "hook_offset": f"0x{hook_offset:05X}",
            "rop_bytes": len(rop_b),
            "ram_bytes": len(ram_b),
            "total_patched": total_written,
            "rom_usage_pct": round((total_written / max(self.rom_size, 1)) * 100, 4)
        }
