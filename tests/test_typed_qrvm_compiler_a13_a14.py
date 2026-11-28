"""A13-A14: preserve provable integer types in ordinary QRVM lowering."""
import unittest
from frontend.quar.ast_nodes import BinaryOperation, Integer, Variable, VariableDeclaration
from qrvm.compiler import QRVMCompiler
from qrvm.instructions import OpCode
from qrvm.vm import QRVM


class TypedCompilerA13A14(unittest.TestCase):
    def compile_binary(self, left_type, right, operator):
        statements = [VariableDeclaration(left_type, 'value', Integer(127)),
                      VariableDeclaration(left_type, 'result', BinaryOperation(Variable('value'), operator, right))]
        return QRVMCompiler().compile(statements)

    def test_a13_declared_integer_and_literal_emit_typed_opcode(self):
        for op, opcode in [('+', OpCode.ADD), ('-', OpCode.SUB), ('*', OpCode.MUL),
                           ('/', OpCode.DIV), ('%', OpCode.MOD), ('&', OpCode.BIT_AND)]:
            with self.subTest(operator=op):
                program = self.compile_binary('i8', Integer(1), op)
                self.assertIn((opcode, 'i8'), program['instructions'])

    def test_a13_ordinary_compiler_checks_overflow(self):
        program = self.compile_binary('i8', Integer(1), '+')
        with self.assertRaisesRegex(RuntimeError, 'overflow'):
            QRVM().run(program)

    def test_a13_unknown_or_mixed_declared_types_do_not_guess(self):
        statements = [VariableDeclaration('i8', 'a', Integer(1)),
                      VariableDeclaration('i16', 'b', Integer(2)),
                      VariableDeclaration('i32', 'c', BinaryOperation(Variable('a'), '+', Variable('b')))]
        program = QRVMCompiler().compile(statements)
        self.assertIn((OpCode.ADD, None), program['instructions'])

    def test_a14_typed_shifts_check_width_and_overflow(self):
        for opcode in (OpCode.SHIFT_LEFT, OpCode.SHIFT_RIGHT):
            with self.subTest(opcode=opcode):
                vm = QRVM()
                with self.assertRaisesRegex(RuntimeError, 'out of range'):
                    vm.run([(OpCode.PUSH_INT, 1), (OpCode.PUSH_INT, 8), (opcode, 'u8')])
        with self.assertRaisesRegex(RuntimeError, 'overflow'):
            QRVM().run([(OpCode.PUSH_INT, 127), (OpCode.PUSH_INT, 1), (OpCode.SHIFT_LEFT, 'i8')])
        vm = QRVM()
        vm.run([(OpCode.PUSH_INT, 8), (OpCode.PUSH_INT, 1), (OpCode.SHIFT_RIGHT, 'u8')])
        self.assertEqual(vm.stack[-1], 4)

    def test_a14_untyped_shift_keeps_legacy_behavior(self):
        vm = QRVM()
        vm.run([(OpCode.PUSH_INT, 1), (OpCode.PUSH_INT, 8), (OpCode.SHIFT_LEFT, None)])
        self.assertEqual(vm.stack[-1], 256)


if __name__ == '__main__':
    unittest.main()
