"""A113-A124: QIR phi merge and loop-edge execution regressions."""
import unittest
from frontend.quar.qir.model import QBlock, QBranch, QFunction, QInstruction, QJump, QPhi, QReturn, QType, QValue, QModule
from frontend.quar.qir.validation import validate_function, QIRValidationError
from qrvm.qir_program_backend import compile_qir_program
from qrvm.vm import QRVM
from tests.test_ch01_qir_nested_paths_a77_a88 import execute


def val(name, kind='i32'):
    """Create a typed QIR value."""
    return QValue(name, QType(kind))


def program(fn):
    """Wrap a no-argument integer-returning function in a printable QIR entry."""
    result = val('printed')
    entry = QFunction('__qir_entry', QType('void'), (), (
        QBlock('entry', (QInstruction('call', (), result, fn.name), QInstruction('print', (result,))), QReturn()),
    ))
    return QModule('phi_regression', (entry, fn))


def diamond(flag, left, right):
    """Build a diamond CFG whose merge uses an edge-specific phi."""
    condition = val('condition', 'bool')
    l, r, chosen = val('left_value'), val('right_value'), val('chosen')
    return QFunction('choose', QType('i32'), (), (
        QBlock('entry', (QInstruction('const', (), condition, flag),), QBranch(condition, 'left', 'right')),
        QBlock('left', (QInstruction('const', (), l, left),), QJump('merge')),
        QBlock('right', (QInstruction('const', (), r, right),), QJump('merge')),
        QBlock('merge', (), QReturn(chosen), (QPhi(chosen, (('left', l), ('right', r))),)),
    ))


def swapping_loop(count):
    """Create a loop with simultaneous phi copies that swap two variables."""
    z, one, eleven, twenty_two = (val(n) for n in ('zero', 'one', 'eleven', 'twenty_two'))
    i, a, b, next_i = (val(n) for n in ('i', 'a', 'b', 'next_i'))
    n, more = val('n'), val('more', 'bool')
    return QFunction('swap_loop', QType('i32'), (), (
        QBlock('entry', (
            QInstruction('const', (), z, 0), QInstruction('const', (), one, 1),
            QInstruction('const', (), eleven, 11), QInstruction('const', (), twenty_two, 22),
            QInstruction('const', (), n, count)), QJump('head')),
        QBlock('head', (QInstruction('lt', (i, n), more),), QBranch(more, 'body', 'exit'), (
            QPhi(i, (('entry', z), ('body', next_i))),
            QPhi(a, (('entry', eleven), ('body', b))),
            QPhi(b, (('entry', twenty_two), ('body', a))),
        )),
        QBlock('body', (QInstruction('add', (i, one), next_i),), QJump('head')),
        QBlock('exit', (), QReturn(a)),
    ))


class PhiExecutionTests(unittest.TestCase):
    def run_fn(self, fn, vm=None):
        """Compile and execute a QIR function through QRVM."""
        return execute(vm or QRVM(), compile_qir_program(program(fn)))

    def test_a113_left_edge(self):
        self.assertEqual(self.run_fn(diamond(True, 17, 29)), '17')

    def test_a114_right_edge(self):
        self.assertEqual(self.run_fn(diamond(False, 17, 29)), '29')

    def test_a115_left_negative_boundary(self):
        self.assertEqual(self.run_fn(diamond(True, -(1 << 31), (1 << 31) - 1)), str(-(1 << 31)))

    def test_a116_right_positive_boundary(self):
        self.assertEqual(self.run_fn(diamond(False, -(1 << 31), (1 << 31) - 1)), str((1 << 31) - 1))

    def test_a117_zero_iteration_loop(self):
        self.assertEqual(self.run_fn(swapping_loop(0)), '11')

    def test_a118_one_iteration_loop(self):
        self.assertEqual(self.run_fn(swapping_loop(1)), '22')

    def test_a119_even_iteration_loop(self):
        self.assertEqual(self.run_fn(swapping_loop(8)), '11')

    def test_a120_odd_iteration_loop(self):
        self.assertEqual(self.run_fn(swapping_loop(9)), '22')

    def test_a121_phi_compilation_determinism(self):
        module = program(swapping_loop(3))
        self.assertEqual(compile_qir_program(module), compile_qir_program(module))

    def test_a122_shared_vm_isolation(self):
        vm = QRVM()
        for count in (0, 1, 2, 3, 4, 1, 0):
            with self.subTest(count=count):
                self.assertEqual(self.run_fn(swapping_loop(count), vm), '11' if count % 2 == 0 else '22')

    def test_a123_missing_phi_edge_rejected(self):
        fn = diamond(True, 1, 2)
        merge = fn.blocks[-1]
        bad = QBlock(merge.label, merge.instructions, merge.terminator,
                     (QPhi(val('chosen'), (('left', val('left_value')),)),))
        malformed = QFunction(fn.name, fn.return_type, fn.parameters, fn.blocks[:-1] + (bad,))
        with self.assertRaisesRegex(QIRValidationError, 'incoming edges'):
            validate_function(malformed)

    def test_a124_wrong_phi_type_rejected(self):
        fn = diamond(True, 1, 2)
        merge = fn.blocks[-1]
        bad = QBlock(merge.label, merge.instructions, merge.terminator,
                     (QPhi(val('chosen'), (('left', val('left_value')), ('right', val('right_value', 'i64')))),))
        malformed = QFunction(fn.name, fn.return_type, fn.parameters, fn.blocks[:-1] + (bad,))
        with self.assertRaises(QIRValidationError):
            validate_function(malformed)


if __name__ == '__main__':
    unittest.main()
