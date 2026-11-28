"""A27-A28: fixed-width integer comparisons in the QIR program backend."""
import unittest
from frontend.quar.qir.model import QBlock, QFunction, QInstruction, QModule, QReturn, QType, QValue
from qrvm.qir_program_backend import compile_qir_program
from qrvm.instructions import OpCode
from qrvm.vm import QRVM


class IntegerComparisonsA27A28(unittest.TestCase):
    def make_program(self, operator, left_type, left_value, right_type, right_value):
        left = QValue("left", QType(left_type))
        right = QValue("right", QType(right_type))
        result = QValue("result", QType("bool"))
        operations = (
            QInstruction("const", (), left, left_value),
            QInstruction("const", (), right, right_value),
            QInstruction(operator, (left, right), result),
            QInstruction("print", (result,), None),
        )
        entry = QFunction("__qir_entry", QType("void"), (), (QBlock("entry", operations, QReturn()),))
        return compile_qir_program(QModule("integer_comparisons", (entry,)))

    def test_i8_less(self):
        QRVM().run(self.make_program("lt", "i8", -128, "i8", 127))

    def test_u128_greater(self):
        package = self.make_program("gt", "u128", 2**127, "u128", 2**64)
        self.assertIn((OpCode.GREATER, None), package["instructions"])
        QRVM().run(package)

    def test_i128_equal(self):
        QRVM().run(self.make_program("eq", "i128", -(2**127), "i128", -(2**127)))

    def test_u16_not_equal(self):
        QRVM().run(self.make_program("ne", "u16", 10, "u16", 11))

    def test_i32_less_equal_legacy(self):
        QRVM().run(self.make_program("le", "i32", -1, "i32", 0))

    def test_mixed_integer_types_rejected(self):
        with self.assertRaises((ValueError, TypeError)):
            self.make_program("eq", "i8", 1, "u8", 1)


if __name__ == "__main__":
    unittest.main()
