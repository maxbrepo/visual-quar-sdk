import unittest
from main import build_frontend
from frontend.quar.qir.model import QBlock, QFunction, QInstruction, QModule, QReturn, QType, QValue
from frontend.quar.qir.program_lowering import lower_ast_program
from frontend.quar.qir.validation import QIRValidationError
from qrvm.qir_program_backend import compile_qir_program
from qrvm.vm import QRVM

class FloatStorageTests(unittest.TestCase):
    def run_source(self, source):
        ast, _ = build_frontend(source)
        module = lower_ast_program(ast, allow_inferred_declarations=True)
        vm = QRVM()
        vm.run(compile_qir_program(module))
        return module, vm.variables

    def test_a257_f32(self):
        module, values = self.run_source('f32 x = 16777217.0;')
        self.assertEqual(list(values.values()), [16777216.0])
        self.assertEqual(module.functions[0].blocks[0].instructions[0].result.type.name, 'f32')

    def test_a258_f64(self):
        _, values = self.run_source('f64 x = 16777217.0;')
        self.assertEqual(list(values.values()), [16777217.0])

    def test_a259_assignment(self):
        _, values = self.run_source('f32 x = 1.0; f32 y = 16777217.0; x = y;')
        self.assertEqual(list(values.values())[-1], 16777216.0)

    def test_a260_inferred_and_copy(self):
        _, values = self.run_source('x = 16777217.0; f64 y = x;')
        self.assertEqual(list(values.values())[-1], 16777217.0)
        for kind, number in [('f32', 1e40), ('f64', float('inf')), ('f32', True)]:
            v = QValue('x', QType(kind))
            module = QModule('test', (QFunction('__qir_entry', QType('void'), (), (QBlock('entry', (QInstruction('const', (), v, number),), QReturn()),)),))
            with self.assertRaises(QIRValidationError):
                compile_qir_program(module)
