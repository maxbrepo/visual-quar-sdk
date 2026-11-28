"""A49-A52: QIR typed branch/call boundary and VM reuse regressions."""
import contextlib
import io
import unittest

from qrvm.qir_program_backend import compile_qir_program
from qrvm.vm import QRVM
from tests.test_ch01_qir_control_flow_a45_a48 import branch_program


class QIRBranchCallBoundaryTests(unittest.TestCase):
    def assert_run(self, vm, kind, number, threshold, expected):
        output = io.StringIO()
        with contextlib.redirect_stdout(output):
            vm.run(compile_qir_program(branch_program(kind, number, threshold)))
        self.assertEqual(output.getvalue().strip(), str(expected))
        self.assertEqual(vm.call_frames, [])
        self.assertEqual(vm.stack, [])
        self.assertIsNone(vm.last_diagnostic)

    def test_signed_minimums_branch_true(self):
        for bits in (8, 16, 32, 64, 128):
            with self.subTest(bits=bits):
                self.assert_run(QRVM(), f"i{bits}", -(2 ** (bits - 1)), 0, 1)

    def test_signed_maximums_branch_false(self):
        for bits in (8, 16, 32, 64, 128):
            with self.subTest(bits=bits):
                self.assert_run(QRVM(), f"i{bits}", 2 ** (bits - 1) - 1, 0, 2)

    def test_unsigned_zero_branch_true(self):
        for bits in (8, 16, 32, 64, 128):
            with self.subTest(bits=bits):
                self.assert_run(QRVM(), f"u{bits}", 0, 2 ** bits - 1, 1)

    def test_unsigned_maximum_equal_false(self):
        for bits in (8, 16, 32, 64, 128):
            with self.subTest(bits=bits):
                maximum = 2 ** bits - 1
                self.assert_run(QRVM(), f"u{bits}", maximum, maximum, 2)

    def test_signed_equal_negative_boundary_false(self):
        for bits in (8, 16, 32, 64, 128):
            with self.subTest(bits=bits):
                minimum = -(2 ** (bits - 1))
                self.assert_run(QRVM(), f"i{bits}", minimum, minimum, 2)

    def test_same_vm_alternating_branches_and_types(self):
        vm = QRVM()
        for kind, number, threshold, expected in (
            ("i8", -128, 0, 1), ("u128", 2 ** 128 - 1, 1, 2),
            ("i64", 0, 0, 2), ("u8", 0, 255, 1),
            ("i128", -(2 ** 127), -(2 ** 127), 2),
        ):
            with self.subTest(kind=kind, number=number):
                self.assert_run(vm, kind, number, threshold, expected)

    def test_recompile_same_module_is_deterministic(self):
        module = branch_program("u64", 1, 2)
        vm = QRVM()
        for _ in range(3):
            self.assert_run(vm, "u64", 1, 2, 1)
        first = compile_qir_program(module)
        second = compile_qir_program(module)
        self.assertEqual(first, second)

    def test_repeated_branch_calls_with_depth_limit(self):
        vm = QRVM(max_call_depth=2)
        for _ in range(3):
            self.assert_run(vm, "i32", -1, 0, 1)
            self.assert_run(vm, "i32", 1, 0, 2)


if __name__ == "__main__":
    unittest.main()
