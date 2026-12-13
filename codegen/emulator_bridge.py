class CasioEmuLuaBridge:
    @staticmethod
    def generate_lua_script(profile_or_arch, payload_or_addr=None, hook_addr=None) -> str:
        if isinstance(profile_or_arch, dict):
            arch = profile_or_arch.get("arch", "nX-U8")
            ram_base = profile_or_arch.get("ram_base", 0xD100)
            hook = profile_or_arch.get("hook_addr", 0x13B9A)
            payload = bytes(payload_or_addr) if isinstance(payload_or_addr, (bytes, bytearray)) else b""
        else:
            arch = str(profile_or_arch)
            ram_base = 0xD100 if "U8" in arch else 0xE200
            hook = hook_addr if isinstance(hook_addr, int) else 0x13B9A
            payload = bytes(payload_or_addr) if isinstance(payload_or_addr, (bytes, bytearray)) else b""

        lua_bytes = ", ".join(f"0x{b:02X}" for b in payload)
        return f"""-- CasioEmu Lua Bridge ({arch})
local ram_base = 0x{ram_base:04X}
local hook_addr = 0x{hook:05X}
local payload = {{{lua_bytes}}}

for i = 1, #payload do
    emu.write_u8(ram_base + i - 1, payload[i])
end
print(string.format("[Casio Micro-OS] Da nap %d bytes vao RAM 0x%04X (Hook: 0x%05X)", #payload, ram_base, hook_addr))
"""
