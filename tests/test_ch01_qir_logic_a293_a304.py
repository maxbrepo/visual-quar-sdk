"""Regression for canonical logical operators and lazy QIR execution."""
import unittest
from main import build_frontend
from frontend.quar.errors import SemanticError
from frontend.quar.qir.program_lowering import lower_ast_program
from qrvm.qir_program_backend import compile_qir_program
from tools.qir_cycle5_03_parity import execute

class LogicTests(unittest.TestCase):
    def run_condition(self, condition):
        ast, _ = build_frontend('if (' + condition + ') { print(1); } else { print(0); }')
        return execute(compile_qir_program(lower_ast_program(ast)))

    def test_a293_and(self):
        for op in ('and', '&&'):
            for a in ('true', 'false'):
                for b in ('true', 'false'):
                    self.assertEqual(self.run_condition(f'{a} {op} {b}'), '1\n' if a == b == 'true' else '0\n')

    def test_a294_or(self):
        for op in ('or', '||'):
            for a in ('true', 'false'):
                for b in ('true', 'false'):
                    self.assertEqual(self.run_condition(f'{a} {op} {b}'), '0\n' if a == b == 'false' else '1\n')

    def test_a295_not(self):
        for op in ('not ', '!'):
            self.assertEqual(self.run_condition(op + 'false'), '1\n')
            self.assertEqual(self.run_condition(op + 'true'), '0\n')

    def test_a296_precedence(self): self.assertEqual(self.run_condition('true || false && false'), '1\n')
    def test_a297_parentheses(self): self.assertEqual(self.run_condition('(true || false) && false'), '0\n')
    def test_a298_mixed_spelling(self): self.assertEqual(self.run_condition('not false && (false or true)'), '1\n')

    def test_a299_lazy_and(self):
        for op in ('and', '&&'):
            self.assertEqual(self.run_condition(f'false {op} (1 / 0 == 1)'), '0\n')

    def test_a300_lazy_or(self):
        for op in ('or', '||'):
            self.assertEqual(self.run_condition(f'true {op} (1 / 0 == 1)'), '1\n')

    def test_a301_invalid_left(self):
        for op in ('and', '&&', 'or', '||'):
            with self.assertRaises(SemanticError): self.run_condition(f'1 {op} true')

    def test_a302_invalid_right(self):
        for op in ('and', '&&', 'or', '||'):
            with self.assertRaises(SemanticError): self.run_condition(f'true {op} 1')

    def test_a303_typed(self): self.check_source('bool a = true; bool b = false;')

    def test_a304_inferred_mixed(self):
        for declarations in ('a = true; b = false;', 'bool a = true; b = false;'):
            self.check_source(declarations)

    def check_source(self, declarations):
        ast, _ = build_frontend(declarations + ' if (a && !b) { print(1); } else { print(0); }')
        self.assertEqual(execute(compile_qir_program(lower_ast_program(ast, allow_inferred_declarations=True))), '1\n')
