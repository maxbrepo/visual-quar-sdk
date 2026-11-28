"""A209-A220: interprocedural QIR/QRVM calls across branches and phi joins."""
import unittest

from frontend.quar.qir.model import QBlock, QBranch, QFunction, QInstruction, QJump, QModule, QPhi, QReturn, QType, QValue
from qrvm.qir_program_backend import compile_qir_program
from qrvm.vm import QRVM
from tests.test_ch01_qir_nested_paths_a77_a88 import execute


def v(name, kind='i32'):
    """Create an explicitly typed QIR value."""
    return QValue(name, QType(kind))


def identity():
    """Return a callee whose argument is returned unchanged."""
    arg = v('arg')
    return QFunction('identity', QType('i32'), (arg,), (QBlock('entry', (), QReturn(arg)),))


def choose():
    """Return a callee with a parameter-driven diamond and phi join."""
    flag = v('flag', 'bool')
    left, right, merged = v('left'), v('right'), v('merged')
    return QFunction('choose', QType('i32'), (flag,), (
        QBlock('entry', (), QBranch(flag, 'yes', 'no')),
        QBlock('yes', (QInstruction('const', (), left, 13),), QJump('merge')),
        QBlock('no', (QInstruction('const', (), right, 29),), QJump('merge')),
        QBlock('merge', (), QReturn(merged), (QPhi(merged, (('yes', left), ('no', right))),)),
    ))


def entry(flags, *, via_identity=False):
    """Return an entry point that calls a branch-and-phi callee repeatedly."""
    instructions = []
    for index, flag in enumerate(flags):
        condition, selected = v(f'flag_{index}', 'bool'), v(f'selected_{index}')
        instructions.extend((QInstruction('const', (), condition, flag),
                             QInstruction('call', (condition,), selected, 'choose')))
        if via_identity:
            forwarded = v(f'forwarded_{index}')
            instructions.append(QInstruction('call', (selected,), forwarded, 'identity'))
            selected = forwarded
        instructions.append(QInstruction('print', (selected,)))
    return QFunction('__qir_entry', QType('void'), (), (QBlock('entry', tuple(instructions), QReturn()),))


def run(flags, *, via_identity=False, vm=None):
    """Compile and execute an interprocedural module with a clean VM state."""
    functions = (entry(flags, via_identity=via_identity), choose())
    if via_identity:
        functions += (identity(),)
    return execute(vm or QRVM(), compile_qir_program(QModule('interprocedural_cfg', functions))).splitlines()


class QIRInterproceduralCFGTests(unittest.TestCase):
    """Exercise actual call frames and phi selection across function boundaries."""

    def test_a209_true_branch_phi(self):
        self.assertEqual(run((True,)), ['13'])

    def test_a210_false_branch_phi(self):
        self.assertEqual(run((False,)), ['29'])

    def test_a211_true_then_false(self):
        self.assertEqual(run((True, False)), ['13', '29'])

    def test_a212_false_then_true(self):
        self.assertEqual(run((False, True)), ['29', '13'])

    def test_a213_alternating_branch_frames(self):
        flags = (True, False) * 8
        self.assertEqual(run(flags), ['13', '29'] * 8)

    def test_a214_repeated_true_branch(self):
        self.assertEqual(run((True,) * 12), ['13'] * 12)

    def test_a215_repeated_false_branch(self):
        self.assertEqual(run((False,) * 12), ['29'] * 12)

    def test_a216_phi_result_passed_to_second_callee(self):
        self.assertEqual(run((True, False), via_identity=True), ['13', '29'])

    def test_a217_chained_calls_repeated(self):
        flags = (False, True, True, False) * 3
        self.assertEqual(run(flags, via_identity=True), ['29', '13', '13', '29'] * 3)

    def test_a218_same_vm_multiple_modules(self):
        vm = QRVM()
        self.assertEqual(run((True, False), vm=vm), ['13', '29'])
        self.assertEqual(run((False, True, False), vm=vm), ['29', '13', '29'])

    def test_a219_bytecode_determinism_with_phi_callee(self):
        module = QModule('deterministic', (entry((True, False), via_identity=True), choose(), identity()))
        self.assertEqual(compile_qir_program(module), compile_qir_program(module))

    def test_a220_independent_vm_execution_of_same_bytecode(self):
        module = QModule('isolated', (entry((False, True, False), via_identity=True), choose(), identity()))
        bytecode = compile_qir_program(module)
        for index in range(4):
            with self.subTest(instance=index):
                self.assertEqual(execute(QRVM(), bytecode).splitlines(), ['29', '13', '29'])


if __name__ == '__main__':
    unittest.main()
