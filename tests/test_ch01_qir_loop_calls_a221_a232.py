"""A221-A232: call-frame isolation when QIR calls occur inside SSA loops."""
import unittest

from frontend.quar.qir.model import (QBlock, QBranch, QFunction, QInstruction,
                                     QJump, QModule, QPhi, QReturn, QType, QValue)
from qrvm.qir_program_backend import compile_qir_program
from qrvm.vm import QRVM
from tests.test_ch01_qir_nested_paths_a77_a88 import execute


def value(name, kind='i32'):
    """Create a typed SSA value."""
    return QValue(name, QType(kind))


def increment():
    """Return a callee that adds one to its argument."""
    argument, one, result = value('arg'), value('one'), value('result')
    return QFunction('increment', QType('i32'), (argument,), (
        QBlock('entry', (QInstruction('const', (), one, 1),
                         QInstruction('add', (argument, one), result)), QReturn(result)),
    ))


def loop(count, initial=0):
    """Build a caller with a loop-carried phi and an interprocedural update."""
    zero, one, bound = value('initial'), value('one'), value('bound')
    index, accumulator = value('index'), value('accumulator')
    next_index, next_accumulator = value('next_index'), value('next_accumulator')
    more = value('more', 'bool')
    instructions = (QInstruction('call', (accumulator,), next_accumulator, 'increment'),)
    return QFunction('loop', QType('i32'), (), (
        QBlock('entry', (QInstruction('const', (), zero, initial),
                         QInstruction('const', (), one, 1),
                         QInstruction('const', (), bound, count)), QJump('head')),
        QBlock('head', (QInstruction('lt', (index, bound), more),), QBranch(more, 'body', 'exit'), (
            QPhi(index, (('entry', value('start_index')), ('body', next_index))),
            QPhi(accumulator, (('entry', zero), ('body', next_accumulator))),
        )),
        QBlock('body', instructions + (QInstruction('add', (index, one), next_index),), QJump('head')),
        QBlock('exit', (), QReturn(accumulator)),
    ))


def module(count, initial=0):
    """Wrap a loop caller and its callee in a printable module."""
    fn = loop(count, initial)
    # The loop index is initialized by a distinct SSA constant in the entry block.
    start = value('start_index')
    first = fn.blocks[0]
    patched = QBlock(first.label, first.instructions + (QInstruction('const', (), start, 0),), first.terminator)
    fn = QFunction(fn.name, fn.return_type, fn.parameters, (patched,) + fn.blocks[1:])
    result = value('printed')
    entry = QFunction('__qir_entry', QType('void'), (), (
        QBlock('entry', (QInstruction('call', (), result, 'loop'),
                         QInstruction('print', (result,))), QReturn()),
    ))
    return QModule('loop_call_frames', (entry, fn, increment()))


def run(count, initial=0, vm=None):
    """Compile and run, checking the VM is clean after execution."""
    return execute(vm if vm is not None else QRVM(), compile_qir_program(module(count, initial)))


class QIRLoopCallsTests(unittest.TestCase):
    def test_a221_zero_calls(self):
        self.assertEqual(run(0), '0')

    def test_a222_one_call(self):
        self.assertEqual(run(1), '1')

    def test_a223_two_calls(self):
        self.assertEqual(run(2), '2')

    def test_a224_twelve_calls(self):
        self.assertEqual(run(12), '12')

    def test_a225_nonzero_initial_accumulator(self):
        self.assertEqual(run(5, 40), '45')

    def test_a226_negative_initial_accumulator(self):
        self.assertEqual(run(7, -10), '-3')

    def test_a227_signed_minimum_without_overflow(self):
        self.assertEqual(run(2, -(1 << 31)), str(-(1 << 31) + 2))

    def test_a228_signed_maximum_without_overflow(self):
        self.assertEqual(run(1, (1 << 31) - 2), str((1 << 31) - 1))

    def test_a229_same_vm_sequential_runs(self):
        vm = QRVM()
        self.assertEqual([run(n, vm=vm) for n in (3, 0, 6, 1)], ['3', '0', '6', '1'])

    def test_a230_compilation_is_deterministic(self):
        ir = module(8, 12)
        self.assertEqual(compile_qir_program(ir), compile_qir_program(ir))

    def test_a231_independent_vm_instances(self):
        bytecode = compile_qir_program(module(9, -3))
        self.assertEqual([execute(QRVM(), bytecode) for _ in range(3)], ['6'] * 3)

    def test_a232_caller_callee_declaration_order(self):
        ir = module(4, 10)
        reversed_ir = QModule(ir.name, (ir.functions[0], ir.functions[2], ir.functions[1]))
        self.assertEqual(execute(QRVM(), compile_qir_program(reversed_ir)), '14')


if __name__ == '__main__':
    unittest.main()
