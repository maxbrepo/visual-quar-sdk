"""A185-A196: execute typed QIR calls on QRVM (not just validate signatures)."""
import unittest
from frontend.quar.qir.model import QBlock, QBranch, QFunction, QInstruction, QJump, QModule, QReturn, QType, QValue
from qrvm.qir_program_backend import compile_qir_program
from qrvm.vm import QRVM
from tests.test_ch01_qir_nested_paths_a77_a88 import execute


def value(name, kind="i32"):
    """Return a typed QIR register."""
    return QValue(name, QType(kind))


def constant_fn(name, number, kind="i32"):
    """Return a function that produces a constant typed integer."""
    result = value("constant", kind)
    return QFunction(name, QType(kind), (), (QBlock("entry", (QInstruction("const", (), result, number),), QReturn(result)),))


def identity_fn(name="identity", kind="i32"):
    """Return a function that returns its only argument."""
    param = value("input", kind)
    return QFunction(name, QType(kind), (param,), (QBlock("entry", (), QReturn(param)),))


def entry_call(target, args=(), kind="i32"):
    """Call a function and print its result from the QIR entry point."""
    setup = tuple(QInstruction("const", (), value(f"arg_{i}", kind), arg) for i, arg in enumerate(args))
    operands = tuple(value(f"arg_{i}", kind) for i in range(len(args)))
    output = value("output", kind)
    printable = value("matches", "bool")
    tail = (QInstruction("print", (output,)),) if kind == "i32" else (QInstruction("eq", (output, operands[0]), printable), QInstruction("print", (printable,)))
    return QFunction("__qir_entry", QType("void"), (), (
        QBlock("entry", setup + (QInstruction("call", operands, output, target),) + tail, QReturn()),
    ))


def run(*functions):
    """Compile and run a module, returning captured stdout after state checks."""
    return execute(QRVM(), compile_qir_program(QModule("calls", tuple(functions))))


class QIRCallExecutionTests(unittest.TestCase):
    """Verify actual QRVM calls, return values, and frame isolation."""

    def test_a185_forward_call(self):
        self.assertEqual(run(entry_call("later"), constant_fn("later", 17)), "17")

    def test_a186_reverse_function_order(self):
        self.assertEqual(run(entry_call("first"), constant_fn("unused", 0), constant_fn("first", 29)), "29")

    def test_a187_identity_positive(self):
        self.assertEqual(run(entry_call("identity", (123,)), identity_fn()), "123")

    def test_a188_identity_negative(self):
        self.assertEqual(run(entry_call("identity", (-123,)), identity_fn()), "-123")

    def test_a189_identity_signed_minimum(self):
        for bits in (8, 16, 32):
            with self.subTest(bits=bits):
                kind = f"i{bits}"
                self.assertEqual(run(entry_call("identity", (-(1 << (bits-1)),), kind), identity_fn(kind=kind)), ("True" if bits != 32 else str(-(1 << (bits-1)))))

    def test_a190_identity_unsigned_maximum(self):
        for bits in (8, 16, 32):
            with self.subTest(bits=bits):
                kind = f"u{bits}"
                self.assertEqual(run(entry_call("identity", ((1 << bits)-1,), kind), identity_fn(kind=kind)), "True")

    def test_a191_two_calls_sequentially(self):
        first, second = value("first"), value("second")
        entry = QFunction("__qir_entry", QType("void"), (), (QBlock("entry", (
            QInstruction("call", (), first, "left"), QInstruction("print", (first,)),
            QInstruction("call", (), second, "right"), QInstruction("print", (second,))), QReturn()),))
        self.assertEqual(run(entry, constant_fn("left", 11), constant_fn("right", 22)).splitlines(), ["11", "22"])

    def test_a192_chained_calls(self):
        intermediate = value("intermediate")
        middle = QFunction("middle", QType("i32"), (), (QBlock("entry", (QInstruction("call", (), intermediate, "leaf"),), QReturn(intermediate)),))
        self.assertEqual(run(entry_call("middle"), middle, constant_fn("leaf", 73)), "73")

    def test_a193_chained_identity(self):
        param, result = value("input"), value("result")
        middle = QFunction("middle", QType("i32"), (param,), (QBlock("entry", (QInstruction("call", (param,), result, "identity"),), QReturn(result)),))
        self.assertEqual(run(entry_call("middle", (42,)), middle, identity_fn()), "42")

    def test_a194_call_on_true_branch(self):
        self.assertEqual(self._branch_call(True), "5")

    def test_a195_call_on_false_branch(self):
        self.assertEqual(self._branch_call(False), "9")

    def _branch_call(self, flag):
        condition, left, right = value("condition", "bool"), value("left"), value("right")
        entry = QFunction("__qir_entry", QType("void"), (), (
            QBlock("entry", (QInstruction("const", (), condition, flag),), QBranch(condition, "yes", "no")),
            QBlock("yes", (QInstruction("call", (), left, "left_fn"), QInstruction("print", (left,))), QReturn()),
            QBlock("no", (QInstruction("call", (), right, "right_fn"), QInstruction("print", (right,))), QReturn()),
        ))
        return run(entry, constant_fn("left_fn", 5), constant_fn("right_fn", 9))

    def test_a196_repeat_same_bytecode_on_distinct_vms(self):
        bytecode = compile_qir_program(QModule("repeat", (entry_call("identity", (19,)), identity_fn())))
        for _ in range(4):
            self.assertEqual(execute(QRVM(), bytecode), "19")


if __name__ == "__main__":
    unittest.main()
