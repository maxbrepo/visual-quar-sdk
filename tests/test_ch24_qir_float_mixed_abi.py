"""Check mixed scalar native calls and void side effects through QIR."""
from tests import test_ch24_qir_float_abi as base
from main import build_frontend
from frontend.quar.qir.program_lowering import lower_ast_program
from qrvm.qir_program_backend import compile_qir_program
from qrvm.native_ffi import NativeLibrary
from qrvm.vm import QRVM


class MixedFloatABITests(base.FloatABITests):
    def run_source(self, source):
        ast, _ = build_frontend(source)
        package = compile_qir_program(lower_ast_program(ast))
        vm = QRVM()
        vm.bind_native(package['native_declarations'], NativeLibrary(self.library_path))
        vm.run(package)
        self.assertEqual(vm.stack, [])
        return package, list(vm.variables.values())[-1]

    def test_mixed_return(self):
        package, result = self.run_source(
            'extern "C" f64 qgf_mixed_scalars(i32 a, f32 b, f64 c, i32 d); '
            'i32 a = 3; f32 b = 1.25; f64 c = 2.125; i32 d = 4; '
            'f64 result = qgf_mixed_scalars(a, b, c, d);')
        self.assertEqual(package['native_declarations']['qgf_mixed_scalars'],
                         (('i32', 'f32', 'f64', 'i32'), 'f64'))
        self.assertEqual(result, 4228.0)

    def test_mixed_void(self):
        package, result = self.run_source(
            'extern "C" void qgf_set_mixed(i32 a, f32 b, f64 c, i32 d); '
            'extern "C" f64 qgf_get_mixed(); '
            'i32 a = 7; f32 b = 0.5; f64 c = 0.125; i32 d = 2; '
            'qgf_set_mixed(a, b, c, d); f64 result = qgf_get_mixed();')
        self.assertEqual(package['native_declarations']['qgf_set_mixed'],
                         (('i32', 'f32', 'f64', 'i32'), 'void'))
        self.assertEqual(result, 2024.5)
