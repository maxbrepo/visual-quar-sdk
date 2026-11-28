"""Verify floating comparisons through the frontend, QIR and QRVM."""
import unittest
import operator
from main import build_frontend
from frontend.quar.qir.program_lowering import lower_ast_program
from qrvm.qir_program_backend import compile_qir_program
from tools.qir_cycle5_03_parity import execute

class FloatComparisonTests(unittest.TestCase):
    def check(self, declarations, left, right):
        for symbol, compare in [('==', operator.eq), ('!=', operator.ne), ('<', operator.lt), ('>', operator.gt), ('<=', operator.le), ('>=', operator.ge)]:
            with self.subTest(declarations=declarations, symbol=symbol):
                ast, _ = build_frontend(declarations + f' if (x {symbol} y) {{ print(1); }} else {{ print(0); }}')
                module = lower_ast_program(ast, allow_inferred_declarations=True)
                self.assertEqual(execute(compile_qir_program(module)), '1\n' if compare(left, right) else '0\n')

    def test_a265_f32(self):
        self.check('f32 x = 16777217.0; f32 y = 16777216.0;', 16777216.0, 16777216.0)
        self.check('f32 x = 1.0; f32 y = 2.0;', 1.0, 2.0)
        self.check('f32 x = 2.0; f32 y = 1.0;', 2.0, 1.0)

    def test_a266_f64(self):
        self.check('f64 x = 16777217.0; f64 y = 16777216.0;', 16777217.0, 16777216.0)
        self.check('x = 1.0; y = 2.0;', 1.0, 2.0)
        self.check('f64 x = 2.0; y = 2.0;', 2.0, 2.0)
