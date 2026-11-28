"""A37-A40: typed QIR call-depth, unwind, diagnostics, and recovery tests."""
import unittest

from qrvm.instructions import OpCode
from qrvm.qir_program_backend import compile_qir_program
from qrvm.vm import QRVM
from tests.test_ch01_qir_nested_recursive_a33_a36 import build_chain, build_recursive


class TypedQIRCallStressTests(unittest.TestCase):
    def test_recursive_depths_and_stack_cleanup(self):
        for depth in (1, 8, 32, 64):
            with self.subTest(depth=depth):
                vm = QRVM()
                vm.run(compile_qir_program(build_recursive("u8", depth)))
                self.assertEqual(vm.stack, [])
                self.assertEqual(vm.call_frames, [])

    def test_recursive_large_integer_type(self):
        vm = QRVM()
        vm.run(compile_qir_program(build_recursive("u128", 48)))
        self.assertEqual(vm.call_frames, [])

    def test_recursive_error_keeps_nested_trace(self):
        program = compile_qir_program(build_recursive("u8", 12))
        instructions = program["functions"]["countdown"]["instructions"]
        # Replace the base-case return's range check with an invalid one.
        check = instructions.index((OpCode.CHECK_INTEGER_RANGE, "u8"))
        instructions[check] = (OpCode.CHECK_INTEGER_RANGE, "not_a_type")
        vm = QRVM()
        with self.assertRaises(RuntimeError):
            vm.run(program)
        self.assertEqual(vm.call_frames, [])
        self.assertGreaterEqual(vm.last_error_frames.count("countdown"), 13)
        self.assertEqual(vm.last_error_frames[0], "<main>")
        self.assertIsNotNone(vm.last_diagnostic)

    def test_nested_error_keeps_caller_chain(self):
        program = compile_qir_program(build_chain("u8", 7))
        instructions = program["functions"]["inner"]["instructions"]
        check = instructions.index((OpCode.CHECK_INTEGER_RANGE, "u8"))
        instructions[check] = (OpCode.CHECK_INTEGER_RANGE, "not_a_type")
        vm = QRVM()
        with self.assertRaises(RuntimeError):
            vm.run(program)
        self.assertEqual(vm.call_frames, [])
        self.assertEqual(vm.last_error_frames, ("<main>", "outer", "inner"))

    def test_recovery_after_recursive_failure(self):
        bad = compile_qir_program(build_recursive("u8", 5))
        instructions = bad["functions"]["countdown"]["instructions"]
        check = instructions.index((OpCode.CHECK_INTEGER_RANGE, "u8"))
        instructions[check] = (OpCode.CHECK_INTEGER_RANGE, "not_a_type")
        vm = QRVM()
        with self.assertRaises(RuntimeError):
            vm.run(bad)
        vm.run(compile_qir_program(build_recursive("u8", 5)))
        self.assertEqual(vm.call_frames, [])
        self.assertEqual(vm.last_error_frames, ())
        self.assertIsNone(vm.last_diagnostic)

    def test_nested_call_repeated_on_one_vm(self):
        vm = QRVM()
        for kind, value in (("i8", -128), ("u16", 65535), ("u128", 2**128 - 1)):
            vm.run(compile_qir_program(build_chain(kind, value)))
            self.assertEqual(vm.stack, [])
            self.assertEqual(vm.call_frames, [])

    def test_deep_recursive_argument_boundary(self):
        vm = QRVM()
        vm.run(compile_qir_program(build_recursive("u8", 100)))
        self.assertEqual(vm.stack, [])
        self.assertEqual(vm.call_frames, [])


if __name__ == "__main__":
    unittest.main()
