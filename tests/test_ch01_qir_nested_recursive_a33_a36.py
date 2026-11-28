"""A33-A36: nested and recursive typed QIR calls, including failure paths."""
import unittest

from frontend.quar.qir.model import (QBlock, QBranch, QFunction, QInstruction,
                                     QModule, QReturn, QType, QValue)
from frontend.quar.qir.validation import QIRValidationError
from qrvm.qir_program_backend import compile_qir_program
from qrvm.vm import QRVM


def value(name, kind="u8"):
    return QValue(name, QType(kind))


def build_chain(kind="u8", input_value=9):
    arg, copied = value("arg", kind), value("copied", kind)
    inner = QFunction("inner", QType(kind), (arg,), (QBlock("body", (QInstruction("copy", (arg,), copied),), QReturn(copied)),))
    outer_arg, called = value("outer_arg", kind), value("called", kind)
    outer = QFunction("outer", QType(kind), (outer_arg,), (QBlock("body", (QInstruction("call", (outer_arg,), called, "inner"),), QReturn(called)),))
    initial, result = value("initial", kind), value("result", kind)
    entry = QFunction("__qir_entry", QType("void"), (), (QBlock("entry", (QInstruction("const", (), initial, input_value), QInstruction("call", (initial,), result, "outer")), QReturn()),))
    return QModule("nested_calls", (entry, outer, inner))


def build_recursive(kind="u8", initial=5):
    number, zero, one = value("number", kind), value("zero", kind), value("one", kind)
    is_zero, smaller, returned = value("is_zero", "bool"), value("smaller", kind), value("returned", kind)
    fn = QFunction("countdown", QType(kind), (number,), (
        QBlock("entry", (QInstruction("const", (), zero, 0), QInstruction("eq", (number, zero), is_zero)), QBranch(is_zero, "base", "step")),
        QBlock("base", (), QReturn(zero)),
        QBlock("step", (QInstruction("const", (), one, 1), QInstruction("sub", (number, one), smaller), QInstruction("call", (smaller,), returned, "countdown")), QReturn(returned)),
    ))
    initial_value, output = value("initial", kind), value("output", kind)
    entry = QFunction("__qir_entry", QType("void"), (), (QBlock("entry", (QInstruction("const", (), initial_value, initial), QInstruction("call", (initial_value,), output, "countdown")), QReturn()),))
    return QModule("recursive_calls", (entry, fn))


class NestedRecursiveQIRTests(unittest.TestCase):
    def test_nested_calls_all_integer_widths(self):
        for kind, n in (("i8", -128), ("i16", -32768), ("i32", -(2**31)), ("i64", -(2**63)), ("i128", -(2**127)), ("u8", 255), ("u16", 65535), ("u32", 2**32-1), ("u64", 2**64-1), ("u128", 2**128-1)):
            with self.subTest(kind=kind): QRVM().run(compile_qir_program(build_chain(kind, n)))

    def test_recursive_calls_signed_and_unsigned(self):
        for kind in ("u8", "i8", "u64", "i128"):
            with self.subTest(kind=kind): QRVM().run(compile_qir_program(build_recursive(kind, 12)))

    def test_recursive_base_case(self): QRVM().run(compile_qir_program(build_recursive("u8", 0)))

    def test_nested_parameter_range_violation(self):
        from qrvm.instructions import OpCode
        program = compile_qir_program(build_chain("u8", 255)); program["instructions"][0] = (OpCode.PUSH_INT, 256)
        with self.assertRaises(RuntimeError): QRVM().run(program)

    def test_nested_return_range_violation(self):
        from qrvm.instructions import OpCode
        program = compile_qir_program(build_chain("u8", 255)); instructions = program["functions"]["inner"]["instructions"]
        index = instructions.index((OpCode.CHECK_INTEGER_RANGE, "u8")); instructions[index:index] = [(OpCode.POP, None), (OpCode.PUSH_INT, 256)]
        with self.assertRaises(RuntimeError): QRVM().run(program)

    def test_call_type_mismatch_rejected(self):
        module = build_chain("u8", 9); entry, outer, inner = module.functions
        wrong = QFunction("outer", outer.return_type, (value("outer_arg", "i16"),), outer.blocks)
        with self.assertRaises(QIRValidationError): compile_qir_program(QModule(module.name, (entry, wrong, inner)))

    def test_recursion_does_not_leak_stack(self):
        vm = QRVM(); vm.run(compile_qir_program(build_recursive("u8", 15))); self.assertEqual(vm.stack, [])

    def test_repeated_runs_reset_frames(self):
        vm = QRVM(); program = compile_qir_program(build_recursive("u8", 8)); vm.run(program); vm.run(program); self.assertEqual(vm.stack, [])


if __name__ == "__main__": unittest.main()
