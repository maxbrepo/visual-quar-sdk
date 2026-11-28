"""A137-A148: QIR control-flow graph contracts and QRVM path stability."""
import unittest

from frontend.quar.qir.model import QBlock, QBranch, QFunction, QInstruction, QJump, QPhi, QReturn, QType
from frontend.quar.qir.validation import QIRValidationError, validate_function
from qrvm.qir_program_backend import compile_qir_program
from qrvm.vm import QRVM
from tests.test_ch01_qir_nested_paths_a77_a88 import execute
from tests.test_ch01_qir_phi_edges_a113_a124 import diamond, program, swapping_loop, val


def rebuild(function, blocks):
    """Return the same QIR function with replacement blocks."""
    return QFunction(function.name, function.return_type, function.parameters, tuple(blocks))


class CFGContractTests(unittest.TestCase):
    def assert_rejected(self, function):
        """Verify invalid control-flow graphs fail validation."""
        with self.assertRaises(QIRValidationError):
            validate_function(function)

    def run_function(self, function):
        """Compile and execute a valid QIR function; return printed output."""
        validate_function(function)
        return execute(QRVM(), compile_qir_program(program(function)))

    def test_a137_duplicate_block_labels(self):
        fn = diamond(True, 4, 8)
        self.assert_rejected(rebuild(fn, fn.blocks + (fn.blocks[1],)))

    def test_a138_empty_block_label(self):
        fn = diamond(True, 4, 8)
        self.assert_rejected(rebuild(fn, (QBlock('', fn.blocks[0].instructions, fn.blocks[0].terminator),) + fn.blocks[1:]))

    def test_a139_unknown_jump_target(self):
        fn = diamond(True, 4, 8)
        blocks = list(fn.blocks)
        blocks[1] = QBlock('left', blocks[1].instructions, QJump('absent'))
        self.assert_rejected(rebuild(fn, blocks))

    def test_a140_unknown_true_branch_target(self):
        fn = diamond(True, 4, 8)
        blocks = list(fn.blocks)
        blocks[0] = QBlock('entry', blocks[0].instructions, QBranch(val('condition', 'bool'), 'absent', 'right'))
        self.assert_rejected(rebuild(fn, blocks))

    def test_a141_unknown_false_branch_target(self):
        fn = diamond(True, 4, 8)
        blocks = list(fn.blocks)
        blocks[0] = QBlock('entry', blocks[0].instructions, QBranch(val('condition', 'bool'), 'left', 'absent'))
        self.assert_rejected(rebuild(fn, blocks))

    def test_a142_nonboolean_branch_condition(self):
        fn = diamond(True, 4, 8)
        blocks = list(fn.blocks)
        blocks[0] = QBlock('entry', blocks[0].instructions, QBranch(val('condition'), 'left', 'right'))
        self.assert_rejected(rebuild(fn, blocks))

    def test_a143_missing_nonvoid_return(self):
        fn = diamond(True, 4, 8)
        blocks = list(fn.blocks)
        blocks[-1] = QBlock('merge', (), QReturn(), blocks[-1].phis)
        self.assert_rejected(rebuild(fn, blocks))

    def test_a144_return_type_mismatch(self):
        fn = diamond(True, 4, 8)
        blocks = list(fn.blocks)
        blocks[-1] = QBlock('merge', (), QReturn(val('chosen', 'i64')), blocks[-1].phis)
        self.assert_rejected(rebuild(fn, blocks))

    def test_a145_entry_phi_rejected(self):
        fn = diamond(True, 4, 8)
        blocks = list(fn.blocks)
        blocks[0] = QBlock('entry', blocks[0].instructions, blocks[0].terminator,
                           (QPhi(val('bad'), (('left', val('left_value')),)),))
        self.assert_rejected(rebuild(fn, blocks))

    def test_a146_diamond_both_branches(self):
        for flag, expected in ((True, '4'), (False, '8')):
            with self.subTest(flag=flag):
                self.assertEqual(self.run_function(diamond(flag, 4, 8)), expected)

    def test_a147_loop_parity_sequence(self):
        for count in (0, 1, 2, 3, 6, 7):
            with self.subTest(count=count):
                self.assertEqual(self.run_function(swapping_loop(count)), '11' if count % 2 == 0 else '22')

    def test_a148_repeatable_compile_and_execution(self):
        module = program(diamond(False, 5, 19))
        first = compile_qir_program(module)
        self.assertEqual(first, compile_qir_program(module))
        for _ in range(3):
            self.assertEqual(execute(QRVM(), first), '19')


if __name__ == '__main__':
    unittest.main()
