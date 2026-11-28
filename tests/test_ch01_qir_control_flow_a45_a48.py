"""A45-A48: focused typed QIR control-flow and call regression tests."""
import contextlib
import io
import unittest

from frontend.quar.qir.model import QBlock, QBranch, QFunction, QInstruction, QModule, QReturn, QType, QValue
from qrvm.qir_program_backend import compile_qir_program
from qrvm.vm import QRVM


def v(name, kind):
    return QValue(name, QType(kind))


def branch_program(kind, number, threshold):
    arg = v("arg", kind)
    bound = v("bound", kind)
    flag = v("flag", "bool")
    low = v("low", "i32")
    high = v("high", "i32")
    fn = QFunction("classify", QType("i32"), (arg,), (
        QBlock("start", (
            QInstruction("const", (), bound, threshold),
            QInstruction("lt", (arg, bound), flag),
        ), QBranch(flag, "low", "high")),
        QBlock("low", (QInstruction("const", (), low, 1),), QReturn(low)),
        QBlock("high", (QInstruction("const", (), high, 2),), QReturn(high)),
    ))
    initial = v("initial", kind)
    result = v("result", "i32")
    entry = QFunction("__qir_entry", QType("void"), (), (
        QBlock("entry", (
            QInstruction("const", (), initial, number),
            QInstruction("call", (initial,), result, "classify"),
            QInstruction("print", (result,)),
        ), QReturn()),
    ))
    return QModule("typed_branches", (entry, fn))


class TypedControlFlowTests(unittest.TestCase):
    def run_case(self, kind, number, threshold, expected):
        vm = QRVM()
        output = io.StringIO()
        with contextlib.redirect_stdout(output):
            vm.run(compile_qir_program(branch_program(kind, number, threshold)))
        self.assertEqual(output.getvalue().strip(), str(expected))
        self.assertEqual(vm.call_frames, [])
        self.assertEqual(vm.stack, [])

    def test_signed_branch_true(self):
        self.run_case("i8", -128, 0, 1)

    def test_signed_branch_false(self):
        self.run_case("i128", 2**127 - 1, 0, 2)

    def test_unsigned_branch_true(self):
        self.run_case("u64", 0, 2**64 - 1, 1)

    def test_unsigned_branch_false(self):
        self.run_case("u128", 2**128 - 1, 2**128 - 1, 2)

    def test_equal_boundary_uses_false_branch(self):
        self.run_case("u8", 255, 255, 2)

    def test_multiple_types_and_paths_on_same_vm(self):
        vm = QRVM()
        for kind, number, threshold, expected in (
            ("i16", -1, 0, "1"), ("u16", 10, 10, "2"),
            ("i32", -2147483648, 0, "1"), ("u32", 4294967295, 1, "2"),
        ):
            with self.subTest(kind=kind):
                output = io.StringIO()
                with contextlib.redirect_stdout(output):
                    vm.run(compile_qir_program(branch_program(kind, number, threshold)))
                self.assertEqual(output.getvalue().strip(), expected)
                self.assertEqual(vm.call_frames, [])


if __name__ == "__main__":
    unittest.main()
