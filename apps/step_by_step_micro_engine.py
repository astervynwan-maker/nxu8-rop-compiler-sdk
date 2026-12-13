import math
import struct
from apps.grouped_stats import ClassInterval, GroupedStatisticsEngine

class CasioStepMicroEngine:
    """
    Động cơ Giải từng bước Siêu nén (Step-by-Step Micro-Engine) cho Casio fx-580VN X / 880BTG.
    Nén toàn bộ các bước giải toán thành các khung dữ liệu nhị phân 12-byte để chạy trực tiếp
    trong vùng nhớ RAM giới hạn của máy tính cầm tay.
    """

    ROM_LABEL_TOKENS = {
        "STEP_1_CLASS": 0x4331,
        "STEP_2_CF":    0x4346,
        "STEP_3_WIDTH": 0x4830,
        "STEP_4_RES":   0x5245,
    }

    def __init__(self, stats_engine: GroupedStatisticsEngine = None):
        self.stats = stats_engine

    def _pack_casio_float_8b(self, value: float) -> bytes:
        raw_double = struct.pack("<d", float(value))
        return bytes((b ^ 0x55) if (b ^ 0x55) != 0x00 else 0x55 for b in raw_double)

    def compile_quartile_steps(self, q: int = 1) -> bytearray:
        target = (q * self.stats.n) / 4.0
        cf_prev = 0
        chosen_interval = self.stats.intervals[0]

        for iv in self.stats.intervals:
            if cf_prev + iv.freq >= target:
                chosen_interval = iv
                break
            cf_prev += iv.freq

        width = chosen_interval.upper - chosen_interval.lower
        final_val = self.stats.quartile(q)

        steps_data = [
            ("STEP_1_CLASS", chosen_interval.lower, 0x0101),
            ("STEP_2_CF",    float(cf_prev),        0x0201),
            ("STEP_3_WIDTH", width,                 0x0301),
            ("STEP_4_RES",   final_val,             0x04FF),
        ]

        compressed_ram_blob = bytearray()
        for token_name, num_val, ctrl_flag in steps_data:
            token_id = self.ROM_LABEL_TOKENS[token_name]
            float_bytes = self._pack_casio_float_8b(num_val)
            frame = struct.pack("<H", token_id) + float_bytes + struct.pack("<H", ctrl_flag)
            compressed_ram_blob.extend(frame)

        return compressed_ram_blob


    @staticmethod
    def _pack_12byte_frame(token_id: int, value: float, is_final: bool = False) -> bytearray:
        """Đóng gói đúng chuẩn 12-byte: [2B Token] + [8B XOR-0x55 Float] + [2B Ctrl Flag]"""
        raw_float = struct.pack("<d", float(value))
        encoded_float = bytes((b ^ 0x55) if b != 0x00 else 0x55 for b in raw_float)
        ctrl_flag = 0x04FF if is_final else 0x0001
        return bytearray(struct.pack("<H", token_id) + encoded_float + struct.pack("<H", ctrl_flag))

    def compile_quadratic_equation(self, a: float, b: float, c: float) -> bytearray:
        """Biên dịch 4 bước giải phương trình bậc 2 vào đúng 48 Bytes RAM (4 x 12B)."""
        if a == 0:
            raise ValueError("Hệ số a phải khác 0 để là phương trình bậc hai.")

        ram_blob = bytearray()
        delta = (b ** 2) - (4 * a * c)
        ram_blob.extend(self._pack_12byte_frame(0x444C, delta, is_final=False))

        if delta > 0:
            sqrt_delta = math.sqrt(delta)
            x1 = (-b - sqrt_delta) / (2 * a)
            x2 = (-b + sqrt_delta) / (2 * a)
            ram_blob.extend(self._pack_12byte_frame(0x5344, sqrt_delta, is_final=False))
            ram_blob.extend(self._pack_12byte_frame(0x5831, x1, is_final=False))
            ram_blob.extend(self._pack_12byte_frame(0x5832, x2, is_final=True))
        elif delta == 0:
            x_double = -b / (2 * a)
            ram_blob.extend(self._pack_12byte_frame(0x5344, 0.0, is_final=False))
            ram_blob.extend(self._pack_12byte_frame(0x5830, x_double, is_final=False))
            ram_blob.extend(self._pack_12byte_frame(0x5830, x_double, is_final=True))
        else:
            real_part = -b / (2 * a)
            imag_part = math.sqrt(abs(delta)) / (2 * a)
            ram_blob.extend(self._pack_12byte_frame(0x4E4F, 0.0, is_final=False))
            ram_blob.extend(self._pack_12byte_frame(0x5250, real_part, is_final=False))
            ram_blob.extend(self._pack_12byte_frame(0x4950, imag_part, is_final=True))

        return ram_blob


    def compile_linear_system_2x2(self, a1: float, b1: float, c1: float, a2: float, b2: float, c2: float) -> bytearray:
        """Biên dịch 4 bước giải hệ PT bậc nhất 2 ẩn (Quy tắc Cramer) vào đúng 48 Bytes RAM."""
        ram_blob = bytearray()
        d = a1 * b2 - a2 * b1
        dx = c1 * b2 - c2 * b1
        dy = a1 * c2 - a2 * c1

        # Bước 1: Định thức chính D (Token: 0x4430)
        ram_blob.extend(self._pack_12byte_frame(0x4430, d, is_final=False))
        # Bước 2: Định thức Dx (Token: 0x4458)
        ram_blob.extend(self._pack_12byte_frame(0x4458, dx, is_final=False))

        if d != 0:
            x = dx / d
            y = dy / d
            # Bước 3: Nghiệm x = Dx / D (Token: 0x5831)
            ram_blob.extend(self._pack_12byte_frame(0x5831, x, is_final=False))
            # Bước 4: Nghiệm y = Dy / D (Token: 0x5931)
            ram_blob.extend(self._pack_12byte_frame(0x5931, y, is_final=True))
        else:
            # D = 0: Vô nghiệm hoặc vô số nghiệm (Token: 0x4E4F)
            ram_blob.extend(self._pack_12byte_frame(0x4E4F, dy, is_final=False))
            ram_blob.extend(self._pack_12byte_frame(0x4E4F, 0.0, is_final=True))

        return ram_blob

if __name__ == "__main__":
    sample_data = [
        ClassInterval(10, 20, 5),
        ClassInterval(20, 30, 12),
        ClassInterval(30, 40, 15),
        ClassInterval(40, 50, 8),
    ]
    engine = GroupedStatisticsEngine(sample_data)
    micro_compiler = CasioStepMicroEngine(engine)
    ram_payload = micro_compiler.compile_quartile_steps(q=1)
    print(f"Dung lượng RAM tiêu thụ: {len(ram_payload)} Bytes | Hex: {ram_payload.hex(' ').upper()}")
