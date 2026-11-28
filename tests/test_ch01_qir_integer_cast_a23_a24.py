"""A23-A24: canonical integer widths and checked QIR-to-QRVM casts."""
import unittest

from frontend.quar.qir.model import QBlock, QFunction, QInstruction, QModule, QReturn, QType, QValue
from qrvm.qir_program_backend import QIRProgramBackendError, compile_qir_program
from frontend.quar.qir.validation import QIRValidationError
from qrvm.instructions import OpCode
from qrvm.vm import QRVM


class QIRIntegerCastWidthsTests(unittest.TestCase):
    def package(self, value, source_name, target_name):
        source = QValue('source', QType(source_name))
        target = QValue('target', QType(target_name))
        instructions = (QInstruction('const', (), source, value), QInstruction('cast', (source,), target))
        entry = QFunction('__qir_entry', QType('void'), (), (QBlock('entry', instructions, QReturn()),))
        return compile_qir_program(QModule('cast_widths', (entry,)))

    def test_narrowing_i128_to_i8_passes(self):
        package = self.package(127, 'i128', 'i8')
        self.assertIn((OpCode.CHECK_INTEGER_RANGE, 'i8'), package['instructions'])
        QRVM().run(package)

    def test_narrowing_i128_to_i8_overflow(self):
        with self.assertRaises(RuntimeError):
            QRVM().run(self.package(128, 'i128', 'i8'))

    def test_negative_to_u8_overflow(self):
        with self.assertRaises(RuntimeError):
            QRVM().run(self.package(-1, 'i16', 'u8'))

    def test_widening_u8_to_u128_without_check(self):
        package = self.package(255, 'u8', 'u128')
        self.assertNotIn((OpCode.CHECK_INTEGER_RANGE, 'u128'), package['instructions'])
        QRVM().run(package)

    def test_source_constant_out_of_range_rejected(self):
        with self.assertRaises((QIRProgramBackendError, QIRValidationError)):
            self.package(256, 'u8', 'u16')

    def test_signed_source_constant_out_of_range_rejected(self):
        with self.assertRaises((QIRProgramBackendError, QIRValidationError)):
            self.package(-129, 'i8', 'i16')

    def test_non_integer_cast_rejected(self):
        with self.assertRaises((QIRProgramBackendError, ValueError)):
            self.package(1, 'i32', 'f64')

    def test_unsigned_128_to_signed_64_overflow(self):
        with self.assertRaises(RuntimeError):
            QRVM().run(self.package(2**64, 'u128', 'i64'))


if __name__ == '__main__':
    unittest.main()
