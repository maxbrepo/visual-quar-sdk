"""A77-A88: typed QIR nested branches, calls, and QRVM state regressions."""
import contextlib
import io
import unittest

from frontend.quar.qir.model import QBlock, QBranch, QFunction, QInstruction, QJump, QModule, QReturn, QType, QValue
from qrvm.qir_program_backend import compile_qir_program
from qrvm.vm import QRVM


def typed(name, kind):
    """Return a named QIR value with an explicit integer or boolean type."""
    return QValue(name, QType(kind))


def nested_module(kind, first, second, threshold, operator='lt'):
    """Create two sequential decisions; return 10, 20, or 30."""
    a, b, limit = typed('a', kind), typed('b', kind), typed('limit', kind)
    first_condition, second_condition = typed('c1', 'bool'), typed('c2', 'bool')
    v10, v20, v30 = (typed('v10', 'i32'), typed('v20', 'i32'), typed('v30', 'i32'))
    blocks = (
        QBlock('start', (
            QInstruction('const', (), a, first),
            QInstruction('const', (), b, second),
            QInstruction('const', (), limit, threshold),
            QInstruction(operator, (a, limit), first_condition),
        ), QBranch(first_condition, 'first_true', 'first_false')),
        QBlock('first_true', (
            QInstruction(operator, (b, limit), second_condition),
        ), QBranch(second_condition, 'both_true', 'only_first')),
        QBlock('first_false', (QInstruction('const', (), v30, 30),), QJump('return_30')),
        QBlock('both_true', (QInstruction('const', (), v10, 10),), QJump('return_10')),
        QBlock('only_first', (QInstruction('const', (), v20, 20),), QJump('return_20')),
        QBlock('return_10', (), QReturn(v10)),
        QBlock('return_20', (), QReturn(v20)),
        QBlock('return_30', (), QReturn(v30)),
    )
    classifier = QFunction('classifier', QType('i32'), (), blocks)
    result = typed('result', 'i32')
    entry = QFunction('__qir_entry', QType('void'), (), (
        QBlock('entry', (
            QInstruction('call', (), result, 'classifier'),
            QInstruction('print', (result,)),
        ), QReturn()),
    ))
    return QModule('nested_paths', (entry, classifier))


def execute(vm, bytecode):
    """Execute compiled QIR and assert the VM has no leftover call state."""
    output = io.StringIO()
    with contextlib.redirect_stdout(output):
        vm.run(bytecode)
    if vm.stack or vm.call_frames or vm.last_diagnostic is not None:
        raise AssertionError('VM state was not clean after execution')
    return output.getvalue().strip()


class NestedQIRPathsTests(unittest.TestCase):
    def check(self, kind, first, second, threshold, expected, operator='lt'):
        """Compile and run one nested branch case, checking its result."""
        module = nested_module(kind, first, second, threshold, operator)
        self.assertEqual(execute(QRVM(), compile_qir_program(module)), str(expected))

    def test_a77_signed_both_true(self):
        for kind in ('i8', 'i16', 'i32', 'i64', 'i128'):
            with self.subTest(kind=kind):
                self.check(kind, -2, -1, 0, 10)

    def test_a78_signed_only_first_true(self):
        for kind in ('i8', 'i16', 'i32', 'i64', 'i128'):
            with self.subTest(kind=kind):
                self.check(kind, -1, 0, 0, 20)

    def test_a79_signed_first_false(self):
        for kind in ('i8', 'i16', 'i32', 'i64', 'i128'):
            with self.subTest(kind=kind):
                self.check(kind, 0, -1, 0, 30)

    def test_a80_unsigned_both_true(self):
        for bits in (8, 16, 32, 64, 128):
            with self.subTest(bits=bits):
                self.check(f'u{bits}', 0, 1, (1 << bits) - 1, 10)

    def test_a81_unsigned_only_first_true(self):
        for bits in (8, 16, 32, 64, 128):
            with self.subTest(bits=bits):
                self.check(f'u{bits}', 0, (1 << bits) - 1, (1 << bits) - 1, 20)

    def test_a82_unsigned_first_false(self):
        for bits in (8, 16, 32, 64, 128):
            with self.subTest(bits=bits):
                self.check(f'u{bits}', (1 << bits) - 1, 0, (1 << bits) - 1, 30)

    def test_a83_signed_minimum(self):
        for bits in (8, 16, 32, 64, 128):
            with self.subTest(bits=bits):
                self.check(f'i{bits}', -(1 << (bits - 1)), -1, 0, 10)

    def test_a84_signed_maximum(self):
        for bits in (8, 16, 32, 64, 128):
            with self.subTest(bits=bits):
                maximum = (1 << (bits - 1)) - 1
                self.check(f'i{bits}', maximum, 0, maximum, 30)

    def test_a85_equality_both_true(self):
        for kind in ('i8', 'i32', 'u64', 'u128'):
            with self.subTest(kind=kind):
                self.check(kind, 7, 7, 7, 10, 'eq')

    def test_a86_equality_only_first_true(self):
        for kind in ('i8', 'i32', 'u64', 'u128'):
            with self.subTest(kind=kind):
                self.check(kind, 7, 8, 7, 20, 'eq')

    def test_a87_repeatability_on_same_vm(self):
        vm = QRVM()
        cases = (('i8', -2, -1, 0, 10), ('u128', 0, 1, 2, 10), ('i64', 0, -1, 0, 30))
        for _ in range(3):
            for kind, a, b, limit, expected in cases:
                with self.subTest(kind=kind, a=a):
                    bytecode = compile_qir_program(nested_module(kind, a, b, limit))
                    self.assertEqual(execute(vm, bytecode), str(expected))

    def test_a88_deterministic_compilation_and_isolated_vms(self):
        module = nested_module('u128', 0, (1 << 128) - 1, (1 << 128) - 1)
        first = compile_qir_program(module)
        second = compile_qir_program(module)
        self.assertEqual(first, second)
        self.assertEqual(execute(QRVM(), first), '20')
        self.assertEqual(execute(QRVM(), second), '20')


if __name__ == '__main__':
    unittest.main()
