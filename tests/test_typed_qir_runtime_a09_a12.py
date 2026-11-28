"""A09-A12: typed QIR arithmetic contract and backward-compatible QRVM execution."""
import unittest

from frontend.quar.numeric_types import INTEGER_BITS, integer_range
from frontend.quar.qir.model import QBlock, QFunction, QInstruction, QReturn, QValue
from frontend.quar.qir.types import canonical_type
from qrvm.instructions import OpCode
from qrvm.qir_backend import compile_qir_function
from qrvm.vm import QRVM


class TypedQIRRuntimeA09A12(unittest.TestCase):
    def evaluate(self, left, right, opcode, type_name):
        vm = QRVM()
        vm.run([(OpCode.PUSH_INT, left), (OpCode.PUSH_INT, right), (opcode, type_name)])
        return vm.stack[-1]

    def test_a09_checked_add_sub_mul_all_integer_widths(self):
        for type_name in INTEGER_BITS:
            minimum, maximum = integer_range(type_name)
            with self.subTest(type_name=type_name):
                self.assertEqual(self.evaluate(1, 2, OpCode.ADD, type_name), 3)
                self.assertEqual(self.evaluate(3, 2, OpCode.SUB, type_name), 1)
                self.assertEqual(self.evaluate(2, 3, OpCode.MUL, type_name), 6)
                for opcode, left, right in ((OpCode.ADD, maximum, 1),
                                            (OpCode.SUB, minimum, 1),
                                            (OpCode.MUL, maximum, 2)):
                    with self.assertRaisesRegex(RuntimeError, 'overflow'):
                        self.evaluate(left, right, opcode, type_name)

    def test_a10_div_mod_signed_overflow_and_zero(self):
        for type_name, (_, signed) in INTEGER_BITS.items():
            with self.subTest(type_name=type_name):
                self.assertEqual(self.evaluate(7, 3, OpCode.DIV, type_name), 2)
                self.assertEqual(self.evaluate(7, 3, OpCode.MOD, type_name), 1)
                for opcode in (OpCode.DIV, OpCode.MOD):
                    with self.assertRaisesRegex(RuntimeError, 'zero'):
                        self.evaluate(7, 0, opcode, type_name)
                if signed:
                    minimum, _ = integer_range(type_name)
                    with self.assertRaisesRegex(RuntimeError, 'overflow'):
                        self.evaluate(minimum, -1, OpCode.DIV, type_name)
                    self.assertEqual(self.evaluate(-7, 3, OpCode.MOD, type_name), -1)

    def test_a10_bitwise_and_reject_non_integer(self):
        for type_name in INTEGER_BITS:
            self.assertEqual(self.evaluate(6, 3, OpCode.BIT_AND, type_name), 2)
            self.assertEqual(self.evaluate(6, 3, OpCode.BIT_OR, type_name), 7)
            self.assertEqual(self.evaluate(6, 3, OpCode.BIT_XOR, type_name), 5)
        with self.assertRaisesRegex(RuntimeError,  'integer operand'):
            self.evaluate(1.5, 2, OpCode.ADD, 'i32')

    def test_a11_untyped_instructions_keep_legacy_behavior(self):
        vm = QRVM()
        vm.run([(OpCode.PUSH_INT, 127), (OpCode.PUSH_INT, 1), (OpCode.ADD, None)])
        self.assertEqual(vm.stack[-1], 128)

    def test_a12_qir_adapter_emits_explicit_result_type(self):
        t = canonical_type('i32')
        a, b, c = (QValue(name, t) for name in ('a', 'b', 'c'))
        fn = QFunction('sum', t, (a, b), (QBlock('entry', (QInstruction('add', (a, b), c),), QReturn(c)),))
        result = compile_qir_function(fn)
        self.assertIn((OpCode.ADD, 'i32'), result['instructions'])


if __name__ == '__main__':
    unittest.main()
