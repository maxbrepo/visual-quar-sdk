"""A19-A20: verify integer range guards without changing legacy bytecode."""
import unittest

from qrvm.bytecode_format import wrap_legacy_program
from qrvm.bytecode_verifier import BytecodeVerificationError, verify_bytecode
from qrvm.instructions import OpCode
from qrvm.vm import QRVM


class TypedRangeVerifierTests(unittest.TestCase):
    def verify(self, instructions):
        return verify_bytecode(wrap_legacy_program(instructions))

    def test_range_check_keeps_stack_depth(self):
        report = self.verify([(OpCode.PUSH_INT, 255),
                              (OpCode.CHECK_INTEGER_RANGE, 'u8'),
                              (OpCode.STORE, 'value'), (OpCode.HALT, None)])
        self.assertEqual(report.stack_checked_bodies, 1)

    def test_range_check_requires_value(self):
        with self.assertRaisesRegex(BytecodeVerificationError, 'underflow'):
            self.verify([(OpCode.CHECK_INTEGER_RANGE, 'u8'), (OpCode.HALT, None)])

    def test_range_check_rejects_noninteger_type(self):
        for name in ('f64', 'bool', 'unknown', '', None, 8):
            with self.subTest(name=name):
                with self.assertRaisesRegex(BytecodeVerificationError, 'canonical integer'):
                    self.verify([(OpCode.PUSH_INT, 1), (OpCode.CHECK_INTEGER_RANGE, name)])

    def test_range_check_requires_canonical_type(self):
        with self.assertRaisesRegex(BytecodeVerificationError, 'canonical integer'):
            self.verify([(OpCode.PUSH_INT, 1), (OpCode.CHECK_INTEGER_RANGE, 'byte')])

    def test_runtime_accepts_boundary(self):
        QRVM().run([(OpCode.PUSH_INT, 255), (OpCode.CHECK_INTEGER_RANGE, 'u8'),
                    (OpCode.STORE, 'value'), (OpCode.HALT, None)])

    def test_runtime_rejects_overflow(self):
        with self.assertRaisesRegex(RuntimeError, 'overflow'):
            QRVM().run([(OpCode.PUSH_INT, 256), (OpCode.CHECK_INTEGER_RANGE, 'u8'),
                        (OpCode.HALT, None)])

    def test_legacy_stack_verification_unchanged(self):
        report = self.verify([(OpCode.PUSH_INT, 1), (OpCode.STORE, 'x'),
                              (OpCode.HALT, None)])
        self.assertEqual(report.stack_checked_bodies, 1)


if __name__ == '__main__':
    unittest.main()
