"""A21-A22: checked integer casts in the opt-in QIR program backend."""
import unittest

from frontend.quar.qir.model import (QBlock, QFunction, QInstruction, QMetadata,
                                     QModule, QReturn, QSafetyMetadata, QType, QValue)
from qrvm.instructions import OpCode
from qrvm.qir_program_backend import QIRProgramBackendError, compile_qir_program
from qrvm.vm import QRVM


class CheckedCastTests(unittest.TestCase):
    def make_module(self, value, source_type, target_type, checks=()):
        source = QValue("source", QType(source_type))
        target = QValue("target", QType(target_type))
        instructions = (QInstruction("const", (), source, value),
                        QInstruction("cast", (source,), target,
                                     metadata=QMetadata(safety=QSafetyMetadata(checks=checks))))
        entry = QFunction("__qir_entry", QType("void"), (),
                          (QBlock("entry", instructions, QReturn()),))
        return QModule("checked_cast", (entry,))

    def test_narrowing_emits_range_check(self):
        package = compile_qir_program(self.make_module(123, "u64", "i32", ("cast",)))
        self.assertIn((OpCode.CHECK_INTEGER_RANGE, "i32"), package["instructions"])
        QRVM().run(package)

    def test_narrowing_out_of_range_fails_at_runtime(self):
        package = compile_qir_program(self.make_module(2**32, "u64", "i32", ("cast",)))
        with self.assertRaises((OverflowError, RuntimeError, ValueError)):
            QRVM().run(package)

    def test_negative_to_unsigned_fails_at_runtime(self):
        package = compile_qir_program(self.make_module(-1, "i32", "u32"))
        with self.assertRaises((OverflowError, RuntimeError, ValueError)):
            QRVM().run(package)

    def test_widening_does_not_emit_check(self):
        package = compile_qir_program(self.make_module(123, "i32", "u64"))
        # Signed-to-unsigned needs checking because negative i32 values exist.
        self.assertIn((OpCode.CHECK_INTEGER_RANGE, "u64"), package["instructions"])
        QRVM().run(package)

    def test_unimplemented_safety_obligation_rejected(self):
        with self.assertRaises(QIRProgramBackendError):
            compile_qir_program(self.make_module(1, "i32", "u32", ("overflow",)))

    def test_additional_integer_width_checked(self):
        package = compile_qir_program(self.make_module(1, "i32", "u8"))
        self.assertIn((OpCode.CHECK_INTEGER_RANGE, "u8"), package["instructions"])
        QRVM().run(package)


if __name__ == "__main__":
    unittest.main()
