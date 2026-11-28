"""A197-A208: QIR-to-QRVM call execution and frame isolation regressions."""
import unittest

from frontend.quar.qir.model import QBlock, QBranch, QFunction, QInstruction, QModule, QReturn, QType, QValue
from qrvm.qir_program_backend import compile_qir_program
from qrvm.vm import QRVM
from tests.test_ch01_qir_nested_paths_a77_a88 import execute


def v(name, kind="i32"):
    """Return a typed QIR register."""
    return QValue(name, QType(kind))


def worker(name, number):
    """Return a no-argument worker that produces one integer."""
    result = v("value")
    return QFunction(name, QType("i32"), (), (QBlock("entry", (QInstruction("const", (), result, number),), QReturn(result)),))


def entry(calls):
    """Return an entry point that prints each requested function result."""
    instructions = []
    for index, target in enumerate(calls):
        result = v(f"result_{index}")
        instructions.extend((QInstruction("call", (), result, target), QInstruction("print", (result,))))
    return QFunction("__qir_entry", QType("void"), (), (QBlock("entry", tuple(instructions), QReturn()),))


def run(calls, workers):
    """Compile and execute calls, returning printed lines after VM-state checks."""
    module = QModule("runtime_calls", (entry(calls), *workers))
    return execute(QRVM(), compile_qir_program(module)).splitlines()


class QIRCallRuntimeTests(unittest.TestCase):
    """Check that call results and frames do not leak between invocations."""

    def test_a197_one_worker(self):
        self.assertEqual(run(("a",), (worker("a", 7),)), ["7"])

    def test_a198_repeated_worker(self):
        self.assertEqual(run(("a", "a", "a"), (worker("a", 7),)), ["7"] * 3)

    def test_a199_alternating_workers(self):
        self.assertEqual(run(("a", "b", "a", "b"), (worker("a", 7), worker("b", 9))), ["7", "9", "7", "9"])

    def test_a200_negative_result(self):
        self.assertEqual(run(("a",), (worker("a", -31),)), ["-31"])

    def test_a201_zero_result(self):
        self.assertEqual(run(("a",), (worker("a", 0),)), ["0"])

    def test_a202_signed_i32_minimum(self):
        self.assertEqual(run(("a",), (worker("a", -(1 << 31)),)), [str(-(1 << 31))])

    def test_a203_signed_i32_maximum(self):
        self.assertEqual(run(("a",), (worker("a", (1 << 31) - 1),)), [str((1 << 31) - 1)])

    def test_a204_unused_worker(self):
        self.assertEqual(run(("a",), (worker("unused", 99), worker("a", 7))), ["7"])

    def test_a205_reordered_declarations(self):
        self.assertEqual(run(("b", "a"), (worker("a", 1), worker("b", 2))), ["2", "1"])

    def test_a206_many_calls(self):
        self.assertEqual(run(("a",) * 20, (worker("a", 3),)), ["3"] * 20)

    def test_a207_compilation_determinism(self):
        module = QModule("repeat", (entry(("a",)), worker("a", 42)))
        self.assertEqual(compile_qir_program(module), compile_qir_program(module))

    def test_a208_independent_vm_instances(self):
        bytecode = compile_qir_program(QModule("repeat", (entry(("a", "b")), worker("a", 4), worker("b", 5))))
        for _ in range(5):
            with self.subTest(instance=_):
                self.assertEqual(execute(QRVM(), bytecode).splitlines(), ["4", "5"])


if __name__ == "__main__":
    unittest.main()
