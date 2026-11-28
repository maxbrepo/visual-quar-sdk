"""Exercise native floating-point signatures through the canonical QIR path."""
import unittest
from tests import test_ch24_06_extended_scalars as fixtures
from main import build_frontend
from frontend.quar.qir.program_lowering import lower_ast_program
from qrvm.qir_program_backend import compile_qir_program
from qrvm.native_ffi import NativeLibrary
from qrvm.vm import QRVM


class FloatABITests(fixtures.ExtendedScalarTests):
    def check_float(self, kind, expected):
        symbol = 'qgf_multiply_' + kind
        source = (f'extern "C" {kind} {symbol}({kind} a, {kind} b); '
                  f'{kind} a = 16777217.0; {kind} b = 2.0; '
                  f'{kind} result = {symbol}(a, b);')
        ast, _ = build_frontend(source)
        package = compile_qir_program(lower_ast_program(ast))
        self.assertEqual(package['native_declarations'][symbol], ((kind, kind), kind))
        vm = QRVM()
        vm.bind_native(package['native_declarations'], NativeLibrary(self.library_path))
        vm.run(package)
        self.assertEqual(list(vm.variables.values())[-1], expected)

    def test_qir_f32(self):
        self.check_float('f32', 33554432.0)

    def test_qir_f64(self):
        self.check_float('f64', 33554434.0)
