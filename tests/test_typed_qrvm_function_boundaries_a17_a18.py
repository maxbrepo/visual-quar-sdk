"""A17-A18: typed integer boundaries at function entry and return."""
import unittest
from frontend.quar.ast_nodes import (FunctionDefinition, FunctionParameter, ReturnStatement,
    FunctionCall, FunctionReference, IndirectFunctionCall, Integer, Variable, VariableDeclaration)
from qrvm.compiler import QRVMCompiler
from qrvm.vm import QRVM
from qrvm.instructions import OpCode


class FunctionIntegerBoundaryTests(unittest.TestCase):
    def run_program(self, statements):
        compiled = QRVMCompiler().compile(statements)
        QRVM().run(compiled)
        return compiled

    def test_parameter_accepts_integer_boundary(self):
        function = FunctionDefinition('void', 'consume', [FunctionParameter('u8', 'value')], [])
        self.run_program([function, FunctionCall('consume', [Integer(255)])])

    def test_parameter_rejects_overflow(self):
        function = FunctionDefinition('void', 'consume', [FunctionParameter('u8', 'value')], [])
        with self.assertRaisesRegex(RuntimeError, 'overflow'):
            self.run_program([function, FunctionCall('consume', [Integer(256)])])

    def test_parameter_rejects_negative_unsigned(self):
        function = FunctionDefinition('void', 'consume', [FunctionParameter('u8', 'value')], [])
        with self.assertRaisesRegex(RuntimeError, 'overflow'):
            self.run_program([function, FunctionCall('consume', [Integer(-1)])])

    def test_return_rejects_overflow(self):
        function = FunctionDefinition('i8', 'produce', [], [ReturnStatement(Integer(128))])
        with self.assertRaisesRegex(RuntimeError, 'overflow'):
            self.run_program([function, VariableDeclaration('i32', 'result', FunctionCall('produce', []))])

    def test_return_accepts_boundary(self):
        function = FunctionDefinition('i8', 'produce', [], [ReturnStatement(Integer(127))])
        self.run_program([function, VariableDeclaration('i32', 'result', FunctionCall('produce', []))])

    def test_function_metadata_preserves_parameter_types(self):
        function = FunctionDefinition('void', 'consume', [FunctionParameter('byte', 'value')], [])
        compiled = QRVMCompiler().compile([function])
        self.assertEqual(compiled['functions']['consume']['parameter_types'], ['byte'])

    def test_legacy_function_without_metadata_is_unchanged(self):
        vm = QRVM()
        vm.run({'instructions': [(OpCode.PUSH_INT, 1000), (OpCode.CALL, ('consume', 1)), (OpCode.HALT, None)],
                'functions': {'consume': {'parameters': ['value'], 'return_type': 'void',
                                          'instructions': [(OpCode.RETURN, False)]}}})


if __name__ == '__main__':
    unittest.main()
