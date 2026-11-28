"""Boolean copy and equality through the canonical QIR backend."""
import unittest
from frontend.quar.qir.model import QBlock, QFunction, QInstruction, QReturn, QType
from tests.test_ch01_qir_call_execution_a185_a196 import value, run, identity_fn


class BooleanContractTests(unittest.TestCase):
    def check_operation(self, op, left, right=None, through_call=False):
        a, b, out = (value(n, 'bool') for n in ('a', 'b', 'out'))
        instructions = [QInstruction('const', (), a, left)]
        if right is not None:
            instructions.append(QInstruction('const', (), b, right))
        instructions.append(QInstruction(op, (a,) if right is None else (a, b), out))
        result = out
        if through_call:
            result = value('returned', 'bool')
            instructions.append(QInstruction('call', (out,), result, 'identity'))
        instructions.append(QInstruction('print', (result,)))
        entry = QFunction('__qir_entry', QType('void'), (), (QBlock('entry', tuple(instructions), QReturn()),))
        expected = left if op == 'copy' else left == right if op == 'eq' else left != right
        self.assertEqual(run(entry, identity_fn(kind='bool')), str(expected))

    def test_a269_copy_true(self): self.check_operation('copy', True)
    def test_a270_copy_false(self): self.check_operation('copy', False)
    def test_a271_eq_tt(self): self.check_operation('eq', True, True)
    def test_a272_eq_tf(self): self.check_operation('eq', True, False)
    def test_a273_eq_ft(self): self.check_operation('eq', False, True)
    def test_a274_eq_ff(self): self.check_operation('eq', False, False)
    def test_a275_ne_tt(self): self.check_operation('ne', True, True)
    def test_a276_ne_tf(self): self.check_operation('ne', True, False)
    def test_a277_ne_ft(self): self.check_operation('ne', False, True)
    def test_a278_ne_ff(self): self.check_operation('ne', False, False)
    def test_a279_copy_call(self): self.check_operation('copy', False, through_call=True)
    def test_a280_equality_call(self): self.check_operation('eq', True, False, through_call=True)
