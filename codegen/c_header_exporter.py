class CasioCHeaderExporter:
    @staticmethod
    def generate_c_header(arg1, arg2, arg3=None) -> str:
        if isinstance(arg2, (bytes, bytearray)):
            arch, payload, mode_name = str(arg1), bytes(arg2), str(arg3 or "MODE")
        elif isinstance(arg3, (bytes, bytearray)):
            arch, mode_name, payload = str(arg1), str(arg2), bytes(arg3)
        else:
            arch, mode_name, payload = "nX-U8", "MODE", b""

        c_array = ", ".join(f"0x{b:02X}" for b in payload)
        guard = f"CASIO_MICRO_OS_{arch.upper().replace('-', '_')}_H"
        return f"""#ifndef {guard}
#define {guard}
#include <stdint.h>
#define CASIO_PAYLOAD_TOTAL_LEN {len(payload)}U
static const uint8_t casio_micro_ram_blob[CASIO_PAYLOAD_TOTAL_LEN] = {{ {c_array} }};
#endif"""
