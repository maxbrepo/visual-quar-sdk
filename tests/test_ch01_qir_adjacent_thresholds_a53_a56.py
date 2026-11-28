"""A53-A56: adjacent integer thresholds and repeated typed QIR branch calls."""
import contextlib
import io
import unittest

from qrvm.qir_program_backend import compile_qir_program
from qrvm.vm import QRVM
from tests.test_ch01_qir_control_flow_a45_a48 import branch_program


class AdjacentBranchThresholdTests(unittest.TestCase):
    def check_case(self, vm, kind, number, threshold, expected):
        output = io.StringIO()
        with contextlib.redirect_stdout(output):
            vm.run(compile_qir_program(branch_program(kind, number, threshold)))
        self.assertEqual(output.getvalue().strip(), str(expected))
        self.assertEqual(vm.stack, [])
        self.assertEqual(vm.call_frames, [])
        self.assertIsNone(vm.last_diagnostic)

    def test_signed_just_below_zero(self):
        for bits in (8, 16, 32, 64, 128):
            with self.subTest(bits=bits):
                self.check_case(QRVM(), f"i{bits}", -1, 0, 1)

    def test_signed_equal_zero(self):
        for bits in (8, 16, 32, 64, 128):
            with self.subTest(bits=bits):
                self.check_case(QRVM(), f"i{bits}", 0, 0, 2)

    def test_signed_just_above_zero(self):
        for bits in (8, 16, 32, 64, 128):
            with self.subTest(bits=bits):
                self.check_case(QRVM(), f"i{bits}", 1, 0, 2)

    def test_unsigned_just_below_maximum(self):
        for bits in (8, 16, 32, 64, 128):
            with self.subTest(bits=bits):
                maximum = (1 << bits) - 1
                self.check_case(QRVM(), f"u{bits}", maximum - 1, maximum, 1)

    def test_unsigned_equal_maximum(self):
        for bits in (8, 16, 32, 64, 128):
            with self.subTest(bits=bits):
                maximum = (1 << bits) - 1
                self.check_case(QRVM(), f"u{bits}", maximum, maximum, 2)

    def test_unsigned_just_above_zero(self):
        for bits in (8, 16, 32, 64, 128):
            with self.subTest(bits=bits):
                self.check_case(QRVM(), f"u{bits}", 1, 0, 2)

    def test_alternating_adjacent_boundaries_on_one_vm(self):
        vm = QRVM()
        for kind, number, threshold, expected in (
            ("u8", 254, 255, 1), ("i128", -1, 0, 1),
            ("u128", (1 << 128) - 1, (1 << 128) - 1, 2),
            ("i8", 0, 0, 2), ("u64", 1, 0, 2),
        ):
            with self.subTest(kind=kind, number=number):
                self.check_case(vm, kind, number, threshold, expected)

    def test_repeated_compilation_and_execution(self):
        vm = QRVM(max_call_depth=2)
        module = branch_program("i64", -1, 0)
        bytecode = compile_qir_program(module)
        self.assertEqual(bytecode, compile_qir_program(module))
        for _ in range(4):
            self.check_case(vm, "i64", -1, 0, 1)


if __name__ == "__main__":
    unittest.main()
