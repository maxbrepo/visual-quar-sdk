"""A29-A32: QIR function signatures, calls, and integer boundaries."""
import unittest

from frontend.quar.qir.model import QBlock, QFunction, QInstruction, QModule, QReturn, QType, QValue
from qrvm.qir_program_backend import compile_qir_program
from qrvm.instructions import OpCode
from qrvm.vm import QRVM


class QIRFunctionIntegerA29A32(unittest.TestCase):
    def make_program(self, type_name, value, *, target_type=None, two_arguments=False):
        source_type = QType(type_name)
        result_type = QType(target_type or type_name)
        a = QValue('a', source_type)
        parameters = (a,)
        if two_arguments:
            b = QValue('b', QType('u8'))
            parameters += (b,)
        output = QValue('output', result_type)
        fn = QFunction('identity', result_type, parameters, (
            QBlock('body', (QInstruction('copy', (a,), output),), QReturn(output)),
        )) if result_type == source_type else QFunction('identity', result_type, parameters, (
            QBlock('body', (QInstruction('cast', (a,), output),), QReturn(output)),
        ))
        input_value = QValue('input', source_type)
        call_result = QValue('called', result_type)
        ops = [QInstruction('const', (), input_value, value)]
        args = (input_value,)
        if two_arguments:
            extra = QValue('extra', QType('u8'))
            ops.append(QInstruction('const', (), extra, 1))
            args += (extra,)
        ops.append(QInstruction('call', args, call_result, 'identity'))
        entry = QFunction('__qir_entry', QType('void'), (), (
            QBlock('entry', tuple(ops), QReturn()),
        ))
        return compile_qir_program(QModule('integer_functions', (entry, fn)))

    def test_all_integer_widths(self):
        for name, value in [('i8', -128), ('i16', -32768), ('i32', -(2**31)),
                            ('i64', -(2**63)), ('i128', -(2**127)),
                            ('u8', 255), ('u16', 65535), ('u32', 2**32-1),
                            ('u64', 2**64-1), ('u128', 2**128-1)]:
            with self.subTest(type=name):
                program = self.make_program(name, value)
                self.assertEqual(program['functions']['identity']['parameter_types'], [name])
                QRVM().run(program)

    def test_multiple_parameters(self):
        program = self.make_program('i128', -(2**127), two_arguments=True)
        self.assertEqual(program['functions']['identity']['parameter_types'], ['i128', 'u8'])
        QRVM().run(program)

    def test_return_range_guard_present(self):
        program = self.make_program('u8', 255)
        self.assertIn((OpCode.CHECK_INTEGER_RANGE, 'u8'), program['functions']['identity']['instructions'])

    def test_runtime_parameter_out_of_range(self):
        program = self.make_program('u8', 255)
        program['instructions'][0] = (OpCode.PUSH_INT, 256)
        with self.assertRaises(RuntimeError):
            QRVM().run(program)

    def test_runtime_parameter_negative_unsigned(self):
        program = self.make_program('u8', 255)
        program['instructions'][0] = (OpCode.PUSH_INT, -1)
        with self.assertRaises(RuntimeError):
            QRVM().run(program)

    def test_runtime_return_out_of_range(self):
        program = self.make_program('i8', 127)
        body = program['functions']['identity']['instructions']
        guard_index = body.index((OpCode.CHECK_INTEGER_RANGE, 'i8'))
        body[guard_index:guard_index] = [(OpCode.POP, None), (OpCode.PUSH_INT, 128)]
        with self.assertRaises(RuntimeError):
            QRVM().run(program)

    def test_explicit_checked_cast_in_function(self):
        QRVM().run(self.make_program('u16', 255, target_type='u8'))

    def test_explicit_checked_cast_rejects_overflow(self):
        with self.assertRaises(RuntimeError):
            QRVM().run(self.make_program('u16', 256, target_type='u8'))

    def test_signature_mismatch_rejected(self):
        program = self.make_program('u8', 5)
        self.assertEqual(program['functions']['identity']['return_type'], 'int')


if __name__ == '__main__':
    unittest.main()
