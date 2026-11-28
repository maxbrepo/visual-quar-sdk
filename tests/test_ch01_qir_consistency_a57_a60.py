"""A57-A60: typed QIR branch consistency, bytecode reuse and VM isolation."""
import contextlib
import io
import unittest

from qrvm.qir_program_backend import compile_qir_program
from qrvm.vm import QRVM
from tests.test_ch01_qir_control_flow_a45_a48 import branch_program


class TypedBranchConsistencyTests(unittest.TestCase):
    def assert_execution(self, vm, bytecode, expected):
        output = io.StringIO()
        with contextlib.redirect_stdout(output):
            vm.run(bytecode)
        self.assertEqual(output.getvalue().strip(), str(expected))
        self.assertEqual(vm.stack, [])
        self.assertEqual(vm.call_frames, [])
        self.assertIsNone(vm.last_diagnostic)

    def test_a57_signed_near_extrema(self):
        for bits in (8, 16, 32, 64, 128):
            minimum = -(1 << (bits - 1))
            maximum = (1 << (bits - 1)) - 1
            for number, threshold, expected in (
                (minimum, minimum + 1, 1),
                (minimum + 1, minimum + 1, 2),
                (maximum - 1, maximum, 1),
                (maximum, maximum, 2),
            ):
                with self.subTest(bits=bits, number=number, threshold=threshold):
                    self.assert_execution(QRVM(), compile_qir_program(
                        branch_program(f"i{bits}", number, threshold)), expected)

    def test_a58_unsigned_near_extrema(self):
        for bits in (8, 16, 32, 64, 128):
            maximum = (1 << bits) - 1
            for number, threshold, expected in (
                (0, 1, 1), (1, 1, 2),
                (maximum - 1, maximum, 1), (maximum, maximum, 2),
            ):
                with self.subTest(bits=bits, number=number, threshold=threshold):
                    self.assert_execution(QRVM(), compile_qir_program(
                        branch_program(f"u{bits}", number, threshold)), expected)

    def test_a59_reuse_compiled_bytecode_on_same_vm(self):
        vm = QRVM()
        for kind, number, threshold, expected in (
            ("i8", -1, 0, 1), ("u128", (1 << 128) - 1, 0, 2),
            ("i128", 0, 0, 2), ("u8", 0, 1, 1),
        ):
            bytecode = compile_qir_program(branch_program(kind, number, threshold))
            for _ in range(3):
                with self.subTest(kind=kind, number=number):
                    self.assert_execution(vm, bytecode, expected)

    def test_a60_separate_vm_instances_same_bytecode(self):
        for kind, number, threshold, expected in (
            ("i64", -(1 << 63), 0, 1),
            ("u64", (1 << 64) - 1, (1 << 64) - 1, 2),
        ):
            bytecode = compile_qir_program(branch_program(kind, number, threshold))
            self.assertEqual(bytecode, compile_qir_program(branch_program(kind, number, threshold)))
            for _ in range(3):
                self.assert_execution(QRVM(), bytecode, expected)


if __name__ == "__main__":
    unittest.main()
