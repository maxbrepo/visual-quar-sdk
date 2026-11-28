"""A233-A244: executable void calls, parameter passing, and call-frame side effects."""
import unittest

from frontend.quar.qir.model import QBlock, QBranch, QFunction, QInstruction, QModule, QReturn, QType, QValue
from qrvm.qir_program_backend import compile_qir_program
from qrvm.vm import QRVM
from tests.test_ch01_qir_nested_paths_a77_a88 import execute


def v(name, kind="i32"):
    """Construct a typed SSA register."""
    return QValue(name, QType(kind))


def sink():
    """Print one i32 argument, then return void."""
    argument = v("argument")
    return QFunction("sink", QType("void"), (argument,), (
        QBlock("entry", (QInstruction("print", (argument,)),), QReturn()),
    ))


def forwarder():
    """Forward one argument through a second void call frame."""
    argument = v("argument")
    return QFunction("forwarder", QType("void"), (argument,), (
        QBlock("entry", (QInstruction("call_void", (argument,), None, "sink"),), QReturn()),
    ))


def chooser():
    """Route a boolean and an integer to a void sink in either branch."""
    flag, argument = v("flag", "bool"), v("argument")
    return QFunction("chooser", QType("void"), (flag, argument), (
        QBlock("entry", (), QBranch(flag, "yes", "no")),
        QBlock("yes", (QInstruction("call_void", (argument,), None, "sink"),), QReturn()),
        QBlock("no", (QInstruction("call_void", (argument,), None, "sink"),), QReturn()),
    ))


def build(calls, target="sink"):
    """Create a void entry point that makes typed calls and prints a final marker."""
    instructions = []
    for index, (flag, number) in enumerate(calls):
        argument = v(f"argument_{index}")
        instructions.append(QInstruction("const", (), argument, number))
        operands = (argument,)
        if target == "chooser":
            condition = v(f"condition_{index}", "bool")
            instructions.append(QInstruction("const", (), condition, flag))
            operands = (condition, argument)
        instructions.append(QInstruction("call_void", operands, None, target))
    marker = v("marker")
    instructions.extend((QInstruction("const", (), marker, 999), QInstruction("print", (marker,))))
    entry = QFunction("__qir_entry", QType("void"), (), (
        QBlock("entry", tuple(instructions), QReturn()),
    ))
    return QModule("void_call_frames", (entry, sink(), forwarder(), chooser()))


def run(calls, target="sink", vm=None):
    """Compile and execute while asserting clean QRVM state."""
    return execute(vm if vm is not None else QRVM(), compile_qir_program(build(calls, target))).splitlines()


class QIRVoidCallExecutionTests(unittest.TestCase):
    def test_a233_no_void_calls(self):
        self.assertEqual(run([]), ["999"])

    def test_a234_single_void_call(self):
        self.assertEqual(run([(True, 17)]), ["17", "999"])

    def test_a235_negative_argument(self):
        self.assertEqual(run([(False, -71)]), ["-71", "999"])

    def test_a236_signed_i32_minimum(self):
        self.assertEqual(run([(True, -(1 << 31))]), [str(-(1 << 31)), "999"])

    def test_a237_signed_i32_maximum(self):
        self.assertEqual(run([(False, (1 << 31) - 1)]), [str((1 << 31) - 1), "999"])

    def test_a238_sequential_void_calls(self):
        self.assertEqual(run([(True, 3), (False, 5), (True, 8)]), ["3", "5", "8", "999"])

    def test_a239_nested_void_call(self):
        self.assertEqual(run([(True, 42)], "forwarder"), ["42", "999"])

    def test_a240_nested_void_calls_repeated(self):
        self.assertEqual(run([(True, 4), (True, -4), (True, 0)], "forwarder"), ["4", "-4", "0", "999"])

    def test_a241_void_call_true_branch(self):
        self.assertEqual(run([(True, 23)], "chooser"), ["23", "999"])

    def test_a242_void_call_false_branch(self):
        self.assertEqual(run([(False, 29)], "chooser"), ["29", "999"])

    def test_a243_same_vm_across_void_call_modules(self):
        vm = QRVM()
        self.assertEqual(run([(True, 6)], "forwarder", vm), ["6", "999"])
        self.assertEqual(run([(False, 7), (True, 9)], "chooser", vm), ["7", "9", "999"])

    def test_a244_bytecode_reusable_across_vm_instances(self):
        bytecode = compile_qir_program(build([(True, 11), (False, 12)], "chooser"))
        self.assertEqual([execute(QRVM(), bytecode).splitlines() for _ in range(3)],
                         [["11", "12", "999"]] * 3)


if __name__ == "__main__":
    unittest.main()
