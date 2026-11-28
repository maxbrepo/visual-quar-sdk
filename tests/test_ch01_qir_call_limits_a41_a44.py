"""A41-A44: optional VM frame-depth limits and recovery guarantees."""
import unittest
from qrvm.vm import QRVM
from qrvm.qir_program_backend import compile_qir_program
from tests.test_ch01_qir_nested_recursive_a33_a36 import build_chain, build_recursive


class QIRCallLimitsTests(unittest.TestCase):
    def test_invalid_limits_rejected(self):
        for limit in (0, -1, True, 1.5, "10"):
            with self.subTest(limit=limit), self.assertRaises(ValueError):
                QRVM(max_call_depth=limit)

    def test_unlimited_default_preserves_existing_behavior(self):
        vm = QRVM()
        vm.run(compile_qir_program(build_recursive("u8", 100)))
        self.assertEqual(vm.call_frames, [])

    def test_exact_depth_allowed(self):
        # Entry frame + countdown frames for 4, 3, 2, 1, 0 = 6.
        vm = QRVM(max_call_depth=6)
        vm.run(compile_qir_program(build_recursive("u8", 4)))
        self.assertEqual(vm.call_frames, [])

    def test_depth_exceeded_is_diagnostic(self):
        vm = QRVM(max_call_depth=5)
        with self.assertRaisesRegex(RuntimeError, r"call depth limit \(5\) exceeded"):
            vm.run(compile_qir_program(build_recursive("u8", 6)))
        self.assertEqual(vm.call_frames, [])
        self.assertIsNotNone(vm.last_diagnostic)
        self.assertEqual(vm.last_error_frames[0], "<main>")
        self.assertIn("countdown", vm.last_error_frames)

    def test_nested_calls_respect_depth(self):
        program = compile_qir_program(build_chain("i128", -(2**127)))
        QRVM(max_call_depth=3).run(program)
        vm = QRVM(max_call_depth=2)
        with self.assertRaisesRegex(RuntimeError, "call depth limit"):
            vm.run(program)
        self.assertEqual(vm.call_frames, [])

    def test_recovery_after_depth_error(self):
        vm = QRVM(max_call_depth=4)
        with self.assertRaises(RuntimeError):
            vm.run(compile_qir_program(build_recursive("u8", 7)))
        vm.run(compile_qir_program(build_recursive("u8", 1)))
        self.assertEqual(vm.call_frames, [])
        self.assertEqual(vm.last_error_frames, ())
        self.assertIsNone(vm.last_diagnostic)

    def test_limit_is_per_vm_instance(self):
        limited = QRVM(max_call_depth=2)
        unlimited = QRVM()
        with self.assertRaises(RuntimeError):
            limited.run(compile_qir_program(build_recursive("u8", 3)))
        unlimited.run(compile_qir_program(build_recursive("u8", 3)))
        self.assertEqual(unlimited.call_frames, [])

    def test_zero_depth_program_with_main_frame(self):
        vm = QRVM(max_call_depth=1)
        from qrvm.instructions import OpCode
        vm.run([(OpCode.HALT, None)])
        self.assertEqual(vm.call_frames, [])

if __name__ == "__main__":
    unittest.main()
