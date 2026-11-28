"""A15-A16: integer assignment boundaries and legacy compatibility."""
import unittest

from frontend.quar.ast_nodes import Assignment, Integer, VariableDeclaration
from qrvm.compiler import QRVMCompiler
from qrvm.instructions import OpCode
from qrvm.vm import QRVM


class TypedIntegerStoreTests(unittest.TestCase):
    def run_statements(self, statements):
        program = QRVMCompiler().compile(statements)
        vm = QRVM()
        vm.run(program)
        return vm, program

    def test_integer_declaration_accepts_boundaries(self):
        for type_name, low, high in [('i8', -128, 127), ('u8', 0, 255), ('i16', -32768, 32767)]:
            for value in (low, high):
                with self.subTest(type=type_name, value=value):
                    _, program = self.run_statements([VariableDeclaration(type_name, 'v', Integer(value))])
                    self.assertIn((OpCode.CHECK_INTEGER_RANGE, type_name), program['instructions'])

    def test_integer_declaration_rejects_out_of_range(self):
        for type_name, value in [('i8', 128), ('i8', -129), ('u8', -1), ('u8', 256)]:
            with self.subTest(type=type_name, value=value):
                with self.assertRaisesRegex(RuntimeError, 'overflow'):
                    self.run_statements([VariableDeclaration(type_name, 'v', Integer(value))])

    def test_assignment_rechecks_declared_type(self):
        statements = [VariableDeclaration('u8', 'v', Integer(1)), Assignment('v', Integer(256))]
        with self.assertRaisesRegex(RuntimeError, 'overflow'):
            self.run_statements(statements)

    def test_integer_type_rejects_bool(self):
        with self.assertRaisesRegex(RuntimeError, 'requires integer operands'):
            QRVM().run([(OpCode.PUSH_BOOL, True), (OpCode.CHECK_INTEGER_RANGE, 'i8')])

    def test_legacy_store_still_accepts_untyped_integer(self):
        vm = QRVM()
        vm.run([(OpCode.PUSH_INT, 1000), (OpCode.STORE, 'value'), (OpCode.LOAD, 'value')])
        self.assertEqual(vm.stack[-1], 1000)

    def test_alias_uses_canonical_type(self):
        _, program = self.run_statements([VariableDeclaration('byte', 'v', Integer(255))])
        self.assertIn((OpCode.CHECK_INTEGER_RANGE, 'u8'), program['instructions'])


if __name__ == '__main__':
    unittest.main()
