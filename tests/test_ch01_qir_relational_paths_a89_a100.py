"""A89-A100: typed QIR relational branch paths and execution isolation."""
import unittest
from frontend.quar.qir.model import QModule
from qrvm.qir_program_backend import compile_qir_program
from qrvm.vm import QRVM
from tests.test_ch01_qir_nested_paths_a77_a88 import nested_module, execute


class RelationalPathsTests(unittest.TestCase):
    """Exercise previously untested relational operators on nested QIR branches."""

    def check(self, kind, a, b, limit, operator, expected):
        """Compile a QIR module and return its observed output for comparison."""
        module = nested_module(kind, a, b, limit, operator)
        self.assertEqual(execute(QRVM(), compile_qir_program(module)), str(expected))

    def test_a89_signed_gt_both(self):
        for bits in (8, 16, 32, 64, 128):
            with self.subTest(bits=bits):
                self.check('i' + str(bits), 2, 3, 1, 'gt', 10)

    def test_a90_signed_gt_only_first(self):
        for bits in (8, 16, 32, 64, 128):
            with self.subTest(bits=bits):
                self.check('i' + str(bits), 2, 1, 1, 'gt', 20)

    def test_a91_signed_gt_first_false(self):
        for bits in (8, 16, 32, 64, 128):
            with self.subTest(bits=bits):
                self.check('i' + str(bits), 1, 3, 1, 'gt', 30)

    def test_a92_unsigned_ge_both(self):
        for bits in (8, 16, 32, 64, 128):
            with self.subTest(bits=bits):
                self.check('u' + str(bits), 2, 1, 1, 'ge', 10)

    def test_a93_unsigned_ge_only_first(self):
        for bits in (8, 16, 32, 64, 128):
            with self.subTest(bits=bits):
                self.check('u' + str(bits), 1, 0, 1, 'ge', 20)

    def test_a94_unsigned_ge_first_false(self):
        for bits in (8, 16, 32, 64, 128):
            with self.subTest(bits=bits):
                self.check('u' + str(bits), 0, 1, 1, 'ge', 30)

    def test_a95_signed_le_both(self):
        for bits in (8, 16, 32, 64, 128):
            with self.subTest(bits=bits):
                self.check('i' + str(bits), -2, -1, -1, 'le', 10)

    def test_a96_signed_le_only_first(self):
        for bits in (8, 16, 32, 64, 128):
            with self.subTest(bits=bits):
                self.check('i' + str(bits), -1, 0, -1, 'le', 20)

    def test_a97_signed_le_first_false(self):
        for bits in (8, 16, 32, 64, 128):
            with self.subTest(bits=bits):
                self.check('i' + str(bits), 0, -1, -1, 'le', 30)

    def test_a98_unsigned_ne_both(self):
        for bits in (8, 16, 32, 64, 128):
            with self.subTest(bits=bits):
                self.check('u' + str(bits), 0, 1, 2, 'ne', 10)

    def test_a99_unsigned_ne_only_first(self):
        for bits in (8, 16, 32, 64, 128):
            with self.subTest(bits=bits):
                self.check('u' + str(bits), 0, 2, 2, 'ne', 20)

    def test_a100_unsigned_ne_first_false(self):
        for bits in (8, 16, 32, 64, 128):
            with self.subTest(bits=bits):
                self.check('u' + str(bits), 2, 0, 2, 'ne', 30)

if __name__ == '__main__':
    unittest.main()
