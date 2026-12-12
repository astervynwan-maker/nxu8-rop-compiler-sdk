import struct

class CasioFirmwarePatcher:
    """
    Bộ tích hợp tính năng trực tiếp vào Firmware gốc (Casio fx-580VN X / fx-880BTG).
    Tích hợp cơ chế Trampoline bảo toàn lệnh gốc và tự động tính lại ROM Checksum.
    """

    def __init__(self, rom_bytes: bytes | bytearray):
        self.rom = bytearray(rom_bytes)
        self.rom_size = len(self.rom)

    def calculate_checksum(self) -> int:
        data_region = self.rom[:-2]
        return sum(data_region) & 0xFFFF

    def update_checksum(self) -> int:
        new_sum = self.calculate_checksum()
        self.rom[-2:] = struct.pack("<H", new_sum)
        return new_sum

    def find_safe_code_cave(self, required_bytes: int) -> int:
        searchable_rom = self.rom[:-16]
        cave_pattern = b"\xFF" * (required_bytes + 16)
        offset = searchable_rom.rfind(cave_pattern)
        if offset == -1:
            raise MemoryError("ROM gốc đã đầy, không còn vùng trống (Code Cave) để tích hợp tính năng.")
        return offset if offset % 2 == 0 else offset + 1

    def build_trampoline_routine(self, original_bytes: bytes, feature_machine_code: bytes, return_addr: int) -> bytes:
        push_context = bytes.fromhex("0AF12AF1")
        pop_context = bytes.fromhex("2AF00AF0")
        ret_offset = return_addr & 0xFFFF
        jmp_back = b"\xF0\x00" + struct.pack("<H", ret_offset)
        return push_context + feature_machine_code + pop_context + original_bytes + jmp_back

    def patch_firmware(self, hook_offset: int, feature_machine_code: bytes) -> dict:
        if hook_offset % 2 != 0:
            raise ValueError("Địa chỉ Hook bắt buộc phải là số chẵn (2-byte aligned) trên chip OKI.")

        original_bytes = bytes(self.rom[hook_offset : hook_offset + 4])
        full_routine = self.build_trampoline_routine(
            original_bytes=original_bytes,
            feature_machine_code=feature_machine_code,
            return_addr=hook_offset + 4
        )

        cave_addr = self.find_safe_code_cave(len(full_routine))
        self.rom[cave_addr : cave_addr + len(full_routine)] = full_routine

        jmp_to_cave = b"\xF0\x00" + struct.pack("<H", cave_addr & 0xFFFF)
        self.rom[hook_offset : hook_offset + 4] = jmp_to_cave

        final_checksum = self.update_checksum()

        return {
            "status": "SUCCESS",
            "cave_address": hex(cave_addr),
            "injected_size": len(full_routine),
            "new_checksum": hex(final_checksum),
            "patched_rom": bytes(self.rom)
        }

        def inject_routine(self, machine_code: bytes, hook_offset: int) -> int:
        res = self.patch_firmware(hook_offset=hook_offset, feature_machine_code=machine_code)
        return int(res["cave_address"], 16)

CasioROMPatcher = CasioFirmwarePatcher

if __name__ == "__main__":
    sample_rom = b"\x11\x22" * 512 + b"\xFF" * 1024
    patcher = CasioFirmwarePatcher(sample_rom)
    stats_code = bytes.fromhex("0AF012342AF05678")
    report = patcher.patch_firmware(hook_offset=0x0100, feature_machine_code=stats_code)
    print(f"Trạng thái: {report['status']} | Vùng nhớ: {report['cave_address']} | Checksum: {report['new_checksum']}")
