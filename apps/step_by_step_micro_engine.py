import math
import struct
from apps.grouped_stats import ClassInterval, GroupedStatisticsEngine


class DualNumber:
    """Số kép a + b*ε (ε^2 = 0) phục vụ Tự động vi phân (Forward-Mode AD) siêu nhẹ cho Casio."""
    def __init__(self, real: float, dual: float = 0.0):
        self.real = float(real)
        self.dual = float(dual)

    def __add__(self, o):
        o = o if isinstance(o, DualNumber) else DualNumber(o)
        return DualNumber(self.real + o.real, self.dual + o.dual)
    __radd__ = __add__

    def __sub__(self, o):
        o = o if isinstance(o, DualNumber) else DualNumber(o)
        return DualNumber(self.real - o.real, self.dual - o.dual)

    def __rsub__(self, o):
        o = o if isinstance(o, DualNumber) else DualNumber(o)
        return DualNumber(o.real - self.real, o.dual - self.dual)

    def __mul__(self, o):
        o = o if isinstance(o, DualNumber) else DualNumber(o)
        return DualNumber(self.real * o.real, self.real * o.dual + self.dual * o.real)
    __rmul__ = __mul__

    def __truediv__(self, o):
        o = o if isinstance(o, DualNumber) else DualNumber(o)
        return DualNumber(self.real / o.real, (self.dual * o.real - self.real * o.dual) / (o.real ** 2))

    def __pow__(self, n):
        n_val = n.real if isinstance(n, DualNumber) else float(n)
        return DualNumber(self.real ** n_val, n_val * (self.real ** (n_val - 1.0)) * self.dual)

    @staticmethod
    def sin(x):
        x = x if isinstance(x, DualNumber) else DualNumber(x)
        return DualNumber(math.sin(x.real), math.cos(x.real) * x.dual)

    @staticmethod
    def cos(x):
        x = x if isinstance(x, DualNumber) else DualNumber(x)
        return DualNumber(math.cos(x.real), -math.sin(x.real) * x.dual)

    @staticmethod
    def exp(x):
        x = x if isinstance(x, DualNumber) else DualNumber(x)
        e = math.exp(x.real)
        return DualNumber(e, e * x.dual)

    @staticmethod
    def log(x):
        x = x if isinstance(x, DualNumber) else DualNumber(x)
        if x.real <= 0:
            raise ValueError("Biểu thức bên trong ln(...) phải dương tại x0!")
        return DualNumber(math.log(x.real), x.dual / x.real)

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
        ctrl_flag = 0x04FF if is_final else 0x0101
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


    def compile_ast_derivative(self, expr_str: str, x0: float = 2.0) -> tuple[bytearray, list[str]]:
        """Phân tích AST biểu thức đa thức và biên dịch 4 bước đạo hàm vào đúng 48 Bytes RAM."""
        import ast
        clean_expr = expr_str.replace("^", "**").replace(" ", "")
        # Tự động thêm dấu * giữa hệ số và biến x (ví dụ: 3x -> 3*x)
        import re
        clean_expr = re.sub(r'(\d)(x)', r'\1*\2', clean_expr)
        
        tree = ast.parse(clean_expr, mode='eval').body
        terms = [] # list of (coef, power)

        def extract_terms(node, sign=1.0):
            if isinstance(node, ast.BinOp):
                if isinstance(node.op, ast.Add):
                    extract_terms(node.left, sign)
                    extract_terms(node.right, sign)
                elif isinstance(node.op, ast.Sub):
                    extract_terms(node.left, sign)
                    extract_terms(node.right, -sign)
                elif isinstance(node.op, ast.Mult):
                    c = float(ast.literal_eval(node.left)) * sign
                    if isinstance(node.right, ast.Name):
                        terms.append((c, 1.0))
                    elif isinstance(node.right, ast.BinOp) and isinstance(node.right.op, ast.Pow):
                        p = float(ast.literal_eval(node.right.right))
                        terms.append((c, p))
                elif isinstance(node.op, ast.Pow):
                    p = float(ast.literal_eval(node.right))
                    terms.append((sign, p))
            elif isinstance(node, ast.UnaryOp) and isinstance(node.op, ast.USub):
                extract_terms(node.operand, -sign)
            elif isinstance(node, ast.Name) and node.id == 'x':
                terms.append((sign, 1.0))
            elif isinstance(node, ast.Constant):
                terms.append((float(node.value) * sign, 0.0))

        extract_terms(tree)
        if not terms:
            raise ValueError("Chỉ hỗ trợ đa thức dạng a*x^n + b*x + c")

        # Tính đạo hàm từng hạng tử qua AST
        deriv_terms = [(c * p, p - 1) for c, p in terms if p != 0]
        
        # Tạo chuỗi biểu diễn đại số từng bước
        f_orig = " + ".join(f"{c:g}x^{int(p)}" if p > 1 else (f"{c:g}x" if p == 1 else f"{c:g}") for c, p in terms).replace("+ -", "- ")
        f_rule = " + ".join(f"({c:g}*{int(p)})x^{int(p-1)}" for c, p in terms if p != 0).replace("+ -", "- ") or "0"
        f_simp = " + ".join(f"{c:g}x^{int(p)}" if p > 1 else (f"{c:g}x" if p == 1 else f"{c:g}") for c, p in deriv_terms).replace("+ -", "- ") or "0"
        
        val_at_x0 = sum(c * (x0 ** p) for c, p in deriv_terms)

        ram_blob = bytearray()
        # Bước 1: Đếm số node hạng tử trên cây AST (Token 0x4153 -> 'AS')
        ram_blob.extend(self._pack_12byte_frame(0x4153, float(len(terms)), is_final=False))
        # Bước 2: Bậc cao nhất của đa thức sau khi hạ bậc (Token 0x4447 -> 'DG')
        max_deg = max((p for _, p in deriv_terms), default=0.0)
        ram_blob.extend(self._pack_12byte_frame(0x4447, max_deg, is_final=False))
        # Bước 3: Hệ số tự do của đạo hàm f'(0) (Token 0x4630 -> 'F0')
        f_prime_0 = sum(c for c, p in deriv_terms if p == 0)
        ram_blob.extend(self._pack_12byte_frame(0x4630, f_prime_0, is_final=False))
        # Bước 4: Giá trị đạo hàm tại x0: f'(x0) (Token 0x4658 -> 'FX')
        ram_blob.extend(self._pack_12byte_frame(0x4658, val_at_x0, is_final=True))

        step_texts = [
            f"AST Parse: f(x) = {f_orig}",
            f"Quy tac: f'(x) = {f_rule}",
            f"Rut gon: f'(x) = {f_simp}",
            f"Tai x={x0:g} => f'({x0:g}) = {val_at_x0:g}"
        ]
        return ram_blob, step_texts


    def compile_ast_integral(self, expr_str: str, lower_a: float = 0.0, upper_b: float = 2.0) -> tuple[bytearray, list[str]]:
        """Phân tích AST biểu thức đa thức và biên dịch 4 bước tính tích phân xác định vào đúng 48 Bytes RAM."""
        import ast, re
        clean_expr = expr_str.replace("^", "**").replace(" ", "")
        clean_expr = re.sub(r'(\d)(x)', r'\1*\2', clean_expr)
        
        tree = ast.parse(clean_expr, mode='eval').body
        terms = []

        def extract_terms(node, sign=1.0):
            if isinstance(node, ast.BinOp):
                if isinstance(node.op, ast.Add):
                    extract_terms(node.left, sign)
                    extract_terms(node.right, sign)
                elif isinstance(node.op, ast.Sub):
                    extract_terms(node.left, sign)
                    extract_terms(node.right, -sign)
                elif isinstance(node.op, ast.Mult):
                    c = float(ast.literal_eval(node.left)) * sign
                    if isinstance(node.right, ast.Name):
                        terms.append((c, 1.0))
                    elif isinstance(node.right, ast.BinOp) and isinstance(node.right.op, ast.Pow):
                        p = float(ast.literal_eval(node.right.right))
                        terms.append((c, p))
                elif isinstance(node.op, ast.Pow):
                    p = float(ast.literal_eval(node.right))
                    terms.append((sign, p))
            elif isinstance(node, ast.UnaryOp) and isinstance(node.op, ast.USub):
                extract_terms(node.operand, -sign)
            elif isinstance(node, ast.Name) and node.id == 'x':
                terms.append((sign, 1.0))
            elif isinstance(node, ast.Constant):
                terms.append((float(node.value) * sign, 0.0))

        extract_terms(tree)
        if not terms:
            raise ValueError("Chỉ hỗ trợ đa thức dạng a*x^n + b*x + c")

        # Tìm nguyên hàm F(x) từng hạng tử: c * x^p -> (c / (p + 1)) * x^(p + 1)
        antideriv_terms = [(c / (p + 1.0), p + 1.0) for c, p in terms]
        
        def eval_poly(poly_terms, x_val):
            return sum(c * (x_val ** p) for c, p in poly_terms)

        val_fa = eval_poly(antideriv_terms, lower_a)
        val_fb = eval_poly(antideriv_terms, upper_b)
        integral_res = val_fb - val_fa

        f_orig = " + ".join(f"{c:g}x^{int(p)}" if p > 1 else (f"{c:g}x" if p == 1 else f"{c:g}") for c, p in terms).replace("+ -", "- ")
        F_str = " + ".join(f"{c:g}x^{int(p)}" if p > 1 else (f"{c:g}x" if p == 1 else f"{c:g}") for c, p in antideriv_terms).replace("+ -", "- ")

        ram_blob = bytearray()
        # Bước 1: Số hạng tử nguyên hàm F(x) (Token 0x4E54 -> 'NT')
        ram_blob.extend(self._pack_12byte_frame(0x4E54, float(len(antideriv_terms)), is_final=False))
        # Bước 2: Giá trị nguyên hàm tại cận dưới F(a) (Token 0x4641 -> 'FA')
        ram_blob.extend(self._pack_12byte_frame(0x4641, val_fa, is_final=False))
        # Bước 3: Giá trị nguyên hàm tại cận trên F(b) (Token 0x4642 -> 'FB')
        ram_blob.extend(self._pack_12byte_frame(0x4642, val_fb, is_final=False))
        # Bước 4: Kết quả tích phân Newton-Leibniz F(b) - F(a) (Token 0x494E -> 'IN')
        ram_blob.extend(self._pack_12byte_frame(0x494E, integral_res, is_final=True))

        step_texts = [
            f"Nguyen ham: F(x) = {F_str}",
            f"Can duoi a={lower_a:g} => F({lower_a:g}) = {val_fa:g}",
            f"Can tren b={upper_b:g} => F({upper_b:g}) = {val_fb:g}",
            f"Tich phan I = F({upper_b:g}) - F({lower_a:g}) = {integral_res:g}"
        ]
        return ram_blob, step_texts


    def compile_dual_autodiff(self, expr_str: str, x0: float = 1.0) -> tuple[bytearray, list[str]]:
        """Tính giá trị & đạo hàm hàm hợp (sin, cos, exp, ln) tại x0 bằng Số Kép trong 48 Bytes RAM."""
        import re
        clean_expr = re.sub(r'(\d)(x|sin|cos|exp|ln)', r'\1*\2', expr_str.replace("^", "**").replace(" ", ""))
        x_dual = DualNumber(x0, 1.0)
        safe_env = {
            "x": x_dual,
            "sin": DualNumber.sin,
            "cos": DualNumber.cos,
            "exp": DualNumber.exp,
            "ln": DualNumber.log,
            "pi": math.pi,
            "e": math.e,
            "__builtins__": {}
        }
        res = eval(clean_expr, safe_env)
        if not isinstance(res, DualNumber):
            res = DualNumber(float(res), 0.0)

        # Tính xấp xỉ sai phân hữu hạn để đối chiếu kiểm chứng
        h = 1e-6
        f_plus = eval(clean_expr, {**safe_env, "x": DualNumber(x0 + h, 0.0)}).real
        num_grad = (f_plus - res.real) / h

        ram_blob = bytearray()
        # Bước 1: Khởi tạo biến kép x = x0 + 1*ε (Token 0x4431 -> 'D1')
        ram_blob.extend(self._pack_12byte_frame(0x4431, x0, is_final=False))
        # Bước 2: Phần thực f(x0) (Token 0x4652 -> 'FR')
        ram_blob.extend(self._pack_12byte_frame(0x4652, res.real, is_final=False))
        # Bước 3: Kiểm chứng sai phân f(x0 + h) (Token 0x4648 -> 'FH')
        ram_blob.extend(self._pack_12byte_frame(0x4648, num_grad, is_final=False))
        # Bước 4: Đạo hàm chính xác phần kép f'(x0) (Token 0x4455 -> 'DU')
        ram_blob.extend(self._pack_12byte_frame(0x4455, res.dual, is_final=True))

        step_texts = [
            f"Khoi tao So Kep: x = {x0:g} + 1*eps",
            f"Phan thuc f({x0:g}) = {res.real:.6g}",
            f"Quy tac day chuyen (Chain Rule) hoan tat",
            f"Phan kep => f'({x0:g}) = {res.dual:.6g}"
        ]
        return ram_blob, step_texts


    def compile_newton_raphson(self, expr_str: str, x0: float = 1.0) -> tuple[bytearray, list[str]]:
        """Giải phương trình f(x) = 0 qua 4 bước lặp Newton-Raphson bằng Số Kép trong 48 Bytes RAM."""
        import re
        clean_expr = re.sub(r'(\d)(x|sin|cos|exp|ln)', r'\1*\2', expr_str.replace("^", "**").replace(" ", ""))
        
        def eval_dual(val_x: float):
            safe_env = {
                "x": DualNumber(val_x, 1.0),
                "sin": DualNumber.sin,
                "cos": DualNumber.cos,
                "exp": DualNumber.exp,
                "ln": DualNumber.log,
                "pi": math.pi,
                "e": math.e,
                "__builtins__": {}
            }
            res = eval(clean_expr, safe_env)
            return res if isinstance(res, DualNumber) else DualNumber(float(res), 0.0)

        ram_blob = bytearray()
        step_texts = []
        curr_x = float(x0)
        tokens = [0x4E31, 0x4E32, 0x4E33, 0x4E34] # N1, N2, N3, N4

        for idx in range(4):
            d_res = eval_dual(curr_x)
            if abs(d_res.dual) < 1e-12:
                raise ValueError(f"Đạo hàm f'({curr_x:g}) ≈ 0 tại bước {idx+1}, hãy chọn giá trị khởi tạo x₀ khác!")
            next_x = curr_x - (d_res.real / d_res.dual)
            ram_blob.extend(self._pack_12byte_frame(tokens[idx], next_x, is_final=(idx == 3)))
            step_texts.append(f"Lan {idx+1}: x{idx+1} = {curr_x:.5g} - f/f' = {next_x:.7g}")
            curr_x = next_x

        return ram_blob, step_texts


    def compile_complex_demoivre(self, real_a: float, imag_b: float, power_n: int = 3) -> tuple[bytearray, list[str]]:
        """Biên dịch 4 bước phân tích Số phức & Công thức De Moivre z^n vào đúng 48 Bytes RAM."""
        r = math.hypot(real_a, imag_b)
        if r == 0:
            raise ValueError("Số phức z = 0 không có dạng lượng giác chuẩn!")
        phi_rad = math.atan2(imag_b, real_a)
        phi_deg = math.degrees(phi_rad)
        
        r_pow = r ** power_n
        phi_n_rad = phi_rad * power_n
        res_re = r_pow * math.cos(phi_n_rad)
        res_im = r_pow * math.sin(phi_n_rad)

        ram_blob = bytearray()
        # Bước 1: Môđun r = sqrt(a^2 + b^2) (Token 0x4D44 -> 'MD')
        ram_blob.extend(self._pack_12byte_frame(0x4D44, r, is_final=False))
        # Bước 2: Acgumen phi (độ) (Token 0x4152 -> 'AR')
        ram_blob.extend(self._pack_12byte_frame(0x4152, phi_deg, is_final=False))
        # Bước 3: Phần thực của z^n theo De Moivre (Token 0x5A52 -> 'ZR')
        ram_blob.extend(self._pack_12byte_frame(0x5A52, res_re, is_final=False))
        # Bước 4: Phần ảo của z^n theo De Moivre (Token 0x5A49 -> 'ZI')
        ram_blob.extend(self._pack_12byte_frame(0x5A49, res_im, is_final=True))

        step_texts = [
            f"Modun: r = sqrt({real_a:g}^2 + {imag_b:g}^2) = {r:.5g}",
            f"Acgumen: phi = {phi_deg:.4g} deg ({phi_rad:.4g} rad)",
            f"De Moivre: z^{power_n} = {r_pow:.4g}(cos {phi_deg*power_n:.4g} + i.sin {phi_deg*power_n:.4g})",
            f"Ket qua z^{power_n} = {res_re:.5g} + ({res_im:.5g})i"
        ]
        return ram_blob, step_texts


    def compile_matrix_2x2(self, m11: float, m12: float, m21: float, m22: float) -> tuple[bytearray, list[str]]:
        """Biên dịch 4 bước tính Định thức & Ma trận nghịch đảo 2x2 vào đúng 48 Bytes RAM."""
        det = m11 * m22 - m12 * m21
        ram_blob = bytearray()
        
        # Bước 1: Định thức det(A) = ad - bc (Token 0x444D -> 'DM')
        ram_blob.extend(self._pack_12byte_frame(0x444D, det, is_final=False))

        if det != 0:
            inv11, inv12 = m22 / det, -m12 / det
            inv21, inv22 = -m21 / det, m11 / det
            # Bước 2: Phần tử đầu ma trận nghịch đảo A^-1[1,1] (Token 0x4931 -> 'I1')
            ram_blob.extend(self._pack_12byte_frame(0x4931, inv11, is_final=False))
            # Bước 3: Phần tử [1,2] của A^-1 (Token 0x4932 -> 'I2')
            ram_blob.extend(self._pack_12byte_frame(0x4932, inv12, is_final=False))
            # Bước 4: Phần tử [2,2] của A^-1 (Token 0x4934 -> 'I4')
            ram_blob.extend(self._pack_12byte_frame(0x4934, inv22, is_final=True))
            step_texts = [
                f"Dinh thuc: det(A) = ({m11:g}*{m22:g}) - ({m12:g}*{m21:g}) = {det:g}",
                f"Phu hop: adj(A) = [[{m22:g}, {-m12:g}], [{-m21:g}, {m11:g}]]",
                f"Hang 1 A^-1: [{inv11:.4g}, {inv12:.4g}]",
                f"Hang 2 A^-1: [{inv21:.4g}, {inv22:.4g}]"
            ]
        else:
            ram_blob.extend(self._pack_12byte_frame(0x4E4F, 0.0, is_final=False))
            ram_blob.extend(self._pack_12byte_frame(0x4E4F, 0.0, is_final=False))
            ram_blob.extend(self._pack_12byte_frame(0x4E4F, 0.0, is_final=True))
            step_texts = [
                f"Dinh thuc: det(A) = 0",
                "Ma tran suy bien (Singular Matrix)",
                "Khong ton tai ma tran nghich dao A^-1",
                "Ket thuc kiem tra: det(A) = 0"
            ]
        return ram_blob, step_texts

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
