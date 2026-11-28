"""A61-A64: typed QIR branch matrix and repeatability regressions."""
import contextlib
import io
import unittest

from qrvm.qir_program_backend import compile_qir_program
from qrvm.vm import QRVM
from tests.test_ch01_qir_control_flow_a45_a48 import branch_program


def execute(vm, bytecode):
    output = io.StringIO()
    with contextlib.redirect_stdout(output):
        vm.run(bytecode)
    return output.getvalue().strip()


class TypedBranchMatrixTests(unittest.TestCase):
    def assert_clean(self, vm):
        self.assertEqual(vm.stack, [])
        self.assertEqual(vm.call_frames, [])
        self.assertIsNone(vm.last_diagnostic)

    def test_a61_signed_zero_crossings(self):
        for bits in (8, 16, 32, 64, 128):
            for number, threshold, expected in ((-1, 0, '1'), (0, 0, '2'), (0, 1, '1'), (1, 0, '2')):
                with self.subTest(bits=bits, number=number, threshold=threshold):
                    vm = QRVM()
                    self.assertEqual(execute(vm, compile_qir_program(branch_program(f'i{bits}', number, threshold))), expected)
                    self.assert_clean(vm)

    def test_a62_unsigned_adjacent_thresholds(self):
        for bits in (8, 16, 32, 64, 128):
            maximum = (1 << bits) - 1
            for number, threshold, expected in ((0, 0, '2'), (0, 1, '1'), (maximum - 1, maximum, '1'), (maximum, maximum, '2')):
                with self.subTest(bits=bits, number=number, threshold=threshold):
                    vm = QRVM()
                    self.assertEqual(execute(vm, compile_qir_program(branch_program(f'u{bits}', number, threshold))), expected)
                    self.assert_clean(vm)

    def test_a63_compilation_is_deterministic(self):
        for kind, number, threshold in (('i8', -128, 0), ('u32', 4294967295, 1), ('i128', -(1 << 127), 0), ('u128', (1 << 128) - 1, 1)):
            with self.subTest(kind=kind):
                first = compile_qir_program(branch_program(kind, number, threshold))
                second = compile_qir_program(branch_program(kind, number, threshold))
                self.assertEqual(first, second)

    def test_a64_interleaved_repeated_execution(self):
        vm = QRVM()
        cases = (('i8', -1, 0, '1'), ('u128', (1 << 128) - 1, 1, '2'), ('u8', 0, 1, '1'), ('i128', 0, 0, '2'))
        compiled = [(compile_qir_program(branch_program(kind, value, bound)), expected) for kind, value, bound, expected in cases]
        for _ in range(4):
            for bytecode, expected in compiled:
                self.assertEqual(execute(vm, bytecode), expected)
                self.assert_clean(vm)


if __name__ == '__main__':
    unittest.main()
