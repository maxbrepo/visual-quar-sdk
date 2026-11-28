import unittest
from tests import test_ch01_qir_float_storage_a257_a260 as storage

class FloatArithmeticTests(unittest.TestCase):
    def check_operation(self, operator, left, right, expected32, expected64):
        for kind, expected in [('f32', expected32), ('f64', expected64)]:
            with self.subTest(kind=kind):
                _, values = storage.FloatStorageTests().run_source(
                    f'{kind} x = {left}; {kind} y = {right}; {kind} z = x {operator} y;')
                self.assertEqual(list(values.values())[-1], expected)

    def test_a261_add(self): self.check_operation('+', '16777216.0', '1.0', 16777216.0, 16777217.0)
    def test_a262_sub(self): self.check_operation('-', '16777216.0', '0.5', 16777216.0, 16777215.5)
    def test_a263_mul(self): self.check_operation('*', '4097.0', '4097.0', 16785408.0, 16785409.0)
    def test_a264_div(self): self.check_operation('/', '1.0', '3.0', 0.3333333432674408, 1.0 / 3.0)
