import argparse
import struct
from apps.grouped_stats import ClassInterval, GroupedStatisticsEngine
from apps.step_by_step_micro_engine import CasioStepMicroEngine

def decode_frames(ram_blob: bytearray):
    for i in range(0, len(ram_blob), 12):
        frame = ram_blob[i:i+12]
        tok = struct.unpack("<H", frame[0:2])[0]
        raw_f = bytes((b ^ 0x55) if b != 0x55 else 0x00 for b in frame[2:10])
        val = struct.unpack("<d", raw_f)[0]
        flag = struct.unpack("<H", frame[10:12])[0]
        print(f"  [Step {(i//12)+1}] Token=0x{tok:04X} | Val={val:g} | Flag=0x{flag:04X} | HEX={frame.hex(' ').upper()}")

def main():
    parser = argparse.ArgumentParser(description="Casio nX-U8/U16 Micro-OS CLI (48B RAM Engine)")
    parser.add_argument("--mode", choices=["stats", "quad", "cramer", "ast"], default="quad", help="Chọn chế độ giải toán")
    parser.add_argument("--out", type=str, help="Xuất gói RAM nhị phân ra file .bin")
    args = parser.parse_args()

    engine = CasioStepMicroEngine()
    print(f"=== CASIO STEP MICRO-ENGINE CLI | MODE: {args.mode.upper()} ===")

    if args.mode == "stats":
        sample = [ClassInterval(10, 20, 5), ClassInterval(20, 30, 12), ClassInterval(30, 40, 15), ClassInterval(40, 50, 8)]
        ram_blob = CasioStepMicroEngine(GroupedStatisticsEngine(sample)).compile_quartile_steps(q=1)
        decode_frames(ram_blob)
    elif args.mode == "quad":
        ram_blob = engine.compile_quadratic_equation(1, -5, 6)
        decode_frames(ram_blob)
    elif args.mode == "cramer":
        ram_blob = engine.compile_linear_system_2x2(2, 1, 5, 1, -1, 1)
        decode_frames(ram_blob)
    elif args.mode == "ast":
        ram_blob, texts = engine.compile_ast_derivative("3x^3 - 5x^2 + 4x - 7", x0=2.0)
        for idx, t in enumerate(texts, 1):
            print(f"  [Step {idx}] {t}")
        decode_frames(ram_blob)

    print(f"\nTổng dung lượng RAM cấp phát: {len(ram_blob)} Bytes (Bad-byte 0x00: {ram_blob.count(0)} bytes)")
    if args.out:
        with open(args.out, "wb") as f:
            f.write(ram_blob)
        print(f"Đã xuất file nhị phân thành công: {args.out}")

if __name__ == "__main__":
    main()
