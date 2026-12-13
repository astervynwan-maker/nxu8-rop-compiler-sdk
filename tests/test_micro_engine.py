from apps.grouped_stats import ClassInterval, GroupedStatisticsEngine
from apps.step_by_step_micro_engine import CasioStepMicroEngine

def assert_valid_48b_blob(blob: bytearray):
    assert len(blob) == 48, f"Kỳ vọng 48 Bytes nhưng nhận được {len(blob)} Bytes"
    assert blob.count(0x00) == 0, "Phát hiện Bad-Byte 0x00 trong chuỗi RAM đã mã hóa!"

def test_mode1_grouped_stats():
    data = [ClassInterval(10, 20, 5), ClassInterval(20, 30, 12), ClassInterval(30, 40, 15)]
    blob = CasioStepMicroEngine(GroupedStatisticsEngine(data)).compile_quartile_steps(q=1)
    assert_valid_48b_blob(blob)

def test_mode2_quadratic():
    engine = CasioStepMicroEngine()
    assert_valid_48b_blob(engine.compile_quadratic_equation(1, -5, 6))  # Delta > 0
    assert_valid_48b_blob(engine.compile_quadratic_equation(1, -4, 4))  # Delta == 0
    assert_valid_48b_blob(engine.compile_quadratic_equation(1, 2, 5))   # Delta < 0

def test_mode3_cramer_2x2():
    engine = CasioStepMicroEngine()
    assert_valid_48b_blob(engine.compile_linear_system_2x2(2, 1, 5, 1, -1, 1))
    assert_valid_48b_blob(engine.compile_linear_system_2x2(1, 2, 3, 2, 4, 6))  # D == 0

def test_mode4_ast_derivative():
    engine = CasioStepMicroEngine()
    blob, steps = engine.compile_ast_derivative("3x^3 - 5x^2 + 4x - 7", x0=2.0)
    assert_valid_48b_blob(blob)
    assert len(steps) == 4
    assert "20" in steps[-1]

def test_emulator_lua_bridge():
    from codegen.emulator_bridge import CasioEmuLuaBridge
    engine = CasioStepMicroEngine()
    blob = engine.compile_quadratic_equation(1, -5, 6)
    lua_code = CasioEmuLuaBridge.generate_lua_injector("nX-U8", bytes(blob))
    assert "0xD100" in lua_code
    assert "emu.write_ram" in lua_code

def test_mode5_ast_integral():
    engine = CasioStepMicroEngine()
    blob, steps = engine.compile_ast_integral("3x^2 + 2x + 1", lower_a=0.0, upper_b=2.0)
    assert_valid_48b_blob(blob)
    assert len(steps) == 4
    assert "14" in steps[-1]

def test_mode6_dual_autodiff():
    engine = CasioStepMicroEngine()
    blob, steps = engine.compile_dual_autodiff("sin(x^2) + exp(2*x) - ln(x)", x0=1.0)
    assert_valid_48b_blob(blob)
    assert len(steps) == 4

def test_mode7_newton_raphson():
    engine = CasioStepMicroEngine()
    blob, steps = engine.compile_newton_raphson("cos(x) - x", x0=0.5)
    assert_valid_48b_blob(blob)
    assert len(steps) == 4
    assert "0.739085" in steps[-1]

def test_c_header_exporter():
    from codegen.c_header_exporter import CasioCHeaderExporter
    engine = CasioStepMicroEngine()
    blob = engine.compile_quadratic_equation(1, -5, 6)
    hdr = CasioCHeaderExporter.generate_c_header("nX-U8", "MODE 2", bytes(blob))
    assert "CASIO_PAYLOAD_TOTAL_LEN  48U" in hdr
    assert "casio_micro_ram_blob" in hdr
