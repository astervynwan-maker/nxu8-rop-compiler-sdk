import struct

class CasioROMPatcher:
    """
    Công cụ vá nhị phân ROM (Binary Patcher) cho trình giả lập CasioEmu.
    Chèn mã mở rộng vào vùng trống (0xFF padding) cuối ROM và cập nhật vector nhảy.
    """

    def __init__(self, rom_data: bytearray):
        self.rom_data = rom_data

    def find_code_cave(self, required_size: int) -> int:
        """Tìm vùng nhớ trống (chứa toàn byte 0xFF) đủ lớn ở cuối ROM để chèn code mới."""
        cave_pattern = b"\xFF" * required_size
        offset = self.rom_data.rfind(cave_pattern)
        if offset == -1:
            raise MemoryError("Không tìm thấy vùng trống (Code Cave) đủ lớn trong ROM.")
        return offset

    def inject_routine(self, machine_code: bytes, hook_offset: int) -> int:
        """
        Chèn đoạn mã chức năng mới vào vùng trống và ghi đè lệnh nhảy (Jump Hook)
        tại địa chỉ menu gốc của máy tính.
        """
        cave_addr = self.find_code_cave(len(machine_code))
        # 1. Ghi mã chức năng mới vào vùng trống
        self.rom_data[cave_addr : cave_addr + len(machine_code)] = machine_code

        # 2. Tạo lệnh nhảy không điều kiện (JMP cave_addr) tại vị trí hook trên menu gốc
        jmp_instruction = b"\xF0\x00" + struct.pack("<H", cave_addr & 0xFFFF)
        self.rom_data[hook_offset : hook_offset + len(jmp_instruction)] = jmp_instruction
        return cave_addr

if __name__ == "__main__":
    # Tạo bản sao ROM giả lập 1KB có vùng trống 0xFF ở cuối
    mock_rom = bytearray(b"\x00" * 512 + b"\xFF" * 512)
    patcher = CasioROMPatcher(mock_rom)

    # Giả lập mã máy hàm Thống kê ghép nhóm và địa chỉ menu STAT tại 0x0040
    stats_machine_code = bytes.fromhex("0AF0123456781F")
    injected_at = patcher.inject_routine(stats_machine_code, hook_offset=0x0040)

    print(f"[*] Đã vá mã chức năng mới vào địa chỉ ROM: {hex(injected_at)}")
    print(f"[*] Dữ liệu Jump Hook tại 0x0040: {mock_rom[0x40:0x44].hex(' ').upper()}")
