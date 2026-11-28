"""A25-A26: integer copy and arithmetic across canonical widths."""
import unittest
from frontend.quar.qir.model import QBlock, QFunction, QInstruction, QModule, QReturn, QType, QValue
from qrvm.qir_program_backend import compile_qir_program
from qrvm.instructions import OpCode
from qrvm.vm import QRVM


class IntegerOperationsA25A26(unittest.TestCase):
    def program(self, kind, name, a, b=None):
        t = QType(name)
        left = QValue("left", t)
        result = QValue("result", t)
        instructions = [QInstruction("const", (), left, a)]
        if kind == "copy":
            instructions.append(QInstruction("copy", (left,), result))
        else:
            right = QValue("right", t)
            instructions.extend((QInstruction("const", (), right, b), QInstruction(kind, (left, right), result)))
        entry = QFunction("__qir_entry", QType("void"), (), (QBlock("entry", tuple(instructions), QReturn()),))
        return compile_qir_program(QModule("integer_operations", (entry,)))

    def test_copy_u128(self):
        QRVM().run(self.program("copy", "u128", 2**127))

    def test_copy_i8(self):
        QRVM().run(self.program("copy", "i8", -128))

    def test_add_u8_within_range(self):
        package = self.program("add", "u8", 100, 155)
        self.assertIn((OpCode.ADD, "u8"), package["instructions"])
        QRVM().run(package)

    def test_add_u8_overflow(self):
        with self.assertRaises(RuntimeError):
            QRVM().run(self.program("add", "u8", 255, 1))

    def test_mul_i128_overflow(self):
        with self.assertRaises(RuntimeError):
            QRVM().run(self.program("mul", "i128", 2**126, 2))

    def test_div_i64_exact(self):
        QRVM().run(self.program("div", "i64", -(2**63), 2))

    def test_mod_i16(self):
        QRVM().run(self.program("mod", "i16", -7, 3))


if __name__ == "__main__":
    unittest.main()
