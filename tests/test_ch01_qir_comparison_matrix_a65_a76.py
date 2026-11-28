"""A65-A76: QIR integer comparison and CFG regression coverage (stdlib only)."""
import contextlib
import io
import unittest

from frontend.quar.qir.model import (
    QBlock, QBranch, QFunction, QInstruction, QJump, QModule,
    QReturn, QType, QValue,
)
from qrvm.qir_program_backend import compile_qir_program
from qrvm.vm import QRVM


def value(name, kind):
    """Create a named QIR value with its explicit type."""
    return QValue(name, QType(kind))


def comparison_program(kind, left, right, operator, *, jump=False):
    """Build a QIR module that prints 1 for true and 0 for false."""
    lhs, rhs = value('lhs', kind), value('rhs', kind)
    condition = value('condition', 'bool')
    yes, no = value('yes', 'i32'), value('no', 'i32')
    blocks = [
        QBlock('start', (
            QInstruction('const', (), lhs, left),
            QInstruction('const', (), rhs, right),
            QInstruction(operator, (lhs, rhs), condition),
        ), QBranch(condition, 'true', 'false')),
        QBlock('true', (QInstruction('const', (), yes, 1),), QJump('done_true') if jump else QReturn(yes)),
        QBlock('false', (QInstruction('const', (), no, 0),), QJump('done_false') if jump else QReturn(no)),
    ]
    if jump:
        blocks.extend((
            QBlock('done_true', (), QReturn(yes)),
            QBlock('done_false', (), QReturn(no)),
        ))
    classifier = QFunction('classifier', QType('i32'), (), tuple(blocks))
    result = value('result', 'i32')
    entry = QFunction('__qir_entry', QType('void'), (), (
        QBlock('entry', (
            QInstruction('call', (), result, 'classifier'),
            QInstruction('print', (result,)),
        ), QReturn()),
    ))
    return QModule('comparison_matrix', (entry, classifier))


def run_bytecode(vm, bytecode):
    """Execute bytecode and return its output while checking VM cleanup."""
    output = io.StringIO()
    with contextlib.redirect_stdout(output):
        vm.run(bytecode)
    if vm.stack or vm.call_frames or vm.last_diagnostic is not None:
        raise AssertionError('QRVM retained state or diagnostics after execution')
    return output.getvalue().strip()


class QIRComparisonMatrixTests(unittest.TestCase):
    OPERATORS = {
        'eq': lambda a, b: a == b,
        'ne': lambda a, b: a != b,
        'lt': lambda a, b: a < b,
        'le': lambda a, b: a <= b,
        'gt': lambda a, b: a > b,
        'ge': lambda a, b: a >= b,
    }

    def assert_matrix(self, kind, pairs, operator, *, jump=False):
        for left, right in pairs:
            with self.subTest(kind=kind, operator=operator, left=left, right=right, jump=jump):
                program = comparison_program(kind, left, right, operator, jump=jump)
                compiled = compile_qir_program(program)
                expected = '1' if self.OPERATORS[operator](left, right) else '0'
                self.assertEqual(run_bytecode(QRVM(), compiled), expected)

    def test_a65_signed_eq(self):
        for bits in (8, 16, 32, 64, 128):
            self.assert_matrix(f'i{bits}', ((-1, -1), (-1, 0), (0, 0)), 'eq')

    def test_a66_signed_ne(self):
        for bits in (8, 16, 32, 64, 128):
            self.assert_matrix(f'i{bits}', ((-1, -1), (-1, 0), (0, 1)), 'ne')

    def test_a67_signed_lt(self):
        for bits in (8, 16, 32, 64, 128):
            minimum = -(1 << (bits - 1))
            self.assert_matrix(f'i{bits}', ((minimum, minimum + 1), (0, 0), (1, 0)), 'lt')

    def test_a68_signed_le(self):
        for bits in (8, 16, 32, 64, 128):
            maximum = (1 << (bits - 1)) - 1
            self.assert_matrix(f'i{bits}', ((maximum - 1, maximum), (maximum, maximum), (maximum, maximum - 1)), 'le')

    def test_a69_signed_gt(self):
        for bits in (8, 16, 32, 64, 128):
            self.assert_matrix(f'i{bits}', ((1, 0), (0, 0), (-1, 0)), 'gt')

    def test_a70_signed_ge(self):
        for bits in (8, 16, 32, 64, 128):
            self.assert_matrix(f'i{bits}', ((1, 0), (0, 0), (-1, 0)), 'ge')

    def test_a71_unsigned_eq(self):
        for bits in (8, 16, 32, 64, 128):
            maximum = (1 << bits) - 1
            self.assert_matrix(f'u{bits}', ((0, 0), (maximum, maximum), (0, maximum)), 'eq')

    def test_a72_unsigned_ne(self):
        for bits in (8, 16, 32, 64, 128):
            maximum = (1 << bits) - 1
            self.assert_matrix(f'u{bits}', ((0, 0), (maximum, maximum), (0, maximum)), 'ne')

    def test_a73_unsigned_lt(self):
        for bits in (8, 16, 32, 64, 128):
            maximum = (1 << bits) - 1
            self.assert_matrix(f'u{bits}', ((0, maximum), (maximum, maximum), (maximum, 0)), 'lt')

    def test_a74_unsigned_le(self):
        for bits in (8, 16, 32, 64, 128):
            maximum = (1 << bits) - 1
            self.assert_matrix(f'u{bits}', ((0, maximum), (maximum, maximum), (maximum, 0)), 'le')

    def test_a75_unsigned_gt(self):
        for bits in (8, 16, 32, 64, 128):
            maximum = (1 << bits) - 1
            self.assert_matrix(f'u{bits}', ((0, maximum), (maximum, maximum), (maximum, 0)), 'gt')

    def test_a76_unsigned_ge_and_jump_paths(self):
        for bits in (8, 16, 32, 64, 128):
            maximum = (1 << bits) - 1
            self.assert_matrix(f'u{bits}', ((0, maximum), (maximum, maximum), (maximum, 0)), 'ge', jump=True)

    def test_repeatability_on_one_vm(self):
        vm = QRVM()
        cases = (('i8', -1, 0, 'lt'), ('u128', (1 << 128) - 1, 0, 'gt'), ('i64', 0, 0, 'eq'))
        compiled = [(compile_qir_program(comparison_program(*case)), case) for case in cases]
        for _ in range(3):
            for bytecode, (kind, left, right, operator) in compiled:
                with self.subTest(kind=kind, operator=operator):
                    self.assertEqual(run_bytecode(vm, bytecode), '1')

    def test_compilation_determinism(self):
        for kind, left, right, operator in (('i128', -(1 << 127), 0, 'le'), ('u128', (1 << 128) - 1, 0, 'ge')):
            with self.subTest(kind=kind):
                program = comparison_program(kind, left, right, operator, jump=True)
                self.assertEqual(compile_qir_program(program), compile_qir_program(program))


if __name__ == '__main__':
    unittest.main()
