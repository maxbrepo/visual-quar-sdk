"""Exercise existing typed QRVM binary bitwise instructions through QIR."""
import unittest
from frontend.quar.qir.model import QBlock, QFunction, QInstruction, QReturn, QType
from tests.test_ch01_qir_call_execution_a185_a196 import value, run

class BitwiseTests(unittest.TestCase):
    def check(self, op, kind, left, right, expected):
        a,b,out,want = (value(n,kind) for n in ('a','b','out','want'))
        match = value('match','bool')
        ins = (QInstruction('const',(),a,left), QInstruction('const',(),b,right),
               QInstruction(op,(a,b),out), QInstruction('const',(),want,expected),
               QInstruction('eq',(out,want),match), QInstruction('print',(match,)))
        entry = QFunction('__qir_entry',QType('void'),(),(QBlock('entry',ins,QReturn()),))
        self.assertEqual(run(entry),'True')

    def test_a281_and(self): self.check('bit_and','i32',12,10,8)
    def test_a282_or(self): self.check('bit_or','i32',12,10,14)
    def test_a283_xor(self): self.check('bit_xor','i32',12,10,6)
    def test_a284_left(self): self.check('shl','i32',3,4,48)
    def test_a285_right(self): self.check('shr','i32',48,4,3)
    def test_a286_signed_and(self): self.check('bit_and','i8',-1,42,42)
    def test_a287_signed_xor(self): self.check('bit_xor','i8',-1,42,-43)
    def test_a288_signed_right(self): self.check('shr','i32',-9,2,-3)
    def test_a289_unsigned_high(self): self.check('shl','u64',1,63,1<<63)
    def test_a290_unsigned_right(self): self.check('shr','u128',1<<127,127,1)
    def test_a291_wide_or(self): self.check('bit_or','u128',1<<127,1,(1<<127)|1)
    def test_a292_wide_xor(self): self.check('bit_xor','u128',(1<<128)-1,1<<127,(1<<127)-1)
