"""Exercise wide integer and boolean values across QIR call boundaries."""
import unittest
from frontend.quar.qir.model import QBlock, QFunction, QInstruction, QReturn, QType
from tests.test_ch01_qir_call_execution_a185_a196 import value, run, identity_fn


class WideCallTests(unittest.TestCase):
    def check_integer(self, kind, number, other):
        """Compare the returned value with independent equal and unequal constants."""
        arg, expected, different, result = (value(n, kind) for n in ('arg', 'expected', 'different', 'result'))
        equal, unequal = value('equal', 'bool'), value('unequal', 'bool')
        entry = QFunction('__qir_entry', QType('void'), (), (QBlock('entry', (
            QInstruction('const', (), arg, number),
            QInstruction('const', (), expected, number),
            QInstruction('const', (), different, other),
            QInstruction('call', (arg,), result, 'identity'),
            QInstruction('eq', (result, expected), equal),
            QInstruction('eq', (result, different), unequal),
            QInstruction('print', (equal,)), QInstruction('print', (unequal,)),
        ), QReturn()),))
        self.assertEqual(run(entry, identity_fn(kind=kind)).splitlines(), ['True', 'False'])

    def test_a245_i64_min(self): self.check_integer('i64', -(1<<63), -(1<<63)+1)
    def test_a246_i64_max(self): self.check_integer('i64', (1<<63)-1, (1<<63)-2)
    def test_a247_u64_max(self): self.check_integer('u64', (1<<64)-1, (1<<64)-2)
    def test_a248_u64_high_bit(self): self.check_integer('u64', 1<<63, 0)
    def test_a249_i128_min(self): self.check_integer('i128', -(1<<127), -(1<<127)+1)
    def test_a250_i128_max(self): self.check_integer('i128', (1<<127)-1, (1<<127)-2)
    def test_a251_u128_max(self): self.check_integer('u128', (1<<128)-1, (1<<128)-2)
    def test_a252_u128_high_bit(self): self.check_integer('u128', 1<<127, 0)
    def test_a253_i128_beyond_i64(self): self.check_integer('i128', 1<<80, 0)
    def test_a254_u128_beyond_u64(self): self.check_integer('u128', (1<<80)+1, 1)

    def check_bool(self, flag):
        """Return a boolean through a function and observe it directly."""
        arg, result = value('arg', 'bool'), value('result', 'bool')
        entry = QFunction('__qir_entry', QType('void'), (), (QBlock('entry', (
            QInstruction('const', (), arg, flag),
            QInstruction('call', (arg,), result, 'identity'),
            QInstruction('print', (result,)),
        ), QReturn()),))
        self.assertEqual(run(entry, identity_fn(kind='bool')), str(flag))

    def test_a255_bool_true(self): self.check_bool(True)
    def test_a256_bool_false(self): self.check_bool(False)
